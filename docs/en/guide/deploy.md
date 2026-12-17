---
order: 4
---

# Deployment

`dist/` contains only static files. Upload the folder, point a web server at it,
and you are done.

## GitHub Pages

The simplest workflow uses a GitHub Actions job:

```yaml
name: docs
on:
  push:
    branches: [main]
permissions:
  contents: read
  pages: write
  id-token: write
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.x'
      - run: pip install -r requirements.txt
      - run: python main.py
      - uses: actions/upload-pages-artifact@v3
        with:
          path: dist
  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment: github-pages
    steps:
      - uses: actions/deploy-pages@v4
```

::: tip Project pages live in a sub directory
Because every URL is relative, the same build works at
`https://user.github.io/repo/` without changing `config.json`.
:::

## Netlify, Vercel, Cloudflare Pages

| Setting | Value |
| --- | --- |
| Build command | `python main.py` |
| Output directory | `dist` |
| Python version | 3.8+ |

## Nginx

```nginx
server {
    listen 80;
    server_name docs.example.com;
    root /var/www/lynkdoc/dist;
    index index.html;

    location / {
        try_files $uri $uri/ $uri.html =404;
    }
}
```

## Any sub directory

Copy `dist/` anywhere inside an existing site:

```bash
cp -r dist /var/www/html/docs
```

All links, stylesheets and scripts are relative, so
`https://example.com/docs/guide/intro.html` resolves correctly.

::: warning Extension-less URLs
Setting `"navSuffixHtml": false` removes `.html` from generated links. The files
on disk keep their extension, so your server needs to rewrite extension-less
requests to the matching `.html` file. Keep the default (`true`) when in doubt.
:::

## What ends up in the output

```text
dist/
├── index.html               # the home page of the default locale
├── logo.png                 # copied from docs/
├── assets/
│   ├── style.css
│   ├── app.js
│   ├── search-index-en.json
│   └── search-index-zh-cn.json
├── guide/
│   ├── intro.html
│   ├── intro.md             # kept so "View Markdown" works
│   └── pic1.png
└── zh-cn/
    └── guide/
        └── intro.html
```
