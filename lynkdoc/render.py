"""HTML page templates.

Every string produced here is plain HTML 5 with relative URLs, so the output
can be dropped into any sub directory of any static host.
"""

import json
import os
import posixpath
import re
import shutil

from . import ASSETS_DIR, __version__
from .site import LinkResolver, encode_url, output_href

# ---------------------------------------------------------------------------
# Inline SVG icons (kept inline so the site works fully offline)
# ---------------------------------------------------------------------------
ICONS = {
    "search": '<svg class="vp-icon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">'
              '<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
              'd="m21 21-4.5-4.5M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0Z"/></svg>',
    "moon": '<svg class="vp-icon vp-icon-moon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">'
            '<path fill="currentColor" d="M12.1 2a9.9 9.9 0 1 0 9.9 9.9c0-.4 0-.8-.1-1.2a.6.6 0 0 0-1-.3 '
            '8 8 0 0 1-10.7-10 .6.6 0 0 0-.8-.8A10 10 0 0 0 12.1 2Z"/></svg>',
    "sun": '<svg class="vp-icon vp-icon-sun" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">'
           '<path fill="currentColor" d="M12 17a5 5 0 1 1 0-10 5 5 0 0 1 0 10Zm0-14a1 1 0 0 1 1 1v1.5a1 1 0 0 1-2 0V4a1 1 0 0 1 1-1Zm0 15.5a1 1 0 0 1 1 1V21a1 1 0 0 1-2 0v-1.5a1 1 0 0 1 1-1ZM3 12a1 1 0 0 1 1-1h1.5a1 1 0 0 1 0 2H4a1 1 0 0 1-1-1Zm15.5 0a1 1 0 0 1 1-1H21a1 1 0 0 1 0 2h-1.5a1 1 0 0 1-1-1ZM5.6 5.6a1 1 0 0 1 1.4 0l1 1a1 1 0 1 1-1.4 1.5l-1-1a1 1 0 0 1 0-1.5Zm10.4 10.4a1 1 0 0 1 1.4 0l1 1a1 1 0 0 1-1.4 1.4l-1-1a1 1 0 0 1 0-1.4Zm2.4-10.4a1 1 0 0 1 0 1.4l-1 1a1 1 0 0 1-1.4-1.4l1-1a1 1 0 0 1 1.4 0ZM8 16a1 1 0 0 1 0 1.4l-1 1a1 1 0 0 1-1.4-1.4l1-1A1 1 0 0 1 8 16Z"/></svg>',
    "github": '<svg class="vp-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">'
              '<path fill="currentColor" d="M12 .3a12 12 0 0 0-3.8 23.4c.6.1.8-.3.8-.6v-2c-3.3.7-4-1.6-4-1.6'
              '-.6-1.4-1.4-1.8-1.4-1.8-1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1 1.8 2.8 1.3 3.5 1'
              ' 0-.8.4-1.3.8-1.6-2.7-.3-5.5-1.3-5.5-6 0-1.2.5-2.3 1.3-3.1-.1-.4-.5-1.6.1-3.2 0 0 1-.3 3.3 1.2a11.5 11.5 0 0 1 6 0C17.3 4.7 18.3 5 18.3 5c.6 1.6.2 2.8.1 3.2.8.8 1.3 1.9 1.3 3.2 0 4.6-2.9 5.6-5.6 5.9.5.4.9 1.1.9 2.2v3.3c0 .3.2.7.8.6A12 12 0 0 0 12 .3Z"/></svg>',
    "chevron": '<svg class="vp-icon vp-chevron" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">'
               '<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
               'stroke-linejoin="round" d="m6 9 6 6 6-6"/></svg>',
    "external": '<svg class="vp-icon vp-external" viewBox="0 0 24 24" width="12" height="12" aria-hidden="true">'
                '<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                'd="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>',
    "menu": '<svg class="vp-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">'
            '<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            'd="M4 7h16M4 12h16M4 17h16"/></svg>',
    "close": '<svg class="vp-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">'
             '<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
             'd="M6 6l12 12M18 6L6 18"/></svg>',
    "list": '<svg class="vp-icon" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">'
            '<path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            'd="M9 6h11M9 12h11M9 18h11M4.5 6h.01M4.5 12h.01M4.5 18h.01"/></svg>',
    "contrast": '<svg class="vp-icon vp-icon-contrast" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">'
                '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/>'
                '<path fill="currentColor" d="M12 3a9 9 0 0 1 0 18Z"/></svg>',
    "globe": '<svg class="vp-icon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">'
             '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/>'
             '<path fill="none" stroke="currentColor" stroke-width="1.8" '
             'd="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3Z"/></svg>',
    "markdown": '<svg class="vp-icon" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">'
                '<rect x="2.5" y="5" width="19" height="14" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.6"/>'
                '<path fill="currentColor" d="M6 15V9h1.7l1.8 2.4L11.3 9H13v6h-1.6v-3.4l-1.7 2.2-1.7-2.2V15H6Zm9.9 0-2.4-3h1.6V9h1.6v3h1.6l-2.4 3Z"/></svg>',
    "edit": '<svg class="vp-icon" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">'
            '<path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" '
            'd="M4 20h4L20 8l-4-4L4 16v4Zm10-14 4 4"/></svg>',
}

_SEARCH_ICON = ICONS["search"]


def esc(value):
    return (
        str(value if value is not None else "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _json(data):
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def _is_absolute_url(url):
    return bool(re.match(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)", url or ""))


def asset_href(site, page, path):
    """Resolve a config level asset path (logo, favicon) for one page."""
    if not path:
        return ""
    if _is_absolute_url(path):
        return path
    if path.startswith("/"):
        resolver = LinkResolver(site, page)
        return resolver.resolve(path, "asset")
    return encode_url(posixpath.join(page.base, path))


# ---------------------------------------------------------------------------
# Page title / head
# ---------------------------------------------------------------------------

def page_title(cfg, page):
    if page.layout == "home":
        return cfg["title"]
    template = (cfg.get("titleTemplate") or "").strip()
    if not template:
        if page.title and page.title != cfg["title"]:
            return "%s | %s" % (page.title, cfg["title"])
        return page.title or cfg["title"]
    if ":title" in template:
        return template.replace(":title", page.title).strip() or page.title
    return template


def build_head(site, page):
    cfg = page.locale.cfg
    title = page_title(cfg, page)
    description = page.description or cfg.get("description") or ""
    parts = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>%s</title>" % esc(title),
    ]
    if description:
        parts.append('<meta name="description" content="%s">' % esc(description))
    parts.append('<meta name="generator" content="LynkDoc %s">' % esc(__version__))

    favicon = cfg["head"].get("favicon")
    if favicon:
        href = asset_href(site, page, favicon)
        if _is_absolute_url(href):
            parts.append('<link rel="icon" href="%s">' % esc(href))
        else:
            parts.append(
                '<link rel="icon" href="%s">' % esc(href)
            )
            if not href.lower().endswith(".svg"):
                parts.append('<link rel="apple-touch-icon" href="%s">' % esc(href))

    for snippet in cfg["head"].get("custom") or []:
        parts.append(snippet)

    # KaTeX stylesheet loads first so style.css can fine-tune the output.
    if getattr(page, "has_math", False):
        parts.append(
            '<link rel="stylesheet" href="%sassets/katex/katex.min.css">' % esc(page.base)
        )
    parts.append('<link rel="stylesheet" href="%sassets/style.css">' % esc(page.base))
    parts.append("<script>%s</script>" % _theme_bootstrap(cfg))
    return "\n".join(parts)


def _theme_bootstrap(cfg):
    """Inline script that applies the colour scheme before the first paint."""
    appearance = cfg.get("appearance", "auto")
    return (
        "(function(){var d=document.documentElement;"
        "var m=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches;"
        "var s=null;try{s=localStorage.getItem('lynkdoc-appearance');}catch(e){}"
        "if(s!=='light'&&s!=='dark'&&s!=='auto'){s='%s';}"
        "var dark=s==='dark'||(s==='auto'&&m);"
        "d.className=dark?'dark':'light';"
        "d.setAttribute('data-appearance',s);"
        "d.style.colorScheme=dark?'dark':'light';})();"
        % appearance
    )


# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------

def _nav_href(site, page, route):
    """Turn a site route into the relative URL of the built page."""
    if _is_absolute_url(route):
        return route
    if not route:
        return ""
    anchor = ""
    if "#" in route:
        route, _, anchor = route.partition("#")
        anchor = "#" + anchor
    if route.endswith(".md"):
        route = route[:-3]
        if route.endswith("/index"):
            route = route[: -len("index")]
    elif route.endswith(".html"):
        route = route[:-5]
        if route.endswith("/index"):
            route = route[: -len("index")]
    target = route + "index.html" if route.endswith("/") else route + ".html"
    return output_href(
        page.dir_route.strip("/"), target.lstrip("/"), site.cfg["navSuffixHtml"]
    ) + anchor


def _nav_active(item, page):
    route = page.route
    if item.get("activeMatch"):
        try:
            if re.search(item["activeMatch"], route):
                return True
        except re.error:
            return False
        # Patterns are usually written without the locale prefix.
        try:
            return re.search(item["activeMatch"], page.local_route) is not None
        except re.error:
            return False
    link = item.get("link") or ""
    if not link or _is_absolute_url(link):
        return False
    if link == "/":
        return route == "/" or route.endswith("/index")
    return route == link or route.startswith(link.rstrip("/") + "/")


def build_nav(site, page, outline_html="", has_sidebar=False):
    """Header row one, local navigation row two, plus the mobile drawers."""
    locale = page.locale
    cfg = locale.cfg
    ui = locale.ui
    items = site.nav_for(locale)

    out = ['<header class="vp-header">']

    # ---- Row 1: brand, navigation, actions ------------------------------
    out.append('<div class="vp-nav"><div class="vp-nav-inner">')
    out.append(_brand_html(site, page))
    out.append('<div class="vp-nav-right">')

    out.append('<nav class="vp-nav-menu" aria-label="%s">' % esc(ui["menu"]))
    for item in items:
        out.append(_nav_item_html(site, page, item, 0))
    out.append("</nav>")

    out.append('<div class="vp-nav-actions">')
    if cfg["search"]["enabled"]:
        placeholder = cfg["search"].get("placeholder") or ui["searchPlaceholder"]
        out.append(
            '<button class="vp-search-button" type="button" data-search-open '
            'aria-label="%s" title="%s">%s<span class="vp-search-label">%s</span>'
            '<span class="vp-search-keys"><kbd>Ctrl</kbd><kbd>K</kbd></span></button>'
            % (esc(ui["search"]), esc(placeholder), _SEARCH_ICON, esc(ui["search"]))
        )

    out.append(_appearance_control(site, page))

    github = cfg["github"]
    if github["enabled"] and github["repo"] and github["navButton"]:
        out.append(
            '<a class="vp-social-link" href="https://github.com/%s" target="_blank" '
            'rel="noopener noreferrer" aria-label="GitHub" title="GitHub">%s</a>'
            % (esc(github["repo"]), ICONS["github"])
        )

    if len(site.locales) > 1:
        out.append(_language_menu(site, page))

    out.append(
        '<button class="vp-menu-button" type="button" data-drawer="nav" '
        'aria-label="%s" aria-expanded="false" aria-controls="vp-drawer-nav">'
        '<span class="vp-menu-icon vp-menu-open">%s</span>'
        '<span class="vp-menu-icon vp-menu-close">%s</span></button>'
        % (esc(ui["menu"]), ICONS["menu"], ICONS["close"])
    )
    out.append("</div>")  # actions
    out.append("</div>")  # right
    out.append("</div></div>")  # inner, nav
    out.append("</header>")

    # ---- Row 2: local navigation, inside the content column -------------
    if outline_html or has_sidebar:
        out.append('<div class="vp-local-nav"><div class="vp-local-nav-inner">')
        if has_sidebar:
            out.append(
                '<button class="vp-local-link vp-local-menu" type="button" '
                'data-drawer="sidebar" aria-expanded="false" aria-controls="vp-drawer-sidebar">'
                "%s<span>%s</span></button>" % (ICONS["menu"], esc(ui["menu"]))
            )
        if outline_html:
            out.append(
                '<button class="vp-local-link vp-local-outline" type="button" '
                'data-outline-toggle aria-expanded="false" aria-controls="vp-outline-panel">'
                "%s<span>%s</span></button>" % (ICONS["list"], esc(ui["pageNav"]))
            )
        out.append("</div>")
        if outline_html:
            out.append(
                '<div class="vp-outline-panel" id="vp-outline-panel" aria-hidden="true">%s</div>'
                % outline_html
            )
        out.append("</div>")

    out.append(_drawers_html(site, page, has_sidebar))
    return "".join(out)


def _brand_html(site, page):
    cfg = page.locale.cfg
    logo = cfg["theme"].get("logo") or ""
    logo_dark = cfg["theme"].get("logoDark") or ""
    logo_text = cfg["theme"].get("logoText") or ""

    out = ['<a class="vp-nav-brand" href="%s">' % esc(_nav_href(site, page, site.home_route(page.locale)))]
    if logo:
        if logo_dark:
            out.append(
                '<img class="vp-nav-logo vp-logo-light" src="%s" alt="%s">'
                % (esc(asset_href(site, page, logo)), esc(cfg["title"]))
            )
            out.append(
                '<img class="vp-nav-logo vp-logo-dark" src="%s" alt="%s">'
                % (esc(asset_href(site, page, logo_dark)), esc(cfg["title"]))
            )
        else:
            out.append(
                '<img class="vp-nav-logo" src="%s" alt="%s">'
                % (esc(asset_href(site, page, logo)), esc(cfg["title"]))
            )
    if logo_text:
        out.append('<span class="vp-nav-title">%s</span>' % esc(logo_text))
    elif not logo:
        out.append('<span class="vp-nav-title">%s</span>' % esc(cfg["title"]))
    out.append("</a>")
    return "".join(out)


def _appearance_control(site, page):
    """Icon button that opens the auto / light / dark picker."""
    ui = page.locale.ui
    return (
        '<div class="vp-nav-item vp-appearance-item" data-dropdown>'
        '<button class="vp-appearance" type="button" aria-haspopup="true" aria-expanded="false" '
        'aria-label="%s" title="%s">'
        '%s%s%s</button>'
        '<div class="vp-dropdown vp-appearance-menu">%s</div>'
        "</div>"
        % (
            esc(ui["appearance"]),
            esc(ui["appearance"]),
            '<span class="vp-appearance-icon" data-mode="auto">%s</span>' % ICONS["contrast"],
            '<span class="vp-appearance-icon" data-mode="light">%s</span>' % ICONS["sun"],
            '<span class="vp-appearance-icon" data-mode="dark">%s</span>' % ICONS["moon"],
            _appearance_options(site, page),
        )
    )


def _appearance_options(site, page):
    ui = page.locale.ui
    options = (
        ("auto", ui["appearanceAuto"], ICONS["contrast"]),
        ("light", ui["appearanceLight"], ICONS["sun"]),
        ("dark", ui["appearanceDark"], ICONS["moon"]),
    )
    out = []
    for mode, label, icon in options:
        out.append(
            '<button class="vp-appearance-option" type="button" data-appearance-set="%s">'
            "%s<span>%s</span></button>" % (mode, icon, esc(label))
        )
    return "".join(out)


def _theme_switch(site, page):
    """Compact three way switch used inside the mobile menu."""
    ui = page.locale.ui
    options = (
        ("auto", ui["appearanceAuto"], ICONS["contrast"]),
        ("light", ui["appearanceLight"], ICONS["sun"]),
        ("dark", ui["appearanceDark"], ICONS["moon"]),
    )
    out = ['<div class="vp-theme-switch" role="group" aria-label="%s">' % esc(ui["appearance"])]
    for mode, label, icon in options:
        out.append(
            '<button class="vp-theme-option" type="button" data-appearance-set="%s" '
            'title="%s" aria-label="%s">%s</button>' % (mode, esc(label), esc(label), icon)
        )
    out.append("</div>")
    return "".join(out)


def _drawers_html(site, page, has_sidebar):
    """Mobile drawers: navigation drops down from the header, sidebar slides in."""
    locale = page.locale
    ui = locale.ui
    cfg = locale.cfg
    out = ['<div class="vp-backdrop" data-drawer-close></div>']

    # -- navigation drawer (hamburger in the top right) -------------------
    out.append(
        '<div class="vp-drawer vp-drawer-nav" id="vp-drawer-nav" aria-hidden="true">'
        '<div class="vp-drawer-panel"><div class="vp-drawer-content vp-nav-drawer">'
    )

    out.append('<div class="vp-nav-drawer-links">')
    for item in site.nav_for(locale):
        if item.get("items"):
            out.append('<div class="vp-nav-drawer-group" data-accordion>')
            out.append(
                '<button class="vp-nav-drawer-row vp-nav-drawer-toggle" type="button" '
                'aria-expanded="false"><span>%s</span>%s</button>'
                % (esc(item["text"]), ICONS["chevron"])
            )
            out.append('<div class="vp-nav-drawer-body">')
            for child in item["items"]:
                if child.get("items"):
                    for grand in child["items"]:
                        out.append(_drawer_link(site, page, grand))
                else:
                    out.append(_drawer_link(site, page, child))
            out.append("</div></div>")
        elif item.get("link"):
            out.append(_drawer_link(site, page, item, " vp-nav-drawer-strong"))
    out.append("</div>")

    out.append(
        '<div class="vp-nav-drawer-row vp-nav-drawer-theme">'
        '<span>%s</span>%s</div>' % (esc(ui["appearance"]), _theme_switch(site, page))
    )

    if len(site.locales) > 1:
        out.append('<div class="vp-nav-drawer-group" data-accordion>')
        out.append(
            '<button class="vp-nav-drawer-row vp-nav-drawer-toggle" type="button" '
            'aria-expanded="false"><span class="vp-nav-drawer-lang">%s%s</span>%s</button>'
            % (ICONS["globe"], esc(locale.label), ICONS["chevron"])
        )
        out.append('<div class="vp-nav-drawer-body">')
        for other in site.locales:
            target = site.page_for_route(other.url_prefix + page.local_route)
            target_route = target.route if target else (
                other.url_prefix + "/" if other.url_prefix else "/"
            )
            active = " is-active" if other.code == locale.code else ""
            out.append(
                '<a class="vp-drawer-link%s" href="%s" hreflang="%s">%s</a>'
                % (active, esc(_nav_href(site, page, target_route)), esc(other.lang), esc(other.label))
            )
        out.append("</div></div>")

    github = cfg["github"]
    if github["enabled"] and github["repo"]:
        out.append(
            '<a class="vp-nav-drawer-github" href="https://github.com/%s" target="_blank" '
            'rel="noopener noreferrer" aria-label="GitHub" title="GitHub">%s</a>'
            % (esc(github["repo"]), ICONS["github"])
        )

    out.append("</div></div></div>")

    # -- sidebar drawer (menu button in the second row) -------------------
    groups = site.sidebar_for(page) if has_sidebar else []
    if groups:
        out.append(
            '<div class="vp-drawer vp-drawer-sidebar" id="vp-drawer-sidebar" aria-hidden="true">'
            '<div class="vp-drawer-panel"><div class="vp-drawer-content">'
            "%s</div></div></div>" % render_sidebar_groups(site, page, groups, mobile=True)
        )
    return "".join(out)


def _drawer_link(site, page, item, extra_class=""):
    active = " is-active" if _nav_active(item, page) else ""
    href = _nav_href(site, page, item.get("link") or "")
    external = ""
    if _is_absolute_url(item.get("link") or ""):
        external = ' target="_blank" rel="noopener noreferrer"'
    return '<a class="vp-drawer-link%s%s" href="%s"%s>%s</a>' % (
        extra_class,
        active,
        esc(href),
        external,
        esc(item["text"]),
    )


def _nav_item_html(site, page, item, depth):
    text = esc(item["text"])
    children = item.get("items") or []
    active = " is-active" if _nav_active(item, page) and not children else ""
    if not children:
        href = _nav_href(site, page, item.get("link") or "")
        external = ' target="_blank" rel="noopener noreferrer"' if _is_absolute_url(item.get("link") or "") else ""
        return '<a class="vp-nav-link%s" href="%s"%s>%s</a>' % (
            active, esc(href), external, text
        )

    out = ['<div class="vp-nav-item has-dropdown" data-dropdown>']
    trigger = '<button class="vp-nav-link" type="button" aria-expanded="false">%s%s</button>' % (
        text, ICONS["chevron"]
    )
    if item.get("link"):
        trigger = '<a class="vp-nav-link" href="%s">%s%s</a>' % (
            esc(_nav_href(site, page, item.get("link"))), text, ICONS["chevron"]
        )
    out.append(trigger)
    out.append('<div class="vp-dropdown">')
    for child in children:
        if child.get("items"):
            out.append('<div class="vp-dropdown-group">')
            if child.get("text"):
                out.append(
                    '<p class="vp-dropdown-title">%s</p>' % esc(child["text"])
                )
            for grand in child["items"]:
                out.append(_dropdown_link(site, page, grand))
            out.append("</div>")
        else:
            out.append(_dropdown_link(site, page, child))
    out.append("</div></div>")
    return "".join(out)


def _dropdown_link(site, page, item):
    href = _nav_href(site, page, item.get("link") or "")
    active = " is-active" if _nav_active(item, page) else ""
    return '<a class="vp-dropdown-link%s" href="%s">%s</a>' % (
        active, esc(href), esc(item["text"])
    )


def _language_menu(site, page):
    locale = page.locale
    ui = locale.ui
    out = ['<div class="vp-nav-item vp-lang" data-dropdown>']
    out.append(
        '<button class="vp-nav-link vp-lang-button" type="button" aria-haspopup="true" '
        'aria-expanded="false" aria-label="%s">%s%s</button>'
        % (esc(ui["language"]), esc(locale.label), ICONS["chevron"])
    )
    out.append('<div class="vp-dropdown vp-lang-dropdown">')
    for other in site.locales:
        target = site.page_for_route(other.url_prefix + page.local_route)
        if target is None:
            target_route = other.url_prefix + "/" if other.url_prefix else "/"
        else:
            target_route = target.route
        active = " is-active" if other.code == locale.code else ""
        out.append(
            '<a class="vp-dropdown-link%s" href="%s" hreflang="%s">%s</a>'
            % (active, esc(_nav_href(site, page, target_route)), esc(other.lang), esc(other.label))
        )
    out.append("</div></div>")
    return "".join(out)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def render_sidebar_groups(site, page, groups, mobile=False):
    out = ['<nav class="vp-sidebar-nav" aria-label="%s">' % esc(page.locale.ui["menu"])]
    for group in groups:
        out.append(_sidebar_group(site, page, group, 0, mobile))
    out.append("</nav>")
    return "".join(out)


def _sidebar_group(site, page, group, depth, mobile):
    items = group.get("items") or []
    if not items:
        return ""
    has_children = any(item.get("items") for item in items)
    title = group.get("text") or ""
    active = _group_active(group, page)

    out = ['<div class="vp-sidebar-group%s">' % (" is-active" if active else "")]
    if title:
        collapsible = bool(items) and (
            has_children or group.get("link") or group.get("collapsible")
        )
        if collapsible:
            out.append(
                '<button class="vp-sidebar-group-title" type="button" aria-expanded="%s" '
                'data-collapse>%s%s</button>'
                % ("false" if group.get("collapsed") else "true", esc(title), ICONS["chevron"])
            )
        else:
            out.append('<p class="vp-sidebar-group-title">%s</p>' % esc(title))
    out.append('<div class="vp-sidebar-items">')
    for item in items:
        out.append(_sidebar_item(site, page, item, depth + 1))
    out.append("</div></div>")
    return "".join(out)


def _sidebar_item(site, page, item, depth):
    children = item.get("items") or []
    active = item.get("link") == page.route
    classes = ["vp-sidebar-item", "level-%d" % depth]
    if active:
        classes.append("is-active")
    if children:
        classes.append("has-children")

    out = ['<div class="%s">' % " ".join(classes)]
    link = item.get("link") or ""
    if link:
        href = _nav_href(site, page, link)
        out.append(
            '<a class="vp-sidebar-link%s" href="%s">%s</a>'
            % (" is-active" if active else "", esc(href), esc(item["text"]))
        )
    else:
        out.append(
            '<p class="vp-sidebar-text">%s</p>' % esc(item["text"])
        )

    if children:
        expanded = "false" if item.get("collapsed") else "true"
        out.append(
            '<button class="vp-sidebar-toggle" type="button" aria-expanded="%s" '
            'data-collapse aria-label="%s">%s</button>' % (expanded, esc(item["text"]), ICONS["chevron"])
        )
        out.append('<div class="vp-sidebar-children">')
        for child in children:
            out.append(_sidebar_item(site, page, child, depth + 1))
        out.append("</div>")
    out.append("</div>")
    return "".join(out)


def _group_active(group, page):
    if group.get("link") == page.route:
        return True
    for item in group.get("items") or []:
        if item.get("link") == page.route:
            return True
        if _group_active(item, page):
            return True
    return False


# ---------------------------------------------------------------------------
# Outline ("On this page")
# ---------------------------------------------------------------------------

def _prune_outline(nodes, levels):
    result = []
    for node in nodes or []:
        children = _prune_outline(node.get("children") or [], levels)
        if int(node.get("level", 2)) in levels:
            item = dict(node)
            item["children"] = children
            result.append(item)
        else:
            result.extend(children)
    return result


def build_outline(page):
    cfg = page.locale.cfg
    levels = cfg["outline"].get("level") or [2, 3]
    nodes = _prune_outline(page.toc, set(int(level) for level in levels))
    if not nodes:
        return ""

    def render(items, top=False):
        parts = ['<ul class="vp-outline-list%s">' % (" is-top" if top else "")]
        for item in items:
            parts.append(
                '<li><a class="vp-outline-link level-%d" href="#%s">%s</a>'
                % (
                    int(item.get("level", 2)),
                    esc(item.get("id", "")),
                    esc(item.get("name", "")),
                )
            )
            children = item.get("children") or []
            if children:
                parts.append(render(children))
            parts.append("</li>")
        parts.append("</ul>")
        return "".join(parts)

    label = cfg["outline"].get("label") or page.locale.ui["toc"]
    return (
        '<div class="vp-outline">'
        '<div class="vp-outline-title">%s</div>%s</div>' % (esc(label), render(nodes, True))
    )


# ---------------------------------------------------------------------------
# Doc footer / page footer
# ---------------------------------------------------------------------------

def build_doc_footer(site, page):
    cfg = page.locale.cfg
    ui = page.locale.ui
    out = []

    edit_url = site.edit_url(page) if cfg["editLink"]["enabled"] or cfg["github"]["enabled"] else ""
    show_md = cfg.get("copyMarkdown") and page.layout != "home"
    if edit_url or show_md:
        out.append('<div class="vp-doc-actions">')
        if edit_url:
            text = cfg["editLink"].get("text") or ui["editLink"]
            out.append(
                '<a class="vp-edit-link" href="%s" target="_blank" rel="noopener noreferrer">'
                "%s<span>%s</span></a>" % (esc(edit_url), ICONS["edit"], esc(text))
            )
        if show_md:
            out.append(
                '<a class="vp-md-link" href="%s">%s<span>%s</span></a>'
                % (esc(site.markdown_url(page)), ICONS["markdown"], esc(ui["viewMarkdown"]))
            )
        out.append("</div>")

    if cfg.get("lastUpdated") and page.frontmatter.get("lastUpdated") is not False:
        stamp = os.path.getmtime(page.src_path)
        out.append(
            '<p class="vp-last-updated">%s <time datetime="%s">%s</time></p>'
            % (
                esc(ui["lastUpdated"]),
                esc(_iso_date(stamp)),
                esc(_human_date(stamp)),
            )
        )

    prev, following = site.prev_next(page)
    if cfg["docFooter"]["prev"] and cfg["docFooter"]["next"] and (prev or following):
        out.append('<nav class="vp-prev-next" aria-label="%s">' % esc(ui["prev"]))
        if prev:
            out.append(
                '<a class="vp-pn vp-pn-prev" href="%s"><span class="vp-pn-label">%s</span>'
                '<span class="vp-pn-title">%s</span></a>'
                % (esc(_nav_href(site, page, prev["link"])), esc(ui["prev"]), esc(prev["text"]))
            )
        else:
            out.append('<span class="vp-pn vp-pn-empty"></span>')
        if following:
            out.append(
                '<a class="vp-pn vp-pn-next" href="%s"><span class="vp-pn-label">%s</span>'
                '<span class="vp-pn-title">%s</span></a>'
                % (esc(_nav_href(site, page, following["link"])), esc(ui["next"]), esc(following["text"]))
            )
        out.append("</nav>")

    if not out:
        return ""
    return '<footer class="vp-doc-footer">%s</footer>' % "".join(out)


def _iso_date(timestamp):
    import datetime

    return datetime.datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d")


def _human_date(timestamp):
    import datetime

    value = datetime.datetime.fromtimestamp(timestamp)
    return value.strftime("%Y-%m-%d")


def build_footer(site, page):
    cfg = page.locale.cfg
    footer = cfg["footer"]
    if not footer.get("show"):
        return ""
    message = footer.get("message") or ""
    copyright_text = footer.get("copyright") or ""
    if not message and not copyright_text:
        return ""
    out = ['<footer class="vp-footer"><div class="vp-footer-inner">']
    if message:
        out.append('<p class="vp-footer-message">%s</p>' % message)
    if copyright_text:
        out.append('<p class="vp-footer-copyright">%s</p>' % copyright_text)
    out.append("</div></footer>")
    return "".join(out)


# ---------------------------------------------------------------------------
# Home layout
# ---------------------------------------------------------------------------

def build_home(site, page):
    fm = page.frontmatter
    hero = fm.get("hero") or {}
    features = fm.get("features") or []
    out = ['<div class="vp-home">']

    if hero:
        out.append(_hero_html(site, page, hero))
    if features:
        out.append(_features_html(features, site, page))

    if page.content_html.strip():
        out.append('<div class="vp-home-content vp-doc">%s</div>' % page.content_html)

    out.append("</div>")
    return "".join(out)


def _locale_route(page, route):
    """Prefix a root absolute route with the locale code when needed."""
    if not route or _is_absolute_url(route) or not route.startswith("/"):
        return route
    prefix = "/" + page.locale.prefix.rstrip("/") if page.locale.prefix else ""
    if not prefix:
        return route
    if route == prefix or route.startswith(prefix + "/"):
        return route
    return prefix + route


def _hero_html(site, page, hero):
    name = esc(hero.get("name") or "")
    text = esc(hero.get("text") or "")
    tagline = esc(hero.get("tagline") or "")
    image = hero.get("image") or {}
    if isinstance(image, str):
        image = {"src": image}
    actions = hero.get("actions") or []

    out = ['<div class="vp-hero%s">' % (" has-image" if image.get("src") else "")]
    out.append('<div class="vp-hero-inner">')
    out.append('<div class="vp-hero-main">')
    if name:
        out.append('<h1 class="vp-hero-name"><span class="vp-hero-name-clip">%s</span></h1>' % name)
    if text:
        out.append('<p class="vp-hero-text">%s</p>' % text)
    if tagline:
        out.append('<p class="vp-hero-tagline">%s</p>' % tagline)
    if actions:
        out.append('<div class="vp-hero-actions">')
        for action in actions:
            theme = str(action.get("theme") or "brand")
            link = action.get("link") or ""
            href = link if _is_absolute_url(link) else _nav_href(
                site, page, _locale_route(page, link)
            )
            out.append(
                '<a class="vp-button %s" href="%s">%s</a>'
                % (esc(theme), esc(href), esc(action.get("text") or ""))
            )
        out.append("</div>")
    out.append("</div>")

    if image.get("src"):
        src = image["src"]
        href = src if _is_absolute_url(src) else asset_href(site, page, src)
        out.append('<div class="vp-hero-image"><div class="vp-hero-image-bg"></div>')
        out.append(
            '<img src="%s" alt="%s" loading="eager">'
            % (esc(href), esc(image.get("alt") or hero.get("name") or ""))
        )
        out.append("</div>")

    out.append("</div></div>")
    return "".join(out)


def _features_html(features, site, page):
    out = ['<div class="vp-features"><div class="vp-features-inner">']
    for feature in features:
        icon = feature.get("icon") or ""
        title = esc(feature.get("title") or "")
        details = esc(feature.get("details") or "")
        link = feature.get("link") or ""
        out.append('<div class="vp-feature">')
        out.append('<article class="vp-feature-box">')
        if icon:
            out.append('<div class="vp-feature-icon">%s</div>' % _emoji_or_text(icon))
        if title:
            out.append('<h2 class="vp-feature-title">%s</h2>' % title)
        if details:
            out.append('<p class="vp-feature-details">%s</p>' % details)
        if link:
            href = link if _is_absolute_url(link) else _nav_href(
                site, page, _locale_route(page, link)
            )
            out.append('<a class="vp-feature-link" href="%s">%s</a>' % (esc(href), esc(feature.get("linkText") or "→")))
        out.append("</article></div>")
    out.append("</div></div>")
    return "".join(out)


def _emoji_or_text(icon):
    icon = str(icon)
    if re.match(r"^:[a-z0-9_+-]+:$", icon):
        from .markdown import EMOJI

        char = EMOJI.get(icon.strip(":"))
        if char:
            return esc(char)
    return esc(icon)


# ---------------------------------------------------------------------------
# Search dialog
# ---------------------------------------------------------------------------

def build_search(site, page):
    if not site.cfg["search"]["enabled"]:
        return ""
    ui = page.locale.ui
    placeholder = page.locale.cfg["search"].get("placeholder") or ui["searchPlaceholder"]
    return (
        '<div class="vp-search" id="vp-search" aria-hidden="true">'
        '<div class="vp-search-backdrop" data-search-close></div>'
        '<div class="vp-search-panel" role="dialog" aria-modal="true" aria-label="%s">'
        '<div class="vp-search-head">%s'
        '<input class="vp-search-input" type="search" placeholder="%s" '
        'autocomplete="off" spellcheck="false" aria-label="%s">'
        '<button class="vp-search-cancel" type="button" data-search-close>Esc</button>'
        "</div>"
        '<div class="vp-search-body"><ul class="vp-search-results"></ul>'
        '<p class="vp-search-empty">%s</p></div>'
        "</div></div>"
        % (
            esc(ui["search"]),
            _SEARCH_ICON,
            esc(placeholder),
            esc(ui["search"]),
            esc(ui["searchEmpty"]),
        )
    )


# ---------------------------------------------------------------------------
# Page assembly
# ---------------------------------------------------------------------------

def build_page(site, page):
    locale = page.locale
    cfg = locale.cfg
    ui = locale.ui
    layout = page.layout

    if layout not in ("home", "page", "doc"):
        layout = "doc"

    has_sidebar = layout == "doc" and bool(site.sidebar_for(page))
    outline = build_outline(page) if layout == "doc" and cfg.get("aside") else ""
    has_aside = bool(outline)
    has_local_nav = layout == "doc" and (has_sidebar or has_aside)

    body_classes = ["vp-layout-%s" % layout]
    if has_sidebar:
        body_classes.append("has-sidebar")
    if has_aside:
        body_classes.append("has-aside")
    if has_local_nav:
        body_classes.append("has-local-nav")

    parts = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="%s" class="light">' % esc(locale.lang))
    parts.append("<head>")
    parts.append(build_head(site, page))
    parts.append("</head>")
    parts.append('<body class="%s">' % " ".join(body_classes))
    parts.append(
        '<a class="vp-skip-link" href="#vp-main">%s</a>' % esc(ui["skipToContent"])
    )
    parts.append(build_nav(site, page, outline, has_sidebar))

    parts.append('<div class="vp-body">')
    if has_sidebar:
        parts.append(
            '<aside class="vp-sidebar" id="vp-sidebar">%s</aside>'
            % render_sidebar_groups(site, page, site.sidebar_for(page))
        )
        parts.append('<div class="vp-sidebar-mask" data-menu-toggle></div>')

    parts.append('<div class="vp-main-wrap">')

    if layout == "home":
        parts.append(
            '<main class="vp-main vp-main-home" id="vp-main">%s</main>'
            % build_home(site, page)
        )
    elif layout == "page":
        parts.append(
            '<main class="vp-main" id="vp-main"><div class="vp-page">'
            '<div class="vp-doc">%s</div></div></main>' % page.content_html
        )
    else:
        parts.append(
            '<main class="vp-main" id="vp-main"><div class="vp-doc">'
            '<div class="vp-doc-content">%s%s</div></div></main>'
            % (page.content_html, build_doc_footer(site, page))
        )
        if has_aside:
            parts.append('<aside class="vp-aside">%s</aside>' % outline)

    parts.append("</div>")  # main wrap
    parts.append(build_footer(site, page))
    parts.append("</div>")  # body

    parts.append(build_search(site, page))
    parts.append(_runtime_config(site, page))
    # Optional runtimes are bundled and only requested by pages that need them.
    if getattr(page, "has_mermaid", False):
        parts.append(
            '<script src="%sassets/mermaid/mermaid.min.js" defer></script>' % esc(page.base)
        )
    if getattr(page, "has_math", False):
        parts.append(
            '<script src="%sassets/katex/katex.min.js" defer></script>' % esc(page.base)
        )
    parts.append('<script src="%sassets/app.js" defer></script>' % esc(page.base))
    parts.append("</body></html>")
    return "\n".join(parts)


def _runtime_config(site, page):
    from .search import index_filename

    cfg = page.locale.cfg
    ui = page.locale.ui
    data = {
        "base": page.base,
        "suffixHtml": bool(cfg["navSuffixHtml"]),
        "search": bool(cfg["search"]["enabled"]),
        "indexUrl": page.base + "assets/" + index_filename(page.locale.code),
        "ui": {
            "searchEmpty": ui["searchEmpty"],
            "searchHint": ui["searchHint"],
            "search": ui["search"],
            "mermaidError": ui.get("mermaidError") or "",
        },
    }
    return "<script>window.LYNK=%s;</script>" % _json(data)


# ---------------------------------------------------------------------------
# Static assets
# ---------------------------------------------------------------------------

def _hex_to_rgb(value):
    value = (value or "").strip().lstrip("#")
    if len(value) == 3:
        value = "".join(char * 2 for char in value)
    if len(value) != 6 or not re.match(r"^[0-9a-fA-F]{6}$", value):
        return (52, 81, 178)
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(value)))) for value in rgb)


def _mix(color, target, ratio):
    rgb = _hex_to_rgb(color)
    target_rgb = _hex_to_rgb(target)
    return _rgb_to_hex(
        tuple(rgb[index] + (target_rgb[index] - rgb[index]) * ratio for index in range(3))
    )


def _rgba(color, alpha):
    rgb = _hex_to_rgb(color)
    return "rgba(%d,%d,%d,%.2f)" % (rgb[0], rgb[1], rgb[2], alpha)


def _theme_variables(cfg):
    theme = cfg["theme"]
    brand = theme.get("brand") or "#3451b2"
    brand_dark = theme.get("brandDark") or _mix(brand, "#ffffff", 0.55)
    lines = [
        ":root{",
        "--vp-c-brand-1:%s;" % brand,
        "--vp-c-brand-2:%s;" % _mix(brand, "#000000", 0.12),
        "--vp-c-brand-3:%s;" % _mix(brand, "#ffffff", 0.25),
        "--vp-c-brand-soft:%s;" % _rgba(brand, 0.14),
        "--vp-c-brand-text:#ffffff;",
        "}",
        "html.dark{",
        "--vp-c-brand-1:%s;" % brand_dark,
        "--vp-c-brand-2:%s;" % _mix(brand_dark, "#000000", 0.18),
        "--vp-c-brand-3:%s;" % _mix(brand_dark, "#ffffff", 0.2),
        "--vp-c-brand-soft:%s;" % _rgba(brand_dark, 0.16),
        "--vp-c-brand-text:#16161a;",
        "}",
    ]
    font = theme.get("fontFamily") or ""
    if font:
        lines.append(":root{--vp-font-family:%s;}" % font)
    return "".join(lines)


def _minify_css(css):
    css = re.sub(r"/\*[\s\S]*?\*/", "", css)
    css = re.sub(r"\s+", " ", css)
    # Never touch "+" and "-": calc() requires spaces around them.
    css = re.sub(r"\s*([{}:;,>~])\s*", r"\1", css)
    css = css.replace(";}", "}")
    return css.strip()


def _minify_js(js):
    lines = []
    for line in js.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        lines.append(stripped)
    return "\n".join(lines)


def write_assets(site):
    target_dir = os.path.join(site.out, "assets")
    os.makedirs(target_dir, exist_ok=True)

    with open(os.path.join(ASSETS_DIR, "style.css"), "r", encoding="utf-8") as handle:
        css = handle.read()
    css = css.replace("/*@THEME_VARIABLES@*/", _theme_variables(site.cfg))
    if site.cfg.get("minify", True):
        css = _minify_css(css)

    with open(os.path.join(target_dir, "style.css"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(css)

    with open(os.path.join(ASSETS_DIR, "app.js"), "r", encoding="utf-8") as handle:
        js = handle.read()
    if site.cfg.get("minify", True):
        js = _minify_js(js)
    with open(os.path.join(target_dir, "app.js"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(js)
    for name in ("style.css", "app.js"):
        if hasattr(site, "_emit"):
            site._emit("assets/" + name)

    pages = getattr(site, "pages", []) or []
    if any(getattr(page, "has_math", False) for page in pages):
        _copy_vendor(site, "katex", "assets/katex")
    if any(getattr(page, "has_mermaid", False) for page in pages):
        _copy_vendor(site, "mermaid", "assets/mermaid")


def _copy_vendor(site, name, target_rel):
    """Copy a bundled runtime (KaTeX, Mermaid) that at least one page uses."""
    source_root = os.path.join(ASSETS_DIR, "vendor", name)
    if not os.path.isdir(source_root):
        return
    for dirpath, dirnames, filenames in os.walk(source_root):
        rel = os.path.relpath(dirpath, source_root)
        rel_posix = "" if rel == "." else rel.replace(os.sep, "/")
        out_rel = target_rel + ("/" + rel_posix if rel_posix else "")
        target_dir = os.path.join(site.out, *out_rel.split("/"))
        os.makedirs(target_dir, exist_ok=True)
        for filename in sorted(filenames):
            shutil.copy2(os.path.join(dirpath, filename), os.path.join(target_dir, filename))
            if hasattr(site, "_emit"):
                site._emit(out_rel + "/" + filename)
    return target_dir
