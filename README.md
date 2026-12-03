# repo_python
# Markdown 实时预览与美化导出工具

基于 Streamlit 的本地 Markdown 编辑、预览与导出工具。左侧编辑，右侧预览，支持四套主题、Pygments 代码高亮与一键复制、文档大纲跳转，以及导出 CSS 已内联的独立 HTML 文件。

## 项目目标

- 提供一个无需后端、无需数据库的本地 Markdown 写作与预览环境；
- 把 Markdown 源文渲染为排版完整、可直接分发的 HTML；
- 用同一套渲染引擎支撑屏幕预览与文件导出，尽量做到所见即所得；
- 保持实现轻量：只依赖 3 个 Python 库，不引入前端框架、CDN 或构建工具。

## 主要功能

| 功能 | 说明 |
| --- | --- |
| 双栏编辑与预览 | 左侧 st.text_area，右侧 st.components.v1.html iframe；提交后立即渲染 |
| 四套主题 | light（GitHub 风格）、dark（VS Code Dark+）、sepia（羊皮纸）、high-contrast（纯黑白） |
| 代码高亮 | Pygments + fenced_code，按主题定制 token 配色 |
| 代码复制 | 每个代码块右上角「复制」按钮，Clipboard API + execCommand 回退，无第三方前端库 |
| 文档大纲 | toc 扩展生成 h1–h3 大纲，侧边栏点击后滚动预览 iframe 到对应标题 |
| HTML 导出 | 下载的 HTML 已内联 CSS 与复制脚本，可离线打开 |
| 示例加载 | 「📄 加载 test.md 示例」直接读取原始 Markdown，避免复制时丢失标记 |
| 其他 | 表格横向滚动、图片自适应、外链新标签页打开 |

## 项目结构

```text
markdown-preview/
├── app.py              # Streamlit 界面与交互
├── md_engine.py        # Markdown -> HTML 渲染引擎、四套 CSS 与 Pygments 样式
├── test.md             # 演示 / 验收用 Markdown 样例
├── requirements.txt    # Python 依赖
└── README.md
```

## 运行环境

- Python 3.10 及以上（开发验证环境：Python 3.14.7）；
- 依赖版本（已验证）：
  - streamlit 1.67.0
  - Markdown 3.11.4
  - Pygments 2.21.0
- 操作系统：Windows 10/11 已验证；macOS / Linux 使用相同命令即可；
- 浏览器：Chrome / Edge / Firefox / Safari 的较新版本；
- 运行时不需要联网（点击文中的外部链接除外）；
- Streamlit 默认地址：http://localhost:8501 。

## 安装依赖

建议使用虚拟环境。Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

如果 PowerShell 禁止激活脚本，也可以不激活，直接使用虚拟环境里的 Python：

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

## 使用方法

1. 启动：

   ```bash
   streamlit run app.py
   ```

2. 首次打开会自动带一段示例文字；也可以点击左侧「📄 加载 test.md 示例」载入演示文档。
3. 编辑后按 Ctrl+Enter（macOS 为 Cmd+Enter），或点击输入框外让其失焦，右侧立即刷新。
4. 顶部「🎨 主题」切换 light / dark / sepia / high-contrast。
5. 代码块右上角点击「复制」，把当前代码复制到剪贴板。
6. 侧边栏「📑 文档大纲」点击任意标题，右侧预览滚动到对应位置。
7. 点击底部「📥 导出为 HTML 文件」，得到 markdown_preview.html；该文件已内联 CSS 和复制脚本，双击即可离线查看。

> 说明：st.text_area 只在提交（失焦 / Ctrl+Enter）时把文本交给 Python，不会在每次按键时刷新预览。

## 依赖说明

`requirements.txt` 内容：

```text
streamlit==1.67.0
Markdown==3.11.4
Pygments==2.21.0
```

| 库 | 版本 | 用途 |
| --- | --- | --- |
| Streamlit | 1.67.0 | 页面布局、输入框、主题下拉框、下载按钮、iframe 预览 |
| Markdown | 3.11.4 | 解析 Markdown，启用 fenced_code、tables、codehilite、toc 扩展 |
| Pygments | 2.21.0 | 代码词法分析与高亮；md_engine.py 中定义了四套 Style 子类，并将生成的 token CSS 内联进 HTML |

除此之外只使用 Python 标准库（pathlib、functools）。代码复制和侧边栏大纲跳转是生成 HTML / Streamlit 组件中的少量内联 JavaScript，不需要安装 Node.js，也没有前端构建步骤。

> 如果指定版本在目标环境中不可用，可放宽为 streamlit>=1.40,<2、Markdown>=3.5,<4、Pygments>=2.17,<3；本项目使用的 API 在这些范围内可用，但未逐一回归所有版本。

## 测试方式

### 1. 语法检查

```bash
python -m py_compile app.py md_engine.py
```

无输出、退出码为 0 即通过。

### 2. 手工验收清单

启动 `streamlit run app.py` 后，按以下步骤检查：

| # | 操作 | 预期结果 |
| --- | --- | --- |
| 1 | 点击「📄 加载 test.md 示例」 | 输入框出现 test.md 原文，右侧出现一级到三级标题 |
| 2 | 观察 test.md 预览 | 有序 / 无序列表、引用、粗体、斜体、Python 代码块、3×3 表格均正常 |
| 3 | 切换四个主题 | 背景、文字、代码块、表格边框与表头颜色随之改变；代码 token 颜色不同 |
| 4 | 点击代码块右上角「复制」 | 按钮短暂变为「已复制」，粘贴可得到完整代码 |
| 5 | 点击侧边栏大纲中的标题 | 右侧预览滚动到对应标题（如果浏览器阻止 iframe 脚本，见“已知限制”） |
| 6 | 点击「📥 导出为 HTML 文件」 | 下载 markdown_preview.html；双击离线打开，样式和复制按钮仍可用 |
| 7 | 点击正文外链 | 在新标签页打开目标网站（不在预览 iframe 内跳转） |

### 3. 开发阶段自动化验证

开发过程中使用 Streamlit、 AppTest 对以下路径做过回归：加载 test.md、生成 TOC、切换四个主题、导出按钮存在性；并用临时脚本核对四套主题的 HTML、Pygments 样式、TOC 中 href 与标题 id 的一致性。这些临时脚本未包含在提交文件中，可按上面的手工清单复验。

## 已知限制

- `st.text_area` 采用提交式更新，不支持逐字符实时预览；这是 Streamlit 原生控件的行为。
- Streamlit 1.67 对 `st.components.v1.html` 仍会打印弃用提示；未来可迁移到 `st.iframe`。
- 侧边栏大纲跳转依赖同源 iframe 中的一小段 JS；若浏览器策略禁止访问 iframe 内容，大纲仍会显示，但点击可能不会滚动。
- 代码复制依赖浏览器剪贴板权限；`navigator.clipboard` 不可用时会回退到 `document.execCommand('copy')`。
- 大纲只收集 h1–h3；导出的独立 HTML 不包含侧边栏，但标题已带 `id`，便于后续扩展。
- 外链统一在新标签页打开（HTML 中使用了 `<base target="_blank">`）。

## 版本

- v1.0，2026-12
