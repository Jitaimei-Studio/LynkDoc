"""Site model: scanning sources, routes, sidebars and the build driver.

The builder keeps every URL it generates relative to the current page.  A page
therefore only needs to know its own route; the resolver in this module turns
any link found in Markdown or configuration into a working relative URL.
"""

import json
import os
import posixpath
import re
import shutil
import time
from urllib.parse import quote

from . import __version__, config as config_mod
from .frontmatter import split_frontmatter
from .markdown import MarkdownRenderer

# Files that never belong in a build output.
SKIP_FILES = {".DS_Store", "Thumbs.db", "desktop.ini"}
# Hidden file inside the output folder listing everything the last build wrote.
# It lets incremental rebuilds remove stale pages without wiping the folder.
MANIFEST_NAME = ".lynkdoc-manifest.json"
SKIP_DIRS = {".git", ".svn", "__pycache__", ".idea", ".vscode", "node_modules"}

_SCHEME_RE = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)")
_H1_RE = re.compile(r"^#[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)
_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})", re.MULTILINE)


# ---------------------------------------------------------------------------
# Small path helpers
# ---------------------------------------------------------------------------

def route_from_rel(rel_path):
    """``guide/about.md`` -> ``/guide/about`` (``index.md`` -> ``/``)."""
    stem = rel_path[:-3]
    if stem == "index":
        return "/"
    if stem.endswith("/index"):
        return "/" + stem[: -len("index")]
    return "/" + stem


def out_file_from_route(route):
    """``/guide/about`` -> ``guide/about.html``; ``/`` -> ``index.html``."""
    if route.endswith("/"):
        return route.lstrip("/") + "index.html"
    return route.lstrip("/") + ".html"


def output_href(page_dir, target_file, suffix_html=True):
    """Relative URL from ``page_dir`` (a route dir) to ``target_file``."""
    target = target_file.lstrip("/")
    rel = posixpath.relpath(target, page_dir or ".")
    if rel == ".":
        rel = "./"
    elif not rel.startswith("."):
        rel = "./" + rel
    # Index pages are addressed by their folder: "../" instead of "../index.html".
    if rel.endswith("index.html"):
        rel = rel[: -len("index.html")]
    if not suffix_html:
        if rel.endswith("/index.html"):
            rel = rel[: -len("index.html")]
        elif rel == "index.html":
            rel = "./"
        elif rel.endswith(".html"):
            rel = rel[:-5]
    return encode_url(rel)


def encode_url(url):
    """Percent-encode the parts of a URL that browsers dislike (spaces, CJK)."""
    return quote(url, safe="/:@-._~!$&'()*+,;=?#%")


def titleize(name):
    """``getting-started`` -> ``Getting Started``."""
    words = re.split(r"[-_\s]+", name)
    return " ".join(word[:1].upper() + word[1:] for word in words if word)


def plain_text(markdown_text):
    """Very small Markdown-to-text conversion used for titles and search."""
    text = re.sub(r"`([^`]*)`", r"\1", markdown_text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_~]{1,3}", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    return text.strip()


def strip_code_blocks(text):
    """Remove fenced code blocks so heading detection ignores code samples."""
    lines = text.split("\n")
    output = []
    fence = None
    for line in lines:
        match = _FENCE_RE.match(line)
        if fence is None and match:
            fence = match.group(1)
            continue
        if fence is not None:
            if line.strip().startswith(fence[0] * len(fence)):
                fence = None
            continue
        output.append(line)
    return "\n".join(output)


# ---------------------------------------------------------------------------
# Model objects
# ---------------------------------------------------------------------------

class Locale(object):
    def __init__(self, code, label, lang, prefix, root, cfg, is_default):
        self.code = code
        self.label = label
        self.lang = lang
        self.prefix = prefix  # "" for the default locale, "zh-cn/" otherwise
        self.root = root
        self.cfg = cfg
        self.is_default = is_default
        self.ui = config_mod.ui_strings(cfg, code)
        self.sidebar_cache = {}

    @property
    def url_prefix(self):
        return "/" + self.prefix.rstrip("/") if self.prefix else ""


class Page(object):
    def __init__(self, src_path, rel_path, locale):
        self.src_path = src_path
        self.rel_path = rel_path  # posix path relative to the locale root
        self.locale = locale
        self.route = locale.url_prefix + route_from_rel(rel_path)
        self.out_file = out_file_from_route(self.route)
        self.frontmatter = {}
        self.title = ""
        self.order = 999
        self.hidden = False
        self.draft = False
        self.layout = "doc"
        self.description = ""
        self.content_html = ""
        self.toc = []
        # Set after rendering: decides whether the page loads the bundled
        # KaTeX / Mermaid runtimes.
        self.has_math = False
        self.has_mermaid = False
        self.raw_text = ""
        self.body_empty = False
        self.section_only = False
        self.is_index = posixpath.basename(rel_path) == "index.md"
        self.is_root_index = rel_path == "index.md"

    @property
    def local_route(self):
        """Route without the locale prefix, e.g. ``/guide/about``."""
        return route_from_rel(self.rel_path)

    @property
    def dir_route(self):
        route = self.route
        if route.endswith("/"):
            return route
        return route.rsplit("/", 1)[0] + "/"

    @property
    def base(self):
        """Relative path from this page back to the site root."""
        depth = len([part for part in self.dir_route.strip("/").split("/") if part])
        return "../" * depth or "./"

    def __repr__(self):
        return "<Page %s>" % self.route


# ---------------------------------------------------------------------------
# Link resolution
# ---------------------------------------------------------------------------

class LinkResolver(object):
    """Convert Markdown links into relative URLs for one page."""

    def __init__(self, site, page):
        self.site = site
        self.page = page
        self.locale = page.locale
        self.page_dir = page.dir_route.strip("/")

    def __call__(self, url, kind="link"):
        return self.resolve(url, kind)

    def resolve(self, url, kind="link"):
        url = (url or "").strip()
        if not url or url.startswith("#") or _SCHEME_RE.match(url):
            return url
        if url.startswith("?"):
            return url

        path, _, anchor = url.partition("#")
        path, _, query = path.partition("?")
        suffix = ("?" + query if query else "") + ("#" + anchor if anchor else "")
        if not path:
            return url

        if path.startswith("/"):
            target_rel = path.lstrip("/")
            target_rel = self._apply_locale_prefix(target_rel, kind)
        else:
            joined = posixpath.normpath(posixpath.join(self.page_dir, path))
            target_rel = "" if joined == "." else joined.lstrip("/")

        if kind == "asset":
            return self._asset_href(target_rel) + suffix
        return self._link_href(path, target_rel) + suffix

    # -- internals ---------------------------------------------------------

    def _apply_locale_prefix(self, target_rel, kind):
        """Root-absolute links are locale aware (``/guide`` -> ``/zh-cn/guide``)."""
        if not self.locale.prefix:
            return target_rel
        prefix = self.locale.prefix
        if target_rel.startswith(prefix):
            return target_rel
        if kind == "asset":
            # Assets fall back to the shared source root when the locale does
            # not provide its own copy (e.g. a logo shared by every locale).
            if not os.path.isfile(os.path.join(self.locale.root, *target_rel.split("/"))):
                if os.path.isfile(
                    os.path.join(self.site.src, *target_rel.split("/"))
                ):
                    return target_rel
        return prefix + target_rel

    def _link_href(self, original, target_rel):
        site = self.site
        # ``target_rel`` is already relative to the site root (locale included).
        if target_rel.lower().endswith(".md"):
            route = route_from_rel(target_rel)
            target_file = out_file_from_route(route)
            return output_href(
                self.page_dir, target_file, site.cfg["navSuffixHtml"]
            )

        # Directory links such as /guide or /guide/ resolve to their index page.
        if original.endswith("/") or site.is_dir_route(target_rel):
            target_file = (target_rel.rstrip("/") + "/index.html").lstrip("/")
            return output_href(
                self.page_dir, target_file, site.cfg["navSuffixHtml"]
            )

        if site.is_page_path(target_rel):
            route = route_from_rel(target_rel + ".md")
            return output_href(
                self.page_dir,
                out_file_from_route(route),
                site.cfg["navSuffixHtml"],
            )

        if target_rel.endswith(".html"):
            return output_href(self.page_dir, target_rel, True)

        # Unknown target: keep it relative and let the browser decide.
        return encode_url(posixpath.relpath(target_rel, self.page_dir or "."))

    def _asset_href(self, target_rel):
        rel = posixpath.relpath(target_rel, self.page_dir or ".")
        if not rel.startswith("."):
            rel = "./" + rel
        return encode_url(rel)


# ---------------------------------------------------------------------------
# Site
# ---------------------------------------------------------------------------

class Site(object):
    def __init__(self, cfg, root="."):
        self.cfg = cfg
        self.root = os.path.abspath(root)
        self.src = os.path.join(self.root, cfg["srcDir"])
        self.out = os.path.join(self.root, cfg["outDir"])
        self.locales = []
        self.pages = []
        self.pages_by_route = {}
        self._page_files = set()
        self._page_dirs = set()

    # -- discovery ---------------------------------------------------------

    def load(self):
        if not os.path.isdir(self.src):
            raise SystemExit(
                "Source directory not found: %s\n"
                "Create it or point 'srcDir' in config.json somewhere else."
                % self.src
            )
        self._init_locales()
        self._scan_pages()
        self._index_pages()
        return self

    def _init_locales(self):
        cfg = self.cfg
        i18n = cfg["i18n"]
        if not i18n["enabled"]:
            code = i18n.get("defaultLocale") or "en"
            self.locales = [
                Locale(code, code, cfg["lang"], "", self.src, cfg, True)
            ]
            return

        default = i18n["defaultLocale"]
        configured = i18n["locales"]
        if not configured:
            # No explicit locales: use every immediate sub directory.
            for name in sorted(os.listdir(self.src)):
                path = os.path.join(self.src, name)
                if os.path.isdir(path):
                    configured[name] = {"label": name, "lang": name}
        codes = list(configured.keys())
        if default not in codes:
            default = codes[0] if codes else default

        for code in codes:
            spec = configured.get(code) or {}
            root = os.path.join(self.src, code)
            prefix = "" if code == default else code + "/"
            merged = config_mod.deep_merge(cfg, self._locale_overrides(spec))
            self.locales.append(
                Locale(
                    code=code,
                    label=str(spec.get("label") or code),
                    lang=str(spec.get("lang") or code),
                    prefix=prefix,
                    root=root,
                    cfg=merged,
                    is_default=(code == default),
                )
            )
        self.default_locale = next(
            (item for item in self.locales if item.is_default), self.locales[0]
        )

    @staticmethod
    def _locale_overrides(spec):
        allowed = ("title", "titleTemplate", "description", "nav", "sidebar",
                   "sidebarScope", "footer", "theme", "outline", "docFooter",
                   "editLink", "github", "search", "lastUpdated", "aside")
        return {key: spec[key] for key in allowed if key in spec}

    def _scan_pages(self):
        for locale in self.locales:
            if not os.path.isdir(locale.root):
                print("  ! locale directory missing: %s" % locale.root)
                continue
            for dirpath, dirnames, filenames in os.walk(locale.root):
                dirnames[:] = sorted(
                    name
                    for name in dirnames
                    if not name.startswith(".") and name not in SKIP_DIRS
                    and not name.startswith("_")
                )
                for name in sorted(filenames):
                    if not name.lower().endswith(".md"):
                        continue
                    if name.startswith("_") or name.startswith("."):
                        continue
                    full = os.path.join(dirpath, name)
                    rel = os.path.relpath(full, locale.root).replace(os.sep, "/")
                    if self._is_excluded(rel):
                        continue
                    page = Page(full, rel, locale)
                    self._read_frontmatter(page)
                    if page.draft:
                        continue
                    self.pages.append(page)

        self.pages.sort(key=lambda item: (item.locale.url_prefix, item.rel_path))

    def _read_frontmatter(self, page):
        with open(page.src_path, "r", encoding="utf-8-sig") as handle:
            text = handle.read()
        page.raw_text = text
        meta, body = split_frontmatter(text)
        page.frontmatter = meta or {}
        page.title = self._title_for(page, body)
        page.body_empty = not body.strip()
        try:
            page.order = float(page.frontmatter.get("order", 999))
        except (TypeError, ValueError):
            page.order = 999
        # A folder index that only carries front matter is a section label: it
        # names the sidebar group but never shows up as an item in it.
        page.section_only = bool(page.is_index and page.body_empty)
        page.hidden = page.frontmatter.get("sidebar") is False or page.section_only
        page.draft = bool(page.frontmatter.get("draft"))
        page.layout = str(page.frontmatter.get("layout") or "").lower()
        page.description = str(page.frontmatter.get("description") or "")

        if not page.layout:
            # A root index.md is the site home only when it actually declares
            # hero/features; otherwise it is an ordinary document page.
            has_home_blocks = bool(
                page.frontmatter.get("hero") or page.frontmatter.get("features")
            )
            page.layout = "home" if (page.is_root_index and has_home_blocks) else "doc"
        if page.frontmatter.get("sidebarText"):
            page.sidebar_text = str(page.frontmatter["sidebarText"])
        else:
            page.sidebar_text = page.title

    def _title_for(self, page, body):
        title = page.frontmatter.get("title")
        if title:
            return plain_text(str(title))
        match = _H1_RE.search(strip_code_blocks(body))
        if match:
            return plain_text(match.group(1))
        name = os.path.splitext(os.path.basename(page.rel_path))[0]
        if name.lower() == "index":
            name = os.path.basename(os.path.dirname(page.rel_path)) or "Home"
        return titleize(name)

    def _is_excluded(self, rel_path):
        for pattern in self.cfg.get("srcExclude") or []:
            pattern = str(pattern).strip()
            if not pattern:
                continue
            if pattern.endswith("/"):
                if rel_path.startswith(pattern):
                    return True
            elif rel_path == pattern or posixpath.basename(rel_path) == pattern:
                return True
        return False

    def _index_pages(self):
        self.pages_by_route = {}
        for page in self.pages:
            existing = self.pages_by_route.get(page.route)
            if existing is not None:
                print(
                    "  ! duplicate route %s: %s overrides %s"
                    % (page.route, page.rel_path, existing.rel_path)
                )
            self.pages_by_route[page.route] = page

        self._page_files = set()
        self._page_dirs = set()
        for page in self.pages:
            full = posixpath.join(
                page.locale.prefix.rstrip("/"), page.rel_path
            ).lstrip("/")
            self._page_files.add(full)
            parts = full.split("/")[:-1]
            for depth in range(1, len(parts) + 1):
                self._page_dirs.add("/".join(parts[:depth]))

    # -- queries -----------------------------------------------------------

    def is_dir_route(self, target_rel):
        return target_rel.rstrip("/") in self._page_dirs

    def is_page_path(self, target_rel):
        return (target_rel + ".md") in self._page_files

    def page_for_route(self, route):
        return self.pages_by_route.get(route)

    def pages_of(self, locale):
        return [page for page in self.pages if page.locale is locale]

    # -- navigation --------------------------------------------------------

    def nav_for(self, locale):
        return self._localize_items(locale.cfg.get("nav") or [], locale)

    def _localize_items(self, items, locale):
        result = []
        for item in items or []:
            link = item.get("link") or ""
            if link.startswith("/") and link != "/":
                link = "/" + locale.prefix + link.lstrip("/")
            elif link == "/" and locale.prefix:
                link = "/" + locale.prefix.rstrip("/") + "/"
            entry = {
                "text": item.get("text") or "",
                "link": link,
                "activeMatch": item.get("activeMatch") or "",
                "items": self._localize_items(item.get("items") or [], locale),
            }
            result.append(entry)
        return result

    def sidebar_for(self, page):
        config = page.locale.cfg.get("sidebar", "auto")
        if config in ("auto", None):
            section = None
            if (page.locale.cfg.get("sidebarScope") or "all") == "section":
                parent = posixpath.dirname(page.rel_path)
                section = parent.split("/")[0] if parent else ""
            return self._auto_sidebar(page.locale, section)
        if isinstance(config, list):
            return self._manual_sidebar(config, page.locale)
        if isinstance(config, dict):
            prefix, items = "", []
            for key, value in config.items():
                if page.route.startswith(key) and len(key) >= len(prefix):
                    prefix, items = key, value
            if not items and "/" in config:
                items = config["/"]
            return self._manual_sidebar(items, page.locale)
        return []

    def _auto_sidebar(self, locale, section=None):
        """Sidebar generated from the folder tree.

        ``section`` restricts the result to the top level folder of the current
        page (``""`` means files sitting next to the locale root).
        """
        cache_key = locale.code if section is None else "%s|%s" % (locale.code, section)
        if cache_key in locale.sidebar_cache:
            return locale.sidebar_cache[cache_key]

        tree = {"files": [], "dirs": {}}
        for page in self.pages_of(locale):
            parts = page.rel_path.split("/")
            node = tree
            for part in parts[:-1]:
                node = node["dirs"].setdefault(part, {"files": [], "dirs": {}})
            node["files"].append(page)

        def root_files_group():
            root_files = [
                page for page in tree["files"]
                if not page.is_index and page.layout != "home" and not page.hidden
            ]
            if not root_files:
                return None
            return {"text": "", "items": self._file_items(root_files), "collapsed": False}

        groups = []
        if section is not None:
            if section == "":
                group = root_files_group()
                groups = [group] if group else []
            else:
                node = tree["dirs"].get(section)
                if node is not None:
                    group = self._dir_group(section, node)
                    if group["items"]:
                        groups = [group]
            if not groups:
                # The section has no visible pages: fall back to the full tree.
                section = None

        if section is None:
            group = root_files_group()
            if group:
                groups.append(group)
            for name in sorted(tree["dirs"]):
                group = self._dir_group(name, tree["dirs"][name])
                if group["items"]:
                    groups.append(group)

        locale.sidebar_cache[cache_key] = groups
        return groups

    def _dir_group(self, name, node):
        items = self._file_items(node["files"])
        for sub in sorted(node["dirs"]):
            child = self._dir_group(name + "/" + sub, node["dirs"][sub])
            if child["items"]:
                items.append(child)
        index = next((page for page in node["files"] if page.is_index), None)
        # The folder's index page names the group; without one the folder name
        # is title-cased ("getting-started" -> "Getting Started"). A section
        # only index (front matter, no body) prefers its sidebarText.
        if index is not None:
            if index.section_only:
                title = index.sidebar_text or index.title
            else:
                title = index.title
        else:
            title = titleize(name.split("/")[-1])
        return {"text": title, "items": items, "link": ""}

    def _file_items(self, pages):
        def sort_key(page):
            return (page.order, page.route)

        visible = [page for page in pages if not page.hidden]
        ordered = sorted(
            [page for page in visible if not page.is_index or page.layout != "home"],
            key=sort_key,
        )
        index_pages = [page for page in ordered if page.is_index]
        rest = [page for page in ordered if not page.is_index]
        ordered = index_pages + rest
        return [
            {
                "text": page.sidebar_text,
                "link": page.route,
                "collapsed": True,
                "items": [],
            }
            for page in ordered
        ]

    def _manual_sidebar(self, items, locale):
        result = []
        for item in items or []:
            if not isinstance(item, dict):
                continue
            entry = {
                "text": str(item.get("text") or ""),
                "link": self._manual_link(item.get("link"), locale),
                "collapsed": bool(item.get("collapsed", False)),
                "collapsible": True,
                "items": self._manual_sidebar(item.get("items") or [], locale),
            }
            result.append(entry)
        return result

    def _manual_link(self, link, locale):
        if not link:
            return ""
        link = str(link)
        if _SCHEME_RE.match(link):
            return link
        if not link.startswith("/"):
            link = "/" + link.lstrip("./")
        if link.endswith(".md"):
            link = route_from_rel(link.lstrip("/"))
        elif link.endswith("/index"):
            link = link[: -len("index")]
        if link.startswith("/") and locale.prefix and link != "/":
            if not link.startswith("/" + locale.prefix):
                link = "/" + locale.prefix + link.lstrip("/")
        return link

    def flatten_sidebar(self, groups):
        flat = []

        def walk(items):
            for item in items:
                if item.get("link"):
                    flat.append(item)
                if item.get("items"):
                    walk(item["items"])

        walk(groups)
        return flat

    def prev_next(self, page):
        groups = self.sidebar_for(page)
        flat = self.flatten_sidebar(groups)
        for index, item in enumerate(flat):
            if item["link"] == page.route:
                previous = flat[index - 1] if index > 0 else None
                following = flat[index + 1] if index + 1 < len(flat) else None
                return previous, following
        return None, None

    # -- build -------------------------------------------------------------

    def build(self, clean=False):
        started = time.time()
        self._prepare_output(clean)
        self._copy_sources()
        self._render_pages()
        self._write_assets()
        self._write_search_index()
        self._finish_output()
        return time.time() - started

    def _prepare_output(self, clean=False):
        """Get the output folder ready without ever wiping unrelated files."""
        if clean and os.path.isdir(self.out):
            try:
                shutil.rmtree(self.out)
            except Exception as error:
                print("  ! could not clean %s (%s), using incremental mode"
                      % (self.out, error))
        os.makedirs(self.out, exist_ok=True)
        self.produced = set()
        self.previous = set()
        manifest = os.path.join(self.out, MANIFEST_NAME)
        if os.path.isfile(manifest):
            try:
                with open(manifest, "r", encoding="utf-8") as handle:
                    self.previous = set(json.load(handle).get("files") or [])
            except (OSError, ValueError):
                self.previous = set()

    def _emit(self, rel_path):
        self.produced.add(rel_path.replace(os.sep, "/"))

    def _finish_output(self):
        """Drop files that the previous build produced but this one did not."""
        for rel_path in sorted(self.previous - self.produced):
            target = os.path.join(self.out, *rel_path.split("/"))
            try:
                if os.path.isfile(target):
                    os.remove(target)
            except OSError:
                continue
        for dirpath, dirnames, filenames in os.walk(self.out, topdown=False):
            if dirpath == self.out:
                continue
            # ``dirnames`` is collected before the children are removed, so
            # look at the real contents instead of trusting that list.
            try:
                if not os.listdir(dirpath):
                    os.rmdir(dirpath)
            except OSError:
                pass
        manifest = os.path.join(self.out, MANIFEST_NAME)
        try:
            with open(manifest, "w", encoding="utf-8", newline="\n") as handle:
                json.dump({"version": __version__, "files": sorted(self.produced)},
                          handle, ensure_ascii=False, indent=1)
        except OSError:
            pass

    def _copy_sources(self):
        """Copy every source file first, then HTML is generated on top."""
        locale_dirs = set()
        if self.cfg["i18n"]["enabled"]:
            locale_dirs = {locale.code for locale in self.locales}

        for locale in self.locales:
            if locale.prefix:
                self._copy_tree(locale.root, os.path.join(self.out, locale.prefix.rstrip("/")))
        default = next((item for item in self.locales if item.is_default), None)
        if default is not None:
            self._copy_tree(default.root, self.out)

        # Shared files living next to the locale folders (logos, CNAME, ...).
        if not self.cfg["i18n"]["enabled"]:
            return
        for name in sorted(os.listdir(self.src)):
            if name in locale_dirs:
                continue
            source = os.path.join(self.src, name)
            target = os.path.join(self.out, name)
            if os.path.isdir(source):
                self._copy_tree(source, target)
            elif os.path.isfile(source):
                shutil.copy2(source, target)
                self._emit(name)

    def _copy_tree(self, source, target):
        if not os.path.isdir(source):
            return
        os.makedirs(target, exist_ok=True)
        for dirpath, dirnames, filenames in os.walk(source):
            dirnames[:] = [
                name for name in dirnames
                if name not in SKIP_DIRS and not name.startswith(".")
            ]
            rel = os.path.relpath(dirpath, source)
            destination = target if rel == "." else os.path.join(target, rel)
            os.makedirs(destination, exist_ok=True)
            for name in filenames:
                if name in SKIP_FILES or name.startswith("."):
                    continue
                shutil.copy2(os.path.join(dirpath, name), os.path.join(destination, name))
                self._emit(os.path.relpath(os.path.join(destination, name), self.out))

    def _render_pages(self):
        from . import render

        # One Markdown instance per locale: building a parser is expensive and
        # every page of a locale shares the same options.
        renderers = {}
        for page in self.pages:
            text = page.raw_text
            if not text:
                with open(page.src_path, "r", encoding="utf-8-sig") as handle:
                    text = handle.read()
                page.raw_text = text
            meta, body = split_frontmatter(text)
            page.frontmatter = meta or {}
            renderer = renderers.get(page.locale.code)
            if renderer is None:
                renderer = MarkdownRenderer(self.markdown_options(page))
                renderers[page.locale.code] = renderer
            renderer.set_resolver(LinkResolver(self, page))
            content, toc = renderer.render(body)
            page.content_html = content
            page.toc = toc
            page.has_math = 'class="vp-math ' in content
            page.has_mermaid = 'class="vp-mermaid"' in content
            html = render.build_page(self, page)
            destination = os.path.join(self.out, *page.out_file.split("/"))
            os.makedirs(os.path.dirname(destination), exist_ok=True)
            with open(destination, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(html)
            self._emit(page.out_file)

    def markdown_options(self, page):
        return {
            "resolve": LinkResolver(self, page),
            "ui": page.locale.ui,
            "emoji": self.cfg["markdown"]["emoji"],
            "externalLinksNewTab": self.cfg["markdown"]["externalLinksNewTab"],
            "lineNumbers": page.locale.cfg["theme"]["codeLineNumbers"],
        }

    def _write_assets(self):
        from . import render

        render.write_assets(self)

    def _write_search_index(self):
        from . import search

        if not self.cfg["search"]["enabled"]:
            return
        search.write_index(self)


    # -- helpers used by the renderer --------------------------------------

    def home_route(self, locale):
        return locale.url_prefix + "/" if locale.url_prefix else "/"

    def edit_url(self, page):
        github = page.locale.cfg["github"]
        if not github["enabled"] and not page.locale.cfg["editLink"]["pattern"]:
            return ""
        pattern = page.locale.cfg["editLink"]["pattern"]
        src_dir = self.cfg["srcDir"].replace(os.sep, "/").strip("/")
        locale_dir = page.locale.code if self.cfg["i18n"]["enabled"] else ""
        full_path = posixpath.join(src_dir, locale_dir, page.rel_path).lstrip("/")
        if not pattern:
            if not github["repo"]:
                return ""
            pattern = "https://github.com/%s/edit/%s/%s" % (
                github["repo"],
                github["branch"],
                ":path",
            )
        return (
            pattern.replace(":path", full_path)
            .replace(":file", page.rel_path)
            .replace(":repo", github["repo"])
            .replace(":branch", github["branch"])
        )

    def markdown_url(self, page):
        target = page.route.lstrip("/") + ".md"
        if page.route.endswith("/"):
            target = page.route.lstrip("/") + "index.md"
        page_dir = page.dir_route.strip("/")
        rel = posixpath.relpath(target, page_dir or ".")
        if not rel.startswith("."):
            rel = "./" + rel
        return encode_url(rel)
