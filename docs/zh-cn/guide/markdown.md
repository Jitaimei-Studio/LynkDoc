---
order: 3
---

# Markdown 能力

LynkDoc 的目标是与 VitePress 保持一致的 Markdown 方言。本页就是一个活的测试
用例：你看到的所有内容都由 `docs/` 下的文件生成。

[[toc]]

## 标题与锚点

每个标题都会生成 id、悬浮锚点，以及右侧目录中的条目。重复的标题会自动追加
数字后缀。

### 三级标题

#### 四级标题

也可以手动指定 id：

```markdown
## 自定义 id {#my-anchor}
```

## 链接

站内链接会被重写为相对地址，因此在任何目录下都能正确跳转：

- Markdown 文件：[快速开始](./intro.md)
- 根路径写法：[配置参考](/reference/config)
- 锚点：[跳到代码块](#代码块)
- 外部链接：[vitepress.dev](https://vitepress.dev)

## 图片

图片默认随正文行内排版，并随源文件一起复制、以相对路径引用：

这是一句正文 ![一张生成的示意图](./pic2.png) 图片会跟在文字后面，后面的内容继续排下去。

需要让图片单独居中时，在图片后加上 `{.center}`：

![居中的示意图](./pic2.png){.center}

也可以把任意内容放进 `::: center` 容器里居中：

::: center
![通过容器居中的示意图](./pic2.png)
:::

## 代码块

围栏代码在构建时完成高亮。语言名可以省略，无法识别的语言会降级为纯文本。

```python
def fib(n: int) -> int:
    """返回第 n 个斐波那契数。"""
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
```

### 行号

在语言后加 `:line-numbers` 显示行号，`:no-line-numbers` 关闭：

```js{2-3}:line-numbers
export function greet(name) {
  const message = `Hello, ${name}!`;
  console.log(message);
  return message;
}
```

### 高亮指定行

`{2,4-5}` 可以高亮单行或区间：

```ts{2,4-5}
const options = {
  srcDir: 'docs',
  cache: false,
  minify: true,
  clean: true,
};
```

### 聚焦与差异标记

`// [!code focus]`、`// [!code --]`、`// [!code ++]`、`// [!code warning]`
和 `// [!code error]` 可以直接写在代码里：

```js
const config = load('config.json'); // [!code focus]
const output = 'dist'; // [!code ++]
const legacy = 'build'; // [!code --]
```

## 代码组

和 VitePress 一样的标签页示例：

::: code-group

```bash [安装]
pip install -r requirements.txt
```

```bash [构建]
python main.py
```

```bash [预览]
python main.py --serve --port 8080
```

:::

## 自定义容器

::: tip 补充说明
容器内部支持行内 Markdown，例如 `code`、**加粗** 或 [链接](./deploy.md)。
:::

::: info
`info` 容器使用蓝色强调色。
:::

::: warning 注意
属性值请始终使用引号，避免解析歧义。
:::

::: danger 危险操作
如果 CI 会自动构建，请不要把 `dist/` 提交进仓库。
:::

::: details 点击展开
折叠内容同样可用，并且支持嵌套 Markdown：

- 第一项
- 第二项

```js
console.log('inside a details block');
```
:::

## 表格

| 功能 | VitePress | LynkDoc |
| --- | :---: | :---: |
| Markdown 渲染 | ✅ | ✅ |
| 自定义容器 | ✅ | ✅ |
| 代码组 | ✅ | ✅ |
| 本地搜索 | ✅ | ✅ |
| 构建运行时 | Node.js | Python |

## 列表

1. 有序列表
2. 保持编号
   - 支持嵌套
   - 支持两级

- 无序列表
- 自由混用

任务清单使用 GFM 复选框语法，勾选状态为只读展示：

- [x] 一条命令构建
- [x] 全站相对路径
- [ ] 原生任务清单
- [ ] 你的待办事项

## 删除线

用两个波浪线包裹文字即可添加删除线，内部仍然支持其他行内 Markdown：

~~这句话已经过时了。~~

~~**加粗**的文字同样可以划掉。~~ 单个 ~波浪线~ 保持原样。

## 数学公式

公式由 KaTeX 排版。运行时、样式表和字体都随站点本地打包，断网或部署到任意子目录都能正常渲染。

行内公式使用单个美元符号：$E = mc^2$ 和 $\frac{a + b}{2}$。

块级公式使用独立成段的双美元符号：

$$
\int_0^\infty e^{-x^2}\,dx = \frac{\sqrt{\pi}}{2}
$$

段落里也可以写 `$$ ... $$`：$$x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}$$

## Mermaid 图表

标记为 `mermaid` 的围栏代码块会由本地打包的 Mermaid 运行时在浏览器中绘制，无需联网：

```mermaid
graph LR
  A[Markdown] --> B[LynkDoc]
  B --> C[静态 HTML]
```

只有包含公式或图表的页面才会加载 KaTeX 与 Mermaid，其余页面保持轻量。

## 徽章

行内徽章适合标注版本信息：

### v0.1 新增 <Badge type="tip" text="stable" />

也有 `warning` 与 `danger` 两种样式：<Badge type="warning" text="beta" />

## Emoji

构建时会展开短代码：:rocket: :sparkles: :fire: :tada:

## 引用

> 文档是你写给未来自己的情书。
>
> —— 佚名

## 脚注

LynkDoc 是一个单命令构建器[^1]，产物是完全静态的[^2]。

[^1]: 一条命令：`python main.py`。
[^2]: 没有服务端渲染，也没有 hydration。

## 定义列表

LynkDoc
: 用 Python 编写的静态文档站构建器。

VitePress
: 本主题对标与参考的项目。

## 行内 HTML

原生 HTML 会被原样保留，因此下面这段可以正常工作：

<p style="padding: 12px 16px; border-left: 3px solid var(--vp-c-brand-1); background: var(--vp-c-bg-soft); border-radius: 6px;">
  写在这里的 HTML 会原样输出。
</p>
