"""SQLAlchemy ORM 表结构定义。"""
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey

from app.core.database import Base


class Resume(Base):
    """简历表：存原始文本 + 解析结果 JSON。"""
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(128), nullable=True)       # 简历标题（自动截取，便于列表展示）
    raw_text = Column(Text, nullable=False)          # 原始简历文本
    parsed_result = Column(Text, nullable=True)      # 实体抽取结果（JSON 字符串）
    created_at = Column(DateTime, nullable=True)


class Job(Base):
    """岗位表：存岗位名称 + JD 文本 + 结构化字段（仿 BOSS 直聘职位卡片）。"""
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(128), nullable=False)      # 岗位名称
    company = Column(String(128), nullable=True)     # 公司名称
    jd_text = Column(Text, nullable=False)           # 岗位描述
    salary_min = Column(Integer, nullable=True)      # 最低薪资（K/月）
    salary_max = Column(Integer, nullable=True)      # 最高薪资（K/月）
    city = Column(String(32), nullable=True)         # 工作城市
    experience = Column(String(32), nullable=True)   # 经验要求（如 1-3年）
    education = Column(String(32), nullable=True)    # 学历要求（如 本科）
    industry = Column(String(64), nullable=True)     # 所属行业
    benefits = Column(Text, nullable=True)           # 福利标签（JSON 数组字符串）
    created_at = Column(DateTime, nullable=True)


class MatchRecord(Base):
    """匹配记录表：存匹配分数与缺口。"""
    __tablename__ = "match_records"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    score = Column(Float, nullable=False)            # 综合匹配分（0~100）
    gap = Column(Text, nullable=True)                # 缺口分析（JSON 字符串）
    created_at = Column(DateTime, nullable=True)


class AdviceRecord(Base):
    """优化建议表：存生成建议文本。"""
    __tablename__ = "advice_records"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    advice_text = Column(Text, nullable=False)       # 优化建议文本
    created_at = Column(DateTime, nullable=True)


class Favorite(Base):
    """收藏表：用户收藏的岗位。"""
    __tablename__ = "favorites"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, unique=True)
    created_at = Column(DateTime, nullable=True)
