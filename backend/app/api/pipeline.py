"""一键全流程聚合接口：串联四个核心功能。

输入一份简历 + 一份岗位描述，一次调用依次执行：
  功能1 实体抽取 -> 功能2 关键词提取 -> 功能3 语义匹配 -> 功能4 优化建议生成

返回各功能的完整结果，供前端流水线展示，也便于报告「系统集成」章节说明
功能之间的数据流向与协同。
"""
from fastapi import APIRouter

from pydantic import BaseModel, Field
from typing import List, Optional

from app.models.schemas import NerOut, KeywordOut, MatchOut, AdviceOut
from app.services.nlp.ner_service import extract_entities
from app.services.nlp.keyword_service import extract_keywords
from app.services.nlp.match_service import match
from app.services.nlp.advice_service import generate_advice

router = APIRouter(prefix="/pipeline", tags=["一键全流程"])


class PipelineIn(BaseModel):
    resume_text: str = Field(..., description="简历原文")
    job_text: str = Field(..., description="岗位描述（JD）")
    top_k: int = Field(10, description="关键词提取数量")


class PipelineOut(BaseModel):
    ner: NerOut
    keywords: KeywordOut
    match: MatchOut
    advice: AdviceOut


@router.post("/run", response_model=PipelineOut)
def run(data: PipelineIn):
    """一键执行完整流程。"""
    # 功能1：实体抽取
    entities = extract_entities(data.resume_text)
    ner_out = NerOut(entities=entities)

    # 功能2：关键词提取（对简历 + 岗位分别提，合并去重）
    resume_kw = extract_keywords(data.resume_text, top_k=data.top_k)
    job_kw = extract_keywords(data.job_text, top_k=data.top_k)
    seen = set()
    merged = []
    for kw in resume_kw + job_kw:
        if kw.word not in seen:
            seen.add(kw.word)
            merged.append(kw)
    kw_out = KeywordOut(keywords=merged)

    # 功能3：语义匹配
    match_result = match(data.resume_text, data.job_text)
    match_out = MatchOut(**match_result)

    # 功能4：优化建议生成（复用功能3 的结果）
    advice_list, method = generate_advice(data.resume_text, data.job_text)
    advice_out = AdviceOut(advice=advice_list, method=method)

    return PipelineOut(
        ner=ner_out,
        keywords=kw_out,
        match=match_out,
        advice=advice_out,
    )
