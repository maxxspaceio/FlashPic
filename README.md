# 图片上传工具

基于 Python Tkinter 的桌面图片上传（图床）小工具，支持 **bm.md** 与 **freeimage.host** 两个上传服务，可多选批量上传、一键复制链接或 Markdown 引用，并带缩略图的历史记录。

## 功能特性

- **双图床切换**：界面上拉框选择 `bm.md` 或 `freeimage.host`
- **多图批量上传**：文件选择窗口支持多选，逐张上传并显示进度（`正在上传 2/5：xxx.png`），完成后汇总成功数
- **两种复制格式**：
  - 复制链接：每行一个 URL
  - 复制 Markdown：`![](url)` 形式（alt 为空），同样每行一条
- **缩略图历史**：上传成功后本地生成 44px 缩略图并以 base64 存入历史文件，原图删除后仍可查看；历史记录保留最近 200 条
- **历史操作**：双击行复制链接，右键菜单（复制链接 / 复制 Markdown / 删除），支持多选批量删除与清空
- **后台线程上传**：上传过程不阻塞界面，失败逐个汇总提示，不影响成功项

## 环境要求

- Python 3.8+（自带 tkinter）
- 依赖库：

```bash
pip install requests pillow
```

`pillow` 仅用于生成缩略图，缺失时程序仍可上传，只是历史列表没有预览图。

## 运行

```bash
python upload_gui.py
```

## 打包为 exe

```bash
pyinstaller --noconfirm --clean --onefile --windowed --name bm-md-uploader upload_gui.py
```

产物为 `dist/bm-md-uploader.exe`，单文件绿色版，双击即用。历史记录自动写在 **exe 同级目录**，因此可以把 exe 拷贝到任意文件夹独立使用。

## 打包配置文件 bm-md-uploader.spec

首次执行 `pyinstaller` 命令时，PyInstaller 会把命令行参数翻译成同名的 `.spec` 配置文件。之后可直接用它打包，无需重复敲参数：

```bash
pyinstaller bm-md-uploader.spec
```

> 注意：改用 spec 方式构建后，命令行参数不再生效；而再次用带参数的 `pyinstaller` 命令构建则会覆盖重写该 spec 文件。

文件由三段构成：

- **`Analysis(['upload_gui.py'], ...)`**：依赖分析。从入口脚本扫描所有 `import`，收集 tkinter、requests、PIL 等模块及其子模块。
  - `pathex`：额外的模块搜索路径
  - `binaries` / `datas`：需附带的外部 DLL 与数据文件（本项目自动识别，故为空）
  - `hiddenimports`：静态扫描发现不了、需手工补的模块（若动态导入导致 exe 报 `ModuleNotFoundError`，在此补充）
  - `excludes`：主动排除的模块，可用于瘦身
- **`PYZ(a.pure)`**：把纯 Python 模块压缩成一个归档。
- **`EXE(...)`**：最终产物定义。
  - `name`：输出 exe 文件名
  - 将 `binaries`、`datas`、`PYZ` 打进同一文件 → 单文件模式
  - `console=False`：窗口模式，运行时不弹黑色控制台
  - `runtime_tmpdir=None`：运行时解压到系统临时目录。这也是源码中历史记录路径需用 `sys.executable`（exe 所在目录）而非 `__file__`（临时解压目录）的原因
  - `upx=True`：装有 UPX 时做体积压缩，未安装则该项无效果
  - `codesign_identity` 等为 macOS 签名相关项，Windows 下为 `None`

该文件体积小、可锁定打包参数，建议纳入版本控制，便于换机或后续调整图标、排除模块时复用。

## 数据文件

| 文件 | 说明 |
|------|------|
| `upload_history.json` | 与程序同目录的历史记录（时间、服务、文件名、大小、链接、base64 缩略图），首次上传时自动创建 |
| `dist/`、`build/` | PyInstaller 输出，可随时删除重建，已在 `.gitignore` 中忽略 |

## 上传接口说明

两个服务的接口细节（逆向自 bm.md 前端源码并实测验证）：

### bm.md

```
POST https://bm.md/api/upload/image
Content-Type: multipart/form-data

file  = <图片二进制>
name  = <文件名>

响应：{"url": "https://tmp.bm.md/file/1557931787756249151"}
```

### freeimage.host

```
POST https://freeimage.host/api/1/upload
Content-Type: multipart/form-data

source = <图片二进制>
key    = <API Key>
action = upload
format = json

响应：取 image.url，回退 image.display_url
```

## 注意事项

- 源码中内嵌了 freeimage.host 的公开演示 API Key，若仓库转为公开，建议改为从环境变量读取
- SVG 图片通常无法生成缩略图（Pillow 不做矢量渲染），此类记录预览为空，但上传与链接不受影响
- 旧版本产生的历史记录没有 `service` / `thumb` 字段，加载时服务默认显示为 `bm.md`，预览为空
- 上传接口无需登录鉴权，请避免上传私密图片；托管链接为公开可访问

## 致谢

- [bm.md](https://bm.md/) —— Markdown 排版助手，其图床接口由本项目前端源码逆向得到
- [freeimage.host](https://freeimage.host/) —— 免费图片托管服务
