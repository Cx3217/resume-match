"""功能4：简历优化建议生成接口。"""
from fastapi import APIRouter

from app.models.schemas import AdviceIn, AdviceOut
from app.services.nlp.advice_service import generate_advice

router = APIRouter(prefix="/advice", tags=["功能4-优化建议生成"])


@router.post("/generate", response_model=AdviceOut)
def generate(data: AdviceIn):
    advice, method = generate_advice(data.resume_text, data.job_text)
    return AdviceOut(advice=advice, method=method)
