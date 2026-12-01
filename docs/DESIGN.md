# FlashPic · MaxxSpace 设计与实现说明

> 面向使用者与下载者的说明见根目录 [`README.md`](../README.md)，本文记录内部设计、构建参数与接口细节。

基于 Python + CustomTkinter 的桌面图片上传工具，支持 **bm.md** 与 **freeimage.host**。应用提供上传中心、历史记录、图片详情和偏好设置，支持拖拽/粘贴上传、系统托盘与全局快捷键。

## 功能特性

- **双图床切换**：默认上传服务可在偏好设置中修改
- **多种上传方式**：文件多选、拖拽、`Ctrl + V` 粘贴图片或文件路径
- **批量上传**：后台线程逐张上传，实时显示进度并汇总失败原因
- **四种复制格式**：URL、Markdown、HTML、BBCode；Markdown 使用空 alt
- **历史记录**：本地保存最近 200 条，支持缩略图、搜索、服务筛选、表格/网格视图和批量删除
- **图片详情**：预览、元数据、复制链接、下载原图
- **关于窗口**：从偏好设置右上角菜单打开，展示版本、产品定位与支持节点
- **系统集成**：系统托盘、关闭到托盘、全局快捷键 `Ctrl + Shift + U`，Windows 命名互斥锁保证单实例并唤醒已有窗口
- **本地设置**：默认服务、复制格式、自动复制、粘贴上传、托盘和快捷键设置持久化

> 当前版本不提供远程销毁或过期倒计时；删除历史记录只会移除本地记录，不会删除图床上的图片。

## 环境要求

- Windows 10/11
- Python 3.10+

## 安装与运行

在项目根目录执行：

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python upload_gui.py
```

`upload_gui.py` 保留为统一入口，实际应用代码位于 `flashpic/` 包中。

## 开发测试

```bash
python -m pip install pytest
python -m pytest -q
```

测试覆盖历史记录兼容与持久化、多实例并发写入、单实例互斥锁、窗口拖动命中、主窗口非阻塞原生拖动与弹窗坐标偏移、设置校验、复制格式、上传响应解析、历史筛选、缩略图生成和主线程 UI 调度。

## 打包为 exe

安装 PyInstaller 与 UPX 后执行：

```bash
python -m pip install -r requirements.txt
python -m pip install pyinstaller
```

打包用的解释器必须装有上面这些依赖，exe 里打进去的就是它所用的库与 Tk/Tcl 运行时。

### 单文件版

```bash
pyinstaller --clean FlashPic.spec
```

产物为 `dist/FlashPic.exe`，约 14.5 MB。每次启动会解压到系统临时目录，正常退出后自动清理；`upload_history.json` 与 `settings.json` 保存在 exe 同级目录。

### Portable 目录版

```bash
python build_portable.py
```

产物为 `dist/FlashPic_v0.0.1-portable.zip`，约 14.1 MB。解压后运行 `FlashPic/FlashPic.exe`，依赖位于 `_internal`，启动时不产生 `_MEI` 临时解压目录。运行时与 portable 包名共用 `flashpic/__init__.py` 中的 `__version__`，界面显示为 `v0.0.1`。

## FlashPic.spec 说明

`FlashPic.spec` 锁定 PyInstaller 构建参数：

- `Analysis(['upload_gui.py'], ...)`：从入口脚本分析依赖，`optimize=1` 让字节码更小、导入更快
- `collect_all('customtkinter')` 与 `collect_all('tkinterdnd2')`：收集主题资源、Tk DnD 二进制文件和隐藏导入
- `keep_win64_tkdnd()`：tkdnd 附带 12 个平台的库（约 2.1 MB），只保留 win-x64
- `datas`：附带 `logo.png`、`flashpic.ico` 与实际注册的 4 个字体及其许可证
- `hiddenimports`：过滤掉 `tkinterdnd2.__pyinstaller`（否则会把整套 PyInstaller / setuptools 依赖图打进包里），并补充 Windows 托盘后端 `pystray._win32`
- `excludes`：requests 的 pyOpenSSL 回退分支在 `ssl.HAS_SNI` 恒为真的环境下是死代码，排除它可连带去掉 cryptography / cffi / setuptools / xml 等；同时排除用不到的 brotli、zstandard 解压、Pillow 的 AVIF、ICC 支持，以及 Pillow 可选但应用未使用的 NumPy 数组接口（避免打入约 27 MB 的 NumPy/OpenBLAS）
- `a.datas` 过滤：删除 Tcl 时区数据（仅 Tcl `clock` 命令读取，应用不使用）
- `PYZ(a.pure)`：把纯 Python 模块压缩成归档
- `FLASHPIC_BUILD_MODE=onedir`：`build_portable.py` 设置此环境变量，使同一个 spec 生成目录版
- `EXE(..., exclude_binaries=True)`：目录版只生成引导 exe
- `COLLECT(...)`：把依赖收集到 `dist/FlashPic/_internal`，运行时直接读取，无需临时解压
- `EXE(...)`：未设置目录模式时生成最终单文件程序
  - `name='FlashPic'`：输出文件名
  - `icon='flashpic/assets/flashpic.ico'`：应用图标，含 16/32/48/64/128/256 多尺寸
  - `console=False`：窗口模式，不显示黑色控制台
  - `runtime_tmpdir=None`：单文件运行时解压到系统临时目录，因此运行时数据使用 `sys.executable` 所在目录，而不是 `__file__` 临时目录
  - `upx=True`：使用 PATH 中的 UPX 压缩 DLL；未安装时 PyInstaller 会跳过压缩，产物约 16.5 MB，安装 UPX 后约 14.5 MB

之后可直接运行单文件版：

```bash
pyinstaller --clean FlashPic.spec
```

## 数据文件

| 文件 | 说明 |
|------|------|
| `upload_history.json` | 上传历史（时间、服务、文件名、大小、链接、base64 缩略图），首次上传时自动创建 |
| `settings.json` | 用户偏好设置，首次保存设置时创建 |
| `*.json.lock` | 多实例写入时使用的临时锁文件，可随程序退出后删除 |
| `dist/`、`build/` | PyInstaller 输出，可删除重建，已在 `.gitignore` 中忽略 |

历史文件兼容旧版本数据：缺少 `service` 时默认显示为 `bm.md`，缺少 `thumb` 时预览为空。

## 上传接口

### bm.md

```text
POST https://bm.md/api/upload/image
Content-Type: multipart/form-data

file = <图片二进制>
name = <文件名>

响应：{"url": "https://tmp.bm.md/file/..."}
```

### freeimage.host

```text
POST https://freeimage.host/api/1/upload
Content-Type: multipart/form-data

source = <图片二进制>
key    = <API Key>
action = upload
format = json

响应：取 image.url，回退 image.display_url
```

freeimage.host 的 API Key 优先从环境变量 `FREEIMAGE_API_KEY` 读取；未设置时使用内置的公开演示 Key。公开演示 Key 可能限流，建议自用部署时配置环境变量。

## 注意事项

- 上传链接为公开可访问链接，请避免上传私密图片
- 运行时数据保存在 exe 同级目录，请将 FlashPic 放在可写目录；安装到 `Program Files` 等受保护目录时无法保存设置和历史
- SVG 通常无法生成缩略图，但上传与复制不受影响
- 系统托盘和全局快捷键仅在 Windows 平台提供
- 源码与设计稿中的品牌名称为 FlashPic，公司名称为 MaxxSpace
