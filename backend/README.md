# 后端说明（FastAPI）

完整运行说明见项目根目录 `README.md`，这里只列后端本身的信息。

## 目录结构

```
backend/
├── app/
│   ├── main.py                  # FastAPI 入口，注册全部路由
│   ├── core/
│   │   ├── config.py            # 路径、模型名、LLM 配置
│   │   └── database.py          # SQLite(ORM) + Chroma 向量库初始化
│   ├── models/
│   │   ├── schemas.py           # Pydantic 请求/响应模型
│   │   └── tables.py            # ORM 表（resumes / jobs / match_records / advice_records / favorites）
│   ├── api/                     # 16 个业务接口
│   │   ├── ner.py keyword.py match.py advice.py classify.py                  # 核心 NLP
│   │   ├── pipeline.py recommend.py talent.py report.py chat.py interview.py # 智能服务
│   │   └── resume.py job.py history.py favorites.py stats.py                 # 产品功能
│   └── services/
│       ├── file_parser.py       # txt / md / docx / pdf 解析
│       └── nlp/
│           ├── ner_service.py keyword_service.py
│           ├── match_service.py advice_service.py
│           ├── classifier_service.py
│           └── vector_store.py  # Chroma 封装（岗位/简历向量）
├── data/                        # 词典、训练数据、分类器、SQLite 库、向量库
├── test_*.py                    # 各功能测试脚本
├── train_classifier.py          # 分类器训练
├── seed_data.py                 # 演示数据导入
└── requirements.txt
```

## 单独启动后端

```bash
cd backend
pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

# 必须设置向量模型镜像（否则首次下载模型会超时）
# Windows CMD:  set HF_ENDPOINT=https://hf-mirror.com
# PowerShell:   $env:HF_ENDPOINT="https://hf-mirror.com"
# Linux/macOS:  export HF_ENDPOINT=https://hf-mirror.com

python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

- 接口文档：http://127.0.0.1:8001/docs
- 健康检查：http://127.0.0.1:8001/health

## 测试与训练

```bash
python test_ner.py          # 功能1 实体抽取
python test_keyword.py      # 功能2 关键词提取
python test_match.py        # 功能3 语义匹配
python test_advice.py       # 功能4 建议生成
python train_classifier.py  # 功能5 方向分类器（重训）
python seed_data.py         # 重置演示数据（需后端已启动）
```
