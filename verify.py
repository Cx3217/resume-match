"""环境自检脚本：解压后先跑这个，确认项目在本机能完整运行。

用法（在项目根目录）：
    python verify.py

检查项：
    1. Python 版本
    2. 依赖是否齐全
    3. 数据文件是否齐全
    4. SQLite 建表是否正常
    5. 五个核心 NLP 功能是否可调用（NER / 关键词 / 匹配 / 建议 / 分类）
"""
import importlib
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(BASE, "backend")
sys.path.insert(0, BACKEND)

OK = "[通过]"
FAIL = "[失败]"
WARN = "[警告]"

results = []


def record(name, ok, detail=""):
    results.append((name, ok))
    print(f"{OK if ok else FAIL} {name}" + (f" —— {detail}" if detail else ""))


def check_python():
    v = sys.version_info
    record("Python 版本", v >= (3, 9), f"{v.major}.{v.minor}.{v.micro}")


def check_deps():
    mods = [
        ("fastapi", "fastapi"),
        ("uvicorn", "uvicorn"),
        ("sqlalchemy", "sqlalchemy"),
        ("jieba", "jieba"),
        ("sklearn", "scikit-learn"),
        ("numpy", "numpy"),
        ("sentence_transformers", "sentence-transformers"),
        ("chromadb", "chromadb"),
        ("docx", "python-docx"),
        ("fitz", "PyMuPDF"),
        ("multipart", "python-multipart"),
    ]
    missing = []
    for mod, pkg in mods:
        try:
            importlib.import_module(mod)
        except Exception:
            missing.append(pkg)
    record("依赖齐全", not missing, "缺少: " + ", ".join(missing) if missing else f"{len(mods)} 个依赖正常")


def check_data_files():
    data_dir = os.path.join(BACKEND, "data")
    need = [
        "skill_dict.txt",
        "stopwords.txt",
        "skill_category.json",
        "resume_train_data.json",
        "sample_resume.txt",
        "sample_job.txt",
    ]
    missing = [f for f in need if not os.path.exists(os.path.join(data_dir, f))]
    record("数据文件齐全", not missing, "缺少: " + ", ".join(missing) if missing else f"{len(need)} 个文件正常")

    clf = os.path.join(data_dir, "classifier")
    has_clf = all(os.path.exists(os.path.join(clf, f)) for f in
                  ("model.pkl", "vectorizer.pkl", "classes.pkl"))
    record("分类器模型文件", has_clf,
           "已随包提供" if has_clf else "缺失，可运行 python train_classifier.py 重新训练")


def check_db():
    try:
        from app.core.database import init_db, engine
        from sqlalchemy import inspect

        init_db()
        tables = inspect(engine).get_table_names()
        need = {"resumes", "jobs", "match_records", "advice_records", "favorites"}
        missing = need - set(tables)
        record("SQLite 建表", not missing,
               "缺少表: " + ", ".join(missing) if missing else f"{len(tables)} 张表正常")
    except Exception as e:
        record("SQLite 建表", False, f"{type(e).__name__}: {e}")


def check_nlp():
    resume = open(os.path.join(BACKEND, "data", "sample_resume.txt"), encoding="utf-8").read()
    job = open(os.path.join(BACKEND, "data", "sample_job.txt"), encoding="utf-8").read()

    try:
        from app.services.nlp.ner_service import extract_entities

        ents = extract_entities(resume)
        record("功能1 实体抽取", len(ents) > 0, f"抽取 {len(ents)} 个实体")
    except Exception as e:
        record("功能1 实体抽取", False, f"{type(e).__name__}: {e}")

    try:
        from app.services.nlp.keyword_service import extract_keywords

        kws = extract_keywords(job, 8)
        record("功能2 关键词提取", len(kws) > 0,
               ", ".join(k.word for k in kws[:5]))
    except Exception as e:
        record("功能2 关键词提取", False, f"{type(e).__name__}: {e}")

    try:
        from app.services.nlp.match_service import match

        m = match(resume, job)
        record("功能3 语义匹配", "score" in m,
               f"分数 {m.get('score')} / 方式 {m.get('method')}")
    except Exception as e:
        record("功能3 语义匹配", False, f"{type(e).__name__}: {e}（首次运行需联网下载向量模型）")

    try:
        from app.services.nlp.advice_service import generate_advice

        adv, method = generate_advice(resume, job)
        record("功能4 建议生成", len(adv) > 0, f"{len(adv)} 条建议 / 方式 {method}")
    except Exception as e:
        record("功能4 建议生成", False, f"{type(e).__name__}: {e}")

    try:
        from app.services.nlp.classifier_service import classify

        c = classify(resume)
        if c:
            record("功能5 方向分类", True, f"{c.get('label')} ({c.get('confidence')})")
        else:
            record("功能5 方向分类", False, "模型未加载，运行 python train_classifier.py")
    except Exception as e:
        record("功能5 方向分类", False, f"{type(e).__name__}: {e}")


def main():
    print("=" * 56)
    print("  项目自检 · AI 招聘简历解析与岗位匹配助手")
    print("=" * 56)
    check_python()
    check_deps()
    check_data_files()
    check_db()
    check_nlp()

    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    print("-" * 56)
    print(f"  结果：{passed}/{total} 项通过")
    if passed == total:
        print("  环境完整 ✔ 直接运行 python start.py 即可启动")
        return 0
    print("  有检查项未通过，请按上面的提示处理；缺依赖执行：")
    print("  pip install -r backend/requirements.txt -i https://mirrors.aliyun.com/pypi/simple/")
    return 1


if __name__ == "__main__":
    sys.exit(main())
