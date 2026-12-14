"""向量库服务：封装 Chroma 的读写，供功能3（语义匹配）与功能4（RAG 检索）复用。

提供：
  - upsert_resume / upsert_job：把简历/岗位文本向量化后写入 Chroma；
  - search_jobs：给定简历，检索语义最相近的岗位（功能3 反向检索场景）；
  - 与 database.get_vector_store 解耦，失败时优雅降级（返回 None）。
"""
from typing import List, Optional

from app.core import config
from app.services.nlp.match_service import _get_model


def _encode(texts: List[str]):
    """向量化一批文本（懒加载模型）。"""
    model = _get_model()
    return model.encode(texts, normalize_embeddings=True)


def upsert_resume(resume_id: str, resume_text: str) -> bool:
    """将简历向量写入 Chroma。成功返回 True，失败返回 False。"""
    try:
        from app.core.database import get_vector_store

        store = get_vector_store()
        vec = _encode([resume_text])[0]
        store["resumes"].upsert(
            ids=[resume_id],
            embeddings=[vec.tolist()],
            documents=[resume_text],
        )
        return True
    except Exception:
        return False


def upsert_job(job_id: str, job_text: str) -> bool:
    """将岗位向量写入 Chroma。成功返回 True，失败返回 False。"""
    try:
        from app.core.database import get_vector_store

        store = get_vector_store()
        vec = _encode([job_text])[0]
        store["jobs"].upsert(
            ids=[job_id],
            embeddings=[vec.tolist()],
            documents=[job_text],
        )
        return True
    except Exception:
        return False


def search_jobs(resume_text: str, top_k: int = 5) -> List[dict]:
    """给定简历文本，检索语义最相近的岗位。

    返回 [{job_id, document, distance}]，失败返回空列表。
    """
    try:
        from app.core.database import get_vector_store

        store = get_vector_store()
        vec = _encode([resume_text])[0]
        res = store["jobs"].query(
            query_embeddings=[vec.tolist()],
            n_results=top_k,
            include=["documents", "distances"],
        )
        ids = res.get("ids", [[]])[0]
        docs = res.get("documents", [[]])[0]
        dists = res.get("distances", [[]])[0]
        return [
            {"job_id": i, "document": d, "distance": float(dist)}
            for i, d, dist in zip(ids, docs, dists)
        ]
    except Exception:
        return []


def delete_resume(resume_id: str) -> bool:
    """从 Chroma 删除简历向量。成功返回 True，失败返回 False。"""
    try:
        from app.core.database import get_vector_store

        store = get_vector_store()
        store["resumes"].delete(ids=[resume_id])
        return True
    except Exception:
        return False


def delete_job(job_id: str) -> bool:
    """从 Chroma 删除岗位向量。成功返回 True，失败返回 False。"""
    try:
        from app.core.database import get_vector_store

        store = get_vector_store()
        store["jobs"].delete(ids=[job_id])
        return True
    except Exception:
        return False
