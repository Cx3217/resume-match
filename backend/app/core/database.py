"""数据库初始化：SQLite（关系型）+ Chroma（向量库）。"""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core import config

# 确保数据目录存在
os.makedirs(config.DATA_DIR, exist_ok=True)

# --- SQLite 关系型数据库 ---
engine = create_engine(
    config.DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI 依赖：提供数据库会话。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """建表（首次运行时调用）。"""
    from app.models import tables  # noqa: F401  确保模型已注册

    Base.metadata.create_all(bind=engine)


# --- Chroma 向量库 ---
_vector_store = None


def get_vector_store():
    """懒加载 Chroma 向量库（全局单例）。"""
    global _vector_store
    if _vector_store is None:
        import chromadb

        client = chromadb.PersistentClient(path=config.CHROMA_PATH)
        # 简历与岗位共用/分集合，按需创建
        _vector_store = {
            "client": client,
            "resumes": client.get_or_create_collection("resumes"),
            "jobs": client.get_or_create_collection("jobs"),
        }
    return _vector_store
