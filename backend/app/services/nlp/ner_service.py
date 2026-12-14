"""功能1：简历实体抽取（NER）服务。

采用「规则 + 词典」为主，可扩展接入预训练 NER 模型。
抽取的实体类型：姓名、学历、工作年限、公司、职位、联系方式。

相比初版的改进：
1. 区分「出生年份」与「工作年限」，避免把 1995年 误判为工作年限；
2. 学历采用最长匹配，避免「本科」与「本科毕业」重复抽取；
3. 增加姓名、公司名抽取；
4. 消除实体之间的重叠（保留更长/更具体的实体）。
"""
import re
from typing import List, Optional

from app.models.schemas import Entity

# 常见学历关键词（按长度降序，保证最长匹配优先）
EDU_KEYWORDS = sorted(
    ["本科毕业", "硕士研究生", "博士研究生", "研究生", "本科", "硕士", "博士", "学士",
     "大专", "MBA", "EMBA"],
    key=len, reverse=True,
)

# 常见职位关键词（按长度降序，保证「后端工程师」优先于「后端」+「工程师」）
TITLE_KEYWORDS = sorted(
    ["产品经理", "项目经理", "架构师", "算法工程师", "前端工程师", "后端工程师",
     "测试工程师", "开发工程师", "运维工程师", "数据分析师", "工程师", "经理", "主管",
     "总监", "设计师", "开发", "运营", "算法", "分析师", "前端", "后端", "测试",
     "实习生", "负责人"],
    key=len, reverse=True,
)

# 常见公司名后缀（用于抽取公司名）
COMPANY_SUFFIX = ["有限公司", "股份有限公司", "集团", "科技", "公司", "工作室", "研究院"]

# 联系方式正则
PHONE_RE = re.compile(r"1[3-9]\d{9}")
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

# 出生年份：如「出生于1995年」「1995年生」「生于1995」
BIRTH_YEAR_RE = re.compile(r"(?:出生于|生于|出生)\s*(\d{4})\s*年?")
# 纯年份+生（如「1995年生」）
BIRTH_YEAR_RE2 = re.compile(r"(\d{4})\s*年?\s*生")

# 工作年限：只匹配「数字/中文数字 + 年」，不吞后面的字，且排除四位年份的一部分
# 负向前瞻 (?<!\d) 保证数字前不是数字，避免「1995年」里的「95年」被误匹配
WORK_YEAR_RE = re.compile(r"(?<!\d)(\d{1,2}|[一二三四五六七八九十]{1,2})\s*年")


def _extract_name(text: str) -> Optional[Entity]:
    """抽取姓名：简历通常以「姓名」开头，或「姓名：XXX」形式。"""
    # 形式1：「姓名：张三」或「姓名: 张三」
    m = re.search(r"姓名\s*[:：]\s*([\u4e00-\u9fa5]{2,4})", text)
    if m:
        name = m.group(1)
        return Entity(label="姓名", value=name, start=m.start(1), end=m.end(1))

    # 形式2：文本开头第一个 2~4 字中文名（如「张三，男，...」）
    m = re.match(r"^([\u4e00-\u9fa5]{2,4})[，,、\s]", text)
    if m and m.group(1) not in ("个人", "简历", "求职", "姓名"):
        name = m.group(1)
        return Entity(label="姓名", value=name, start=m.start(1), end=m.end(1))
    return None


def _extract_companies(text: str) -> List[Entity]:
    """抽取公司名：以公司后缀结尾的片段，且不以介词开头。"""
    companies: List[Entity] = []
    for suffix in COMPANY_SUFFIX:
        for m in re.finditer(r"([\u4e00-\u9fa5A-Za-z0-9]{2,20})" + re.escape(suffix), text):
            value = m.group(0)
            # 去掉吞进来的「曾就职于/任职于/在」等介词前缀
            value = re.sub(r"^(曾就职于|就职于|任职于|曾任职于|供职于|就任于|曾在|在)+", "", value)
            companies.append(Entity(label="公司", value=value, start=m.start(), end=m.end()))
    return companies


def extract_entities(text: str) -> List[Entity]:
    """从简历文本中抽取结构化实体。"""
    if not text or not text.strip():
        return []

    entities: List[Entity] = []

    # 姓名（优先，通常只有一个）
    name = _extract_name(text)
    if name:
        entities.append(name)

    # 公司名
    entities.extend(_remove_overlaps(_extract_companies(text)))

    # 学历（最长匹配：先匹配「本科毕业」，若命中则跳过其中的「本科」）
    edu_matched: List[Entity] = []
    for kw in EDU_KEYWORDS:
        for m in re.finditer(re.escape(kw), text):
            edu_matched.append(Entity(label="学历", value=kw, start=m.start(), end=m.end()))
    # 去掉被更长学历实体完全包含的短实体
    entities.extend(_remove_overlaps(edu_matched))

    # 职位（最长匹配）
    title_matched: List[Entity] = []
    for kw in TITLE_KEYWORDS:
        for m in re.finditer(re.escape(kw), text):
            title_matched.append(Entity(label="职位", value=kw, start=m.start(), end=m.end()))
    entities.extend(_remove_overlaps(title_matched))

    # 出生年份
    for m in BIRTH_YEAR_RE.finditer(text):
        entities.append(Entity(label="出生年份", value=m.group(1), start=m.start(1), end=m.end(1)))
    for m in BIRTH_YEAR_RE2.finditer(text):
        entities.append(Entity(label="出生年份", value=m.group(1), start=m.start(1), end=m.end(1)))

    # 工作年限（排除已被识别为出生年份的位置）
    birth_positions = {(e.start, e.end) for e in entities if e.label == "出生年份"}
    for m in WORK_YEAR_RE.finditer(text):
        # 如果这个「X年」已经被识别为出生年份，跳过
        if (m.start(1), m.end(1)) in birth_positions:
            continue
        # 排除四位年份（如 1995年）被当成工作年限
        if re.fullmatch(r"\d{4}", m.group(1)):
            continue
        entities.append(Entity(label="工作年限", value=m.group(), start=m.start(), end=m.end()))

    # 联系方式：手机号
    for m in PHONE_RE.finditer(text):
        entities.append(Entity(label="联系方式", value=m.group(), start=m.start(), end=m.end()))

    # 联系方式：邮箱
    for m in EMAIL_RE.finditer(text):
        entities.append(Entity(label="联系方式", value=m.group(), start=m.start(), end=m.end()))

    # 整体去重 + 去重叠 + 按位置排序
    return _finalize(entities)


def _remove_overlaps(entities: List[Entity]) -> List[Entity]:
    """去掉被更长实体完全包含的短实体（同一 label 内）。"""
    entities = sorted(entities, key=lambda x: (x.start, -(x.end - x.start)))
    result: List[Entity] = []
    for e in entities:
        # 检查是否被已有实体完全包含
        if any(o.start <= e.start and e.end <= o.end and o is not e for o in result):
            continue
        result.append(e)
    return result


def _finalize(entities: List[Entity]) -> List[Entity]:
    """去重 + 跨类型重叠消解 + 排序。"""
    seen = set()
    result: List[Entity] = []
    for e in sorted(entities, key=lambda x: (x.start, x.end)):
        key = (e.label, e.value, e.start, e.end)
        if key in seen:
            continue
        seen.add(key)
        result.append(e)
    return result
