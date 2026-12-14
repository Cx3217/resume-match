"""功能1（NER）测试脚本。

包含正常输入 + 异常/边界输入的测试用例，可直接运行查看输出，
结果可用于实验报告第 4.1 章「功能测试与结果分析」。

运行：python test_ner.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.nlp.ner_service import extract_entities


def print_result(case_name, text):
    print(f"\n{'='*50}")
    print(f"【{case_name}】")
    print(f"输入：{text}")
    entities = extract_entities(text)
    if not entities:
        print("结果：未抽取到实体")
    else:
        for e in entities:
            print(f"  [{e.label}] {e.value}")
    print('='*50)


if __name__ == "__main__":
    # --- 正常输入 ---
    print_result("正常输入1：完整简历", 
        "王小明，出生于1995年，本科，5年工作经验，在某某科技有限公司担任后端工程师，13812345678")
    print_result("正常输入2：含邮箱与公司",
        "李华，男，硕士学历，3年Java开发经验，曾就职于腾讯科技有限公司，邮箱 lihua@qq.com")
    print_result("正常输入3：简洁简历",
        "张伟 1998年生 本科 2年经验 前端工程师 15800001111")

    # --- 异常/边界输入 ---
    print_result("边界输入1：空字符串", "")
    print_result("边界输入2：纯英文", "John Smith, Bachelor, 3 years experience, engineer@abc.com")
    print_result("边界输入3：无任何实体", "这是一段没有任何结构化信息的普通文字。")
    print_result("边界输入4：纯数字", "1234567890")
