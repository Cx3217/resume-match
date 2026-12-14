"""演示数据种子脚本：批量导入岗位 + 简历，并跑一轮岗位推荐生成历史记录。

用法（后端需已启动在 8001）：
    python seed_data.py

说明：本项目没有需要训练的模型（NER=规则、关键词=jieba、匹配=预训练
sentence-transformers、建议=模板），此脚本的作用是「填充演示数据」。
岗位带薪资/城市/经验/学历/行业/福利等结构化字段（仿 BOSS 直聘职位卡片）。
"""
import json
import os
import urllib.request

# 后端地址（可用环境变量 API_BASE 覆盖，便于换端口时使用）
API = os.environ.get("API_BASE", "http://127.0.0.1:8001").rstrip("/")

# 岗位数据（含结构化字段，仿 BOSS 直聘职位卡片）
JOBS = [
    {"title": "算法工程师（NLP）", "company": "智言科技", "jd_text": "负责自然语言处理算法研发，要求熟悉 Python、深度学习、PyTorch、大语言模型 LLM、BERT", "salary_min": 25, "salary_max": 50, "city": "北京", "experience": "3-5年", "education": "硕士", "industry": "互联网", "benefits": ["五险一金", "双休", "年终奖", "股票期权", "弹性工作"]},
    {"title": "推荐算法工程师", "company": "星云互联", "jd_text": "负责推荐系统算法研发，要求熟悉推荐系统、机器学习、深度学习、协同过滤、Python", "salary_min": 30, "salary_max": 60, "city": "上海", "experience": "3-5年", "education": "硕士", "industry": "互联网", "benefits": ["五险一金", "餐补", "年终奖", "房补"]},
    {"title": "前端开发工程师", "company": "极光软件", "jd_text": "负责前端页面开发，要求熟悉 Vue、React、JavaScript、TypeScript、CSS", "salary_min": 15, "salary_max": 30, "city": "深圳", "experience": "1-3年", "education": "本科", "industry": "互联网", "benefits": ["五险一金", "双休", "零食下午茶"]},
    {"title": "后端开发工程师", "company": "云舟科技", "jd_text": "负责后端服务开发，要求熟悉 Java、Spring Boot、Spring Cloud、MySQL、Redis、微服务", "salary_min": 20, "salary_max": 40, "city": "杭州", "experience": "3-5年", "education": "本科", "industry": "互联网", "benefits": ["五险一金", "双休", "年终奖", "弹性工作"]},
    {"title": "数据工程师", "company": "数澜科技", "jd_text": "负责数据仓库与数据平台建设，要求熟悉 SQL、Spark、Hive、Flink、ETL、数据仓库", "salary_min": 25, "salary_max": 45, "city": "北京", "experience": "3-5年", "education": "本科", "industry": "互联网", "benefits": ["五险一金", "年终奖", "股票期权"]},
    {"title": "数据分析师", "company": "鲸准数据", "jd_text": "负责业务数据分析与可视化，要求熟悉 SQL、Python、数据分析、Tableau、数据可视化", "salary_min": 15, "salary_max": 25, "city": "上海", "experience": "1-3年", "education": "本科", "industry": "互联网", "benefits": ["五险一金", "双休", "带薪年假"]},
    {"title": "测试开发工程师", "company": "云测科技", "jd_text": "负责自动化测试平台建设，要求熟悉 Python、Selenium、接口测试、自动化测试、CI/CD", "salary_min": 15, "salary_max": 28, "city": "深圳", "experience": "1-3年", "education": "本科", "industry": "互联网", "benefits": ["五险一金", "双休", "零食下午茶"]},
    {"title": "运维工程师", "company": "华云科技", "jd_text": "负责服务器与集群运维，要求熟悉 Linux、Docker、Kubernetes、Shell、Nginx、监控", "salary_min": 15, "salary_max": 30, "city": "杭州", "experience": "3-5年", "education": "大专", "industry": "互联网", "benefits": ["五险一金", "值班补贴", "年终奖"]},
    {"title": "产品经理", "company": "灵犀科技", "jd_text": "负责产品规划与需求分析，要求熟悉 Axure、需求分析、数据分析、用户调研、项目管理", "salary_min": 20, "salary_max": 35, "city": "北京", "experience": "3-5年", "education": "本科", "industry": "互联网", "benefits": ["五险一金", "双休", "年终奖"]},
    {"title": "安全工程师", "company": "盾甲安全", "jd_text": "负责安全渗透与漏洞挖掘，要求熟悉渗透测试、漏洞挖掘、Python、网络协议、安全加固", "salary_min": 25, "salary_max": 50, "city": "深圳", "experience": "3-5年", "education": "本科", "industry": "信息安全", "benefits": ["五险一金", "年终奖", "股票期权", "免费体检"]},
    {"title": "Android 开发工程师", "company": "蜂鸟移动", "jd_text": "负责移动端应用开发，要求熟悉 Kotlin、Java、Android SDK、Flutter、移动端架构", "salary_min": 18, "salary_max": 35, "city": "广州", "experience": "1-3年", "education": "本科", "industry": "移动互联网", "benefits": ["五险一金", "双休", "餐补"]},
    {"title": "云计算工程师", "company": "天翼云", "jd_text": "负责云平台架构与运维，要求熟悉 AWS、Docker、Kubernetes、云原生、Linux、Terraform", "salary_min": 30, "salary_max": 55, "city": "上海", "experience": "5-10年", "education": "本科", "industry": "云计算", "benefits": ["五险一金", "年终奖", "股票期权", "补充医疗"]},
    {"title": "iOS 开发工程师", "company": "微光科技", "jd_text": "负责 iOS 应用开发，要求熟悉 Swift、Objective-C、UIKit、iOS 架构设计", "salary_min": 20, "salary_max": 40, "city": "北京", "experience": "3-5年", "education": "本科", "industry": "移动互联网", "benefits": ["五险一金", "双休", "年终奖"]},
    {"title": "大数据开发工程师", "company": "深蓝数据", "jd_text": "负责大数据平台建设，要求熟悉 Hadoop、Spark、Hive、Flink、Kafka、SQL", "salary_min": 25, "salary_max": 50, "city": "杭州", "experience": "3-5年", "education": "本科", "industry": "互联网", "benefits": ["五险一金", "年终奖", "股票期权"]},
    {"title": "机器学习工程师", "company": "深智科技", "jd_text": "负责机器学习算法研发，要求熟悉机器学习、深度学习、Python、PyTorch、特征工程", "salary_min": 30, "salary_max": 60, "city": "北京", "experience": "3-5年", "education": "硕士", "industry": "人工智能", "benefits": ["五险一金", "年终奖", "股票期权", "免费三餐"]},
    {"title": "游戏客户端开发", "company": "幻境游戏", "jd_text": "负责游戏客户端开发，要求熟悉 Unity、C#、游戏引擎、图形渲染、性能优化", "salary_min": 20, "salary_max": 40, "city": "广州", "experience": "3-5年", "education": "本科", "industry": "游戏", "benefits": ["五险一金", "年终奖", "项目分红", "免费三餐"]},
    {"title": "金融风控算法工程师", "company": "瑞银金科", "jd_text": "负责金融风控模型研发，要求熟悉机器学习、风控建模、Python、逻辑回归、评分卡", "salary_min": 35, "salary_max": 70, "city": "上海", "experience": "3-5年", "education": "硕士", "industry": "金融", "benefits": ["五险一金", "年终奖", "补充医疗", "带薪年假"]},
    {"title": "电商运营", "company": "乐购电商", "jd_text": "负责电商平台运营，要求熟悉数据分析、用户运营、活动策划、Excel、电商平台", "salary_min": 10, "salary_max": 20, "city": "杭州", "experience": "1-3年", "education": "本科", "industry": "电子商务", "benefits": ["五险一金", "双休", "绩效奖金"]},
    {"title": "UI 设计师", "company": "悦目设计", "jd_text": "负责产品界面设计，要求熟悉 Sketch、Figma、Photoshop、UI 设计、交互设计", "salary_min": 15, "salary_max": 25, "city": "深圳", "experience": "1-3年", "education": "本科", "industry": "互联网", "benefits": ["五险一金", "双休", "带薪年假"]},
    {"title": "新媒体运营", "company": "潮玩传媒", "jd_text": "负责新媒体内容运营，要求熟悉公众号、短视频、文案撰写、数据分析、用户增长", "salary_min": 8, "salary_max": 15, "city": "广州", "experience": "应届", "education": "本科", "industry": "文化传媒", "benefits": ["五险一金", "双休", "绩效奖金"]},
]

# 12 份覆盖不同技术方向的模拟简历
RESUMES = [
    "张三，男，1995年生，硕士学历，3年算法开发经验。\n联系方式：13812345678，邮箱：zhangsan@example.com\n技能：Python、机器学习、自然语言处理、深度学习、PyTorch、TensorFlow\n工作经历：某科技公司算法工程师，负责 NLP 相关项目研发。",
    "王芳，女，1997年生，本科学历，2年前端开发经验。\n技能：Vue、React、JavaScript、TypeScript、CSS、Webpack\n工作经历：某互联网公司前端工程师，负责官网与后台管理系统开发。",
    "刘强，男，1994年生，本科学历，5年后端开发经验。\n技能：Java、Spring Boot、Spring Cloud、MySQL、Redis、RabbitMQ、微服务\n工作经历：某电商公司后端工程师，负责订单与支付系统开发。",
    "陈静，女，1996年生，硕士学历，3年数据开发经验。\n技能：SQL、Python、Spark、Hive、Flink、数据仓库、ETL\n工作经历：某金融公司数据工程师，负责数据仓库建设。",
    "赵敏，女，1997年生，本科学历，2年数据分析经验。\n技能：SQL、Python、数据分析、Tableau、数据可视化、Excel\n工作经历：某零售公司数据分析师，负责经营分析报表。",
    "孙磊，男，1995年生，本科学历，4年测试经验。\n技能：Python、Selenium、接口测试、自动化测试、测试用例、CI/CD\n工作经历：某软件公司测试工程师，负责自动化测试平台建设。",
    "周杰，男，1993年生，大专学历，6年运维经验。\n技能：Linux、Docker、Kubernetes、Shell、Nginx、监控告警\n工作经历：某互联网公司运维工程师，负责服务器集群运维。",
    "吴倩，女，1994年生，本科学历，5年产品经验。\n技能：Axure、需求分析、数据分析、用户调研、项目管理\n工作经历：某科技公司产品经理，负责 B 端产品规划。",
    "郑昊，男，1995年生，硕士学历，3年安全经验。\n技能：渗透测试、漏洞挖掘、Python、网络协议、安全加固、逆向\n工作经历：某安全公司安全工程师，负责渗透测试与安全评估。",
    "冯雪，女，1996年生，本科学历，3年移动端经验。\n技能：Kotlin、Java、Android SDK、Flutter、移动端架构、Retrofit\n工作经历：某互联网公司 Android 工程师，负责 App 开发。",
    "何军，男，1994年生，硕士学历，4年推荐算法经验。\n技能：推荐系统、机器学习、深度学习、协同过滤、Python、PyTorch\n工作经历：某内容平台推荐算法工程师，负责信息流推荐。",
    "罗刚，男，1993年生，本科学历，5年云计算经验。\n技能：AWS、Docker、Kubernetes、云原生、Linux、Terraform\n工作经历：某云服务商云计算工程师，负责云平台架构。",
]


def req(method: str, path: str, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(
        API + path, data=data, headers={"Content-Type": "application/json"}, method=method
    )
    return json.loads(urllib.request.urlopen(r, timeout=120).read().decode())


def clear_data():
    """清空现有简历、岗位和历史。"""
    resumes = req("GET", "/resumes")
    jobs = req("GET", "/jobs")
    history = req("GET", "/history")
    for r in resumes:
        req("DELETE", f"/resumes/{r['id']}")
    for j in jobs:
        req("DELETE", f"/jobs/{j['id']}")
    for h in history:
        req("DELETE", f"/history/{h['id']}")
    print(f"  已清空 {len(resumes)} 份简历、{len(jobs)} 个岗位、{len(history)} 条历史")


def main():
    print("=== 0. 清空旧数据 ===")
    clear_data()

    print(f"\n=== 1. 导入 {len(JOBS)} 个岗位（含结构化字段）===")
    for i, j in enumerate(JOBS, 1):
        r = req("POST", "/jobs", j)
        print(f"  [{i:2d}] {r['title']} @ {r['city']} {r['salary_min']}-{r['salary_max']}K")

    print(f"\n=== 2. 对每份简历跑岗位推荐（简历自动入库 + 生成历史）===")
    for i, text in enumerate(RESUMES, 1):
        r = req("POST", "/recommend", {"resume_text": text, "top_k": 3})
        top = r["recommendations"][0] if r["recommendations"] else None
        name = text.split("，")[0]
        if top:
            print(f"  [{i:2d}] {name} -> 最佳匹配「{top['job_title']}」{top['score']} 分")
        else:
            print(f"  [{i:2d}] {name} -> 无匹配结果")

    print("\n=== 3. 统计 ===")
    resumes = req("GET", "/resumes")
    jobs = req("GET", "/jobs")
    history = req("GET", "/history")
    print(f"  简历 {len(resumes)} 份 · 岗位 {len(jobs)} 个 · 历史记录 {len(history)} 条")
    print("\n完成！刷新前端页面即可看到满屏数据。")


if __name__ == "__main__":
    main()
