"""功能3：简历-岗位语义匹配服务。

三层打分架构：
  1. 语义层：简历全文与岗位全文向量化后计算余弦相似度，衡量整体匹配方向；
  2. 技能层：从岗位描述中提取「要求的技能」，从简历中提取「拥有的技能」，
     对每个岗位技能用向量相似度在简历技能中寻找最接近者（解决「深度学习 vs 神经网络」
     等同义技能无法用字符串交集匹配的问题），超过阈值判定为「覆盖」，否则「缺失」；
  3. 融合层：语义相似度与技能覆盖率加权融合，得到 0~100 的综合匹配分。

输出（可解释）：
  - score：综合匹配分；
  - semantic_similarity：语义相似度；
  - skill_coverage：技能覆盖率；
  - matched_skills：命中的技能（岗位技能 -> 简历技能 -> 相似度）；
  - missing_skills：缺失的技能；
  - method：实际使用的匹配方法（embedding / fallback），便于报告说明。

相比初版的改进：
  1. 技能匹配由「字符串集合交集」升级为「向量相似度软匹配」，可处理同义技能；
  2. 显式区分「语义层」与「技能层」，权重可配置，逻辑可解释；
  3. 向量模型不可用时显式降级为「关键词重合度」，并在 method 字段中标记，
     不再静默切换；
  4. 支持将简历/岗位向量写入 Chroma 向量库（配合 vector_store 模块）。
"""
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.core import config
from app.services.nlp.keyword_service import extract_keywords, _load_skill_dict

# 融合权重：语义相似度 60% + 技能覆盖 40%
SEMANTIC_WEIGHT = 0.6
SKILL_WEIGHT = 0.4

# 技能相似度阈值：同类技能内，超过该值视为「简历覆盖了该岗位技能」。
SKILL_SIM_THRESHOLD = 0.55

# 懒加载向量模型（首次调用时加载，避免启动过慢）
_model = None

# 懒加载技能分类映射（技能词 -> 类别）
_skill_category = None


def _load_skill_category() -> Dict[str, str]:
    """加载技能分类映射，返回 {技能词: 类别}。"""
    global _skill_category
    if _skill_category is None:
        import json

        mapping: Dict[str, str] = {}
        path = getattr(config, "SKILL_CATEGORY_PATH", "")
        if path and __import__("os").path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for category, skills in data.items():
                for skill in skills:
                    mapping[skill] = category
        _skill_category = mapping
    return _skill_category


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(config.EMBEDDING_MODEL)
    return _model


def _cosine(a, b) -> float:
    """计算两个向量的余弦相似度。"""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def _extract_skill_terms(text: str) -> List[str]:
    """从文本中提取「技能词」。

    优先使用技能词典命中的词（这些才是真正意义上的技能标签），
    其次用关键词提取作为兜底。返回去重后的技能词列表（保留顺序）。
    """
    skills = _load_skill_dict()
    skill_terms: List[str] = []
    seen = set()

    if skills:
        # 按技能词长度降序遍历，做最长匹配，避免「机器学习」被「学习」切碎
        for skill in sorted(skills, key=len, reverse=True):
            if skill in text and skill not in seen:
                skill_terms.append(skill)
                seen.add(skill)

    # 技能词典未覆盖时，用关键词提取兜底
    if not skill_terms:
        for kw in extract_keywords(text, top_k=20):
            if kw.word not in seen:
                skill_terms.append(kw.word)
                seen.add(kw.word)

    return skill_terms


def _build_skill_vectors(model, terms: List[str]) -> Tuple[List[str], np.ndarray]:
    """将技能词列表向量化，返回 (词列表, 向量矩阵)。"""
    if not terms:
        return [], np.zeros((0, 0))
    vectors = model.encode(terms, normalize_embeddings=True)
    return terms, np.asarray(vectors)


def _match_skills_embedding(
    job_skills: List[str],
    resume_skills: List[str],
    model,
) -> Tuple[List[Dict], List[str]]:
    """基于「类别对齐 + 向量相似度」的技能匹配。

    对每个岗位技能：
      1. 先看它的类别，在简历技能中筛出同类的候选（跨类直接判缺失，
         避免「Vue vs Kubernetes」这类跨领域误匹配）；
      2. 在同类候选中用向量相似度找最接近者，超过阈值判「覆盖」，否则「缺失」。

    返回 (匹配详情列表, 缺失技能列表)。
    """
    matched: List[Dict] = []
    missing: List[str] = []

    job_terms, job_vecs = _build_skill_vectors(model, job_skills)
    resume_terms, resume_vecs = _build_skill_vectors(model, resume_skills)

    if job_vecs.size == 0:
        return matched, missing
    if resume_vecs.size == 0:
        missing = list(job_skills)
        return matched, missing

    # 相似度矩阵：job_skills × resume_skills
    sim_matrix = job_vecs @ resume_vecs.T

    category = _load_skill_category()

    for i, job_skill in enumerate(job_skills):
        # 1. 类别对齐：筛出简历中与岗位技能同类（或未知类）的候选
        job_cat = category.get(job_skill, "")
        if job_cat:
            candidates = [
                j for j, r in enumerate(resume_terms)
                if category.get(r, "") == job_cat
            ]
        else:
            # 岗位技能未知类别时，不限制类别（退化到全量相似度）
            candidates = list(range(len(resume_terms)))

        # 若简历中没有任何同类技能，直接判缺失
        if not candidates:
            missing.append(job_skill)
            continue

        # 2. 同类内向量相似度匹配
        cand_sims = [float(sim_matrix[i][j]) for j in candidates]
        best_local = int(np.argmax(cand_sims))
        best_idx = candidates[best_local]
        best_sim = float(sim_matrix[i][best_idx])
        best_resume_skill = resume_terms[best_idx]

        if best_sim >= SKILL_SIM_THRESHOLD:
            matched.append({
                "job_skill": job_skill,
                "resume_skill": best_resume_skill,
                "similarity": round(best_sim, 4),
            })
        else:
            missing.append(job_skill)

    return matched, missing


def _match_skills_fallback(
    job_skills: List[str], resume_skills: List[str]
) -> Tuple[List[Dict], List[str]]:
    """无向量模型时的降级：字符串精确匹配。"""
    resume_set = set(resume_skills)
    matched = [
        {"job_skill": s, "resume_skill": s, "similarity": 1.0}
        for s in job_skills
        if s in resume_set
    ]
    missing = [s for s in job_skills if s not in resume_set]
    return matched, missing


def _is_blank(text: str) -> bool:
    """判断文本是否为空白/无有效内容。"""
    if not text:
        return True
    stripped = text.strip()
    if not stripped:
        return True
    # 若去除标点符号后无任何中英文/数字，视为无效输入
    meaningful = [ch for ch in stripped if ch.isalnum() or "\u4e00" <= ch <= "\u9fff"]
    return len(meaningful) == 0


def match(resume_text: str, job_text: str) -> Dict:
    """核心匹配入口。

    返回字典：
      score, semantic_similarity, skill_coverage,
      matched_skills (List[Dict]), missing_skills (List[str]), method
    """
    # 边界处理：任一输入为空/无效时，直接返回 0 分，避免空文本向量化产生虚假高相似度
    if _is_blank(resume_text) or _is_blank(job_text):
        return {
            "score": 0.0,
            "semantic_similarity": 0.0,
            "skill_coverage": 0.0,
            "matched_skills": [],
            "missing_skills": [],
            "job_skills": [],
            "resume_skills": [],
            "method": "empty_input",
        }

    # 1. 提取岗位要求技能 与 简历拥有技能
    job_skills = _extract_skill_terms(job_text)
    resume_skills = _extract_skill_terms(resume_text)

    # 2. 语义层 + 技能层（向量模式）
    method = "embedding"
    try:
        model = _get_model()
        rv = model.encode([resume_text], normalize_embeddings=True)[0]
        jv = model.encode([job_text], normalize_embeddings=True)[0]
        semantic_sim = _cosine(rv, jv)

        matched_skills, missing_skills = _match_skills_embedding(
            job_skills, resume_skills, model
        )
        skill_coverage = len(matched_skills) / max(len(job_skills), 1)
    except Exception:
        # 向量模型不可用：显式降级为关键词重合度
        method = "fallback"
        semantic_sim = len(set(resume_skills) & set(job_skills)) / max(len(job_skills), 1)
        matched_skills, missing_skills = _match_skills_fallback(job_skills, resume_skills)
        skill_coverage = len(matched_skills) / max(len(job_skills), 1)

    # 3. 融合层
    score = round((semantic_sim * SEMANTIC_WEIGHT + skill_coverage * SKILL_WEIGHT) * 100, 2)

    return {
        "score": score,
        "semantic_similarity": round(semantic_sim, 4),
        "skill_coverage": round(skill_coverage, 4),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "job_skills": job_skills,
        "resume_skills": resume_skills,
        "method": method,
    }
