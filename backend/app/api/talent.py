"""人才搜索接口：HR 输入岗位 JD，反向从简历库检索最匹配的人才。

这是「岗位推荐（简历→岗位）」的反向链路，补全双向匹配闭环：
  简历 → 岗位（/recommend）：求职者视角，找适合的岗位；
  岗位 → 简历（/talents/search）：HR 视角，找适合的人才。
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.schemas import TalentSearchIn
from app.models.tables import Resume
from app.services.nlp.match_service import match
from app.services.nlp.ner_service import extract_entities

router = APIRouter(prefix="/talents", tags=["人才搜索"])


@router.post("/search")
def search_talents(body: TalentSearchIn, db: Session = Depends(get_db)):
    """给定岗位 JD，返回匹配度降序的 Top-N 份简历。"""
    jd_text = (body.jd_text or "").strip()
    if not jd_text:
        raise HTTPException(status_code=400, detail="岗位描述不能为空")

    resumes = db.query(Resume).all()
    if not resumes:
        raise HTTPException(status_code=400, detail="简历库为空，请先导入简历")

    results = []
    for r in resumes:
        m = match(r.raw_text, jd_text)

        # 从简历中提取姓名、学历等关键信息，便于 HR 快速浏览
        name, education, years, position = "", "", "", ""
        for e in extract_entities(r.raw_text):
            if e.label == "姓名" and not name:
                name = e.value
            elif e.label == "学历" and not education:
                education = e.value
            elif e.label == "工作年限" and not years:
                years = e.value
            elif e.label == "职位" and not position:
                position = e.value

        results.append({
            "resume_id": r.id,
            "title": r.title or name or "简历",
            "name": name,
            "education": education,
            "years": years,
            "position": position,
            "score": m["score"],
            "semantic_similarity": m["semantic_similarity"],
            "skill_coverage": m["skill_coverage"],
            "matched_skills": m["matched_skills"],
            "missing_skills": m["missing_skills"],
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return {
        "total": len(results),
        "talents": results[: body.top_k],
    }
