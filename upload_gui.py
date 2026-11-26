"""图片上传 GUI 工具 - bm.md / freeimage.host 图床"""

import base64
import datetime
import io
import json
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    import requests
except ImportError:
    requests = None

try:
    from PIL import Image
except ImportError:
    Image = None

BM_MD_API_URL = "https://bm.md/api/upload/image"
FREEIMAGE_API_URL = "https://freeimage.host/api/1/upload"
FREEIMAGE_API_KEY = "6d207e02198a847aa98d0a2a901485a5"

if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(APP_DIR, "upload_history.json")
MAX_HISTORY = 200
THUMB_SIZE = 44

FILE_TYPES = [
    ("图片文件", "*.png *.jpg *.jpeg *.gif *.webp *.bmp *.svg *.ico"),
    ("所有文件", "*.*"),
]


def human_size(num):
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024 or unit == "GB":
            return f"{num} B" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024


def make_thumbnail_b64(path):
    if Image is None:
        return None
    # 缩略图失败不应阻断上传流程
    try:
        with Image.open(path) as im:
            im.thumbnail((THUMB_SIZE, THUMB_SIZE))
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA")
            buf = io.BytesIO()
            im.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return None


def upload_bm_md(path):
    name = os.path.basename(path)
    with open(path, "rb") as f:
        resp = requests.post(
            BM_MD_API_URL,
            files={"file": (name, f)},
            data={"name": name},
            timeout=60,
        )
    payload = resp.json()
    url = payload.get("url") if isinstance(payload, dict) else None
    if not url:
        err = payload.get("error") if isinstance(payload, dict) else None
        raise RuntimeError(err or f"服务器返回异常（HTTP {resp.status_code}）")
    return url


def upload_freeimage(path):
    with open(path, "rb") as f:
        resp = requests.post(
            FREEIMAGE_API_URL,
            data={"key": FREEIMAGE_API_KEY, "action": "upload", "format": "json"},
            files={"source": f},
            timeout=120,
        )
    payload = resp.json()
    if resp.status_code != 200 or payload.get("status_code") != 200:
        error = payload.get("error") or {}
        raise RuntimeError(
            error.get("message") or f"服务器返回异常（HTTP {resp.status_code}）"
        )
    image = payload.get("image") or {}
    url = image.get("url") or image.get("display_url") or payload.get("url")
    if not url:
        raise RuntimeError("上传响应缺少图片链接")
    return url


UPLOADERS = {
    "bm.md": upload_bm_md,
    "freeimage.host": upload_freeimage,
}


class UploadApp:
    def __init__(self, root):
        self.root = root
        self.root.title("图片上传工具 · bm.md / freeimage.host")
        self.root.geometry("880x640")
        self.root.minsize(720, 480)

        self.service_var = tk.StringVar(value="bm.md")
        self.last_urls = []
        self._thumb_cache = {}
        self.history = self.load_history()
        self._build_ui()
        self.refresh_history()

    def _build_ui(self):
        pad = {"padx": 8, "pady": 6}

        style = ttk.Style(self.root)
        style.configure("Treeview", rowheight=52)

        top = ttk.Frame(self.root)
        top.pack(fill="x", **pad)

        ttk.Label(top, text="上传服务：").pack(side="left")
        self.service_combo = ttk.Combobox(
            top,
            textvariable=self.service_var,
            values=list(UPLOADERS),
            state="readonly",
            width=16,
        )
        self.service_combo.pack(side="left", padx=(0, 12))

        self.upload_btn = ttk.Button(
            top, text="选择图片并上传（可多选）", command=self.choose_and_upload
        )
        self.upload_btn.pack(side="left")

        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(top, textvariable=self.status_var, foreground="#666").pack(
            side="left", padx=12
        )

        result = ttk.LabelFrame(self.root, text="本次上传链接")
        result.pack(fill="x", **pad)

        self.result_text = tk.Text(
            result, height=4, wrap="none", state="disabled", font=("Consolas", 9)
        )
        self.result_text.pack(side="left", fill="both", expand=True, padx=8, pady=8)

        result_btns = ttk.Frame(result)
        result_btns.pack(side="left", padx=(0, 8), pady=8)
        self.copy_url_btn = ttk.Button(
            result_btns, text="复制链接", command=self.copy_result_plain, state="disabled"
        )
        self.copy_url_btn.pack(fill="x")
        self.copy_md_btn = ttk.Button(
            result_btns,
            text="复制 Markdown",
            command=self.copy_result_markdown,
            state="disabled",
        )
        self.copy_md_btn.pack(fill="x", pady=(6, 0))

        hist = ttk.LabelFrame(self.root, text="历史记录（双击复制链接，右键更多操作）")
        hist.pack(fill="both", expand=True, **pad)

        columns = ("time", "service", "name", "size", "url")
        self.tree = ttk.Treeview(
            hist, columns=columns, show="tree headings", selectmode="extended"
        )
        self.tree.heading("#0", text="预览")
        self.tree.heading("time", text="上传时间")
        self.tree.heading("service", text="服务")
        self.tree.heading("name", text="文件名")
        self.tree.heading("size", text="大小")
        self.tree.heading("url", text="链接")
        self.tree.column("#0", width=64, stretch=False)
        self.tree.column("time", width=140, stretch=False)
        self.tree.column("service", width=100, stretch=False)
        self.tree.column("name", width=160, stretch=False)
        self.tree.column("size", width=70, stretch=False)
        self.tree.column("url", width=280)

        vsb = ttk.Scrollbar(hist, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        vsb.pack(side="left", fill="y", padx=(0, 8), pady=8)
        self.tree.bind("<Double-1>", lambda _e: self.copy_selected())
        self.tree.bind("<Button-3>", self._show_menu)

        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="复制链接", command=self.copy_selected)
        self.menu.add_command(label="复制 Markdown", command=self.copy_selected_markdown)
        self.menu.add_separator()
        self.menu.add_command(label="删除选中", command=self.delete_selected)

        bottom = ttk.Frame(self.root)
        bottom.pack(fill="x", **pad)
        ttk.Button(bottom, text="复制选中链接", command=self.copy_selected).pack(side="left")
        ttk.Button(
            bottom, text="复制选中 Markdown", command=self.copy_selected_markdown
        ).pack(side="left", padx=8)
        ttk.Button(bottom, text="删除选中", command=self.delete_selected).pack(side="left")
        ttk.Button(bottom, text="清空历史", command=self.clear_history).pack(
            side="left", padx=8
        )

        self.count_var = tk.StringVar()
        ttk.Label(bottom, textvariable=self.count_var, foreground="#666").pack(side="right")

    # ---------- 历史记录 ----------

    def load_history(self):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def save_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history[:MAX_HISTORY], f, ensure_ascii=False, indent=2)
        except OSError as exc:
            messagebox.showerror("保存失败", f"无法写入历史记录文件：\n{exc}")

    def _photo_for(self, entry):
        key = entry.get("url", "")
        if key in self._thumb_cache:
            return self._thumb_cache[key]
        photo = ""
        b64 = entry.get("thumb")
        if b64:
            try:
                photo = tk.PhotoImage(data=b64)
            except tk.TclError:
                photo = ""
        self._thumb_cache[key] = photo
        return photo

    def refresh_history(self):
        self.tree.delete(*self.tree.get_children())
        for item in self.history:
            self.tree.insert(
                "",
                "end",
                image=self._photo_for(item),
                values=(
                    item.get("time", ""),
                    item.get("service", "bm.md"),
                    item.get("name", ""),
                    item.get("size", ""),
                    item.get("url", ""),
                ),
            )
        self.count_var.set(f"共 {len(self.history)} 条")

    # ---------- 上传 ----------

    def choose_and_upload(self):
        paths = filedialog.askopenfilenames(
            title="选择要上传的图片（可多选）", filetypes=FILE_TYPES
        )
        if paths:
            self.upload_files(list(paths))

    def upload_files(self, paths, service=None):
        if not paths:
            return
        service = service or self.service_var.get()
        self.last_urls = []
        self._render_results()
        self.copy_url_btn.configure(state="disabled")
        self.copy_md_btn.configure(state="disabled")
        self.upload_btn.configure(state="disabled")
        self.status_var.set(f"准备上传 {len(paths)} 张图片（{service}）…")
        threading.Thread(
            target=self._upload_worker, args=(paths, service), daemon=True
        ).start()

    def upload_file(self, path, service=None):
        self.upload_files([path], service)

    def _upload_worker(self, paths, service):
        total = len(paths)
        errors = []
        done = 0
        for idx, path in enumerate(paths, 1):
            name = os.path.basename(path)
            self.root.after(
                0, self.status_var.set, f"正在上传 {idx}/{total}：{name}（{service}）…"
            )
            try:
                url = UPLOADERS[service](path)
                entry = {
                    "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "service": service,
                    "name": name,
                    "size": human_size(os.path.getsize(path)),
                    "url": url,
                    "thumb": make_thumbnail_b64(path),
                }
            except requests.RequestException as exc:
                errors.append(f"{name}：网络请求失败（{exc}）")
                continue
            except RuntimeError as exc:
                errors.append(f"{name}：{exc}")
                continue
            except (OSError, ValueError) as exc:
                errors.append(f"{name}：处理失败（{exc}）")
                continue
            done += 1
            self.root.after(0, self._on_item_success, entry)
        self.root.after(0, self._on_batch_done, done, total, errors)

    def _on_item_success(self, entry):
        self.history.insert(0, entry)
        del self.history[MAX_HISTORY:]
        self.save_history()
        self.refresh_history()
        self.last_urls.append(entry["url"])
        self._render_results()
        self.copy_url_btn.configure(state="normal")
        self.copy_md_btn.configure(state="normal")

    def _on_batch_done(self, done, total, errors):
        self.upload_btn.configure(state="normal")
        if done:
            self.copy_to_clipboard("\n".join(self.last_urls))
            self.status_var.set(f"上传完成：成功 {done}/{total}，链接已复制")
        else:
            self.status_var.set(f"上传失败：成功 0/{total}")
        if errors:
            messagebox.showwarning(
                "部分上传失败" if done else "上传失败",
                "\n".join(errors[:10]) + ("\n…" if len(errors) > 10 else ""),
            )

    def _render_results(self):
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        if self.last_urls:
            self.result_text.insert("1.0", "\n".join(self.last_urls))
        self.result_text.configure(state="disabled")

    # ---------- 复制 / 删除 ----------

    def copy_to_clipboard(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def copy_result_plain(self):
        if self.last_urls:
            self.copy_to_clipboard("\n".join(self.last_urls))
            self.status_var.set(f"已复制 {len(self.last_urls)} 条链接")

    def copy_result_markdown(self):
        if self.last_urls:
            self.copy_to_clipboard("\n".join(f"![]({u})" for u in self.last_urls))
            self.status_var.set(f"已复制 {len(self.last_urls)} 条 Markdown")

    def _selected_urls(self):
        return [self.tree.item(iid, "values")[4] for iid in self.tree.selection()]

    def copy_selected(self):
        urls = self._selected_urls()
        if not urls:
            messagebox.showinfo("提示", "请先在历史记录中选择一条记录")
            return
        self.copy_to_clipboard("\n".join(urls))
        self.status_var.set(f"已复制 {len(urls)} 条链接")

    def copy_selected_markdown(self):
        urls = self._selected_urls()
        if not urls:
            messagebox.showinfo("提示", "请先在历史记录中选择一条记录")
            return
        self.copy_to_clipboard("\n".join(f"![]({u})" for u in urls))
        self.status_var.set(f"已复制 {len(urls)} 条 Markdown")

    def _show_menu(self, event):
        row = self.tree.identify_row(event.y)
        if not row:
            return
        if row not in self.tree.selection():
            self.tree.selection_set(row)
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("提示", "请先选择要删除的记录")
            return
        indexes = sorted((self.tree.index(iid) for iid in selected), reverse=True)
        for idx in indexes:
            del self.history[idx]
        self.save_history()
        self.refresh_history()
        self.status_var.set("已删除选中记录")

    def clear_history(self):
        if not self.history:
            return
        if not messagebox.askyesno("确认", f"确定清空全部 {len(self.history)} 条历史记录？"):
            return
        self.history.clear()
        self.save_history()
        self.refresh_history()
        self.status_var.set("历史记录已清空")


def main():
    root = tk.Tk()

    if requests is None:
        root.withdraw()
        messagebox.showerror("缺少依赖", "需要安装 requests 库：\n\npip install requests")
        return

    try:
        style = ttk.Style(root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except tk.TclError:
        pass

    UploadApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()