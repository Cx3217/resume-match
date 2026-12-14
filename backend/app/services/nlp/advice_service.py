"""功能4：简历优化建议生成服务（文本生成，必选）。

生成策略：
1. 若配置了大模型 API（LLM_API_KEY + LLM_API_BASE），调用大模型生成建议；
2. 否则使用规则模板兜底，基于功能3 的匹配结果（含技能缺口、相似度）生成
   结构化、有针对性、可量化的中文优化建议。

说明：本功能「吃进」功能3 的完整匹配结果，形成完整业务闭环：
  简历 + 岗位 → 匹配分析（功能3）→ 优化建议（功能4）。
"""
from typing import List, Tuple

from app.core import config
from app.services.nlp.match_service import match


def _build_template_advice(resume_text: str, job_text: str, match_result: dict) -> List[str]:
    """规则模板生成：基于匹配结果产出结构化、可操作的建议。

    建议维度：
      1. 技能缺口（缺失技能 -> 补充建议）；
      2. 技能亮点（命中技能 -> 突出/前置建议）；
      3. 简历结构通用建议（年限、量化、自我评价）。
    """
    advice: List[str] = []
    missing = match_result.get("missing_skills", [])
    matched = match_result.get("matched_skills", [])
    score = match_result.get("score", 0.0)

    # 1. 技能缺口维度
    if missing:
        advice.append(
            f"【补充技能】岗位要求但简历未体现：{'、'.join(missing)}。"
            "建议在技能栏补充这些关键词，并各附一条相关的项目/实践经历佐证，"
            "避免仅罗列名称而无落地证据。"
        )
    else:
        advice.append("【技能覆盖】简历技能已完整覆盖岗位要求，建议将重点从'补技能'转向'强化成果量化'。")

    # 2. 技能亮点维度
    if matched:
        top_matched = [m["job_skill"] for m in matched[:5]]
        advice.append(
            f"【突出亮点】与岗位强相关的技能有：{'、'.join(top_matched)}。"
            "建议将这些技能前置到简历的技能模块顶部，并在每段工作经历中"
            "用「技能 + 具体业务 + 量化结果」的结构描述。"
        )

    # 3. 基于匹配分的整体建议
    if score >= 70:
        advice.append(
            f"【整体评估】当前简历与岗位匹配度较高（{score} 分）。"
            "建议重点补充 1~2 个可量化的项目成果（如'提升了 X% 效率'），"
            "并针对岗位 JD 的细节做措辞对齐，进一步拉开与竞争者的差距。"
        )
    elif score >= 40:
        advice.append(
            f"【整体评估】当前匹配度中等（{score} 分），存在明显提升空间。"
            "建议优先补齐缺失的核心技能，并调整简历描述使其更贴近岗位关键词。"
        )
    else:
        advice.append(
            f"【整体评估】当前匹配度偏低（{score} 分）。"
            "简历与目标岗位的技能栈重叠较少，建议结合自身实际，"
            "针对该岗位重点补齐 2~3 项硬技能后再投递。"
        )

    # 4. 通用结构建议（基于简历文本特征）
    if "年" in resume_text and not any(k in resume_text for k in ("年经验", "年工作", "年开发")):
        advice.append(
            "【工作年限】简历中出现了年限信息，建议统一为「X 年工作经验」的规范表述，"
            "便于 HR 与岗位要求快速比对。"
        )

    advice.append(
        "【简历结构】建议在开头增加 3~5 行与目标岗位高度相关的自我评价/求职意向，"
        "直接点明最匹配的核心技能与经验，帮助 HR 在 10 秒内抓住重点。"
    )

    return advice


def _build_llm_prompt(resume_text: str, job_text: str, match_result: dict) -> str:
    """构建大模型 prompt，把匹配结果作为结构化上下文注入。"""
    missing = match_result.get("missing_skills", [])
    matched = [m["job_skill"] for m in match_result.get("matched_skills", [])]
    score = match_result.get("score", 0.0)

    return (
        "你是资深 HR 简历顾问。请根据下面的简历、岗位描述，以及我们已有的匹配分析结果，"
        "给出 4~6 条具体、可操作、可量化的中文简历优化建议，每条单独一行，"
        "不要空话套话，要结合缺失技能给出针对性修改方向。\n\n"
        f"【匹配分析】综合匹配分 {score} 分；缺失技能：{('、'.join(missing) if missing else '无')}；"
        f"已匹配技能：{('、'.join(matched) if matched else '无')}。\n\n"
        f"【简历】\n{resume_text}\n\n【岗位描述】\n{job_text}"
    )


def _generate_by_llm(resume_text: str, job_text: str, match_result: dict) -> List[str]:
    """调用大模型 API 生成建议（OpenAI 兼容接口，需配置 LLM_API_KEY）。"""
    import requests

    prompt = _build_llm_prompt(resume_text, job_text, match_result)
    resp = requests.post(
        f"{config.LLM_API_BASE}/chat/completions",
        headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
        json={
            "model": config.LLM_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
        },
        timeout=30,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return [line.strip("-· ") for line in content.splitlines() if line.strip()]


def generate_advice(resume_text: str, job_text: str) -> Tuple[List[str], str]:
    """返回 (建议列表, 生成方式)。

    生成方式：llm / template。大模型不可用或未配置时，优雅降级为模板。
    """
    # 边界处理：任一输入为空，返回空建议
    if not resume_text or not resume_text.strip() or not job_text or not job_text.strip():
        return [], "empty_input"

    # 先做匹配分析，拿到结构化缺口信息（功能3 的产出，功能4 复用）
    match_result = match(resume_text, job_text)

    # 优先走大模型，失败/未配置则走模板
    if config.LLM_API_KEY and config.LLM_API_BASE and config.LLM_MODEL:
        try:
            return _generate_by_llm(resume_text, job_text, match_result), "llm"
        except Exception:
            pass

    return _build_template_advice(resume_text, job_text, match_result), "template"
