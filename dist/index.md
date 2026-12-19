---
layout: home

hero:
  name: LynkDoc
  text: Markdown in, documentation out
  tagline: One Python command turns a folder of Markdown files into a fast, themeable static documentation site. No Node.js, no bundler, no lock-in.
  image:
    src: /logo.png
    alt: LynkDoc
  actions:
    - theme: brand
      text: Get started
      link: /guide/intro
    - theme: alt
      text: View on GitHub
      link: https://github.com/Jitaimei-Studio/LynkDoc

features:
  - icon: ⚡
    title: One command build
    details: Run python main.py and you are done. The output is a plain folder of HTML, CSS and JS files you can drop on any host.
  - icon: 📦
    title: No CDN, no network
    details: Stylesheets, scripts and icons are bundled locally, so the generated site keeps working completely offline.
  - icon: 🌗
    title: Dark mode built in
    details: Follows the system preference, remembers the reader's choice and applies it before the first paint, so there is no flash.
  - icon: 🌐
    title: Multilingual
    details: Keep each language in its own folder. The default locale lives at the root, every other locale under its language code.
  - icon: 🔗
    title: Relative URLs everywhere
    details: Every link is relative, so the site survives any sub directory, GitHub Pages, a CDN or even a USB stick.
  - icon: 🧩
    title: Configuration driven
    details: Navigation, sidebar, footer, outline, theme colour and every button label live in a single config.json.
---

## Why another documentation builder?

Because most static site generators ask you to install a JavaScript toolchain, a
package manager and a few hundred megabytes of dependencies before you can write
a single paragraph.

LynkDoc is an experiment in the opposite direction: **one Python file plus a
handful of small modules**, no build server, no plugin ecosystem to learn. The
Markdown features you expect from VitePress are implemented directly.

```bash
pip install -r requirements.txt
python main.py
```

That is the whole workflow. Open `dist/index.html` and the site is there.
