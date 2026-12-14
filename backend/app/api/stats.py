"""数据统计接口：供数据看板使用。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tables import Job, Resume, MatchRecord, Favorite

router = APIRouter(prefix="/stats", tags=["数据看板"])


@router.get("")
def get_stats(db: Session = Depends(get_db)):
    """返回平台统计概览：岗位/简历/匹配数 + 城市/行业/薪资/经验分布。"""
    jobs = db.query(Job).all()
    job_count = len(jobs)
    resume_count = db.query(Resume).count()
    match_count = db.query(MatchRecord).count()
    favorite_count = db.query(Favorite).count()

    # 城市分布
    city_dist = {}
    for j in jobs:
        c = j.city or "未知"
        city_dist[c] = city_dist.get(c, 0) + 1

    # 行业分布
    industry_dist = {}
    for j in jobs:
        ind = j.industry or "未知"
        industry_dist[ind] = industry_dist.get(ind, 0) + 1

    # 薪资分布（按区间）
    salary_buckets = ["8-15K", "15-25K", "25-35K", "35-50K", "50K+"]
    bucket_map = {}
    for j in jobs:
        if not j.salary_max:
            continue
        if j.salary_max <= 15:
            key = "8-15K"
        elif j.salary_max <= 25:
            key = "15-25K"
        elif j.salary_max <= 35:
            key = "25-35K"
        elif j.salary_max <= 50:
            key = "35-50K"
        else:
            key = "50K+"
        bucket_map[key] = bucket_map.get(key, 0) + 1
    salary_dist = [{"range": k, "count": bucket_map.get(k, 0)} for k in salary_buckets]

    # 经验分布
    exp_dist = {}
    for j in jobs:
        e = j.experience or "不限"
        exp_dist[e] = exp_dist.get(e, 0) + 1

    # 平均薪资（按薪资上限）
    salaried = [j.salary_max for j in jobs if j.salary_max]
    avg_salary = round(sum(salaried) / len(salaried), 1) if salaried else 0

    return {
        "job_count": job_count,
        "resume_count": resume_count,
        "match_count": match_count,
        "favorite_count": favorite_count,
        "avg_salary": avg_salary,
        "city_dist": city_dist,
        "industry_dist": industry_dist,
        "salary_dist": salary_dist,
        "exp_dist": exp_dist,
    }
