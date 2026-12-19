---
order: 2
---

# 快速开始

LynkDoc 读取源目录，把每个 Markdown 文件渲染为 HTML，并输出一个可直接部署的
静态站点。不需要常驻本地服务，运行时也没有任何依赖：产物就是文件。

## 环境要求

| 依赖 | 说明 |
| --- | --- |
| Python | 3.8 及以上，支持 Windows、macOS、Linux |
| Markdown | 执行 `pip install -r requirements.txt` |
| PyYAML | 可选，安装后用于解析 front matter |

## 安装

```bash
git clone https://github.com/Jitaimei-Studio/LynkDoc.git
cd LynkDoc
pip install -r requirements.txt
```

## 构建

```bash
python main.py
```

命令会先打印 banner，然后扫描 `docs/`，把所有源文件复制到 `dist/`，再把
HTML 渲染到对应位置。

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

::: tip 边写边看
加上 `--serve` 可以在 `http://127.0.0.1:8080` 预览。预览服务是可选的，
构建本身从来不需要它。
:::

## 命令行参数

| 参数 | 说明 |
| --- | --- |
| `python main.py` | 使用当前目录的 `config.json` 构建 |
| `--src <dir>` | 覆盖 `srcDir` |
| `--out <dir>` | 覆盖 `outDir` |
| `--config <file>` | 指定其他配置文件 |
| `--serve` | 构建后启动预览服务 |
| `--port <n>` | 预览端口，默认 `8080` |
| `--clean` | 清空输出目录后重新构建（默认增量覆盖） |
| `--version` | 输出版本号 |

## 目录结构

```text
LynkDoc/
├── main.py              # 命令行入口
├── config.json          # 站点配置
├── lynkdoc/             # 构建器实现
│   ├── config.py        # 默认值与配置归一化
│   ├── markdown.py      # Markdown 渲染管线
│   ├── highlight.py     # 语法高亮
│   ├── site.py          # 扫描、路由、侧边栏
│   ├── render.py        # HTML 模板
│   └── assets/          # 主题 CSS + JS
└── docs/                # 你的内容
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

## 一个页面的构建过程

1. `docs/` 下的所有文件先被复制到 `dist/`，包括 `.md` 文件，这样"查看
   Markdown"按钮始终指向真实存在的文件。
2. 每个 Markdown 文件渲染后写入 `dist/<路径>/<文件名>.html`。
3. 导航由目录树自动生成，无需手写侧边栏。

::: warning 保持目录整洁
一个目录会成为一个侧边栏分组，每个 Markdown 文件成为其中一个条目。文件名以
`_` 或 `.` 开头的文件会被忽略，可以用来放草稿。
:::

## 接下来

- [Markdown 能力](./markdown.md) —— 渲染器支持的全部语法
- [部署](./deploy.md) —— GitHub Pages、Nginx 等
- [配置参考](/reference/config) —— `config.json` 的每个选项
