"""简历方向分类器训练脚本。

技术路线：jieba 分词 + TF-IDF 向量化 + 逻辑回归（LogisticRegression）。
这是文本分类的经典 baseline，答辩可讲「特征工程 + 线性分类器」。

用法：
    python train_classifier.py

产出（保存到 data/classifier/）：
    vectorizer.pkl  TF-IDF 向量器
    model.pkl       训练好的分类模型
    classes.pkl     类别标签列表
"""
import json
import os

import jieba
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import cross_val_score, train_test_split

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(DATA_DIR, "classifier")


def tokenize(text: str) -> str:
    """jieba 分词后用空格连接，供 TfidfVectorizer 按空格切词。"""
    return " ".join(jieba.lcut(text))


def main():
    # 加载自定义技能词典，让「自然语言处理」「深度学习」等长词被正确切分
    skill_dict = os.path.join(DATA_DIR, "skill_dict.txt")
    if os.path.exists(skill_dict):
        jieba.load_userdict(skill_dict)

    # 1. 加载训练数据
    data = json.load(open(os.path.join(DATA_DIR, "resume_train_data.json"), encoding="utf-8"))
    texts = [d["text"] for d in data]
    labels = [d["label"] for d in data]
    classes = sorted(set(labels))
    print(f"数据量：{len(texts)} 条，类别数：{len(classes)}")
    print("类别：", "、".join(classes))

    # 2. TF-IDF 向量化（词级特征）
    vectorizer = TfidfVectorizer(max_features=3000)
    X = vectorizer.fit_transform([tokenize(t) for t in texts])
    print(f"TF-IDF 特征矩阵：{X.shape}")

    # 3. 划分训练集 / 测试集（stratify 保持类别比例）
    X_train, X_test, y_train, y_test = train_test_split(
        X, labels, test_size=0.2, random_state=42, stratify=labels
    )
    print(f"训练集 {X_train.shape[0]} 条 / 测试集 {X_test.shape[0]} 条")

    # 4. 训练逻辑回归分类器
    model = LogisticRegression(max_iter=1000, random_state=42)
    model.fit(X_train, y_train)

    # 5. 评估
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\n=== 测试集准确率：{acc:.4f} ===")
    print("\n分类报告（precision / recall / f1-score）：")
    print(classification_report(y_test, y_pred))

    # 6. 交叉验证（评估模型稳定性）
    cv_scores = cross_val_score(model, X, labels, cv=3)
    print(f"3 折交叉验证准确率：{cv_scores.mean():.4f}（±{cv_scores.std():.4f}）")

    # 7. 保存模型
    os.makedirs(OUT_DIR, exist_ok=True)
    joblib.dump(vectorizer, os.path.join(OUT_DIR, "vectorizer.pkl"))
    joblib.dump(model, os.path.join(OUT_DIR, "model.pkl"))
    joblib.dump(classes, os.path.join(OUT_DIR, "classes.pkl"))
    print(f"\n模型已保存到：{OUT_DIR}")


if __name__ == "__main__":
    main()
