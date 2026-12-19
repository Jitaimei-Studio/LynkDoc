# Configuration reference

Every behaviour is controlled by `config.json` at the project root. Missing keys
fall back to sensible defaults, so an empty `{}` already produces a working site.

## Site

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `title` | string | `"LynkDoc"` | Site name, shown in the navbar |
| `titleTemplate` | string | `""` | `<title>` template; empty means "page \| site" |
| `description` | string | `""` | Default meta description |
| `lang` | string | `"en-US"` | `<html lang>` for the default locale |
| `srcDir` | string | `"docs"` | Source folder |
| `outDir` | string | `"dist"` | Output folder |
| `srcExclude` | string[] | `["README.md"]` | File names or `prefix/` folders to skip |

## Behaviour

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `appearance` | `"auto"`/`"light"`/`"dark"` | `"auto"` | Initial colour scheme |
| `navSuffixHtml` | boolean | `true` | Keep `.html` in generated links |
| `copyMarkdown` | boolean | `true` | Show the "View Markdown" action |
| `minify` | boolean | `true` | Minify the bundled CSS and JS |

## Head

```json
{
  "head": {
    "favicon": "/logo.png",
    "custom": [
      "<meta name=\"keywords\" content=\"docs, markdown\">",
      "<link rel=\"stylesheet\" href=\"https://example.com/extra.css\">"
    ]
  }
}
```

`custom` snippets are injected verbatim into every `<head>`, which covers SEO
tags, analytics and extra stylesheets.

## Theme

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `brand` | string | `"#3451b2"` | Accent colour in light mode |
| `brandDark` | string | `"#a8b1ff"` | Accent colour in dark mode |
| `logo` | string | `""` | Navbar logo, relative to `srcDir` or absolute |
| `logoDark` | string | `""` | Logo variant for dark mode |
| `logoText` | string | `""` | Text next to the logo |
| `fontFamily` | string | `""` | Override the font stack |
| `codeLineNumbers` | boolean | `false` | Show line numbers in every code block |

## Navigation

```json
{
  "nav": [
    { "text": "Guide", "link": "/guide/intro", "activeMatch": "^/guide/" },
    { "text": "Links", "items": [
      { "text": "GitHub", "link": "https://github.com/Jitaimei-Studio/LynkDoc" }
    ] }
  ]
}
```

`activeMatch` is a regular expression tested against the current route. Items
without a `link` become dropdown menus.

## Sidebar

| Value | Behaviour |
| --- | --- |
| `"auto"` | Generated from the folder structure (default) |
| `false` or `[]` | No sidebar at all |
| `[...]` | A single manual sidebar for every page |
| `{ "/guide/": [...] }` | One sidebar per route prefix |

When the sidebar is generated automatically, `sidebarScope` controls its reach:

| Value | Behaviour |
| --- | --- |
| `"all"` | List every folder of the locale (default) |
| `"section"` | Only list the top level folder of the current page, e.g. `/guide/example` shows just the `guide/` pages |

A folder `index.md` that only contains front matter (no body) is not listed as an
item; it only names the sidebar group:

```markdown
---
sidebarText: Guide
---
```

A manual sidebar item looks like this:

```json
{
  "text": "Guide",
  "collapsed": false,
  "items": [
    { "text": "Getting started", "link": "/guide/intro" },
    { "text": "Advanced", "items": [{ "text": "Deploy", "link": "/guide/deploy" }] }
  ]
}
```

Per-page control lives in front matter:

```yaml
---
order: 2          # sort weight inside its sidebar group
sidebar: false    # hide the page from the sidebar
sidebarText: API  # label used in the sidebar
---
```

## Outline and footer

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `aside` | boolean | `true` | Show the right-hand outline |
| `outline.level` | number[] | `[2, 3]` | Heading levels to include |
| `outline.label` | string | `""` | Custom outline title |
| `docFooter.prev` / `.next` | boolean | `true` | Show previous / next links |
| `footer.show` | boolean | `true` | Show the page footer |
| `footer.message` / `.copyright` | string | `""` | Footer text (HTML allowed) |
| `lastUpdated` | boolean | `false` | Show the file modification date |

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

The edit link is built from `repo`, `branch`, `srcDir` and the file path. For a
different host, override `editLink.pattern` with `:path`, `:repo` or `:branch`
placeholders:

```json
{ "editLink": { "pattern": "https://git.example.com/-/edit/main/:path" } }
```

## Internationalisation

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

The default locale is served from the site root, every other locale from
`/<code>/`. Each locale folder may contain its own `nav`, `sidebar`, `footer`,
`theme` and `ui` overrides.

## Search

```json
{ "search": { "enabled": true, "placeholder": "Search docs" } }
```

One index per language is generated at build time (`assets/search-index-<code>.json`) and loaded on
demand, so it costs nothing until a reader presses <kbd>Ctrl</kbd> + <kbd>K</kbd>.
