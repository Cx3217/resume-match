"""功能2：技能关键词提取接口。"""
from fastapi import APIRouter

from app.models.schemas import TextIn, KeywordOut
from app.services.nlp.keyword_service import extract_keywords

router = APIRouter(prefix="/keyword", tags=["功能2-关键词提取"])


@router.post("/extract", response_model=KeywordOut)
def extract(data: TextIn, top_k: int = 10):
    keywords = extract_keywords(data.text, top_k=top_k)
    return KeywordOut(keywords=keywords)
