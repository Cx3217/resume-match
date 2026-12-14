"""简历诊断报告接口：一键聚合各 NLP 功能，生成结构化诊断报告。

数据来源（体现「统一主题、完整流程」）：
  1. 实体抽取（功能1）→ 简历基本信息画像；
  2. 关键词提取（功能2）→ 技能关键词；
  3. 方向分类（sklearn 分类器）→ 简历所属技术方向；
  4. 语义匹配（功能3）→ 与目标岗位的匹配分析（若提供岗位）；
  5. 优化建议（功能4）→ 针对性改进建议（若提供岗位）；
  6. 信息完整度评分 → 简历本身的质量评估。
"""
from fastapi import APIRouter, HTTPException

from app.models.schemas import ReportIn
from app.services.nlp.ner_service import extract_entities
from app.services.nlp.keyword_service import extract_keywords
from app.services.nlp.classifier_service import classify
from app.services.nlp.match_service import match
from app.services.nlp.advice_service import generate_advice

router = APIRouter(prefix="/report", tags=["简历诊断报告"])

# 用于信息完整度评分的实体维度
QUALITY_DIMS = ["姓名", "学历", "联系方式", "公司", "工作年限", "职位"]


def _compute_quality(entities: dict, keywords_count: int) -> dict:
    """计算简历信息完整度评分（0~100）。

    信息完整度占 70 分（姓名/学历/联系方式/公司/年限/职位六维各 ~11.7 分），
    技能关键词丰富度占 30 分（按数量阶梯给分）。
    """
    score = 0
    dims_detail = []
    for dim in QUALITY_DIMS:
        vals = entities.get(dim, [])
        hit = len(vals) > 0
        dims_detail.append({"dim": dim, "hit": hit, "value": vals[0] if vals else ""})
        if hit:
            score += 70 / len(QUALITY_DIMS)

    # 技能丰富度（0~30）
    if keywords_count >= 12:
        score += 30
    elif keywords_count >= 8:
        score += 24
    elif keywords_count >= 5:
        score += 16
    elif keywords_count >= 2:
        score += 8

    return {"score": round(score, 1), "dims": dims_detail}


@router.post("/resume")
def resume_report(body: ReportIn):
    """生成简历诊断报告。"""
    resume_text = (body.resume_text or "").strip()
    if not resume_text:
        raise HTTPException(status_code=400, detail="简历内容不能为空")

    job_text = (body.job_text or "").strip()

    # 1. 实体抽取
    entity_dict = {}
    for e in extract_entities(resume_text):
        entity_dict.setdefault(e.label, []).append(e.value)

    # 2. 关键词提取
    keywords = [k.word for k in extract_keywords(resume_text, top_k=12)]

    # 3. 方向分类
    classification = classify(resume_text)

    # 4. 信息完整度评分
    quality = _compute_quality(entity_dict, len(keywords))

    # 5. 匹配分析 + 优化建议（若提供岗位）
    match_result = None
    advice = None
    advice_method = None
    if job_text:
        match_result = match(resume_text, job_text)
        advice, advice_method = generate_advice(resume_text, job_text)

    return {
        "entities": entity_dict,
        "keywords": keywords,
        "classification": classification,
        "quality": quality,
        "match": match_result,
        "advice": advice,
        "advice_method": advice_method,
    }
