"""一键启动：后端 + 前端 + 自动填数据 + 打开浏览器。

用法：
    python start.py              # 正常启动（依赖已装）
    python start.py --install    # 先自动安装依赖再启动（首次运行推荐）
    python start.py --no-seed    # 不自动填充演示数据

说明：
    - 后端默认 8001 端口（被占用会自动往后找空闲端口）
    - 前端默认 3000 端口（同上）
    - 数据库为空时会自动导入 20 个岗位 + 12 份简历的演示数据
    - 向量模型需联网下载一次（已内置 hf-mirror 国内镜像，约 470MB）
    - 按 Ctrl+C 停止全部服务
"""
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(BASE, "backend")
FRONTEND = os.path.join(BASE, "frontend")

BACKEND_PORT_START = 8001
FRONTEND_PORT_START = 3000

REQUIRED_MODULES = [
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


# ---------------------------------------------------------------- 环境检查
def check_python():
    if sys.version_info < (3, 9):
        print(f"[错误] 需要 Python 3.9 及以上，当前是 {sys.version.split()[0]}")
        print("       建议安装 Python 3.10 / 3.11 / 3.12。")
        return False
    return True


def missing_modules():
    import importlib

    missing = []
    for mod, pkg in REQUIRED_MODULES:
        try:
            importlib.import_module(mod)
        except Exception:
            missing.append(pkg)
    return missing


def install_deps():
    print("[依赖] 正在安装（使用阿里云镜像加速）...")
    cmd = [
        sys.executable, "-m", "pip", "install", "-r",
        os.path.join(BACKEND, "requirements.txt"),
        "-i", "https://mirrors.aliyun.com/pypi/simple/",
        "--no-cache-dir",
    ]
    code = subprocess.call(cmd)
    if code != 0:
        print("[依赖] 安装失败。请检查网络，或手动执行：")
        print("       pip install -r backend/requirements.txt -i https://mirrors.aliyun.com/pypi/simple/")
        return False
    print("[依赖] 安装完成。")
    return True


# ---------------------------------------------------------------- 端口
def port_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return s.connect_ex(("127.0.0.1", port)) != 0


def pick_port(start, span=20):
    for p in range(start, start + span):
        if port_free(p):
            return p
    raise RuntimeError(f"{start}~{start + span} 之间没有空闲端口")


# ---------------------------------------------------------------- 等待 / 请求
def wait_health(port, timeout=90):
    url = f"http://127.0.0.1:{port}/health"
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(1)
    return False


def get_json(url):
    import json

    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode())


# ---------------------------------------------------------------- 主流程
def main():
    try:
        sys.stdout.reconfigure(line_buffering=True)   # 保证日志实时输出
    except Exception:
        pass

    args = sys.argv[1:]
    auto_install = "--install" in args
    auto_seed = "--no-seed" not in args

    print("=" * 56)
    print("  AI 招聘 · 简历解析与岗位匹配助手")
    print("=" * 56)

    if not check_python():
        return 1

    missing = missing_modules()
    if missing:
        print(f"[依赖] 缺少 {len(missing)} 个依赖：{', '.join(missing)}")
        if auto_install:
            if not install_deps():
                return 1
            missing = missing_modules()
            if missing:
                print(f"[依赖] 仍有依赖缺失：{missing}")
                return 1
        else:
            print("       首次运行请执行：python start.py --install")
            print("       或手动：pip install -r backend/requirements.txt -i https://mirrors.aliyun.com/pypi/simple/")
            return 1

    env = os.environ.copy()
    env["HF_ENDPOINT"] = "https://hf-mirror.com"   # 向量模型国内镜像
    env["PYTHONIOENCODING"] = "utf-8"

    backend_port = pick_port(BACKEND_PORT_START)
    frontend_port = pick_port(FRONTEND_PORT_START)
    if backend_port != BACKEND_PORT_START:
        print(f"[提示] {BACKEND_PORT_START} 被占用，后端改用 {backend_port}")

    # 1. 后端
    print(f"[1/3] 启动后端 http://127.0.0.1:{backend_port} ...")
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app",
         "--host", "127.0.0.1", "--port", str(backend_port)],
        cwd=BACKEND, env=env,
    )

    if not wait_health(backend_port):
        print("[错误] 后端启动失败，请查看上方日志（常见原因：依赖缺失 / 端口被占）。")
        backend.terminate()
        return 1
    print("      后端就绪 ✔")

    # 2. 演示数据（仅在库为空时导入）
    if auto_seed:
        try:
            jobs = get_json(f"http://127.0.0.1:{backend_port}/jobs")
        except Exception:
            jobs = []
        if not jobs:
            print("[2/3] 数据库为空，正在导入演示数据（首次会加载向量模型，稍慢）...")
            seed_env = os.environ.copy()
            seed_env["HF_ENDPOINT"] = "https://hf-mirror.com"
            seed_env["API_BASE"] = f"http://127.0.0.1:{backend_port}"
            seed_env["PYTHONIOENCODING"] = "utf-8"
            code = subprocess.call([sys.executable, "seed_data.py"], cwd=BACKEND, env=seed_env)
            print("      演示数据导入完成 ✔" if code == 0
                  else "      演示数据导入失败（可稍后手动运行 backend/seed_data.py）")
        else:
            print(f"[2/3] 数据库已有 {len(jobs)} 个岗位，跳过导入 ✔")

    # 3. 前端（先把 API 地址对齐到实际后端端口）
    app_js = os.path.join(FRONTEND, "app.js")
    try:
        with open(app_js, encoding="utf-8") as f:
            content = f.read()
        new_content = re.sub(
            r'const API_BASE = "http://127\.0\.0\.1:\d+";',
            f'const API_BASE = "http://127.0.0.1:{backend_port}";',
            content,
        )
        if new_content != content:
            with open(app_js, "w", encoding="utf-8") as f:
                f.write(new_content)
            print(f"[3/3] 前端 API 地址已对齐到 {backend_port} ✔")
    except Exception as e:
        print(f"[3/3] [提示] 前端 API 地址自动对齐失败：{e}")

    print(f"      启动前端 http://127.0.0.1:{frontend_port} ...")
    frontend = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(frontend_port), "--bind", "127.0.0.1"],
        cwd=FRONTEND,
    )
    time.sleep(1)

    url = f"http://127.0.0.1:{frontend_port}/"
    print()
    print("-" * 56)
    print(f"  前端页面   {url}")
    print(f"  后端 API   http://127.0.0.1:{backend_port}/")
    print(f"  接口文档   http://127.0.0.1:{backend_port}/docs")
    print("-" * 56)
    print("  按 Ctrl+C 停止服务")
    print()

    webbrowser.open(url)

    try:
        backend.wait()
    except KeyboardInterrupt:
        print("\n正在停止服务...")
        backend.terminate()
        frontend.terminate()
        try:
            backend.wait(timeout=5)
            frontend.wait(timeout=5)
        except Exception:
            backend.kill()
            frontend.kill()
        print("已停止。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
