"""功能2：技能关键词提取服务。

采用 TF-IDF + TextRank 结合的方式提取关键词。
对单条文本，主要用 jieba 分词 + TF-IDF（基于自定义技能词典加权）。
"""
import os
from typing import List, Set

import jieba
import jieba.analyse

from app.core import config
from app.models.schemas import Keyword


def _load_skill_dict() -> Set[str]:
    """加载自定义技能词典（如存在），返回技能词集合。"""
    if config.SKILL_DICT_PATH and os.path.exists(config.SKILL_DICT_PATH):
        jieba.load_userdict(config.SKILL_DICT_PATH)
        with open(config.SKILL_DICT_PATH, encoding="utf-8") as f:
            skills = set()
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # 取第一个空格前的词作为技能词
                word = line.split()[0]
                skills.add(word)
            return skills
    return set()


def _load_stopwords() -> Set[str]:
    """加载停用词表（如存在），返回停用词集合。"""
    if config.STOPWORDS_PATH and os.path.exists(config.STOPWORDS_PATH):
        with open(config.STOPWORDS_PATH, encoding="utf-8") as f:
            return {line.strip() for line in f if line.strip() and not line.startswith("#")}
    return set()


def extract_keywords(text: str, top_k: int = 10) -> List[Keyword]:
    """提取关键词，返回带权重的列表。

    策略：技能词典命中的词优先（权重较高），再融合 TF-IDF 与 TextRank 的结果。
    """
    skills = _load_skill_dict()
    stopwords = _load_stopwords()

    # 用 TF-IDF 提取
    tfidf_kw = jieba.analyse.extract_tags(text, topK=top_k * 3, withWeight=True)

    # 用 TextRank 提取，作为补充
    textrank_kw = jieba.analyse.textrank(text, topK=top_k * 3, withWeight=True)

    # 合并两个来源的权重，并过滤停用词与纯符号/单字
    merged = {}
    for word, weight in tfidf_kw:
        if _is_valid_keyword(word, stopwords):
            merged[word] = merged.get(word, 0.0) + weight
    for word, weight in textrank_kw:
        if _is_valid_keyword(word, stopwords):
            merged[word] = merged.get(word, 0.0) + weight * 0.5

    # 技能词典命中的词，额外加权，让技能词更突出
    for word in list(merged.keys()):
        if word in skills:
            merged[word] *= 1.5

    # 按权重降序排序，取 top_k
    sorted_items = sorted(merged.items(), key=lambda x: x[1], reverse=True)[:top_k]
    return [Keyword(word=w, weight=round(wt, 4)) for w, wt in sorted_items]


def _is_valid_keyword(word: str, stopwords: Set[str]) -> bool:
    """判断词是否为有效关键词：非停用词、非纯符号、非单字符。"""
    word = word.strip()
    if not word or len(word) < 2:
        return False
    if word in stopwords:
        return False
    if not any(ch.isalnum() or "\u4e00" <= ch <= "\u9fff" for ch in word):
        return False
    return True
