"""功能4（简历优化建议生成）测试脚本。

包含正常输入 + 异常/边界输入的测试用例，可直接运行查看输出，
结果可用于实验报告第 4.4 章「功能测试与结果分析」。

运行：python test_advice.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.nlp.advice_service import generate_advice


def print_result(case_name, resume, job):
    print(f"\n{'='*60}")
    print(f"【{case_name}】")
    print(f"简历：{resume[:40]}{'...' if len(resume) > 40 else ''}")
    print(f"岗位：{job[:40]}{'...' if len(job) > 40 else ''}")
    advice, method = generate_advice(resume, job)
    print(f"生成方式：{method}")
    if not advice:
        print("结果：无建议")
    else:
        for i, a in enumerate(advice, 1):
            print(f"  {i}. {a}")
    print('='*60)


if __name__ == "__main__":
    sample_resume = open(
        os.path.join(os.path.dirname(__file__), "data", "sample_resume.txt"),
        encoding="utf-8",
    ).read()
    sample_job = open(
        os.path.join(os.path.dirname(__file__), "data", "sample_job.txt"),
        encoding="utf-8",
    ).read()

    # --- 正常输入 ---
    print_result("正常输入1：有技能缺口（算法简历 vs NLP算法岗）", sample_resume, sample_job)

    print_result(
        "正常输入2：低匹配（前端简历 vs 算法岗）",
        "李四，本科，2年经验，前端工程师，技能：Vue、React、JavaScript、CSS、HTML。",
        sample_job,
    )

    print_result(
        "正常输入3：高匹配（技能几乎全覆盖）",
        "王五，硕士，5年算法经验，技能：Python、TensorFlow、PyTorch、自然语言处理、深度学习、机器学习、数据挖掘、大模型、Docker、Kubernetes。",
        sample_job,
    )

    # --- 异常/边界输入 ---
    print_result("边界输入1：空简历", "", sample_job)
    print_result("边界输入2：空岗位", sample_resume, "")
    print_result("边界输入3：两者皆空", "", "")
