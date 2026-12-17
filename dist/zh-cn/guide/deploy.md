---
order: 4
---

# 部署

`dist/` 里只有静态文件。把整个目录上传，让 Web 服务器指向它即可。

## GitHub Pages

最省事的方式是用 GitHub Actions：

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

::: tip 项目站点位于二级目录
因为所有链接都是相对路径，同一份产物可以直接部署到
`https://user.github.io/repo/`，无需修改 `config.json`。
:::

## Netlify、Vercel、Cloudflare Pages

| 配置项 | 值 |
| --- | --- |
| 构建命令 | `python main.py` |
| 输出目录 | `dist` |
| Python 版本 | 3.8+ |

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

## 任意二级目录

把 `dist/` 复制到现有站点的任意子目录：

```bash
cp -r dist /var/www/html/docs
```

所有链接、样式和脚本都是相对的，因此
`https://example.com/docs/guide/intro.html` 能正确加载。

::: warning 无后缀链接
把 `"navSuffixHtml"` 设为 `false` 会去掉生成链接中的 `.html`。磁盘上的文件仍
然保留扩展名，所以服务器需要把无后缀请求重写到对应的 `.html` 文件。拿不准时
保持默认值（`true`）。
:::

## 产物结构

```text
dist/
├── index.html               # 默认语言首页
├── logo.png                 # 从 docs/ 复制而来
├── assets/
│   ├── style.css
│   ├── app.js
│   ├── search-index-en.json
│   └── search-index-zh-cn.json
├── guide/
│   ├── intro.html
│   ├── intro.md             # 保留，用于"查看 Markdown"
│   └── pic1.png
└── zh-cn/
    └── guide/
        └── intro.html
```
