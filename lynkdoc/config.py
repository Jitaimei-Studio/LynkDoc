"""Configuration handling for LynkDoc.

Every behaviour of the generated site is driven by ``config.json``.  The
defaults below describe a complete, working site, so a missing or partial
configuration file never breaks the build.
"""

import copy
import json
import os

# ---------------------------------------------------------------------------
# Default translations for every piece of text the theme renders itself.
# A locale may override any key through ``i18n.locales.<code>.ui`` and the site
# owner may override them globally through the top level ``ui`` object.
# ---------------------------------------------------------------------------
DEFAULT_UI = {
    "en": {
        "search": "Search",
        "searchPlaceholder": "Search docs",
        "searchEmpty": "No results found",
        "searchHint": "Type to start searching",
        "toc": "On this page",
        "editLink": "Edit this page on GitHub",
        "viewMarkdown": "View Markdown",
        "prev": "Previous page",
        "next": "Next page",
        "copy": "Copy code",
        "copied": "Copied",
        "appearance": "Appearance",
        "appearanceAuto": "Auto",
        "appearanceLight": "Light",
        "appearanceDark": "Dark",
        "pageNav": "On this page",
        "menu": "Menu",
        "language": "Change language",
        "skipToContent": "Skip to content",
        "lastUpdated": "Last updated",
        "home": "Home",
        "outline": "On this page",
        "noOutline": "",
        "returnToTop": "Return to top",
        "externalLink": "Opens in a new window",
        "mermaidError": "Diagram could not be rendered",
    },
    "zh-cn": {
        "search": "搜索",
        "searchPlaceholder": "搜索文档",
        "searchEmpty": "没有找到结果",
        "searchHint": "输入关键词开始搜索",
        "toc": "本页目录",
        "editLink": "在 GitHub 上编辑此页面",
        "viewMarkdown": "查看 Markdown",
        "prev": "上一页",
        "next": "下一页",
        "copy": "复制代码",
        "copied": "已复制",
        "appearance": "外观",
        "appearanceAuto": "自动",
        "appearanceLight": "浅色",
        "appearanceDark": "深色",
        "pageNav": "页面导航",
        "menu": "菜单",
        "language": "切换语言",
        "skipToContent": "跳到主要内容",
        "lastUpdated": "最后更新于",
        "home": "首页",
        "outline": "本页目录",
        "noOutline": "",
        "returnToTop": "回到顶部",
        "externalLink": "在新窗口打开",
        "mermaidError": "图表渲染失败",
    },
    "zh-tw": {
        "search": "搜尋",
        "searchPlaceholder": "搜尋文件",
        "searchEmpty": "找不到結果",
        "searchHint": "輸入關鍵字開始搜尋",
        "toc": "本頁目錄",
        "editLink": "在 GitHub 上編輯此頁面",
        "viewMarkdown": "檢視 Markdown",
        "prev": "上一頁",
        "next": "下一頁",
        "copy": "複製程式碼",
        "copied": "已複製",
        "appearance": "外觀",
        "appearanceAuto": "自動",
        "appearanceLight": "淺色",
        "appearanceDark": "深色",
        "pageNav": "頁面導覽",
        "menu": "選單",
        "language": "切換語言",
        "skipToContent": "跳至主要內容",
        "lastUpdated": "最後更新於",
        "home": "首頁",
        "outline": "本頁目錄",
        "noOutline": "",
        "returnToTop": "回到頂端",
        "externalLink": "在新視窗開啟",
        "mermaidError": "圖表渲染失敗",
    },
}

DEFAULTS = {
    # -- site identity ------------------------------------------------------
    "title": "LynkDoc",
    # ":title" is replaced by the page title. Empty means "<page> | <site>".
    "titleTemplate": "",
    "description": "",
    "lang": "en-US",
    # -- input / output -----------------------------------------------------
    "srcDir": "docs",
    "outDir": "dist",
    # files copied but never rendered, relative to srcDir (glob-ish prefixes)
    "srcExclude": ["README.md"],
    # -- behaviour ----------------------------------------------------------
    "appearance": "auto",  # auto | light | dark
    "navSuffixHtml": True,  # keep the .html suffix in generated links
    "copyMarkdown": True,  # show the "View Markdown" action in the doc footer
    "minify": True,  # minify the bundled CSS/JS
    # -- <head> -------------------------------------------------------------
    "head": {
        "favicon": "",  # e.g. "/logo.png" (copied from srcDir) or an absolute URL
        "custom": [],  # raw HTML snippets injected verbatim into every <head>
    },
    # -- theme --------------------------------------------------------------
    "theme": {
        "brand": "#3451b2",
        "brandDark": "#a8b1ff",
        "logo": "",
        "logoDark": "",
        "logoText": "",
        "fontFamily": "",
        "codeLineNumbers": False,
    },
    # -- layout -------------------------------------------------------------
    "nav": [],
    "sidebar": "auto",
    # Auto sidebar scope: "all" lists every folder, "section" only the folder
    # the current page lives in.
    "sidebarScope": "all",
    "aside": True,
    "outline": {"level": [2, 3], "label": ""},
    "docFooter": {"prev": True, "next": True},
    "editLink": {"enabled": True, "text": "", "pattern": ""},
    "lastUpdated": False,
    "footer": {"show": True, "message": "", "copyright": ""},
    "search": {"enabled": True, "placeholder": ""},
    "github": {
        "enabled": False,
        "repo": "",
        "branch": "main",
        "navButton": True,
    },
    # -- i18n ---------------------------------------------------------------
    "i18n": {
        "enabled": False,
        "defaultLocale": "en",
        # code -> { label, lang, title, description, nav, sidebar, footer, ui, theme }
        "locales": {},
    },
    # -- markdown -----------------------------------------------------------
    "markdown": {
        "emoji": True,
        "externalLinksNewTab": True,
        "lineNumbers": False,
    },
    # -- free form text overrides ------------------------------------------
    "ui": {},
}


def deep_merge(base, override):
    """Recursively merge ``override`` into a copy of ``base``."""
    if not isinstance(override, dict):
        return copy.deepcopy(override) if override is not None else copy.deepcopy(base)
    result = copy.deepcopy(base) if isinstance(base, dict) else {}
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _as_bool(value, fallback):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("1", "true", "yes", "on"):
            return True
        if lowered in ("0", "false", "no", "off"):
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    return fallback


def _as_list(value, fallback):
    if isinstance(value, list):
        return value
    if value is None:
        return fallback
    return [value]


def _as_dict(value, fallback):
    if isinstance(value, dict):
        return value
    return fallback


def load_config(path):
    """Read ``config.json`` and merge it on top of :data:`DEFAULTS`."""
    raw = {}
    if path and os.path.isfile(path):
        with open(path, "r", encoding="utf-8-sig") as handle:
            text = handle.read().strip()
        if text:
            try:
                raw = json.loads(text)
            except ValueError as exc:
                raise SystemExit(
                    "Failed to parse %s: %s" % (path, exc)
                )
        if not isinstance(raw, dict):
            raise SystemExit("Failed to parse %s: root value must be an object" % path)
    return normalize(deep_merge(DEFAULTS, raw))


def normalize(cfg):
    """Coerce loosely typed user input into the shapes the builder expects."""
    cfg = dict(cfg)

    cfg["title"] = str(cfg.get("title") or "LynkDoc")
    cfg["description"] = str(cfg.get("description") or "")
    cfg["lang"] = str(cfg.get("lang") or "en-US")
    cfg["srcDir"] = str(cfg.get("srcDir") or "docs")
    cfg["outDir"] = str(cfg.get("outDir") or "dist")
    cfg["srcExclude"] = [str(item) for item in _as_list(cfg.get("srcExclude"), [])]

    appearance = str(cfg.get("appearance") or "auto").lower()
    cfg["appearance"] = appearance if appearance in ("auto", "light", "dark") else "auto"
    cfg["navSuffixHtml"] = _as_bool(cfg.get("navSuffixHtml"), True)
    cfg["copyMarkdown"] = _as_bool(cfg.get("copyMarkdown"), True)
    cfg["minify"] = _as_bool(cfg.get("minify"), True)

    # ``head`` accepts either the object form or a plain list of snippets.
    head = cfg.get("head")
    if isinstance(head, list):
        head = {"favicon": "", "custom": head}
    head = _as_dict(head, {})
    cfg["head"] = {
        "favicon": str(head.get("favicon") or ""),
        "custom": [str(item) for item in _as_list(head.get("custom"), [])],
    }

    theme = _as_dict(cfg.get("theme"), {})
    cfg["theme"] = {
        "brand": str(theme.get("brand") or "#3451b2"),
        "brandDark": str(theme.get("brandDark") or "#a8b1ff"),
        "logo": str(theme.get("logo") or ""),
        "logoDark": str(theme.get("logoDark") or ""),
        "logoText": str(theme.get("logoText") or ""),
        "fontFamily": str(theme.get("fontFamily") or ""),
        "codeLineNumbers": _as_bool(
            theme.get(
                "codeLineNumbers",
                _as_dict(cfg.get("markdown"), {}).get("lineNumbers"),
            ),
            False,
        ),
    }

    nav = cfg.get("nav")
    cfg["nav"] = normalize_nav(nav)

    sidebar = cfg.get("sidebar", "auto")
    if sidebar is None or sidebar is True:
        sidebar = "auto"
    if sidebar is False:
        sidebar = []
    cfg["sidebar"] = sidebar

    scope = str(cfg.get("sidebarScope") or "all").lower()
    cfg["sidebarScope"] = scope if scope in ("all", "section") else "all"

    cfg["aside"] = _as_bool(cfg.get("aside"), True)

    outline = _as_dict(cfg.get("outline"), {})
    levels = outline.get("level", [2, 3])
    if not isinstance(levels, list):
        levels = [2, 3]
    levels = [int(level) for level in levels if isinstance(level, (int, float))
              and 1 <= int(level) <= 6]
    cfg["outline"] = {
        "level": levels or [2, 3],
        "label": str(outline.get("label") or ""),
    }

    footer = _as_dict(cfg.get("footer"), {})
    cfg["footer"] = {
        "show": _as_bool(footer.get("show"), True),
        "message": str(footer.get("message") or ""),
        "copyright": str(footer.get("copyright") or ""),
    }

    doc_footer = _as_dict(cfg.get("docFooter"), {})
    cfg["docFooter"] = {
        "prev": _as_bool(doc_footer.get("prev"), True),
        "next": _as_bool(doc_footer.get("next"), True),
    }

    edit_link = _as_dict(cfg.get("editLink"), {})
    cfg["editLink"] = {
        "enabled": _as_bool(edit_link.get("enabled"), True),
        "text": str(edit_link.get("text") or ""),
        "pattern": str(edit_link.get("pattern") or ""),
    }

    cfg["lastUpdated"] = _as_bool(cfg.get("lastUpdated"), False)
    cfg["search"] = {
        "enabled": _as_bool(_as_dict(cfg.get("search"), {}).get("enabled"), True),
        "placeholder": str(_as_dict(cfg.get("search"), {}).get("placeholder") or ""),
    }

    # ``github`` accepts `true`/`false` for a quick toggle as well.
    github = cfg.get("github")
    if isinstance(github, bool):
        github = {"enabled": github}
    github = _as_dict(github, {})
    cfg["github"] = {
        "enabled": _as_bool(github.get("enabled"), False),
        "repo": str(github.get("repo") or "").strip().strip("/"),
        "branch": str(github.get("branch") or "main"),
        "navButton": _as_bool(github.get("navButton"), True),
    }

    i18n = _as_dict(cfg.get("i18n"), {})
    locales = _as_dict(i18n.get("locales"), {})
    cfg["i18n"] = {
        "enabled": _as_bool(i18n.get("enabled"), False),
        "defaultLocale": str(i18n.get("defaultLocale") or "en"),
        "locales": {str(code): _as_dict(value, {}) for code, value in locales.items()},
    }

    markdown_cfg = _as_dict(cfg.get("markdown"), {})
    cfg["markdown"] = {
        "emoji": _as_bool(markdown_cfg.get("emoji"), True),
        "externalLinksNewTab": _as_bool(markdown_cfg.get("externalLinksNewTab"), True),
        "lineNumbers": _as_bool(markdown_cfg.get("lineNumbers"), False),
    }

    cfg["ui"] = _as_dict(cfg.get("ui"), {})

    return cfg


def normalize_nav(nav):
    """Normalise a nav array into ``[{text, link, items, activeMatch}]``."""
    items = []
    for entry in _as_list(nav, []):
        if not isinstance(entry, dict):
            if isinstance(entry, str):
                items.append({"text": entry, "link": "/" + entry.strip("/")})
            continue
        item = {
            "text": str(entry.get("text") or ""),
            "link": str(entry.get("link") or ""),
            "activeMatch": str(entry.get("activeMatch") or ""),
            "items": normalize_nav(entry.get("items") or []),
        }
        if not item["text"] and not item["items"]:
            continue
        items.append(item)
    return items


def ui_strings(cfg, locale_code):
    """Resolve the UI strings for ``locale_code`` (config > builtin > english)."""
    base = dict(DEFAULT_UI.get("en", {}))
    key = (locale_code or "").lower()
    if key in DEFAULT_UI:
        base.update(DEFAULT_UI[key])
    else:
        # Accept more specific codes such as "zh-CN" or "zh-cn-extra".
        for code, strings in DEFAULT_UI.items():
            if key.startswith(code) or code.startswith(key):
                base.update(strings)
                break
    locale_cfg = cfg.get("i18n", {}).get("locales", {}).get(locale_code, {})
    base.update(_as_dict(locale_cfg.get("ui"), {}))
    base.update(_as_dict(cfg.get("ui"), {}))
    return base
