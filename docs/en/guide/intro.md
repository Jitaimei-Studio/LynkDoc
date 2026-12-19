---
order: 2
---

# Getting started

LynkDoc reads a source folder, renders every Markdown file to HTML and writes a
ready-to-deploy static site. There is no development server requirement and no
runtime dependency: the output is just files.

## Requirements

| Requirement | Notes |
| --- | --- |
| Python | 3.8 or newer, on Windows, macOS or Linux |
| Markdown | `pip install -r requirements.txt` |
| PyYAML | Optional. Used for front matter when available |

## Install

```bash
git clone https://github.com/Jitaimei-Studio/LynkDoc.git
cd LynkDoc
pip install -r requirements.txt
```

## Build

```bash
python main.py
```

The command prints a banner, scans `docs/`, copies every source file into
`dist/` and then renders the HTML next to it.

```text
----------
LynkDoc version 0.1.26120801
Copyright (c) 2026 Jitaimei Studio
https://github.com/Jitaimei-Studio/LynkDoc
----------
  source     /Users/you/LynkDoc/docs
  output     /Users/you/LynkDoc/dist

  building 10 page(s) in 2 locale(s) ...

  done in 0.18s  ->  dist
  10 page(s), generated at /Users/you/LynkDoc/dist
```

::: tip Working while you write
Add `--serve` to preview the result on `http://127.0.0.1:8080`. The preview
server is optional; the build itself never needs it.
:::

## Command line options

| Option | Description |
| --- | --- |
| `python main.py` | Build using `config.json` in the current directory |
| `--src <dir>` | Override `srcDir` |
| `--out <dir>` | Override `outDir` |
| `--config <file>` | Use another configuration file |
| `--serve` | Serve the output folder after building |
| `--port <n>` | Port for `--serve` (default `8080`) |
| `--clean` | Rebuild from scratch instead of patching `dist/` |
| `--version` | Print the version |

## Project structure

```text
LynkDoc/
├── main.py              # command line entry point
├── config.json          # site configuration
├── lynkdoc/             # builder implementation
│   ├── config.py        # defaults + normalisation
│   ├── markdown.py      # Markdown pipeline
│   ├── highlight.py     # syntax highlighter
│   ├── site.py          # scanning, routes, sidebar
│   ├── render.py        # HTML templates
│   └── assets/          # theme CSS + JS
└── docs/                # your content
    ├── logo.png
    ├── en/
    │   ├── index.md
    │   └── guide/
    │       ├── intro.md
    │       └── pic1.png
    └── zh-cn/
        └── guide/
            └── intro.md
```

## How a page becomes HTML

1. Every file in `docs/` is copied to `dist/` first, including the `.md` files,
   so the "View Markdown" link always points at a real file.
2. Each Markdown file is rendered and written as `dist/<path>/<name>.html`.
3. Navigation is generated from the folder tree — no manual sidebar needed.

::: warning Keep folders tidy
A folder becomes a sidebar group and every Markdown file becomes an item. Files
whose name starts with `_` or `.` are ignored, which is handy for drafts.
:::

## Next steps

- [Markdown features](./markdown.md) — everything the renderer understands
- [Deployment](./deploy.md) — GitHub Pages, Nginx and friends
- [Configuration reference](/reference/config) — every option in `config.json`
