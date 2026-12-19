---
layout: home

hero:
  name: LynkDoc
  text: 把 Markdown 变成文档站
  tagline: 一条 Python 命令，将 Markdown 文件夹构建成快速、可定制的静态文档站点。无需 Node.js，无需打包器，不锁定任何平台。
  image:
    src: /logo.png
    alt: LynkDoc
  actions:
    - theme: brand
      text: 快速开始
      link: /guide/intro
    - theme: alt
      text: 在 GitHub 查看
      link: https://github.com/Jitaimei-Studio/LynkDoc

features:
  - icon: ⚡
    title: 一条命令构建
    details: 运行 python main.py 即可完成。产物是纯 HTML、CSS、JS 文件夹，放到任意静态托管都能运行。
  - icon: 📦
    title: 不依赖 CDN
    details: 样式、脚本与图标全部本地打包，站点在完全断网的环境下依然正常访问。
  - icon: 🌗
    title: 原生深色模式
    details: 默认跟随系统，同时记住读者的手动选择，在首屏渲染前完成切换，不闪白。
  - icon: 🌐
    title: 多语言
    details: 每种语言独立目录存放，默认语言位于根路径，其他语言以语言代码作为子目录。
  - icon: 🔗
    title: 全站相对路径
    details: 所有链接都是相对地址，可部署到任意二级目录、GitHub Pages、CDN，甚至 U 盘。
  - icon: 🧩
    title: 配置驱动
    details: 导航、侧边栏、页脚、目录、主题色与所有按钮文案，全部由 config.json 控制。
---

## 为什么再造一个文档构建器？

大多数静态站点生成器要求你先安装一套 JavaScript 工具链、包管理器和数百兆
依赖，然后才能写下第一段文字。

LynkDoc 想尝试相反的方向：**一个 Python 入口 + 若干职责清晰的模块**，没有构建
服务，没有需要学习的插件生态。VitePress 里常用的 Markdown 能力都直接实现了。

```bash
pip install -r requirements.txt
python main.py
```

整个工作流就这么多。打开 `dist/index.html`，站点已经在那里了。
