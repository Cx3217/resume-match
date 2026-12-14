# AI 招聘简历解析与岗位匹配助手

自然语言处理课程 · 期末小组项目

围绕「简历求职」统一主题，构建从算法到产品的完整闭环：**5 个核心 NLP 功能 + 6 个智能服务 + 6 个产品功能**。

---

## 一、解压后怎么跑（3 步）

> 环境要求：**Python 3.9 ~ 3.13**（推荐 3.10 / 3.11 / 3.12），pip 可用，能联网。
> 不需要 Node.js、不需要前端构建工具、不需要单独装数据库。

### 第 1 步：装依赖（只做一次）

**方式 A（推荐，Windows 双击也行）**

```bash
python start.py --install
```

脚本会自动用阿里云镜像安装 `backend/requirements.txt` 里的全部依赖，然后直接启动。

**方式 B（手动）**

```bash
pip install -r backend/requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
```

### 第 2 步：启动

**Windows**：双击 `start.bat`（或在终端执行 `start.bat`）
**macOS / Linux**：`bash start.sh`
**通用**：`python start.py`

启动脚本会自动完成这些事：

1. 检查依赖（缺了会提示）
2. 启动后端（默认 8001，被占用自动顺延）
3. 数据库为空时自动导入演示数据（20 个岗位 + 12 份简历 + 匹配历史）
4. 启动前端（默认 3000，被占用自动顺延）
5. 自动打开浏览器

看到下面这样的输出就成功了：

```
  前端页面   http://127.0.0.1:3000/
  后端 API   http://127.0.0.1:8001/
  接口文档   http://127.0.0.1:8001/docs
```

按 `Ctrl+C` 停止服务。

### 第 3 步：确认环境没问题（可选）

```bash
python verify.py
```

会逐项检查 Python 版本、依赖、数据文件、数据库建表、五个核心算法，最后给出「通过 x/x 项」。

---

## 二、手动启动（不用一键脚本时）

```bash
# 终端 1：后端
cd backend
# Windows CMD:  set HF_ENDPOINT=https://hf-mirror.com
# PowerShell:   $env:HF_ENDPOINT="https://hf-mirror.com"
# Linux/macOS:  export HF_ENDPOINT=https://hf-mirror.com
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001

# 终端 2：前端
cd frontend
python -m http.server 3000 --bind 127.0.0.1
```

> ⚠️ **必须设置 `HF_ENDPOINT=https://hf-mirror.com`**
> 语义匹配用的向量模型 `paraphrase-multilingual-MiniLM-L12-v2`（约 470MB）默认从 huggingface.co 下载，
> 国内网络会超时失败。走 hf-mirror 镜像即可正常下载，下载一次后本地缓存，之后离线可用。
> 一键脚本 `start.py` 已内置该环境变量，无需手动设置。

---

## 三、功能清单

### 核心 NLP 功能（5）

| 功能 | NLP 技术 | 接口 |
|---|---|---|
| 1. 简历实体抽取 | 命名实体识别（规则 + 词典 + 最长匹配 + 重叠消解） | `POST /ner/extract` |
| 2. 技能关键词提取 | TF-IDF + TextRank + 技能词典加权 + 停用词过滤 | `POST /keyword/extract` |
| 3. 简历—岗位语义匹配 | 向量化 + 余弦相似度 + 技能分类对齐 + 三层打分 | `POST /match/score` |
| 4. 简历优化建议生成 | 文本生成（大模型 API / 规则模板兜底） | `POST /advice/generate` |
| 5. 简历方向分类 | 机器学习（jieba + TF-IDF + 逻辑回归，测试集 91.67%） | `POST /classify` |

### 智能服务（6）

| 功能 | 接口 |
|---|---|
| 一键全流程（四功能串联） | `POST /pipeline/run` |
| 岗位智能推荐（简历→岗位，两阶段检索） | `POST /recommend` |
| 人才搜索（岗位→简历，反向匹配） | `POST /talents/search` |
| 简历诊断报告（五功能聚合生成） | `POST /report/resume` |
| 求职助手（RAG 检索增强问答） | `POST /chat` |
| 面试题生成（按技能生成技术/项目/行为题） | `POST /interview/questions` |

### 产品功能（6）

职位广场（搜索 / 多条件筛选 / 按匹配度排序 / 收藏）、简历库、岗位库（支持 txt/md/docx/pdf 上传）、匹配历史、职位收藏、数据看板。

---

## 四、技术栈

- **前端**：原生 HTML + CSS + JavaScript 单页应用（原生 Canvas / CSS 可视化，零 CDN 依赖，断网也能显示）
- **后端**：Python + FastAPI
- **NLP**：jieba（分词 / 关键词）、sentence-transformers（文本向量化）
- **机器学习**：scikit-learn（TfidfVectorizer + LogisticRegression）
- **文件解析**：PyMuPDF（PDF）、python-docx（Word）
- **数据库**：SQLite（关系型，5 张表）+ Chroma（向量库，2 个集合）
- **文本生成**：大模型 API（可选）+ 规则模板兜底

---

## 五、接口一览（16 个业务接口）

| 接口 | 方法 | 说明 |
|---|---|---|
| `/ner/extract` | POST | 简历实体抽取 |
| `/keyword/extract?top_k=10` | POST | 技能关键词提取 |
| `/match/score` | POST | 简历-岗位语义匹配 |
| `/advice/generate` | POST | 简历优化建议生成 |
| `/classify` | POST | 简历方向分类 |
| `/pipeline/run` | POST | 一键全流程 |
| `/recommend` | POST | 岗位智能推荐 |
| `/talents/search` | POST | 人才搜索 |
| `/report/resume` | POST | 简历诊断报告 |
| `/chat` | POST | 求职助手 RAG 问答 |
| `/interview/questions` | POST | 面试题生成 |
| `/resumes`、`/resumes/{id}`、`/resumes/upload` | GET/POST/DELETE | 简历库管理（含文件上传） |
| `/jobs`、`/jobs/{id}`、`/jobs/search`、`/jobs/upload`、`/jobs/rank` | GET/POST/DELETE | 岗位库管理 / 搜索筛选 / 匹配排序 |
| `/history`、`/history/{id}` | GET/DELETE | 匹配历史 |
| `/favorites`、`/favorites/{id}` | GET/POST/DELETE | 职位收藏 |
| `/stats` | GET | 数据看板统计 |

完整参数与在线调试：http://127.0.0.1:8001/docs

---

## 六、测试脚本（实验报告素材）

每个核心功能都带 **正常输入 + 异常/边界输入** 用例，输出即为报告第 4 章的测试结果：

```bash
cd backend
python test_ner.py        # 功能1 实体抽取：3 正常 + 4 边界
python test_keyword.py    # 功能2 关键词提取
python test_match.py      # 功能3 语义匹配：高匹配 / 低匹配 / 同义技能 / 空输入
python test_advice.py     # 功能4 建议生成
```

训练分类器（模型已随包提供，想重跑训练过程时用）：

```bash
cd backend
python train_classifier.py     # 输出分类报告 + 交叉验证 + 学习曲线
```

重置演示数据：

```bash
cd backend
python seed_data.py            # 清空并重导 20 岗位 + 12 简历 + 历史
```

---

## 七、数据与模型文件

| 文件 | 说明 |
|---|---|
| `backend/data/skill_dict.txt` | 技能词典（约 130 词，jieba 用户词典） |
| `backend/data/skill_category.json` | 技能分类体系（8 大类，功能 3 类别对齐用） |
| `backend/data/stopwords.txt` | 停用词表（约 140 词） |
| `backend/data/resume_train_data.json` | 分类训练数据（12 类 × 5 条 = 60 条） |
| `backend/data/classifier/` | 训练好的分类器（model / vectorizer / classes） |
| `backend/data/resume_match.db` | SQLite 库（首次启动时自动建表并由一键脚本导入演示数据） |
| `backend/data/chroma/` | Chroma 向量库（随包附带岗位/简历向量） |
| `backend/data/sample_resume.txt`、`sample_job.txt` | 示例简历 / 岗位 |

> 向量模型本体不入包（约 470MB），首次运行自动下载到 `~/.cache/huggingface/hub/`。
> 若答辩现场无网络，可提前在联网机器上跑一次 `python verify.py` 完成缓存，再把整个 `~/.cache/huggingface` 目录拷贝过去。

---

## 八、目录结构

```
resume-match/
├── start.py                  # 一键启动（含依赖检查 / 建库 / 填数据 / 端口顺延）
├── start.bat / start.sh      # Windows / macOS-Linux 双击入口
├── verify.py                 # 环境自检
├── README.md
├── 实验报告内容.md            # 实验报告正文（Markdown 源）
├── 图1-系统总体设计图.png/.svg
├── 图2-功能分解图.png/.svg
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI 入口
│   │   ├── core/             # 配置、SQLite + Chroma 初始化
│   │   ├── models/           # Pydantic schemas、ORM tables
│   │   ├── api/              # 16 个业务接口
│   │   └── services/
│   │       ├── file_parser.py        # txt/md/docx/pdf 解析
│   │       └── nlp/                  # 算法服务层
│   │           ├── ner_service.py
│   │           ├── keyword_service.py
│   │           ├── match_service.py
│   │           ├── advice_service.py
│   │           ├── classifier_service.py
│   │           └── vector_store.py
│   ├── data/                 # 词典 / 模型 / 数据库 / 向量库 / 示例数据
│   ├── test_*.py             # 测试脚本
│   ├── train_classifier.py   # 分类器训练
│   ├── seed_data.py          # 演示数据
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── style.css
    └── app.js
```

---

## 九、常见问题

**Q1：`ModuleNotFoundError: No module named 'fastapi'`**
依赖没装或装到了别的 Python 解释器。执行 `python start.py --install`，或确认 `pip` 与 `python` 属于同一环境：
`python -m pip install -r backend/requirements.txt -i https://mirrors.aliyun.com/pypi/simple/`

**Q2：首次匹配卡很久 / 报模型下载失败**
向量模型在下载（约 470MB）。确认已设置 `HF_ENDPOINT=https://hf-mirror.com`；手动启动时必须自己设置，一键脚本已内置。

**Q3：前端页面报 `Failed to fetch`**
后端没起来或端口不一致。看启动日志里后端实际端口，确认 `frontend/app.js` 顶部 `API_BASE` 指向同一端口（`start.py` 会自动对齐）。

**Q4：`Address already in use`**
8001 / 3000 被占用。`start.py` 会自动顺延端口；手动启动时换端口即可，并同步修改 `app.js` 的 `API_BASE`。

**Q5：分类器加载失败 / 预测为空**
sklearn 版本差异导致 pkl 不兼容。进 `backend` 目录重新训练：`python train_classifier.py`（几秒钟）。

**Q6：功能 4 的建议是模板生成**
默认走模板兜底。要接大模型，设置环境变量 `LLM_API_KEY` / `LLM_API_BASE` / `LLM_MODEL`（OpenAI 兼容接口）后重启后端即可，返回里 `method` 会变成 `llm`。

---

## 十、其他说明

- 功能 3 在向量模型不可用时会**显式降级**为关键词重合度算法（返回 `method=fallback`），不会 500 崩溃。
- 所有示例简历、岗位、公司均为虚构数据，不含真实个人信息；不提交任何真实密钥。
- 前端所有需要简历 / 岗位的功能都提供「从简历库 / 从岗位库选择」下拉，选中自动填入真实数据，演示时无需手敲。
