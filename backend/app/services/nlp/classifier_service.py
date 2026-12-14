"""简历方向分类服务：加载 sklearn 训练好的分类器，预测简历所属方向。

训练脚本见 backend/train_classifier.py（jieba + TF-IDF + LogisticRegression）。
模型文件：data/classifier/{model.pkl, vectorizer.pkl, classes.pkl}
"""
import os
from typing import Optional

import jieba
import joblib

from app.core import config

_model = None
_vectorizer = None
_classes = None

CLASSIFIER_DIR = os.path.join(config.DATA_DIR, "classifier")


def _load() -> bool:
    """懒加载模型（首次调用时加载）。成功返回 True，模型未训练返回 False。"""
    global _model, _vectorizer, _classes
    if _model is None:
        # 加载技能词典，保持与训练时一致的分词
        if os.path.exists(config.SKILL_DICT_PATH):
            jieba.load_userdict(config.SKILL_DICT_PATH)
        model_path = os.path.join(CLASSIFIER_DIR, "model.pkl")
        vec_path = os.path.join(CLASSIFIER_DIR, "vectorizer.pkl")
        classes_path = os.path.join(CLASSIFIER_DIR, "classes.pkl")
        if not (os.path.exists(model_path) and os.path.exists(vec_path)):
            return False
        _model = joblib.load(model_path)
        _vectorizer = joblib.load(vec_path)
        _classes = joblib.load(classes_path) if os.path.exists(classes_path) else list(_model.classes_)
    return _model is not None


def classify(text: str) -> Optional[dict]:
    """预测简历方向。

    返回 {label, confidence, top:[{label, probability}]}；模型未训练返回 None。
    """
    if not _load():
        return None
    tokens = " ".join(jieba.lcut(text))
    X = _vectorizer.transform([tokens])
    proba = _model.predict_proba(X)[0]
    pred = _model.predict(X)[0]
    pairs = sorted(zip(_classes, proba), key=lambda x: -x[1])
    return {
        "label": pred,
        "confidence": round(float(max(proba)), 4),
        "top": [{"label": l, "probability": round(float(p), 4)} for l, p in pairs[:3]],
    }
