from __future__ import annotations

import re
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import fitz


PAGE_TOKEN_PATTERN = re.compile(r"\d+\s*-\s*\d+|\d+")


def parse_page_selection(selection: str, page_count: int) -> list[int]:
    cleaned = selection.strip()
    if not cleaned:
        raise ValueError("请输入要截取的页面，例如 3 或 5-10。")

    invalid_chars = re.sub(r"[\d,\-\s]", "", cleaned)
    if invalid_chars:
        raise ValueError("页码格式无效，只支持数字、逗号和连字符。")

    tokens = PAGE_TOKEN_PATTERN.findall(cleaned)
    if not tokens:
        raise ValueError("未识别到有效页码，请输入例如 3 或 5-10。")

    normalized = re.sub(r"\s+", "", cleaned)
    collapsed = ",".join(tokens)
    if normalized != collapsed:
        raise ValueError("页码格式无效，请使用类似 3、5-10 或 1,3,5-10 的写法。")

    pages: list[int] = []
    for token in tokens:
        if "-" in token:
            start_str, end_str = token.split("-", 1)
            start = int(start_str)
            end = int(end_str)
            if start > end:
                raise ValueError(f"区间 {token} 无效，起始页不能大于结束页。")
            pages.extend(range(start, end + 1))
        else:
            pages.append(int(token))

    out_of_range = sorted({page for page in pages if page < 1 or page > page_count})
    if out_of_range:
        raise ValueError(f"页码超出范围：{', '.join(map(str, out_of_range))}。PDF 共 {page_count} 页。")

    deduped_pages: list[int] = []
    seen = set()
    for page in pages:
        if page not in seen:
            deduped_pages.append(page)
            seen.add(page)
    return deduped_pages


def build_page_label(selection: str) -> str:
    tokens = PAGE_TOKEN_PATTERN.findall(selection)
    return "_".join(token.replace(" ", "") for token in tokens)


def build_output_path(pdf_path: Path, page_label: str) -> Path:
    base_name = f"{pdf_path.stem}_截取_{page_label}"
    candidate = pdf_path.with_name(f"{base_name}.pdf")
    counter = 1
    while candidate.exists():
        candidate = pdf_path.with_name(f"{base_name}_{counter}.pdf")
        counter += 1
    return candidate


def extract_pages(input_path: Path, pages: list[int], output_path: Path) -> None:
    with fitz.open(input_path) as source:
        result = fitz.open()
        try:
            for page_number in pages:
                result.insert_pdf(source, from_page=page_number - 1, to_page=page_number - 1)
            result.save(output_path)
        finally:
            result.close()


class PdfCutApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("PDF 页面截取工具")
        self.root.geometry("620x280")
        self.root.minsize(620, 280)

        self.file_path_var = tk.StringVar()
        self.page_input_var = tk.StringVar()
        self.info_var = tk.StringVar(value="请选择一个 PDF 文件。")
        self.output_var = tk.StringVar(value="输出文件名会自动生成，并保存在原 PDF 同目录。")

        self._build_ui()

    def _build_ui(self) -> None:
        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="PDF 文件").grid(row=0, column=0, sticky="w", pady=(0, 12))
        file_entry = ttk.Entry(frame, textvariable=self.file_path_var)
        file_entry.grid(row=0, column=1, sticky="ew", pady=(0, 12), padx=(12, 12))
        ttk.Button(frame, text="选择文件", command=self.choose_file).grid(row=0, column=2, sticky="ew", pady=(0, 12))

        ttk.Label(frame, text="截取页面").grid(row=1, column=0, sticky="w", pady=(0, 12))
        page_entry = ttk.Entry(frame, textvariable=self.page_input_var)
        page_entry.grid(row=1, column=1, sticky="ew", pady=(0, 12), padx=(12, 12))
        page_entry.bind("<Return>", lambda _event: self.export_pdf())
        ttk.Label(frame, text="例如：3 或 5-10 或 1,3,5-10").grid(row=1, column=2, sticky="w", pady=(0, 12))

        info_label = ttk.Label(frame, textvariable=self.info_var, foreground="#1f4f7a", wraplength=560, justify="left")
        info_label.grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 12))

        output_label = ttk.Label(frame, textvariable=self.output_var, wraplength=560, justify="left")
        output_label.grid(row=3, column=0, columnspan=3, sticky="w", pady=(0, 18))

        ttk.Button(frame, text="开始导出", command=self.export_pdf).grid(row=4, column=0, columnspan=3, sticky="ew")

        tips = (
            "说明：\n"
            "1. 输入单页：3\n"
            "2. 输入连续页：5-10\n"
            "3. 输入多个页面：1,3,5-10\n"
            "4. 导出的页面顺序会按输入顺序保留，重复页会自动去重"
        )
        ttk.Label(frame, text=tips, justify="left").grid(row=5, column=0, columnspan=3, sticky="w", pady=(18, 0))

    def choose_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="选择 PDF 文件",
            filetypes=[("PDF 文件", "*.pdf")],
        )
        if not file_path:
            return

        pdf_path = Path(file_path)
        self.file_path_var.set(str(pdf_path))

        try:
            with fitz.open(pdf_path) as document:
                page_count = document.page_count
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("打开失败", f"无法读取该 PDF 文件：\n{exc}")
            self.info_var.set("请选择一个可读取的 PDF 文件。")
            return

        self.info_var.set(f"当前文件：{pdf_path.name}，共 {page_count} 页。")

    def export_pdf(self) -> None:
        file_path = self.file_path_var.get().strip()
        page_selection = self.page_input_var.get().strip()

        if not file_path:
            messagebox.showwarning("缺少文件", "请先选择一个 PDF 文件。")
            return

        pdf_path = Path(file_path)
        if not pdf_path.exists():
            messagebox.showerror("文件不存在", "所选 PDF 文件不存在，请重新选择。")
            return

        try:
            with fitz.open(pdf_path) as document:
                page_count = document.page_count
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("读取失败", f"无法读取 PDF 文件：\n{exc}")
            return

        try:
            pages = parse_page_selection(page_selection, page_count)
        except ValueError as exc:
            messagebox.showerror("页码错误", str(exc))
            return

        page_label = build_page_label(page_selection)
        output_path = build_output_path(pdf_path, page_label)

        try:
            extract_pages(pdf_path, pages, output_path)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("导出失败", f"导出 PDF 时发生错误：\n{exc}")
            return

        self.output_var.set(f"导出完成：{output_path.name}")
        messagebox.showinfo("导出成功", f"新文件已生成：\n{output_path}")


def main() -> None:
    root = tk.Tk()
    try:
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")
    except tk.TclError:
        pass

    PdfCutApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
