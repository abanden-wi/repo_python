"""Streamlit 界面：四主题预览、代码复制、侧边栏大纲与 HTML 导出。

输入语义：st.text_area 只在失焦或 Ctrl+Enter / Cmd+Enter 时把文本交给 Python，
所以这里不做无效的“假防抖”，提交后立即渲染。
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from md_engine import THEMES, MarkdownEngine

st.set_page_config(
    page_title="Markdown 实时预览",
    page_icon="📝",
    layout="wide",
)

st.title("📝 Markdown 实时预览与美化导出")
st.caption(
    "四个主题、代码块一键复制、侧边栏大纲；按 Ctrl+Enter（Mac 为 Cmd+Enter）"
    "或点击输入框外刷新预览，底部可导出独立 HTML。"
)

SAMPLE_MARKDOWN = """# 欢迎使用 Markdown 实时预览

在左侧编辑内容，按 Ctrl+Enter（或点击输入框外）即可刷新右侧预览。

## 代码高亮

```python
from dataclasses import dataclass


@dataclass
class Article:
    title: str
    tags: list[str]

    def summary(self) -> str:
        return f"{self.title}（{len(self.tags)} 个标签）"
```

## 表格

| 功能 | 状态 | 说明 |
| :--- | :---: | :--- |
| 即时预览 | ✅ | 提交输入后立刻渲染 |
| 代码高亮 | ✅ | Pygments + fenced_code |
| 代码复制 | ✅ | 代码块右上角按钮 |
| 文档大纲 | ✅ | 侧边栏点击跳转 |
| 文件导出 | ✅ | 底部按钮下载独立 HTML |

## 引用与列表

> 好的工具，应该让写作本身变得轻盈。

1. 支持 **fenced_code** 扩展
2. 支持 **tables** 扩展
3. 支持一键导出 HTML

更多语法参考 [Markdown 指南](https://www.markdownguide.org/)。
"""

TEST_FILE = Path(__file__).with_name("test.md")

_THEME_LABELS = {
    "light": "☀️ 亮色 (light)",
    "dark": "🌙 暗色 (dark)",
    "sepia": "📜 羊皮纸 (sepia)",
    "high-contrast": "◼️ 高对比 (high-contrast)",
}

#: 侧边栏大纲的点击桥接：TOC 在父页面，预览在 iframe 里，
#: 因此用一小段同源 JS 把点击转成 iframe 内部的 scrollIntoView。
_TOC_BRIDGE = """
<script>
(function () {
    var doc = window.parent.document;

    if (doc.__mdTocClick) {
        doc.removeEventListener('click', doc.__mdTocClick, true);
    }

    doc.__mdTocClick = function (event) {
        var node = event.target;
        if (!node || !node.closest) return;

        var link = node.closest('a[href^="#"]');
        if (!link) return;

        var id = decodeURIComponent(link.getAttribute('href').slice(1));
        var frames = Array.prototype.slice.call(doc.querySelectorAll('iframe'));
        var frame = frames.find(function (f) {
            try {
                return f.contentDocument && f.contentDocument.querySelector('.md-body');
            } catch (e) {
                return false;
            }
        });
        if (!frame) return;

        var target = frame.contentDocument.getElementById(id);
        if (!target) return;

        event.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };

    doc.addEventListener('click', doc.__mdTocClick, true);
})();
</script>
"""


def _load_test_markdown() -> None:
    """把 test.md 原文载入输入框，避免从渲染结果复制时丢失 Markdown 标记。"""
    if TEST_FILE.exists():
        st.session_state.editor_text = TEST_FILE.read_text(encoding="utf-8")


# --------------------------------------------------------------------------- #
# 会话状态
# --------------------------------------------------------------------------- #
if "editor_text" not in st.session_state:
    st.session_state.editor_text = SAMPLE_MARKDOWN
if "preview_html" not in st.session_state:
    st.session_state.preview_html = ""
if "toc_html" not in st.session_state:
    st.session_state.toc_html = ""
if "rendered_text" not in st.session_state:
    st.session_state.rendered_text = None
if "rendered_theme" not in st.session_state:
    st.session_state.rendered_theme = None

engine = MarkdownEngine()

# --------------------------------------------------------------------------- #
# 顶部控制栏
# --------------------------------------------------------------------------- #
top = st.columns([1.6, 2.4])

with top[0]:
    theme = st.selectbox(
        "🎨 主题",
        options=list(THEMES),
        index=0,
        format_func=lambda name: _THEME_LABELS.get(name, name),
    )

with top[1]:
    st.caption("提交输入后自动刷新；代码块右上角可一键复制；侧边栏可点击大纲跳转。")

st.divider()

# --------------------------------------------------------------------------- #
# 左右两列：左输入，右预览
# --------------------------------------------------------------------------- #
left, right = st.columns(2, gap="large")

with left:
    st.subheader("Markdown 输入区")
    st.button(
        "📄 加载 test.md 示例",
        on_click=_load_test_markdown,
        disabled=not TEST_FILE.exists(),
        help="直接读取项目根目录的 test.md，避免从渲染结果复制时丢失 Markdown 标记。",
    )
    md_input = st.text_area(
        "在此输入内容",
        key="editor_text",
        height=540,
        placeholder="在这里输入 Markdown…",
    )
    st.caption("提示：Ctrl+Enter（Mac 为 Cmd+Enter）可立即提交并刷新预览。")

# 提交后（或切换主题后）才重新渲染；下载按钮等 rerun 不会重复解析
if md_input != st.session_state.rendered_text or theme != st.session_state.rendered_theme:
    preview_html, toc_html = engine.render_with_toc(md_input, theme)
    st.session_state.preview_html = preview_html
    st.session_state.toc_html = toc_html
    st.session_state.rendered_text = md_input
    st.session_state.rendered_theme = theme

with right:
    st.subheader("实时预览区")
    components.html(st.session_state.preview_html, height=565, scrolling=True)

# --------------------------------------------------------------------------- #
# 侧边栏大纲
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.subheader("📑 文档大纲")
    if st.session_state.toc_html:
        st.markdown(st.session_state.toc_html, unsafe_allow_html=True)
        st.caption("点击标题可跳转到右侧预览中的对应位置。")
    else:
        st.caption("当前文档没有一级到三级标题。")

# 让侧边栏大纲的锚点点击能滚动到预览 iframe 内部
components.html(_TOC_BRIDGE, height=1)

# --------------------------------------------------------------------------- #
# 底部导出：下载当前预览对应的完整 HTML（CSS 与复制脚本都已内联）
# --------------------------------------------------------------------------- #
st.divider()

st.download_button(
    "📥 导出为 HTML 文件",
    data=st.session_state.preview_html,
    file_name="markdown_preview.html",
    mime="text/html",
    key="download_html",
    help="导出的文件已内联当前主题的全部 CSS 和代码复制脚本，可直接双击在浏览器打开。",
)

st.caption("导出的 HTML 是独立文件，不依赖 Streamlit，也不加载任何外部资源。")
