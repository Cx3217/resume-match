"""匹配历史记录接口：列表 / 详情 / 删除。"""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tables import MatchRecord, Resume, Job

router = APIRouter(prefix="/history", tags=["匹配历史"])


def _ts(dt) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""


@router.get("")
def list_history(db: Session = Depends(get_db)):
    """历史记录列表（按时间倒序）。"""
    rows = db.query(MatchRecord).order_by(MatchRecord.id.desc()).all()
    result = []
    for r in rows:
        resume = db.query(Resume).filter(Resume.id == r.resume_id).first()
        job = db.query(Job).filter(Job.id == r.job_id).first()
        result.append({
            "id": r.id,
            "resume_id": r.resume_id,
            "resume_title": resume.title if resume else "（已删除）",
            "job_id": r.job_id,
            "job_title": job.title if job else "（已删除）",
            "score": r.score,
            "created_at": _ts(r.created_at),
        })
    return result


@router.get("/{record_id}")
def get_history(record_id: int, db: Session = Depends(get_db)):
    """历史记录详情（含完整推荐结果）。"""
    r = db.query(MatchRecord).filter(MatchRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="记录不存在")
    return {
        "id": r.id,
        "resume_id": r.resume_id,
        "job_id": r.job_id,
        "score": r.score,
        "gap": json.loads(r.gap) if r.gap else [],
        "created_at": _ts(r.created_at),
    }


@router.delete("/{record_id}")
def delete_history(record_id: int, db: Session = Depends(get_db)):
    """删除历史记录。"""
    r = db.query(MatchRecord).filter(MatchRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="记录不存在")
    db.delete(r)
    db.commit()
    return {"deleted": record_id}
