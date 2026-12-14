"""功能3（简历-岗位语义匹配）测试脚本。

包含正常输入 + 异常/边界输入的测试用例，可直接运行查看输出，
结果可用于实验报告第 4.3 章「功能测试与结果分析」。

运行：python test_match.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.nlp.match_service import match


def print_result(case_name, resume, job):
    print(f"\n{'='*60}")
    print(f"【{case_name}】")
    print(f"简历：{resume[:50]}{'...' if len(resume) > 50 else ''}")
    print(f"岗位：{job[:50]}{'...' if len(job) > 50 else ''}")
    r = match(resume, job)
    print(f"综合匹配分：{r['score']} 分")
    print(f"语义相似度：{r['semantic_similarity']} | 技能覆盖率：{r['skill_coverage']} | 方法：{r['method']}")
    if r["matched_skills"]:
        print("命中技能：")
        for m in r["matched_skills"]:
            print(f"  岗位[{m['job_skill']}] <- 简历[{m['resume_skill']}] (相似度 {m['similarity']})")
    else:
        print("命中技能：无")
    if r["missing_skills"]:
        print(f"缺失技能：{'、'.join(r['missing_skills'])}")
    else:
        print("缺失技能：无")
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
    print_result("正常输入1：高匹配（算法简历 vs NLP算法岗）", sample_resume, sample_job)

    print_result(
        "正常输入2：低匹配（前端简历 vs 算法岗）",
        "李四，本科，2年经验，前端工程师，技能：Vue、React、JavaScript、CSS、HTML。",
        sample_job,
    )

    print_result(
        "正常输入3：同义技能匹配（深度学习 vs 神经网络）",
        "王五，硕士，技能：深度学习、Python、数据分析。",
        "岗位要求：熟悉神经网络、Python、数据挖掘。",
    )

    # --- 异常/边界输入 ---
    print_result("边界输入1：空简历", "", sample_job)
    print_result("边界输入2：空岗位", sample_resume, "")
    print_result("边界输入3：两者皆空", "", "")
    print_result("边界输入4：纯符号/无有效技能", "%%%%%% #####", "岗位要求：###")
