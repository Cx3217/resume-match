"""功能3：简历-岗位语义匹配接口。"""
from fastapi import APIRouter

from app.models.schemas import MatchIn, MatchOut
from app.services.nlp.match_service import match

router = APIRouter(prefix="/match", tags=["功能3-语义匹配"])


@router.post("/score", response_model=MatchOut)
def score(data: MatchIn):
    """计算简历与岗位的综合匹配分，返回可解释的匹配详情。"""
    result = match(data.resume_text, data.job_text)
    return MatchOut(**result)
