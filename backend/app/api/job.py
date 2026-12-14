"""岗位库管理接口：上传 / 创建 / 列表 / 搜索筛选 / 详情 / 删除。"""
import datetime
import json
import os
import shutil
import tempfile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.schemas import JobIn, RankIn
from app.models.tables import Job
from app.services.file_parser import parse_file
from app.services.nlp.match_service import match
from app.services.nlp.vector_store import upsert_job, delete_job

router = APIRouter(prefix="/jobs", tags=["岗位库"])

ALLOWED_EXTS = {".txt", ".md", ".text", ".docx", ".pdf"}


def _ts(dt) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""


def _serialize(j: Job) -> dict:
    return {
        "id": j.id,
        "title": j.title,
        "company": j.company or "",
        "jd_text": j.jd_text,
        "salary_min": j.salary_min,
        "salary_max": j.salary_max,
        "city": j.city or "",
        "experience": j.experience or "",
        "education": j.education or "",
        "industry": j.industry or "",
        "benefits": json.loads(j.benefits) if j.benefits else [],
        "created_at": _ts(j.created_at),
    }


def _create_job(data: JobIn, db: Session) -> dict:
    if not data.title or not data.title.strip():
        raise HTTPException(status_code=400, detail="岗位名称不能为空")
    if not data.jd_text or not data.jd_text.strip():
        raise HTTPException(status_code=400, detail="岗位描述不能为空")

    benefits_json = json.dumps(data.benefits, ensure_ascii=False) if data.benefits else None
    job = Job(
        title=data.title,
        company=data.company,
        jd_text=data.jd_text,
        salary_min=data.salary_min,
        salary_max=data.salary_max,
        city=data.city,
        experience=data.experience,
        education=data.education,
        industry=data.industry,
        benefits=benefits_json,
        created_at=datetime.datetime.now(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    # 向量化入库（岗位推荐的核心：语义召回）
    upsert_job(str(job.id), data.jd_text)
    return _serialize(job)


@router.post("/upload")
def upload_job(
    file: UploadFile = File(...),
    title: str = None,
    db: Session = Depends(get_db),
):
    """上传岗位描述文件（txt/md/docx/pdf），解析为文本后入库。"""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型 {ext}，仅支持 txt/md/docx/pdf")

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
    tmp_path = tmp.name
    tmp.close()
    try:
        with open(tmp_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        text = parse_file(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"文件解析失败：{str(e)}")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="文件内容为空")

    # 标题默认取文件名（去掉扩展名），结构化字段走表单补充
    title = title or os.path.splitext(file.filename)[0]
    return _create_job(JobIn(title=title, jd_text=text), db)


@router.post("")
def create_job(body: JobIn, db: Session = Depends(get_db)):
    """创建岗位（带薪资/城市/经验/学历/行业/福利等结构化字段）。"""
    return _create_job(body, db)


@router.get("/search")
def search_jobs(
    keyword: str = None,
    city: str = None,
    salary_min: int = None,
    salary_max: int = None,
    experience: str = None,
    education: str = None,
    industry: str = None,
    sort: str = "default",
    db: Session = Depends(get_db),
):
    """职位搜索 + 多条件筛选 + 排序（仿 BOSS 直聘）。

    - keyword：关键词，模糊匹配职位名/公司名/JD 文本
    - city / experience / education / industry：精确筛选
    - salary_min / salary_max：薪资区间筛选（单位 K/月）
    - sort：default（最新）/ salary（高薪优先）
    """
    q = db.query(Job)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(Job.title.like(like), Job.company.like(like), Job.jd_text.like(like)))
    if city:
        q = q.filter(Job.city == city)
    if salary_min is not None:
        q = q.filter(Job.salary_max >= salary_min)
    if salary_max is not None:
        q = q.filter(Job.salary_min <= salary_max)
    if experience:
        q = q.filter(Job.experience == experience)
    if education:
        q = q.filter(Job.education == education)
    if industry:
        q = q.filter(Job.industry == industry)

    rows = q.all()
    if sort == "salary":
        rows = sorted(rows, key=lambda j: j.salary_max or 0, reverse=True)
    else:
        rows = sorted(rows, key=lambda j: j.id, reverse=True)
    return [_serialize(j) for j in rows]


@router.post("/rank")
def rank_jobs(body: RankIn, db: Session = Depends(get_db)):
    """按简历匹配度给岗位排序（AI 匹配排序）。

    对（筛选后的）每个岗位调 match_service 计算匹配分，按分数降序返回，
    每个岗位附带 score / matched_skills / missing_skills。
    """
    q = db.query(Job)
    if body.city:
        q = q.filter(Job.city == body.city)
    if body.experience:
        q = q.filter(Job.experience == body.experience)
    if body.education:
        q = q.filter(Job.education == body.education)
    if body.industry:
        q = q.filter(Job.industry == body.industry)
    if body.salary_min is not None:
        q = q.filter(Job.salary_max >= body.salary_min)
    if body.salary_max is not None:
        q = q.filter(Job.salary_min <= body.salary_max)

    jobs = q.all()
    if not jobs:
        return []

    results = []
    for job in jobs:
        m = match(body.resume_text, job.jd_text)
        results.append({
            **_serialize(job),
            "score": m["score"],
            "matched_skills": m["matched_skills"],
            "missing_skills": m["missing_skills"],
        })
    results.sort(key=lambda x: -x["score"])
    return results


@router.get("")
def list_jobs(db: Session = Depends(get_db)):
    """岗位列表（按创建时间倒序）。"""
    rows = db.query(Job).order_by(Job.id.desc()).all()
    return [_serialize(j) for j in rows]


@router.get("/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db)):
    """岗位详情。"""
    j = db.query(Job).filter(Job.id == job_id).first()
    if not j:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return _serialize(j)


@router.delete("/{job_id}")
def delete_job_api(job_id: int, db: Session = Depends(get_db)):
    """删除岗位（同时删向量）。"""
    j = db.query(Job).filter(Job.id == job_id).first()
    if not j:
        raise HTTPException(status_code=404, detail="岗位不存在")
    db.delete(j)
    db.commit()
    delete_job(str(job_id))
    return {"deleted": job_id}
