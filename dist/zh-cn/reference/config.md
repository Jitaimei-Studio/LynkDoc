# 配置参考

站点的所有行为都由根目录的 `config.json` 控制。缺失的键会自动使用默认值，
因此 `{}` 也能构建出一个可用的站点。

## 站点信息

| 配置项 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `title` | string | `"LynkDoc"` | 站点名称，显示在导航栏 |
| `titleTemplate` | string | `""` | `<title>` 模板，留空则为「页面标题 \| 站点名称」 |
| `description` | string | `""` | 默认 meta 描述 |
| `lang` | string | `"en-US"` | 默认语言的 `<html lang>` |
| `srcDir` | string | `"docs"` | 源目录 |
| `outDir` | string | `"dist"` | 输出目录 |
| `srcExclude` | string[] | `["README.md"]` | 要跳过的文件名或 `前缀/` 目录 |

## 行为开关

| 配置项 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `appearance` | `"auto"`/`"light"`/`"dark"` | `"auto"` | 初始配色方案 |
| `navSuffixHtml` | boolean | `true` | 生成链接是否保留 `.html` 后缀 |
| `copyMarkdown` | boolean | `true` | 是否显示"查看 Markdown" |
| `minify` | boolean | `true` | 是否压缩内置 CSS 与 JS |

## 自定义头部

```json
{
  "head": {
    "favicon": "/logo.png",
    "custom": [
      "<meta name=\"keywords\" content=\"文档, markdown\">",
      "<link rel=\"stylesheet\" href=\"https://example.com/extra.css\">"
    ]
  }
}
```

`custom` 中的片段会原样插入每个页面的 `<head>`，可用于 SEO、统计脚本或额外
样式表。

## 主题

| 配置项 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `brand` | string | `"#3451b2"` | 浅色模式主题色 |
| `brandDark` | string | `"#a8b1ff"` | 深色模式主题色 |
| `logo` | string | `""` | 导航栏 logo，可相对 `srcDir` 或使用绝对地址 |
| `logoDark` | string | `""` | 深色模式下的 logo |
| `logoText` | string | `""` | logo 右侧文字 |
| `fontFamily` | string | `""` | 覆盖字体设置 |
| `codeLineNumbers` | boolean | `false` | 所有代码块显示行号 |

## 导航栏

```json
{
  "nav": [
    { "text": "指南", "link": "/guide/intro", "activeMatch": "^/guide/" },
    { "text": "链接", "items": [
      { "text": "GitHub", "link": "https://github.com/Jitaimei-Studio/LynkDoc" }
    ] }
  ]
}
```

`activeMatch` 是用于匹配当前路由的正则表达式。没有 `link` 的条目会渲染为下拉
菜单。

## 侧边栏

| 取值 | 行为 |
| --- | --- |
| `"auto"` | 根据目录结构自动生成（默认） |
| `false` 或 `[]` | 不显示侧边栏 |
| `[...]` | 全站使用一个手动侧边栏 |
| `{ "/guide/": [...] }` | 按路由前缀配置侧边栏 |

自动生成时，`sidebarScope` 决定侧边栏的范围：

| 取值 | 行为 |
| --- | --- |
| `"all"` | 列出当前语言的所有目录（默认） |
| `"section"` | 只列出当前页面所在的一级目录，例如 `/guide/example` 只显示 `guide/` 下的文档 |

只有 front matter、没有正文的目录 `index.md` 不会作为条目出现在侧边栏里，
它只用于命名分组：

```markdown
---
sidebarText: 指南
---
```

手动条目的结构如下：

```json
{
  "text": "指南",
  "collapsed": false,
  "items": [
    { "text": "快速开始", "link": "/guide/intro" },
    { "text": "进阶", "items": [{ "text": "部署", "link": "/guide/deploy" }] }
  ]
}
```

单个页面的控制写在 front matter 中：

```yaml
---
order: 2          # 在同一分组内的排序权重
sidebar: false    # 从侧边栏隐藏
sidebarText: API  # 侧边栏中显示的名称
---
```

## 目录与页脚

| 配置项 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `aside` | boolean | `true` | 是否显示右侧目录 |
| `outline.level` | number[] | `[2, 3]` | 收录的标题层级 |
| `outline.label` | string | `""` | 自定义目录标题 |
| `docFooter.prev` / `.next` | boolean | `true` | 是否显示上一篇 / 下一篇 |
| `footer.show` | boolean | `true` | 是否显示页脚 |
| `footer.message` / `.copyright` | string | `""` | 页脚文案（支持 HTML） |
| `lastUpdated` | boolean | `false` | 是否显示文件修改时间 |

## GitHub

```json
{
  "github": {
    "enabled": true,
    "repo": "Jitaimei-Studio/LynkDoc",
    "branch": "main",
    "navButton": true
  }
}
```

编辑链接由 `repo`、`branch`、`srcDir` 与文件路径拼接而成。如果使用其他代码
托管平台，可以用 `:path`、`:repo`、`:branch` 占位符覆盖 `editLink.pattern`：

```json
{ "editLink": { "pattern": "https://git.example.com/-/edit/main/:path" } }
```

## 国际化

```json
{
  "i18n": {
    "enabled": true,
    "defaultLocale": "en",
    "locales": {
      "en": { "label": "English", "lang": "en-US" },
      "zh-cn": { "label": "简体中文", "lang": "zh-CN", "nav": [], "footer": {} }
    }
  }
}
```

默认语言输出到站点根目录，其他语言输出到 `/<code>/`。每个语言目录都可以覆盖
`nav`、`sidebar`、`footer`、`theme` 与 `ui`。

## 搜索

```json
{ "search": { "enabled": true, "placeholder": "搜索文档" } }
```

每种语言各自生成一份索引（`assets/search-index-<code>.json`），按需加载，读者按下
<kbd>Ctrl</kbd> + <kbd>K</kbd> 之前不产生任何开销。
