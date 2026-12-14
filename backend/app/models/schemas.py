"""Pydantic 请求/响应模型。"""
from typing import List, Optional

from pydantic import BaseModel, Field


# ---------- 通用 ----------
class TextIn(BaseModel):
    """通用文本输入。"""
    text: str = Field(..., description="待处理的文本")


# ---------- 功能1：简历实体抽取 ----------
class Entity(BaseModel):
    """单个实体。"""
    label: str = Field(..., description="实体类型，如 姓名/技能/学历/公司/职位/联系方式")
    value: str = Field(..., description="实体内容")
    start: int = Field(..., description="实体在原文中的起始位置")
    end: int = Field(..., description="实体在原文中的结束位置")


class NerOut(BaseModel):
    entities: List[Entity] = Field(default_factory=list, description="抽取出的实体列表")


# ---------- 功能2：技能关键词提取 ----------
class Keyword(BaseModel):
    """单个关键词。"""
    word: str = Field(..., description="关键词")
    weight: float = Field(..., description="权重分数")


class KeywordOut(BaseModel):
    keywords: List[Keyword] = Field(default_factory=list, description="带权重的关键词列表")


# ---------- 功能3：简历-岗位语义匹配 ----------
class MatchIn(BaseModel):
    resume_text: str = Field(..., description="简历原文")
    job_text: str = Field(..., description="岗位描述（JD）")


class SkillMatch(BaseModel):
    """单个技能匹配详情（可解释输出）。"""
    job_skill: str = Field(..., description="岗位要求的技能")
    resume_skill: str = Field(..., description="简历中命中的技能")
    similarity: float = Field(..., description="两者向量相似度")


class MatchOut(BaseModel):
    score: float = Field(..., description="综合匹配分（0~100）")
    semantic_similarity: float = Field(..., description="语义相似度（0~1）")
    skill_coverage: float = Field(..., description="技能覆盖率（0~1）")
    matched_skills: List[SkillMatch] = Field(default_factory=list, description="命中的技能详情")
    missing_skills: List[str] = Field(default_factory=list, description="缺失的技能")
    job_skills: List[str] = Field(default_factory=list, description="岗位要求技能列表")
    resume_skills: List[str] = Field(default_factory=list, description="简历拥有技能列表")
    method: str = Field(..., description="匹配方法：embedding / fallback")


# ---------- 功能4：简历优化建议生成 ----------
class AdviceIn(BaseModel):
    resume_text: str = Field(..., description="简历原文")
    job_text: str = Field(..., description="岗位描述（JD）")


class AdviceOut(BaseModel):
    advice: List[str] = Field(default_factory=list, description="分条优化建议")
    method: str = Field(..., description="生成方式：llm / template")


# ---------- 简历/岗位库管理 ----------
class ResumeIn(BaseModel):
    text: str = Field(..., description="简历文本")
    title: Optional[str] = Field(None, description="简历标题（可选，默认自动截取前 20 字）")


class JobIn(BaseModel):
    title: str = Field(..., description="岗位名称")
    jd_text: str = Field(..., description="岗位描述（JD）")
    company: Optional[str] = Field(None, description="公司名称")
    salary_min: Optional[int] = Field(None, description="最低薪资（K/月）")
    salary_max: Optional[int] = Field(None, description="最高薪资（K/月）")
    city: Optional[str] = Field(None, description="工作城市")
    experience: Optional[str] = Field(None, description="经验要求，如 1-3年")
    education: Optional[str] = Field(None, description="学历要求，如 本科")
    industry: Optional[str] = Field(None, description="所属行业")
    benefits: Optional[List[str]] = Field(None, description="福利标签列表")


# ---------- 职位匹配排序 ----------
class RankIn(BaseModel):
    resume_text: str = Field(..., description="简历文本，用于计算与各岗位的匹配度")
    city: Optional[str] = Field(None, description="按城市筛选")
    experience: Optional[str] = Field(None, description="按经验筛选")
    education: Optional[str] = Field(None, description="按学历筛选")
    industry: Optional[str] = Field(None, description="按行业筛选")
    salary_min: Optional[int] = Field(None, description="最低薪资")
    salary_max: Optional[int] = Field(None, description="最高薪资")


# ---------- 岗位智能推荐 ----------
class RecommendIn(BaseModel):
    resume_text: Optional[str] = Field(None, description="简历文本（与 resume_id 二选一）")
    resume_id: Optional[int] = Field(None, description="简历库中的简历 id（与 resume_text 二选一）")
    top_k: int = Field(5, description="返回匹配度最高的 Top-N 个岗位")


# ---------- 人才搜索（岗位→简历反向匹配） ----------
class TalentSearchIn(BaseModel):
    jd_text: str = Field(..., description="岗位描述（JD），用于反向检索匹配的简历")
    top_k: int = Field(10, description="返回匹配度最高的 Top-N 份简历")


# ---------- 简历诊断报告 ----------
class ReportIn(BaseModel):
    resume_text: str = Field(..., description="简历原文")
    job_text: Optional[str] = Field(None, description="目标岗位描述（可选，提供后生成匹配与建议）")


# ---------- 求职助手（RAG 问答） ----------
class ChatIn(BaseModel):
    message: str = Field(..., description="用户提问")


# ---------- 面试题生成 ----------
class InterviewIn(BaseModel):
    job_text: str = Field(..., description="岗位描述（JD）")
    count: int = Field(8, description="生成题目数量")
