"""岗位智能推荐接口：一份简历匹配库内所有岗位，返回 Top-N 排序。

两阶段检索策略（答辩可讲的算法设计点）：
  1. 语义召回：用 Chroma 向量库检索语义最相近的岗位（候选集）；
  2. 精确匹配：对候选岗位用 match_service 的三层打分做精排。
岗位数量较少（<=15）时直接全量精排，保证结果最准确。
"""
import datetime
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.schemas import RecommendIn
from app.models.tables import Resume, Job, MatchRecord
from app.services.nlp.match_service import match
from app.services.nlp.vector_store import search_jobs, upsert_resume

router = APIRouter(prefix="/recommend", tags=["岗位推荐"])

# 岗位数超过该阈值时启用「向量召回 + 精排」两阶段，否则全量精排
RECALL_THRESHOLD = 15


@router.post("")
def recommend(body: RecommendIn, db: Session = Depends(get_db)):
    """对简历做岗位推荐，返回匹配度降序的 Top-N 岗位。"""
    resume_text = body.resume_text
    resume_id = body.resume_id
    top_k = body.top_k

    # 1. 确定简历文本与 id（若未入库则自动入库，便于历史记录关联）
    if resume_id is not None:
        r = db.query(Resume).filter(Resume.id == resume_id).first()
        if not r:
            raise HTTPException(status_code=404, detail="简历不存在")
        resume_text = r.raw_text
    elif resume_text and resume_text.strip():
        title = ""
        for line in resume_text.splitlines():
            if line.strip():
                title = line.strip()[:20]
                break
        r = Resume(title=title or "简历", raw_text=resume_text, created_at=datetime.datetime.now())
        db.add(r)
        db.commit()
        db.refresh(r)
        resume_id = r.id
        upsert_resume(str(r.id), resume_text)
    else:
        raise HTTPException(status_code=400, detail="请提供简历文本或简历 id")

    # 2. 拉取库内所有岗位
    jobs = db.query(Job).all()
    if not jobs:
        raise HTTPException(status_code=400, detail="岗位库为空，请先添加岗位")

    # 3. 语义召回（岗位多时启用）
    recall_method = "full_scan"
    recalled_ids = set()
    if len(jobs) > RECALL_THRESHOLD:
        recall_method = "embedding"
        recalled = search_jobs(resume_text, top_k=max(top_k, 10))
        recalled_ids = {
            int(x["job_id"])
            for x in recalled
            if x.get("job_id") and str(x["job_id"]).isdigit()
        }
        if not recalled_ids:
            recall_method = "full_scan_fallback"

    # 4. 精排打分
    results = []
    for job in jobs:
        if recalled_ids and job.id not in recalled_ids:
            continue
        m = match(resume_text, job.jd_text)
        results.append({
            "job_id": job.id,
            "job_title": job.title,
            "score": m["score"],
            "semantic_similarity": m["semantic_similarity"],
            "skill_coverage": m["skill_coverage"],
            "matched_skills": m["matched_skills"],
            "missing_skills": m["missing_skills"],
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    results = results[:top_k]

    # 5. 存历史记录（top-1 作为本次推荐的代表）
    if results:
        top = results[0]
        rec = MatchRecord(
            resume_id=resume_id,
            job_id=top["job_id"],
            score=top["score"],
            gap=json.dumps(results, ensure_ascii=False),
            created_at=datetime.datetime.now(),
        )
        db.add(rec)
        db.commit()

    return {
        "resume_id": resume_id,
        "total_jobs": len(jobs),
        "recall_method": recall_method,
        "recommendations": results,
    }
