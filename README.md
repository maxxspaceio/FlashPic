<div align="center">

<img src="flashpic/assets/logo.png" alt="FlashPic" width="84" />

# FlashPic

**免登录的桌面图床上传工具** —— 拖拽、粘贴、批量上传，直链自动进剪贴板

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/平台-Windows%2010%2F11-0078D4?logo=windows&logoColor=white)
![UI](https://img.shields.io/badge/UI-CustomTkinter-006F5D)
![Build](https://img.shields.io/badge/打包-PyInstaller%20单文件%2F目录版-59657E)

上传到 [bm.md](https://bm.md) 或 [freeimage.host](https://freeimage.host)，无需账号，装好即用。

</div>

---

## 界面预览

![FlashPic 界面预览](docs/preview.png)

## 它能做什么

- **三种上传方式**：文件多选、拖拽进窗口、`Ctrl + V` 粘贴剪贴板图片
- **双图床**：bm.md（国内直连，支持 GIF 与多图并发）与 freeimage.host（海外 CDN），默认节点可随时切换
- **批量上传**：后台线程逐张上传，实时进度，失败原因汇总，不卡界面
- **四种复制格式**：直链 URL / Markdown / HTML / BBCode，上传成功后自动按所选格式写回剪贴板
- **本地历史**：保留最近 200 条，缩略图、搜索、按节点筛选、表格与网格两种视图、勾选批量删除
- **图片详情**：在线预览、分辨率与体积、复制链接、下载原图
- **关于窗口**：从偏好设置右上角菜单查看版本、产品说明与支持节点
- **系统集成**：系统托盘、关窗进托盘、全局快捷键 `Ctrl + Shift + U` 随时呼出
- **始终单实例**：重复双击会唤醒已有窗口，不会启动多个应用进程
- **两种绿色版**：单文件 exe 约 14.5 MB；portable 目录版压缩包约 14.1 MB，启动无需临时解压

## 快速开始

### 直接运行

用源码打包（见下方[打包为 exe](#打包为-exe)）：

- 单文件版：运行 `dist/FlashPic.exe`。
- Portable 目录版：解压 `dist/FlashPic_v0.0.1-portable.zip`，运行 `FlashPic/FlashPic.exe`。请保留同目录下的 `_internal` 文件夹，不要只复制 exe。

两种版本都需放在**可写目录**，以便保存设置和历史。

### 从源码运行

克隆仓库后（尚未推送到 GitHub 时，用本地目录代替这一步），在 Python 3.10+ 环境中：

```bash
git clone <仓库地址>
cd image-upload

python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python upload_gui.py
```

## 使用

| 操作 | 方式 |
|------|------|
| 上传剪贴板截图 | 窗口聚焦时按 `Ctrl + V` |
| 呼出 / 隐藏主窗口 | 全局 `Ctrl + Shift + U`（任意界面） |
| 打开文件选择框 | 托盘菜单「选择图片上传」或工作台的「选择图片并上传」 |
| 复制单张直链 | 历史列表双击该行，或详情页「复制直链」 |
| 批量导出 Markdown | 勾选多行后点「批量复制 Markdown」 |
| 下载原图 | 详情页「下载原图」 |

支持格式：`png` `jpg` `jpeg` `gif` `webp` `bmp` `svg` `ico`。界面按单文件 20 MB 提示，实际上限以图床为准。

## 设置

偏好设置窗口里的选项持久化在 `settings.json`，字段如下：

| 键 | 默认值 | 说明 |
|----|--------|------|
| `provider` | `bm.md` | 默认上传节点，可选 `freeimage.host` |
| `copy_format` | `markdown` | 自动复制格式：`url` / `markdown` / `html` / `bbcode` |
| `auto_copy` | `true` | 上传成功后自动复制 |
| `paste_upload` | `true` | 允许 `Ctrl + V` 粘贴上传 |
| `global_hotkey` | `true` | 注册全局 `Ctrl + Shift + U` |
| `close_to_tray` | `true` | 关窗最小化到托盘而不退出 |

freeimage.host 的 API Key 优先读环境变量 `FREEIMAGE_API_KEY`；未设置时使用内置的公开演示 Key，可能被限流，自用建议配置自己的 Key：

```powershell
setx FREEIMAGE_API_KEY "你的key"
```

## 数据文件

运行时数据与程序放在同一目录，全部为明文，可直接备份或迁移。

| 文件 | 说明 |
|------|------|
| `upload_history.json` | 上传历史（时间、节点、文件名、大小、链接、base64 缩略图），首次上传时创建 |
| `settings.json` | 偏好设置，首次保存设置时创建 |
| `*.json.lock` | 多实例并发写入的临时锁文件，程序退出后可删除 |

历史文件兼容旧版本数据：缺少 `service` 时按 `bm.md` 显示，缺少 `thumb` 时预览为空。

## 打包为 exe

```bash
python -m pip install -r requirements.txt
python -m pip install pyinstaller
# 安装 UPX 并确保 upx.exe 在 PATH 中，否则产物会更大
```

### 单文件版

```bash
pyinstaller --clean FlashPic.spec
```

产物为 `dist/FlashPic.exe`，每次启动会解压到系统临时目录，正常退出后自动清理。

### Portable 目录版（推荐）

```bash
python build_portable.py
```

产物为 `dist/FlashPic_v0.0.1-portable.zip`。解压后运行 `FlashPic/FlashPic.exe`，依赖位于同目录的 `_internal` 文件夹，启动时不会解压到系统临时目录。

构建解释器必须装有上述依赖，exe 里打进去的就是它所用的库与 Tk/Tcl 运行时。`FlashPic.spec` 里的体积裁剪（tkdnd 只留 win-x64、剔除 pyOpenSSL 死代码链、排除未使用的 NumPy、去掉 Tcl 时区数据等）逐条记录在 [docs/DESIGN.md](docs/DESIGN.md)。

## 项目结构

```
image-upload/
├── upload_gui.py          # 统一入口
├── FlashPic.spec          # PyInstaller 构建参数（单文件 / 目录版）
├── build_portable.py      # 生成 portable 目录版 zip
├── requirements.txt
├── flashpic/
│   ├── app.py             # 主窗口、页面路由、上传流程
│   ├── components.py      # 按钮/卡片/图标等基础控件
│   ├── theme.py           # 配色、字体与图标注册
│   ├── storage.py         # 历史与设置的持久化（带文件锁）
│   ├── services.py        # bm.md / freeimage.host 上传与响应解析
│   ├── imaging.py         # 缩略图生成与解码
│   ├── formatting.py      # 四种链接格式
│   ├── dispatch.py        # 工作线程回主线程的调度
│   ├── system.py          # 系统托盘与全局快捷键
│   └── pages/             # 工作台 / 本地记录 / 详情 / 偏好设置 / 关于
├── docs/                  # 设计说明、接口细节与截图
└── tests/                 # 44 个单元测试
```

## 测试

```bash
python -m pip install pytest
python -m pytest -q
```

覆盖历史记录兼容与持久化、多实例并发写入、单实例启动、窗口拖动命中测试、设置校验、版本号一致性、复制格式、上传响应解析、历史筛选、缩略图生成和主线程 UI 调度。

## 技术栈

Python · CustomTkinter · tkinterdnd2（拖拽）· pystray（托盘）· Pillow（缩略图）· requests（上传）· PyInstaller（单文件打包）

## 已知限制

- 上传得到的是**公开可访问**的链接，请勿上传私密内容
- 删除历史记录只清理本地，不会删除图床上的图片；当前版本不提供远程销毁或过期倒计时
- 仅 Windows 提供系统托盘与全局快捷键
- SVG 一般无法生成缩略图，但上传与复制不受影响
- 请放在可写目录运行；装进 `Program Files` 等受保护目录时无法保存设置和历史

## 许可

本仓库当前未附带开源许可证文件，版权归 MaxxSpace 所有。品牌名为 FlashPic，公司名为 MaxxSpace。
