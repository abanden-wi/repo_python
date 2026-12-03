# Markdown 预览演示

这是一份用于现场演示的测试文档，覆盖常用 Markdown 语法，可直接粘贴到左侧输入框验证渲染效果。

## 文本样式

这里演示**粗体**、*斜体*、***粗斜体***，以及 `行内代码` 和 [超链接](https://www.markdownguide.org/)。

### 列表

无序列表：

- 支持 GitHub 风格的 Markdown 语法
- 支持表格与围栏代码块
  - 嵌套的列表项
  - 另一个嵌套的列表项
- 支持亮色 / 暗色主题切换

有序列表：

1. 在左侧输入 Markdown
2. 按 Ctrl+Enter 提交，或点击输入框外失焦
3. 在右侧查看渲染结果

## 引用

> 好的工具，应该让写作本身变得轻盈。
>
> 这句话可以用来说明引用块的样式。

### Python 代码块

```python
from dataclasses import dataclass


@dataclass
class Article:
    """一篇待发布的文章。"""

    title: str
    tags: list[str]

    def summary(self) -> str:
        return f"{self.title}（{len(self.tags)} 个标签）"


if __name__ == "__main__":
    article = Article(title="Markdown 预览", tags=["python", "streamlit"])
    print(article.summary())
```

## 表格

| 功能 | 用法 / 快捷键 | 说明 |
| :--- | :--- | :--- |
| 提交渲染 | Ctrl+Enter | 输入框失焦也会提交 |
| 切换主题 | 顶部下拉框 | 支持 light / dark |
