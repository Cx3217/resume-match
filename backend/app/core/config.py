"""全局配置项。"""
import os

# 项目根目录（backend 目录）
# config.py 位于 app/core/ 下，需向上三级：core -> app -> backend
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 数据目录
DATA_DIR = os.path.join(BASE_DIR, "data")

# SQLite 数据库路径
SQLITE_PATH = os.path.join(DATA_DIR, "resume_match.db")

# Chroma 向量库持久化路径
CHROMA_PATH = os.path.join(DATA_DIR, "chroma")

# 向量模型（sentence-transformers，可换成更轻量的本地模型）
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"

# 自定义技能词典路径（功能2用）
SKILL_DICT_PATH = os.path.join(DATA_DIR, "skill_dict.txt")

# 技能分类映射路径（功能3用：技能词 -> 所属类别）
SKILL_CATEGORY_PATH = os.path.join(DATA_DIR, "skill_category.json")

# 停用词表路径（功能2、功能3用）
STOPWORDS_PATH = os.path.join(DATA_DIR, "stopwords.txt")

# 大模型 API 配置（功能4用，可选；未配置时走模板兜底）
LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
LLM_API_BASE = os.environ.get("LLM_API_BASE", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "")

# 数据库连接串
DATABASE_URL = f"sqlite:///{SQLITE_PATH}"

# 服务是否处于调试模式
DEBUG = True
