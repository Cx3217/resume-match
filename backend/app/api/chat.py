"""求职助手接口：基于岗位库的检索增强问答（RAG）。

流程：
  1. 意图识别：判断用户提问类型（岗位推荐 / 薪资 / 城市 / 技能要求 / 面试 / 简历）；
  2. 检索召回：将用户提问向量化，与岗位库所有 JD 计算余弦相似度，召回 Top-K；
  3. 生成回答：优先调用大模型（若配置），否则基于召回的岗位信息用模板生成结构化回答，
     并附上「检索依据」使 RAG 可解释。

这是必选文本生成功能中的「问答」形态，体现检索增强生成（RAG）的技术含量。
"""
from typing import List, Optional, Tuple

import numpy as np
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core import config
from app.core.database import get_db
from app.models.schemas import ChatIn
from app.models.tables import Job
from app.services.nlp.match_service import _get_model

router = APIRouter(prefix="/chat", tags=["求职助手"])

# 意图关键词（按优先级匹配）
INTENT_KEYWORDS = [
    ("薪资", ["薪资", "工资", "待遇", "多少k", "多少K", "月薪", "薪酬", "薪水"]),
    ("城市", ["城市", "地点", "在哪儿", "在哪", "哪里", "地区", "base"]),
    ("技能", ["技能", "要求", "需要会", "会什么", "技术栈", "能力", "必备"]),
    ("推荐", ["推荐", "适合", "匹配", "什么工作", "哪些岗位", "什么岗位", "投什么", "找什么工作"]),
    ("面试", ["面试", "面经", "笔试", "考察"]),
    ("简历", ["简历", "怎么写", "润色", "优化", "改简历"]),
]


def _detect_intent(message: str) -> str:
    """基于关键词的意图识别，返回意图类型。"""
    for intent, kws in INTENT_KEYWORDS:
        for kw in kws:
            if kw in message:
                return intent
    return "综合"


def _retrieve(message: str, jobs: List[Job], top_k: int = 3) -> List[dict]:
    """向量召回：提问与岗位 JD 计算语义相似度，返回 Top-K 相关岗位。"""
    if not jobs:
        return []
    try:
        model = _get_model()
        qv = model.encode([message], normalize_embeddings=True)[0]
        jds = [j.jd_text for j in jobs]
        jv = model.encode(jds, normalize_embeddings=True)
        sims = np.asarray(jv) @ qv  # 余弦相似度（已归一化）
        order = np.argsort(-sims)[:top_k]
        return [
            {
                "job_id": jobs[i].id,
                "title": jobs[i].title,
                "company": jobs[i].company or "某公司",
                "city": jobs[i].city or "",
                "salary_min": jobs[i].salary_min,
                "salary_max": jobs[i].salary_max,
                "experience": jobs[i].experience or "",
                "education": jobs[i].education or "",
                "industry": jobs[i].industry or "",
                "jd_text": jobs[i].jd_text,
                "similarity": round(float(sims[i]), 4),
            }
            for i in order
        ]
    except Exception:
        return []


def _answer_by_template(message: str, intent: str, retrieved: List[dict]) -> str:
    """模板兜底生成回答（无需大模型）。"""
    if intent == "薪资":
        if not retrieved:
            return "目前岗位库为空，暂无薪资数据。请先到「岗位库」添加一些岗位，我就能帮你分析薪资啦。"
        salaried = [j for j in retrieved if j["salary_max"]]
        if salaried:
            lo = min(j["salary_min"] or 0 for j in salaried)
            hi = max(j["salary_max"] for j in salaried)
            lines = "\n".join(
                f"· {j['title']}：{j['salary_min'] or '面议'}-{j['salary_max'] or '面议'}K"
                for j in salaried[:5]
            )
            return f"与你问题相关的岗位薪资区间约为 {lo}-{hi}K，具体如下：\n{lines}\n（薪资随城市、经验浮动，以上为岗位库内的参考数据。）"
        return "相关岗位暂未填写薪资，建议查看岗位详情或放宽筛选。"

    if intent == "城市":
        if not retrieved:
            return "岗位库为空，暂无城市分布数据。"
        cities = [j["city"] for j in retrieved if j["city"]]
        if not cities:
            return "相关岗位暂未标注城市。"
        from collections import Counter

        dist = Counter(cities)
        lines = "\n".join(f"· {c}：{n} 个岗位" for c, n in dist.most_common())
        return f"相关岗位的城市分布：\n{lines}"

    if intent == "技能":
        if not retrieved:
            return "岗位库为空，暂无技能要求数据。"
        from app.services.nlp.keyword_service import extract_keywords

        all_kw = set()
        for j in retrieved:
            all_kw.update(k.word for k in extract_keywords(j["jd_text"], top_k=8))
        return f"综合来看，这些岗位普遍要求的技能包括：{'、'.join(list(all_kw)[:15])}。"

    if intent == "推荐":
        if not retrieved:
            return "岗位库为空，暂时无法推荐。请先到「岗位库」添加岗位，或告诉我你的技能方向，我帮你分析。"
        lines = "\n".join(
            f"· {j['title']} @ {j['city'] or '全国'}（{j['salary_min'] or '面议'}-{j['salary_max'] or '面议'}K）"
            for j in retrieved
        )
        return f"根据你的描述，以下几个岗位可能适合你：\n{lines}\n\n你可以去「职位广场」查看详情，或用「按简历匹配度排序」更精准地匹配。"

    if intent == "面试":
        if not retrieved:
            return "岗位库为空，暂无面试参考。"
        return "建议重点准备：① 岗位 JD 中列出的核心技能（如算法题、框架原理）；② 2~3 个能体现你项目深度的案例；③ 常见行为面（为什么离开上家、职业规划）。也可以到「面试题生成」功能，基于具体岗位生成针对性题目。"

    if intent == "简历":
        return "简历优化小贴士：① 开头写 3~5 行与目标岗位强相关的自我评价；② 技能按岗位要求排序、前置核心技能；③ 项目经历用「技能 + 业务 + 量化结果」结构；④ 年限、学历等用规范表述。你可以到「简历诊断报告」功能，粘贴简历一键生成完整诊断。"

    # 综合意图
    if not retrieved:
        return "我是求职助手，可以帮你：① 推荐岗位；② 查询薪资/城市分布；③ 了解技能要求；④ 准备面试；⑤ 优化简历。试试直接问我，例如「有哪些算法岗位」或「前端工程师薪资多少」。"
    lines = "\n".join(
        f"· {j['title']} @ {j['city'] or '全国'}（{j['salary_min'] or '面议'}-{j['salary_max'] or '面议'}K）"
        for j in retrieved
    )
    return f"我理解你的问题，并检索到了以下相关岗位：\n{lines}\n\n你可以继续问我更具体的问题（如薪资、技能要求、城市分布），或使用「职位广场」「岗位推荐」功能进一步筛选。"


def _answer_by_llm(message: str, retrieved: List[dict]) -> str:
    """调用大模型生成回答（OpenAI 兼容，需配置 LLM_API_KEY）。"""
    import requests

    ctx = "\n".join(
        f"- {j['title']}（{j['company']}，{j['city'] or '全国'}，"
        f"{j['salary_min'] or '面议'}-{j['salary_max'] or '面议'}K，{j['industry'] or '不限'}）：{j['jd_text'][:120]}"
        for j in retrieved
    )
    prompt = (
        "你是「AI 招聘助手」，请基于以下岗位库信息回答用户的问题，"
        "回答要具体、有帮助，控制在 150 字以内。\n\n"
        f"【岗位库信息】\n{ctx or '（无）'}\n\n【用户问题】\n{message}"
    )
    resp = requests.post(
        f"{config.LLM_API_BASE}/chat/completions",
        headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
        json={"model": config.LLM_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.6},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


@router.post("")
def chat(body: ChatIn, db: Session = Depends(get_db)):
    """求职助手主入口：意图识别 → 检索召回 → 生成回答。"""
    message = (body.message or "").strip()
    if not message:
        return {"answer": "请先输入你的问题～", "method": "empty", "intent": "综合", "retrieved": []}

    intent = _detect_intent(message)
    jobs = db.query(Job).all()
    retrieved = _retrieve(message, jobs, top_k=3)

    method = "template"
    if config.LLM_API_KEY and config.LLM_API_BASE and config.LLM_MODEL:
        try:
            answer = _answer_by_llm(message, retrieved)
            method = "llm"
        except Exception:
            answer = _answer_by_template(message, intent, retrieved)
    else:
        answer = _answer_by_template(message, intent, retrieved)

    return {
        "answer": answer,
        "method": method,
        "intent": intent,
        "retrieved": retrieved,
    }
