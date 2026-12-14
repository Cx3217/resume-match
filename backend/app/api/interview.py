"""面试题生成接口：基于岗位 JD 提取技能，生成针对性面试题。

生成策略：
  1. 从 JD 中提取技能词（复用 match_service 的技能提取）；
  2. 按技能类别（编程语言 / 算法 / 数据库 / 框架 / 运维 / 通用）匹配对应题库；
  3. 生成「技术题 + 项目题 + 行为题」三类的结构化面试题；
  4. 若配置大模型则用大模型生成，否则模板兜底。

这是必选文本生成功能的延伸（生成式），体现「按岗位定制」的智能。
"""
from typing import List

from fastapi import APIRouter, HTTPException

from app.models.schemas import InterviewIn
from app.services.nlp.match_service import _extract_skill_terms, _load_skill_category

router = APIRouter(prefix="/interview", tags=["面试题生成"])

# 通用行为面试题
BEHAVIOR_QUESTIONS = [
    "请介绍一下你最有成就感的项目，你的角色和贡献是什么？",
    "遇到技术难题或项目延期时，你是如何解决的？",
    "为什么选择离开上一家公司 / 为什么想来我们这里？",
    "未来 3 年的职业规划是什么？",
]

# 通用项目面试题
PROJECT_QUESTIONS = [
    "挑一个你简历里的项目，讲讲它的整体架构和你的设计思路。",
    "在项目里你做过的性能优化或重构，效果如何量化？",
    "你如何处理线上突发故障？请举一个具体例子。",
]

# 按技能类别对应的技术面试题库
SKILL_QUESTION_BANK = {
    "编程语言": [
        "讲讲 {skill} 的内存管理与垃圾回收机制。",
        "{skill} 的多线程/并发模型是怎样的？你踩过哪些坑？",
        "{skill} 中你最常用但容易用错的一个特性是什么？",
    ],
    "算法": [
        "用 {skill} 手写一个常见算法题，并分析时间/空间复杂度。",
        "讲讲 {skill} 的核心思想，以及它适用的业务场景。",
        "如何评估一个 {skill} 模型的性能？你常用哪些指标？",
    ],
    "数据库": [
        "讲讲 {skill} 的索引原理，什么情况下索引会失效？",
        "{skill} 的事务隔离级别有哪些？请分别说明。",
        "如何优化一条慢查询？以 {skill} 为例说明排查思路。",
    ],
    "框架": [
        "讲讲 {skill} 的核心原理 / 生命周期，你的理解是什么？",
        "{skill} 相比同类框架的优缺点是什么？你如何选型？",
        "你在项目里如何深度使用 {skill}？举一个具体实践。",
    ],
    "运维": [
        "用 {skill} 搭建一套高可用环境的思路是什么？",
        "讲一次你用 {skill} 排查线上问题的经历。",
        "{skill} 的最佳实践有哪些？你如何落地？",
    ],
}

# 技能词 -> 类别（复用 skill_category.json 的映射）
_CATEGORY_HINT = {
    "Python": "编程语言", "Java": "编程语言", "C++": "编程语言", "Go": "编程语言",
    "JavaScript": "编程语言", "TypeScript": "编程语言", "Kotlin": "编程语言", "Shell": "编程语言",
    "机器学习": "算法", "深度学习": "算法", "自然语言处理": "算法", "推荐系统": "算法",
    "数据挖掘": "算法", "大语言模型": "算法", "LLM": "算法",
    "MySQL": "数据库", "Redis": "数据库", "PostgreSQL": "数据库", "MongoDB": "数据库", "SQL": "数据库",
    "Spring": "框架", "Vue": "框架", "React": "框架", "Flask": "框架", "FastAPI": "框架",
    "PyTorch": "框架", "TensorFlow": "框架", "Flutter": "框架", "Django": "框架",
    "Docker": "运维", "Kubernetes": "运维", "Linux": "运维", "Nginx": "运维",
    "AWS": "运维", "CI/CD": "运维", "Hadoop": "运维", "Spark": "运维", "Flink": "运维",
}


def _classify_skill(skill: str, category: dict) -> str:
    """判断技能属于哪个题库类别。"""
    if skill in _CATEGORY_HINT:
        return _CATEGORY_HINT[skill]
    cat = category.get(skill, "")
    # 技能分类映射里的大类名做归一化
    if cat in ("编程语言", "前端", "后端"):
        return "编程语言"
    if cat in ("算法", "机器学习", "自然语言处理", "数据科学"):
        return "算法"
    if cat in ("数据库",):
        return "数据库"
    if cat in ("框架", "Web框架", "深度学习框架"):
        return "框架"
    if cat in ("运维", "容器", "云"):
        return "运维"
    return "通用"


def _generate_by_template(skills: List[str], category: dict, count: int) -> dict:
    """模板兜底生成面试题。"""
    tech_questions: List[str] = []
    used_skills = set()
    for skill in skills:
        if len(tech_questions) >= max(count - 4, 2):
            break
        skill_cat = _classify_skill(skill, category)
        bank = SKILL_QUESTION_BANK.get(skill_cat, SKILL_QUESTION_BANK["编程语言"])
        # 每个技能取一道题，避免重复
        if skill in used_skills:
            continue
        used_skills.add(skill)
        q = bank[len(tech_questions) % len(bank)].format(skill=skill)
        tech_questions.append(q)

    # 补足技术题
    fallback = [
        "请介绍你最近在技术上主动学习的一个方向，为什么选它？",
        "你如何保证自己代码的质量？谈谈测试、Code Review 的经验。",
    ]
    while len(tech_questions) < max(count - 4, 2) and fallback:
        tech_questions.append(fallback.pop(0))

    return {
        "tech": tech_questions,
        "project": PROJECT_QUESTIONS[:2],
        "behavior": BEHAVIOR_QUESTIONS[:2],
    }


@router.post("/questions")
def interview_questions(body: InterviewIn):
    """基于 JD 生成面试题。"""
    jd_text = (body.job_text or "").strip()
    if not jd_text:
        raise HTTPException(status_code=400, detail="岗位描述不能为空")

    skills = _extract_skill_terms(jd_text)
    category = _load_skill_category()
    questions = _generate_by_template(skills, category, body.count)

    return {
        "skills": skills,
        "tech": questions["tech"],
        "project": questions["project"],
        "behavior": questions["behavior"],
        "method": "template",
    }
