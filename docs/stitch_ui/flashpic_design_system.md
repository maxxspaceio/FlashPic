---
name: "FlashPic Design System"
description: "现代、简约、轻盈的免费暂存图片图床桌面端设计系统，以青碧色（#0E9F8A）为品牌核心，强调即传即用与清晰的时间感知。"
---

## Overview

FlashPic 是一款面向桌面端用户的免费暂存图片图床工具，主打「免登录、即传即用、阅后即逝」的极简体验。整体设计采用**现代极简主义（Modern Minimalism）**与**功能主义（Functional Clarity）**：大量留白让视觉焦点始终落在用户的图片与链接操作上，克制的青碧色系传递快速、可靠、轻量化的工具感，而源自品牌 Logo 的琥珀橙则专门用于表达「暂存倒计时」与「即将过期」的时间状态。

目标受众为开发者、设计师、内容创作者以及需要快速分享截图与临时图片链接的日常桌面端用户。界面应让人感到**轻快、直观、毫无负担**——打开即上传，上传即得链接，一切管理动作一目了然。

## Colors

以用户指定的品牌色 `#0E9F8A`（`brand-teal`）为色彩锚点，衍生出符合 WCAG AA 对比度标准的亮色与暗色语义色板。亮色模式采用带有极微弱薄荷冷调的纯净白（`#F5FBF7` 与 `#FFFFFF`）作为画布与卡片层级，使彩色图片缩略图在中性背景上保持真实色彩而不偏色。

- **Brand Teal (`#0E9F8A`)**：品牌识别主色，用于 Logo 装饰、拖拽上传区激活态边框、进度条与品牌高亮。
- **Brand Amber (`#F59E0B`)**：源自 Logo 中时钟太阳的辅助强调色，仅用于表达「即将过期（如剩余不足 1 小时）」等时间紧迫状态。
- **Light Primary (`#00685A`)**：亮色模式下的高对比度交互主色，确保白色文字（`#FFFFFF`）在其上达到 4.5:1 以上的可读性。
- **Surface Hierarchy**：通过 `surface`（`#F5FBF7`）→ `surface-container-lowest`（`#FFFFFF`）→ `surface-container-low`（`#EFF5F2`）→ `surface-container`（`#E9EFEC`）构建柔和的层级区分，减少生硬边框。

```yaml
colors:
  brand-teal: "#0E9F8A"
  brand-amber: "#F59E0B"
  light:
    primary: "#00685A"
    on-primary: "#FFFFFF"
    primary-container: "#008472"
    on-primary-container: "#F4FFFA"
    secondary: "#3D665D"
    on-secondary: "#FFFFFF"
    secondary-container: "#BDE9DD"
    on-secondary-container: "#416A61"
    tertiary: "#96432C"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#B55B41"
    on-tertiary-container: "#FFFBFF"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#F5FBF7"
    on-background: "#171D1B"
    surface: "#F5FBF7"
    surface-dim: "#D6DBD8"
    surface-bright: "#F5FBF7"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#EFF5F2"
    surface-container: "#E9EFEC"
    surface-container-high: "#E4E9E6"
    surface-container-highest: "#DEE4E1"
    on-surface: "#171D1B"
    surface-variant: "#D8E6E0"
    on-surface-variant: "#3D4946"
    outline: "#6D7A76"
    outline-variant: "#BCC9C5"
    inverse-surface: "#2C3230"
    inverse-on-surface: "#ECF2EF"
    inverse-primary: "#63DAC3"
  dark:
    primary: "#63DAC3"
    on-primary: "#00382F"
    primary-container: "#18A28D"
    on-primary-container: "#002C25"
    secondary: "#A4CFC4"
    on-secondary: "#0A372F"
    secondary-container: "#254E45"
    on-secondary-container: "#93BEB3"
    tertiary: "#FFB5A0"
    on-tertiary: "#5C1905"
    tertiary-container: "#D8765A"
    on-tertiary-container: "#4E0F00"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#0F1513"
    on-background: "#DEE4E1"
    surface: "#0F1513"
    surface-dim: "#0F1513"
    surface-bright: "#343A38"
    surface-container-lowest: "#0A0F0E"
    surface-container-low: "#171D1B"
    surface-container: "#1B211F"
    surface-container-high: "#252B29"
    surface-container-highest: "#303634"
    on-surface: "#DEE4E1"
    surface-variant: "#3D4946"
    on-surface-variant: "#BCC9C5"
    outline: "#86948F"
    outline-variant: "#3D4946"
    inverse-surface: "#DEE4E1"
    inverse-on-surface: "#2C3230"
    inverse-primary: "#006B5C"
```

## Typography

采用三字体协同策略，兼顾现代几何感、界面可读性与图床工具特有的链接/代码展示需求：
- **Headline (`Wix Madefor Display`)**：几何感现代无衬线字体，用于品牌标题、页面主标题与关键引导文案。
- **Body (`Instrument Sans`)**：清晰利落的新格罗特斯克字体，用于正文、按钮标签、表格与表单控件，小字号下依然保持高辨识度。
- **Mono (`Source Code Pro`)**：等宽字体，专门用于图片直链（Direct URL）、Markdown / HTML / BBCode 代码片段、文件尺寸与过期倒计时数字（配合 `tabular-nums` 防止数字跳动）。

```yaml
typography:
  display-lg:
    fontFamily: "Wix Madefor Display"
    fontSize: 40px
    fontWeight: 700
    lineHeight: 48px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Wix Madefor Display"
    fontSize: 30px
    fontWeight: 700
    lineHeight: 38px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Wix Madefor Display"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 40px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Wix Madefor Display"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.15px
  headline-sm:
    fontFamily: "Wix Madefor Display"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: 0px
  title-lg:
    fontFamily: "Instrument Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: 0px
  title-md:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-sm:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Instrument Sans"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.2px
  mono-md:
    fontFamily: "Source Code Pro"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "Source Code Pro"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

针对桌面端 PC Web / 客户端应用，采用 **定宽居中容器（Max-width 1160px）** 与 **12 栏弹性网格**，确保在 1280px 及以上桌面屏幕上拥有充裕的左右呼吸感。严格遵循 `4px` 基础步进与 `8px` 主节奏。

- **顶部导航栏**：固定高度 `64px`，包含 FlashPic 品牌 Logo、核心视图切换（上传中心 / 本地记录）以及当前本地存储状态提示。
- **核心上传工作台**：单屏聚焦布局，上方为宽敞的拖拽/粘贴上传区域，下方紧跟格式与过期时间预设条，上传后平滑过渡出结果卡片。
- **管理看板与分享页**：采用留白优先的卡片网格与双栏详情布局（左侧大尺寸图片预览，右侧链接与生命周期控制面板）。

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 32px
```

## Elevation & Depth

采用 **浅色调层级（Tonal Layering）+ 极轻描边（Low-contrast Outlines）** 的现代扁平深浅策略，避免厚重阴影带来的视觉压迫感：
- 页面底色为 `light-surface`（`#F5FBF7`），核心交互卡片（上传区、图片管理卡片、链接面板）使用纯白 `light-surface-container-lowest`（`#FFFFFF`）并搭配 `1px` 的 `light-outline-variant`（`#BCC9C5`）低对比度描边。
- 仅在悬浮菜单、弹窗或拖拽悬停态使用极柔和的环境微阴影（如 `0 8px 24px -4px rgba(0, 104, 90, 0.08)`），赋予交互轻盈的浮动感。

## Shapes

整体圆角语言呼应 FlashPic Logo 温和饱满的圆角矩形特征，传递友好、现代、无锐角攻击性的工具气质。大容器使用较大圆角（`16px`–`24px`），内部嵌套元素按外框减去内边距逐级缩小圆角（如卡片 `16px` 内嵌缩略图使用 `12px`，按钮与标签使用 `8px` 或全圆角 `9999px`）。

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

动效遵循「轻快、即刻响应、克制」的原则：
- 按钮悬停、标签切换、链接复制成功反馈在 `120ms` 内完成，让复制动作显得干脆利落。
- 上传卡片展开、模态框进入采用 `220ms` 减速曲线，模拟图片轻盈落入画布的物理质感。
- 仅动画化 `transform`、`opacity` 和颜色属性，绝不触发布局重排，并尊重 `prefers-reduced-motion`。

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **语调风格**：简洁、直接、友好且值得信赖。用词精准无废话，避免营销腔调（不用“颠覆”“赋能”“极致”等词汇）。
- **动词优先**：所有操作按钮使用明确的结果导向动词，例如「上传图片」「复制 Markdown」「立即销毁」「下载原图」，不使用「提交」「确定」。
- **时间与容量格式**：
  - 剩余时间清晰直观，如「23 小时 45 分后过期」「14 分钟后销毁」。
  - 文件大小统一保留一位小数或整数单位，如 `1.4 MB`、`340 KB`。
- **空状态与提示**：当本地历史为空时，简明提示「暂无本地暂存记录，上传后的图片链接会自动保存在此浏览器中」。

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
