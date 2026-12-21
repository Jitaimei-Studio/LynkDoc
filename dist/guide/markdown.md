---
order: 3
---

# Markdown features

LynkDoc aims to accept the same Markdown dialect as VitePress. This page is a
living test case: everything you see here is produced by the files in `docs/`.

[[toc]]

## Headings and anchors

Every heading gets an id, a hover anchor and an entry in the right-hand
outline. Duplicate titles get a numeric suffix automatically.

### A third level heading

#### A fourth level heading

Headings can also define a custom id:

```markdown
## Custom id {#my-anchor}
```

## Links

Internal links are rewritten to relative URLs, so they work from any directory:

- Markdown file: [the getting started page](./intro.md)
- Root absolute: [configuration](/reference/config)
- Anchor: [jump to code blocks](#code-blocks)
- External: [vitepress.dev](https://vitepress.dev)

## Images

Images flow inline with the surrounding text and are copied together with the
rest of the sources:

A small illustration follows this sentence ![A generated illustration](./pic1.png) and the line keeps going after it.

To centre an image on its own line, append `{.center}`:

![Centred illustration](./pic1.png){.center}

Anything can be centred with the `::: center` container:

::: center
![Centred through a container](./pic1.png)
:::

## Code blocks

Fenced code is highlighted at build time. The language name is optional, and an
unknown language falls back to plain text.

```python
def fib(n: int) -> int:
    """Return the n-th Fibonacci number."""
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
```

### Line numbers

Add `:line-numbers` to display a gutter, `:no-line-numbers` to hide it again:

```js{2-3}:line-numbers
export function greet(name) {
  const message = `Hello, ${name}!`;
  console.log(message);
  return message;
}
```

### Highlighted lines

`{2,4-5}` highlights individual lines or ranges:

```ts{2,4-5}
const options = {
  srcDir: 'docs',
  cache: false,
  minify: true,
  clean: true,
};
```

### Focus and diff markers

`// [!code focus]`, `// [!code --]`, `// [!code ++]`, `// [!code warning]` and
`// [!code error]` annotate a line from inside the code itself:

```js
const config = load('config.json'); // [!code focus]
const output = 'dist'; // [!code ++]
const legacy = 'build'; // [!code --]
```

## Code groups

Tabbed examples, exactly like VitePress:

::: code-group

```bash [Install]
pip install -r requirements.txt
```

```bash [Build]
python main.py
```

```bash [Preview]
python main.py --serve --port 8080
```

:::

## Custom containers

::: tip Good to know
Containers accept inline Markdown such as `code`, **bold** or [links](./deploy.md).
:::

::: info
The `info` container uses a blue accent.
:::

::: warning Watch out
Attributes are rendered without escaping surprises — always quote them.
:::

::: danger Stop
Never commit the generated `dist/` folder if your CI builds it for you.
:::

::: details Click to expand
Hidden content works too, including nested Markdown:

- first item
- second item

```js
console.log('inside a details block');
```
:::

## Tables

| Feature | VitePress | LynkDoc |
| --- | :---: | :---: |
| Markdown rendering | ✅ | ✅ |
| Custom containers | ✅ | ✅ |
| Code groups | ✅ | ✅ |
| Local search | ✅ | ✅ |
| Build runtime | Node.js | Python |

## Lists

1. Ordered lists
2. Keep their numbering
   - nested bullets work
   - with two levels

- Unordered lists
- Mix freely

Task lists use GFM checkboxes; ticked items are read-only by design:

- [x] One command build
- [x] Relative URLs everywhere
- [ ] Native task lists
- [ ] Anything else on your roadmap

## Strikethrough

Wrap text in double tildes to cross it out; inline Markdown still works inside:

~~This sentence is no longer true.~~

~~**Bold** text can be struck out too.~~ A single ~tilde~ is left alone.

## Math

Formulas are typeset with KaTeX. The runtime, stylesheet and fonts are bundled
with the site, so math works offline and from any sub-directory.

Inline math uses single dollars: $E = mc^2$ and $\frac{a + b}{2}$.

Display math uses double dollars as a block:

$$
\int_0^\infty e^{-x^2}\,dx = \frac{\sqrt{\pi}}{2}
$$

`$$ ... $$` also works inside a paragraph: $$x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}$$

## Mermaid diagrams

A fenced block tagged `mermaid` is drawn in the browser by the bundled Mermaid
runtime, with no network access required:

```mermaid
graph LR
  A[Markdown] --> B[LynkDoc]
  B --> C[Static HTML]
```

KaTeX and Mermaid are only loaded by pages that actually contain math or a
diagram, so other pages stay small.

## Badges

Inline badges are handy for version notes:

### New in v0.1 <Badge type="tip" text="stable" />

The `warning` and `danger` variants exist as well: <Badge type="warning" text="beta" />

## Emoji

Shortcodes are expanded at build time: :rocket: :sparkles: :fire: :tada:

## Blockquotes

> Documentation is a love letter you write to your future self.
>
> — Unknown

## Footnotes

LynkDoc is a single-command builder[^1], and the output is completely static[^2].

[^1]: One command: `python main.py`.
[^2]: No server side rendering, no hydration.

## Definition lists

LynkDoc
: A static documentation site builder written in Python.

VitePress
: The project this theme is modelled after.

## Inline HTML

Raw HTML passes straight through, so this works:

<p style="padding: 12px 16px; border-left: 3px solid var(--vp-c-brand-1); background: var(--vp-c-bg-soft); border-radius: 6px;">
  Any HTML you write here is kept as-is.
</p>
