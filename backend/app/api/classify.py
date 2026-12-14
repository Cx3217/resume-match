"""简历方向分类接口。"""
from fastapi import APIRouter

from app.models.schemas import TextIn
from app.services.nlp.classifier_service import classify

router = APIRouter(prefix="/classify", tags=["方向分类"])


@router.post("")
def classify_resume(body: TextIn):
    """预测简历所属方向（需先运行 backend/train_classifier.py 训练模型）。"""
    result = classify(body.text)
    if result is None:
        return {"available": False, "message": "分类模型未训练，请先运行 backend/train_classifier.py"}
    result["available"] = True
    return result
