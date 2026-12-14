"""职位收藏接口：收藏 / 取消收藏 / 收藏列表。"""
import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tables import Favorite, Job

router = APIRouter(prefix="/favorites", tags=["职位收藏"])


def _serialize_fav(fav: Favorite, job: Job) -> dict:
    return {
        "id": fav.id,
        "job_id": job.id,
        "title": job.title,
        "company": job.company or "",
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "city": job.city or "",
        "experience": job.experience or "",
        "education": job.education or "",
        "industry": job.industry or "",
        "jd_text": job.jd_text,
        "created_at": fav.created_at.strftime("%Y-%m-%d %H:%M:%S") if fav.created_at else "",
    }


@router.post("/{job_id}")
def add_favorite(job_id: int, db: Session = Depends(get_db)):
    """收藏职位。"""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    exists = db.query(Favorite).filter(Favorite.job_id == job_id).first()
    if exists:
        return {"favorited": True, "message": "已在收藏中"}
    fav = Favorite(job_id=job_id, created_at=datetime.datetime.now())
    db.add(fav)
    db.commit()
    return {"favorited": True, "job_id": job_id}


@router.get("")
def list_favorites(db: Session = Depends(get_db)):
    """收藏列表（含岗位详情）。"""
    favs = db.query(Favorite).order_by(Favorite.id.desc()).all()
    result = []
    for fav in favs:
        job = db.query(Job).filter(Job.id == fav.job_id).first()
        if job:
            result.append(_serialize_fav(fav, job))
    return result


@router.delete("/{job_id}")
def remove_favorite(job_id: int, db: Session = Depends(get_db)):
    """取消收藏。"""
    fav = db.query(Favorite).filter(Favorite.job_id == job_id).first()
    if not fav:
        raise HTTPException(status_code=404, detail="未收藏该职位")
    db.delete(fav)
    db.commit()
    return {"favorited": False, "job_id": job_id}
