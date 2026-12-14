"""功能2（关键词提取）测试脚本。

包含正常输入 + 异常/边界输入的测试用例，可直接运行查看输出，
结果可用于实验报告第 4.2 章「功能测试与结果分析」。

运行：python test_keyword.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.nlp.keyword_service import extract_keywords


def print_result(case_name, text, top_k=10):
    print(f"\n{'='*50}")
    print(f"【{case_name}】")
    print(f"输入：{text[:50]}{'...' if len(text) > 50 else ''}")
    keywords = extract_keywords(text, top_k=top_k)
    if not keywords:
        print("结果：未提取到关键词")
    else:
        print("关键词：", ", ".join(f"{k.word}({k.weight})" for k in keywords))
    print('='*50)


if __name__ == "__main__":
    job = open(os.path.join(os.path.dirname(__file__), "data", "sample_job.txt"), encoding="utf-8").read()
    resume = open(os.path.join(os.path.dirname(__file__), "data", "sample_resume.txt"), encoding="utf-8").read()

    # --- 正常输入 ---
    print_result("正常输入1：岗位 JD", job, top_k=10)
    print_result("正常输入2：简历文本", resume, top_k=10)
    print_result("正常输入3：简短技能描述",
        "熟练使用 Python、Java，掌握机器学习、深度学习、自然语言处理，熟悉 TensorFlow 和 PyTorch。", top_k=8)

    # --- 异常/边界输入 ---
    print_result("边界输入1：空字符串", "")
    print_result("边界输入2：纯英文", "Python Java Machine Learning Deep Learning NLP", top_k=8)
    print_result("边界输入3：无技能内容", "今天天气很好，适合出门散步。", top_k=5)
    print_result("边界输入4：超短文本", "算法", top_k=5)
