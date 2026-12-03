"""Markdown 渲染引擎。

把 Markdown 文本转换为一份可直接放进 iframe（或浏览器打开、另存为 .html）的
完整 HTML 文档：

* 使用 ``markdown`` 库，启用 ``fenced_code`` / ``tables`` / ``codehilite`` / ``toc``；
* 代码高亮由 Pygments 完成，并针对四套主题分别定制了 token 配色；
* 亮色参考 GitHub、暗色参考 VS Code Dark+，另有 Sepia 与 High-Contrast；
* 代码块右上角带一个纯原生 JS 的“复制”按钮，不依赖任何前端库；
* 支持把标题大纲（TOC）单独返回，供 Streamlit 侧边栏展示。
"""

from __future__ import annotations

from functools import lru_cache

import markdown
from markdown.extensions.toc import slugify_unicode
from pygments.formatters import HtmlFormatter
from pygments.style import Style
from pygments.token import (
    Comment,
    Generic,
    Keyword,
    Name,
    Number,
    Operator,
    Punctuation,
    String,
    Text,
)

__all__ = ["MarkdownEngine", "THEMES"]

#: 支持的主题名称（顺序即下拉框顺序）
THEMES = ("light", "dark", "sepia", "high-contrast")

_EXTENSIONS = ("fenced_code", "tables", "codehilite", "toc")

_EXTENSION_CONFIGS = {
    "codehilite": {
        "css_class": "codehilite",  # 与下面 CSS 中的类名保持一致
        "guess_lang": False,        # 不猜测语言，避免把普通代码块染错颜色
        "linenums": False,          # 不显示行号
    },
    "toc": {
        "toc_depth": "1-3",             # 大纲只收一级到三级标题
        "permalink": False,             # 不显示 ¶ 永久链接
        "anchorlink": False,
        "slugify": slugify_unicode,     # 保留中文标题，生成可用的锚点 id
    },
}


# --------------------------------------------------------------------------- #
# Pygments 自定义主题
# --------------------------------------------------------------------------- #
class _GitHubLightStyle(Style):
    """GitHub Primer 风格的浅色代码高亮。"""

    name = "github-light"
    background_color = "#f6f8fa"

    styles = {
        Text: "#1f2328",
        Comment: "italic #6e7781",
        Keyword: "#cf222e",
        Keyword.Constant: "#0550ae",
        Keyword.Type: "#8250df",
        Operator: "#0550ae",
        Punctuation: "#1f2328",
        Name: "#1f2328",
        Name.Builtin: "#8250df",
        Name.Class: "#8250df",
        Name.Function: "#8250df",
        Name.Namespace: "#8250df",
        Name.Variable: "#953800",
        Name.Attribute: "#0550ae",
        Name.Tag: "#116329",
        Name.Constant: "#0550ae",
        String: "#0a3069",
        String.Escape: "#cf222e",
        Number: "#0550ae",
        Generic.Deleted: "#82071e",
        Generic.Inserted: "#116329",
    }


class _VSCodeDarkStyle(Style):
    """VS Code Dark+ 风格的深色代码高亮。"""

    name = "vscode-dark-plus"
    background_color = "#1e1e1e"

    styles = {
        Text: "#d4d4d4",
        Comment: "italic #6a9955",
        Keyword: "#569cd6",
        Keyword.Constant: "#569cd6",
        Keyword.Type: "#4ec9b0",
        Operator: "#d4d4d4",
        Punctuation: "#d4d4d4",
        Name: "#d4d4d4",
        Name.Builtin: "#4ec9b0",
        Name.Class: "#4ec9b0",
        Name.Function: "#dcdcaa",
        Name.Namespace: "#4ec9b0",
        Name.Variable: "#9cdcfe",
        Name.Attribute: "#9cdcfe",
        Name.Tag: "#569cd6",
        Name.Constant: "#4fc1ff",
        String: "#ce9178",
        String.Escape: "#d7ba7d",
        Number: "#b5cea8",
        Generic.Deleted: "#f44747",
        Generic.Inserted: "#b5cea8",
    }


class _SepiaStyle(Style):
    """羊皮纸 / 暖黄色护眼代码高亮。"""

    name = "sepia"
    background_color = "#efe3c8"

    styles = {
        Text: "#5b4636",
        Comment: "italic #8a7159",
        Keyword: "#9c3d2e",
        Keyword.Constant: "#8a5a2b",
        Keyword.Type: "#7a4b8c",
        Operator: "#8a5a2b",
        Punctuation: "#5b4636",
        Name: "#5b4636",
        Name.Builtin: "#7a4b8c",
        Name.Class: "#7a4b8c",
        Name.Function: "#7a4b8c",
        Name.Namespace: "#7a4b8c",
        Name.Variable: "#8a5a2b",
        Name.Attribute: "#8a5a2b",
        Name.Tag: "#5b7a3a",
        Name.Constant: "#8a5a2b",
        String: "#5b7a3a",
        String.Escape: "#9c3d2e",
        Number: "#8a5a2b",
        Generic.Deleted: "#9c3d2e",
        Generic.Inserted: "#5b7a3a",
    }


class _HighContrastStyle(Style):
    """纯黑白高对比度代码高亮。"""

    name = "high-contrast"
    background_color = "#000000"

    styles = {
        Text: "#ffffff",
        Comment: "italic #c8c8c8",
        Keyword: "bold #ffffff",
        Keyword.Constant: "#ffffff",
        Keyword.Type: "bold #ffffff",
        Operator: "#ffffff",
        Punctuation: "#ffffff",
        Name: "#ffffff",
        Name.Builtin: "#ffffff",
        Name.Class: "bold #ffffff",
        Name.Function: "bold #ffffff",
        Name.Namespace: "#ffffff",
        Name.Variable: "#ffffff",
        Name.Attribute: "#ffffff",
        Name.Tag: "#ffffff",
        Name.Constant: "#ffffff",
        String: "#ffffff",
        String.Escape: "#ffffff",
        Number: "#ffffff",
        Generic.Deleted: "#ffffff",
        Generic.Inserted: "#ffffff",
    }


#: 每个主题对应的 Pygments 高亮样式
_PYGMENTS_STYLES = {
    "light": _GitHubLightStyle,
    "dark": _VSCodeDarkStyle,
    "sepia": _SepiaStyle,
    "high-contrast": _HighContrastStyle,
}


@lru_cache(maxsize=None)
def _pygments_css(theme: str) -> str:
    """返回 Pygments 生成的 token 颜色规则（作用域限定在 .codehilite 内）。"""
    style = _PYGMENTS_STYLES.get(theme, _GitHubLightStyle)
    return HtmlFormatter(style=style).get_style_defs(".codehilite")


# --------------------------------------------------------------------------- #
# 代码块复制：纯原生 JS，不依赖任何前端库
# --------------------------------------------------------------------------- #
_COPY_SCRIPT = """
<script>
(function () {
    function fallbackCopy(text, done) {
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.top = '-9999px';
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try {
            ok = document.execCommand('copy');
        } catch (e) {
            ok = false;
        }
        document.body.removeChild(ta);
        done(ok);
    }

    document.querySelectorAll('.codehilite').forEach(function (block) {
        var code = block.querySelector('code');
        if (!code) return;

        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'copy-btn';
        btn.textContent = '复制';
        btn.setAttribute('aria-label', '复制代码');

        btn.addEventListener('click', function () {
            var text = code.innerText;
            function done(ok) {
                btn.textContent = ok ? '已复制' : '复制失败';
                window.setTimeout(function () { btn.textContent = '复制'; }, 1500);
            }
            if (navigator.clipboard && window.isSecureContext) {
                navigator.clipboard.writeText(text).then(function () {
                    done(true);
                }, function () {
                    fallbackCopy(text, done);
                });
            } else {
                fallbackCopy(text, done);
            }
        });

        block.appendChild(btn);
    });
})();
</script>
"""


# --------------------------------------------------------------------------- #
# 结构 / 排版样式：颜色全部走 CSS 变量，四套主题共用
# --------------------------------------------------------------------------- #
_BASE_CSS = '''
*, *::before, *::after { box-sizing: border-box; }

html {
    -webkit-text-size-adjust: 100%;
    scroll-behavior: smooth;
}

body {
    margin: 0;
    padding: 40px 24px 64px;
    background: var(--bg);
    color: var(--fg);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans",
        Helvetica, Arial, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei",
        sans-serif;
    font-size: 16px;
    line-height: 1.6;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
}

.md-body {
    max-width: 880px;
    margin: 0 auto;
    overflow-wrap: break-word;
}

.md-body > :first-child { margin-top: 0; }
.md-body > :last-child { margin-bottom: 0; }

h1, h2, h3, h4, h5, h6 {
    margin: 1.6em 0 0.6em;
    color: var(--heading);
    font-weight: 600;
    line-height: 1.25;
    scroll-margin-top: 20px;
}
h1 {
    font-size: 2em;
    letter-spacing: -0.015em;
    padding-bottom: 0.3em;
    border-bottom: 1px solid var(--border);
}
h2 {
    font-size: 1.5em;
    padding-bottom: 0.25em;
    border-bottom: 1px solid var(--border-soft);
}
h3 { font-size: 1.25em; }
h4 { font-size: 1em; }
h5 { font-size: 0.875em; }
h6 { font-size: 0.85em; color: var(--muted); }

p { margin: 0.85em 0; }

a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; text-underline-offset: 2px; }
a:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
    border-radius: 2px;
}

ul, ol { margin: 0.85em 0; padding-left: 1.8em; }
li { margin: 0.3em 0; }
li > ul, li > ol { margin: 0.2em 0; }
li::marker { color: var(--muted); }

blockquote {
    margin: 1.1em 0;
    padding: 0.5em 1em;
    color: var(--muted);
    background: var(--blockquote-bg);
    border-left: 0.25em solid var(--border);
    border-radius: 0 6px 6px 0;
}
blockquote > :first-child { margin-top: 0; }
blockquote > :last-child { margin-bottom: 0; }

hr {
    height: 0.25em;
    margin: 1.8em 0;
    padding: 0;
    border: 0;
    background: var(--border);
}

img {
    max-width: 100%;
    height: auto;
    border-radius: 8px;
}

strong { font-weight: 600; }

code, kbd, samp {
    font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace;
    font-size: 85%;
}

code {
    padding: 0.2em 0.4em;
    background: var(--inline-code-bg);
    color: var(--inline-code-fg);
    border-radius: 6px;
    white-space: break-spaces;
}

pre { margin: 1em 0; }

pre code {
    padding: 0;
    background: transparent;
    color: inherit;
    border-radius: 0;
    white-space: pre;
}

/* Pygments 的代码块容器 */
.codehilite {
    position: relative;
    margin: 1em 0;
    background: var(--code-bg);
    border: 1px solid var(--code-border);
    border-radius: 8px;
    overflow: hidden;
}
.codehilite pre {
    margin: 0;
    padding: 16px 18px;
    background: transparent;
    border: 0;
    border-radius: 0;
    overflow-x: auto;
    line-height: 1.6;
}
.codehilite code {
    padding: 0;
    background: transparent;
    color: inherit;
}

/* 代码块右上角的复制按钮（由页面底部的原生 JS 注入） */
.copy-btn {
    position: absolute;
    top: 8px;
    right: 8px;
    z-index: 2;
    padding: 3px 9px;
    font-family: inherit;
    font-size: 12px;
    line-height: 1.6;
    color: var(--muted);
    background: var(--copy-bg);
    border: 1px solid var(--code-border);
    border-radius: 4px;
    cursor: pointer;
    opacity: 0.65;
    transition: opacity 0.15s ease, background-color 0.15s ease, color 0.15s ease;
}
.codehilite:hover .copy-btn,
.copy-btn:focus-visible { opacity: 1; }
.copy-btn:hover {
    color: var(--copy-hover-fg);
    background: var(--copy-hover-bg);
}

/* 表格 */
table {
    display: block;
    width: max-content;
    max-width: 100%;
    margin: 1.2em 0;
    border-collapse: collapse;
    border-spacing: 0;
    overflow-x: auto;
    font-size: 0.95em;
}
th, td {
    padding: 8px 14px;
    border: 1px solid var(--border);
    text-align: left;
    vertical-align: top;
}
th {
    font-weight: 600;
    background: var(--table-head-bg);
}
tbody tr:nth-child(2n) { background: var(--table-stripe-bg); }

::selection { background: var(--selection-bg); }

::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb {
    background: var(--border);
    border-radius: 5px;
    border: 2px solid transparent;
    background-clip: content-box;
}
::-webkit-scrollbar-thumb:hover { background: var(--muted); background-clip: content-box; }

@media (max-width: 640px) {
    body { padding: 24px 16px 48px; }
    h1 { font-size: 1.75em; }
    h2 { font-size: 1.35em; }
    h3 { font-size: 1.15em; }
}
'''

# --------------------------------------------------------------------------- #
# 亮色主题：GitHub Markdown 风格
# --------------------------------------------------------------------------- #
_LIGHT_CSS = '''
:root {
    color-scheme: light;

    --bg: #ffffff;
    --fg: #1f2328;
    --heading: #1f2328;
    --muted: #59636e;
    --border: #d1d9e0;
    --border-soft: #e6eaef;
    --accent: #0969da;

    --code-bg: #f6f8fa;
    --code-border: #e6eaef;
    --inline-code-bg: #eff1f3;
    --inline-code-fg: #1f2328;

    --blockquote-bg: #f6f8fa;
    --table-head-bg: #f6f8fa;
    --table-stripe-bg: #f6f8fa;
    --selection-bg: #b6d7ff;

    --copy-bg: #ffffff;
    --copy-hover-bg: #eef1f4;
    --copy-hover-fg: #1f2328;
}
'''

# --------------------------------------------------------------------------- #
# 暗色主题：VS Code Dark+ 风格
# --------------------------------------------------------------------------- #
_DARK_CSS = '''
:root {
    color-scheme: dark;

    --bg: #1e1e1e;
    --fg: #d4d4d4;
    --heading: #e6e6e6;
    --muted: #9d9d9d;
    --border: #3f3f3f;
    --border-soft: #2b2b2b;
    --accent: #4daafc;

    --code-bg: #1e1e1e;
    --code-border: #3f3f3f;
    --inline-code-bg: #2d2d2d;
    --inline-code-fg: #d4d4d4;

    --blockquote-bg: #252526;
    --table-head-bg: #252526;
    --table-stripe-bg: #252526;
    --selection-bg: #264f78;

    --copy-bg: #2d2d2d;
    --copy-hover-bg: #3a3a3a;
    --copy-hover-fg: #ffffff;
}
'''

# --------------------------------------------------------------------------- #
# 羊皮纸主题：暖黄色护眼
# --------------------------------------------------------------------------- #
_SEPIA_CSS = '''
:root {
    color-scheme: light;

    --bg: #f4ecd8;
    --fg: #5b4636;
    --heading: #3e2f23;
    --muted: #8a7159;
    --border: #d8c3a5;
    --border-soft: #e6d7bd;
    --accent: #a0522d;

    --code-bg: #efe3c8;
    --code-border: #dcc9a8;
    --inline-code-bg: #e8d9bd;
    --inline-code-fg: #5b4636;

    --blockquote-bg: #efe3c8;
    --table-head-bg: #efe3c8;
    --table-stripe-bg: #f9f2e2;
    --selection-bg: #e5cfa5;

    --copy-bg: #f9f2e2;
    --copy-hover-bg: #e8d9bd;
    --copy-hover-fg: #3e2f23;
}

body {
    font-family: Georgia, "Times New Roman", "Songti SC", "Noto Serif SC", serif;
    line-height: 1.7;
}
'''

# --------------------------------------------------------------------------- #
# 高对比度主题：纯黑白
# --------------------------------------------------------------------------- #
_HIGH_CONTRAST_CSS = '''
:root {
    color-scheme: dark;

    --bg: #000000;
    --fg: #ffffff;
    --heading: #ffffff;
    --muted: #e6e6e6;
    --border: #ffffff;
    --border-soft: #ffffff;
    --accent: #ffffff;

    --code-bg: #000000;
    --code-border: #ffffff;
    --inline-code-bg: #ffffff;
    --inline-code-fg: #000000;

    --blockquote-bg: #000000;
    --table-head-bg: #ffffff;
    --table-stripe-bg: #000000;
    --selection-bg: #ffffff;

    --copy-bg: #000000;
    --copy-hover-bg: #ffffff;
    --copy-hover-fg: #000000;
}

a {
    text-decoration: underline;
    text-underline-offset: 3px;
}
a:hover {
    color: #000000;
    background: #ffffff;
    text-decoration: none;
}

th { color: #000000; }

::selection { background: #ffffff; color: #000000; }
'''

_THEME_CSS = {
    "light": _LIGHT_CSS,
    "dark": _DARK_CSS,
    "sepia": _SEPIA_CSS,
    "high-contrast": _HIGH_CONTRAST_CSS,
}

#: 完整 HTML 文档模板（{theme} / {css} / {body} / {script} 在 render 中填充）
_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN" data-theme="{theme}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- 正文里的链接在新标签页打开，避免外部站点用 X-Frame-Options 拒绝被 iframe 嵌入 -->
<base target="_blank">
<title>Markdown 预览</title>
<style>
{css}
</style>
</head>
<body>
<main class="md-body">
{body}
</main>
{script}
</body>
</html>
"""


class MarkdownEngine:
    """Markdown -> 完整 HTML 文档 的渲染引擎。

    用法::

        engine = MarkdownEngine()
        html = engine.render("# 你好", theme="dark")
        html, toc = engine.render_with_toc("# 你好", theme="dark")
    """

    def __init__(self) -> None:
        self._md = markdown.Markdown(
            extensions=list(_EXTENSIONS),
            extension_configs=_EXTENSION_CONFIGS,
            output_format="html",
        )

    @staticmethod
    def _normalize_theme(theme: str) -> str:
        theme = (theme or "light").lower()
        return theme if theme in _THEME_CSS else "light"

    def render(self, text: str, theme: str = "light") -> str:
        """渲染成完整 HTML；不需要大纲时用它。"""
        html, _ = self.render_with_toc(text, theme)
        return html

    def render_with_toc(self, text: str, theme: str = "light") -> tuple[str, str]:
        """渲染成完整 HTML，并返回标题大纲 HTML。

        返回:
            ``(html, toc_html)``；文档没有一级到三级标题时 ``toc_html`` 为空字符串。
        """
        theme = self._normalize_theme(theme)

        # 复用同一个 Markdown 实例前必须 reset，否则引用、脚注等状态会残留
        self._md.reset()
        body = self._md.convert(text or "")

        toc_html = self._build_toc(self._md.toc_tokens)
        html = self._wrap_document(body, theme)
        return html, toc_html

    def _wrap_document(self, body: str, theme: str) -> str:
        css = "\n".join(
            [
                _BASE_CSS,
                _THEME_CSS[theme],
                _pygments_css(theme),
            ]
        )
        return _HTML_TEMPLATE.format(
            theme=theme,
            css=css,
            body=body,
            script=_COPY_SCRIPT,
        )

    @staticmethod
    def _build_toc(tokens: list[dict]) -> str:
        """把 markdown 的 toc_tokens 转成嵌套的锚点列表。"""
        if not tokens:
            return ""

        def build(items: list[dict]) -> str:
            parts = ["<ul>"]
            for item in items:
                parts.append(
                    f'<li><a href="#{item["id"]}">{item["name"]}</a>'
                )
                children = item.get("children") or []
                if children:
                    parts.append(build(children))
                parts.append("</li>")
            parts.append("</ul>")
            return "".join(parts)

        return f'<div class="md-toc">{build(tokens)}</div>'
