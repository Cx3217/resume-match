"""FastAPI 应用入口。"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, ner, keyword, match, advice, pipeline, resume, job, recommend, history, classify, stats, favorites, talent, report, chat, interview
from app.core.database import init_db

app = FastAPI(
    title="AI 招聘简历解析与岗位匹配助手",
    description="自然语言处理课程期末项目后端",
    version="1.0.0",
)

# 允许前端跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(health.router)
app.include_router(ner.router)
app.include_router(keyword.router)
app.include_router(match.router)
app.include_router(advice.router)
app.include_router(pipeline.router)
app.include_router(resume.router)
app.include_router(job.router)
app.include_router(recommend.router)
app.include_router(history.router)
app.include_router(classify.router)
app.include_router(stats.router)
app.include_router(favorites.router)
app.include_router(talent.router)
app.include_router(report.router)
app.include_router(chat.router)
app.include_router(interview.router)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def root():
    return {"message": "AI 招聘简历解析与岗位匹配助手", "docs": "/docs"}
