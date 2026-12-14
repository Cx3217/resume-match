"""文件解析服务：把上传的简历/岗位文件解析为纯文本。

支持：txt / md / docx / pdf。
"""
import os


def parse_file(file_path: str) -> str:
    """根据扩展名解析文件为文本，返回纯文本字符串。"""
    ext = os.path.splitext(file_path)[1].lower()
    if ext in (".txt", ".md", ".text"):
        return _parse_txt(file_path)
    if ext == ".docx":
        return _parse_docx(file_path)
    if ext == ".pdf":
        return _parse_pdf(file_path)
    raise ValueError(f"不支持的文件类型：{ext}（仅支持 txt / md / docx / pdf）")


def _parse_txt(path: str) -> str:
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.read()


def _parse_docx(path: str) -> str:
    import docx

    d = docx.Document(path)
    parts = [p.text for p in d.paragraphs if p.text.strip()]
    # 表格里的内容也读出来（简历经常用表格排版）
    for table in d.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append("  ".join(cells))
    return "\n".join(parts)


def _parse_pdf(path: str) -> str:
    import fitz  # PyMuPDF

    doc = fitz.open(path)
    try:
        pages = [page.get_text() for page in doc]
    finally:
        doc.close()
    return "\n".join(pages)
