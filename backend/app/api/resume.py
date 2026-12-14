"""简历库管理接口：上传 / 创建 / 列表 / 详情 / 删除。"""
import datetime
import os
import shutil
import tempfile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.schemas import ResumeIn
from app.models.tables import Resume
from app.services.file_parser import parse_file
from app.services.nlp.vector_store import upsert_resume, delete_resume

router = APIRouter(prefix="/resumes", tags=["简历库"])

ALLOWED_EXTS = {".txt", ".md", ".text", ".docx", ".pdf"}


def _make_title(text: str) -> str:
    """从简历文本自动截取标题（取第一个非空行的前 20 字）。"""
    for line in text.splitlines():
        line = line.strip()
        if line:
            return line[:20] if len(line) > 20 else line
    return "未命名简历"


def _ts(dt) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""


def _serialize(r: Resume) -> dict:
    return {
        "id": r.id,
        "title": r.title,
        "raw_text": r.raw_text,
        "created_at": _ts(r.created_at),
    }


def _create_resume(text: str, db: Session, title: str = None) -> dict:
    title = title or _make_title(text)
    resume = Resume(title=title, raw_text=text, created_at=datetime.datetime.now())
    db.add(resume)
    db.commit()
    db.refresh(resume)
    # 向量化入库（供后续语义检索，失败不影响主流程）
    upsert_resume(str(resume.id), text)
    return _serialize(resume)


@router.post("/upload")
def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """上传简历文件（txt/md/docx/pdf），解析为文本后入库。"""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTS:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型 {ext}，仅支持 txt/md/docx/pdf")

    # 保存到临时文件再解析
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

    return _create_resume(text, db)


@router.post("")
def create_resume(body: ResumeIn, db: Session = Depends(get_db)):
    """创建简历（直接传文本）。"""
    if not body.text or not body.text.strip():
        raise HTTPException(status_code=400, detail="简历文本不能为空")
    return _create_resume(body.text, db, title=body.title)


@router.get("")
def list_resumes(db: Session = Depends(get_db)):
    """简历列表（按创建时间倒序）。"""
    rows = db.query(Resume).order_by(Resume.id.desc()).all()
    return [
        {"id": r.id, "title": r.title, "preview": r.raw_text[:50], "created_at": _ts(r.created_at)}
        for r in rows
    ]


@router.get("/{resume_id}")
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    """简历详情。"""
    r = db.query(Resume).filter(Resume.id == resume_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="简历不存在")
    return _serialize(r)


@router.delete("/{resume_id}")
def delete_resume_api(resume_id: int, db: Session = Depends(get_db)):
    """删除简历（同时删向量）。"""
    r = db.query(Resume).filter(Resume.id == resume_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="简历不存在")
    db.delete(r)
    db.commit()
    delete_resume(str(resume_id))
    return {"deleted": resume_id}
