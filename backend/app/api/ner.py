"""功能1：简历实体抽取接口。"""
from fastapi import APIRouter

from app.models.schemas import TextIn, NerOut
from app.services.nlp.ner_service import extract_entities

router = APIRouter(prefix="/ner", tags=["功能1-实体抽取"])


@router.post("/extract", response_model=NerOut)
def extract(data: TextIn):
    entities = extract_entities(data.text)
    return NerOut(entities=entities)
