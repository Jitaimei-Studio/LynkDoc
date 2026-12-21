"""Markdown -> HTML pipeline.

This module reproduces the Markdown features documented by VitePress:

* automatic heading anchors, ``[[toc]]`` and an outline tree
* custom containers (``::: tip``, ``::: warning``, ``::: details``, ...)
* fenced code blocks with syntax highlighting, line highlighting,
  line numbers, diff/focus markers and ``::: code-group`` tabs
* smart internal link rewriting so every URL in the output is relative
* ``<Badge>``, emoji short codes, GFM tables, footnotes, definition lists
* GFM task lists and ``~~strikethrough~~``
* ``$math$`` / ``$$display math$$`` (rendered in the browser by the bundled
  KaTeX runtime) and mermaid diagram code fences (rendered by the bundled
  Mermaid runtime), so nothing depends on a CDN
"""

import re
from xml.etree import ElementTree as etree

from markdown import Markdown
from markdown.blockprocessors import BlockProcessor
from markdown.extensions import Extension
from markdown.extensions.toc import TocExtension
from markdown.inlinepatterns import InlineProcessor
from markdown.preprocessors import Preprocessor
from markdown.treeprocessors import Treeprocessor

from . import highlight

HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")
TOC_MARKER = "<!--lynkdoc-toc-->"
_SLUG_STRIP_RE = re.compile(r"[^\w\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\s-]", re.UNICODE)


def slugify(value, separator="-"):
    """Slug generator that keeps CJK characters in the anchor id."""
    value = re.sub(r"<[^>]+>", "", value or "")
    value = value.strip().lower()
    value = _SLUG_STRIP_RE.sub("", value)
    value = re.sub(r"[\s_-]+", separator, value).strip(separator)
    return value or "section"


# ---------------------------------------------------------------------------
# Fence handling
# ---------------------------------------------------------------------------

_FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*([^\n]*)$")
_MARKER_RE = re.compile(
    r"\s*(?://|#|/\*|<!--)\s*\[!code\s+(highlight|focus|warning|error|\-\-|\+\+)\]\s*(?:\*/|-->)?\s*$"
)
_RANGE_RE = re.compile(r"\{([\d,\s-]+)\}")


def _parse_fence_info(info):
    """Split a fence info string into ``(lang, label, ranges, flags)``."""
    info = (info or "").strip()
    ranges = []
    label = ""
    flags = set()

    label_match = re.search(r"\[([^\]]*)\]", info)
    if label_match:
        label = label_match.group(1).strip()
        info = info[: label_match.start()] + info[label_match.end():]

    range_match = _RANGE_RE.search(info)
    if range_match:
        ranges = _parse_ranges(range_match.group(1))
        info = info[: range_match.start()] + info[range_match.end():]

    for flag in re.findall(r":(line-numbers|no-line-numbers|lines)\b", info):
        flags.add(flag)
        info = info.replace(":" + flag, "")

    lang = info.strip().split()[0] if info.strip() else ""
    lang = lang.strip("{}").strip()
    return lang, label, ranges, flags


def _parse_ranges(text):
    """Parse ``1,3-5`` into ``{0, 2, 3, 4}`` (zero based)."""
    result = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, _, end = part.partition("-")
            try:
                start_i, end_i = int(start), int(end)
            except ValueError:
                continue
            for number in range(start_i, end_i + 1):
                result.add(max(0, number - 1))
        else:
            try:
                result.add(max(0, int(part) - 1))
            except ValueError:
                continue
    return result


def _strip_markers(code):
    """Remove ``[!code ...]`` comments and collect per-line flags."""
    lines = code.split("\n")
    flags = [set() for _ in lines]
    for index, line in enumerate(lines):
        while True:
            match = _MARKER_RE.search(line)
            if not match:
                break
            flags[index].add(match.group(1))
            line = line[: match.start()].rstrip()
        lines[index] = line
    return "\n".join(lines), flags


def render_mermaid_block(code):
    """Build a Mermaid container drawn in the browser by the bundled script.

    The diagram source is kept in ``data-mermaid-src`` (so it can be redrawn
    when the colour scheme changes) and inside a ``<pre>`` element as a
    no-JavaScript fallback.
    """
    source = code.strip("\n")
    return (
        '<div class="vp-mermaid" data-mermaid-src="%s">'
        '<pre class="vp-mermaid-source"><code>%s</code></pre></div>'
        % (_attr(source), _escape(source))
    )


def render_code_block(code, lang, label="", ranges=None, flags=None, options=None):
    """Build the HTML for a single fenced code block."""
    options = options or {}
    if lang and lang.lower() == "mermaid":
        return render_mermaid_block(code)
    ui = options.get("ui", {})
    code, markers = _strip_markers(code)
    lines = highlight.highlight_lines(code, lang)
    total = len(lines)

    highlighted = set(ranges or [])
    focused = set()
    added = set()
    removed = set()
    warnings = set()
    errors = set()
    for index, line_flags in enumerate(markers):
        if "highlight" in line_flags:
            highlighted.add(index)
        if "focus" in line_flags:
            focused.add(index)
        if "++" in line_flags:
            added.add(index)
        if "--" in line_flags:
            removed.add(index)
        if "warning" in line_flags:
            warnings.add(index)
        if "error" in line_flags:
            errors.add(index)

    line_numbers = options.get("lineNumbers", False)
    if "line-numbers" in (flags or set()):
        line_numbers = True
    if "no-line-numbers" in (flags or set()):
        line_numbers = False

    classes = ["vp-code"]
    if lang:
        classes.append("language-" + re.sub(r"[^\w-]", "", lang))
    if line_numbers:
        classes.append("line-numbers")
    if focused:
        classes.append("has-focused-lines")

    html = []
    html.append('<div class="%s">' % " ".join(classes))
    html.append(
        '<button class="vp-code-copy" type="button" aria-label="%s" title="%s">'
        '<span class="vp-copy-icon" aria-hidden="true"></span></button>'
        % (_attr(ui.get("copy", "Copy code")), _attr(ui.get("copy", "Copy code")))
    )
    if label:
        html.append('<span class="vp-code-title">%s</span>' % _escape(label))
    elif lang:
        html.append('<span class="vp-code-lang">%s</span>' % _escape(lang))
    html.append('<pre class="vp-code-pre"><code>')
    for index in range(total):
        line_classes = ["line"]
        if index in highlighted:
            line_classes.append("highlighted")
        if index in focused:
            line_classes.append("focused")
        if index in added:
            line_classes.append("diff")
            line_classes.append("add")
        if index in removed:
            line_classes.append("diff")
            line_classes.append("remove")
        if index in warnings:
            line_classes.append("warning")
        if index in errors:
            line_classes.append("error")
        content = lines[index] if index < len(lines) else ""
        # No newline between the spans: inside <pre> it would render as an
        # extra empty line. The copy button joins the lines again in JS.
        html.append('<span class="%s">%s</span>' % (" ".join(line_classes), content))
    html.append("</code></pre></div>")
    return "".join(html)


def _escape(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _attr(text):
    return _escape(text).replace('"', "&quot;")


class FencePreprocessor(Preprocessor):
    """Convert ``` fenced blocks into themed code blocks before parsing."""

    def __init__(self, md, options):
        Preprocessor.__init__(self, md)
        self.options = options

    def run(self, lines):
        output = []
        index = 0
        while index < len(lines):
            match = _FENCE_OPEN_RE.match(lines[index])
            if not match:
                output.append(lines[index])
                index += 1
                continue

            fence = match.group(1)
            info = match.group(2)
            closing = re.compile(r"^ {0,3}%s{%d,}\s*$" % (re.escape(fence[0]), len(fence)))

            index += 1
            body = []
            while index < len(lines):
                if closing.match(lines[index]):
                    index += 1
                    break
                body.append(lines[index])
                index += 1

            lang, label, ranges, flags = _parse_fence_info(info)
            block = render_code_block(
                "\n".join(body), lang, label, ranges, flags, self.options
            )
            output.append("")
            output.append(self.md.htmlStash.store(block))
            output.append("")
        return output


class CodeGroupPreprocessor(Preprocessor):
    """Expand ``::: code-group`` into a tabbed code block."""

    def __init__(self, md, options):
        Preprocessor.__init__(self, md)
        self.options = options

    def run(self, lines):
        output = []
        index = 0
        while index < len(lines):
            if not re.match(r"^\s*:{3,}\s*code-group\s*$", lines[index]):
                output.append(lines[index])
                index += 1
                continue

            fence = re.match(r"^\s*(:{3,})", lines[index]).group(1)
            index += 1
            inner = []
            while index < len(lines):
                if re.match(r"^\s*%s{%d,}\s*$" % (re.escape(":"), len(fence)), lines[index]):
                    index += 1
                    break
                inner.append(lines[index])
                index += 1

            block = self._render_group(inner)
            output.append("")
            output.append(self.md.htmlStash.store(block))
            output.append("")
        return output

    def _render_group(self, lines):
        blocks = []
        index = 0
        while index < len(lines):
            match = _FENCE_OPEN_RE.match(lines[index])
            if not match:
                index += 1
                continue
            fence = match.group(1)
            info = match.group(2)
            closing = re.compile(r"^ {0,3}%s{%d,}\s*$" % (re.escape(fence[0]), len(fence)))
            index += 1
            body = []
            while index < len(lines):
                if closing.match(lines[index]):
                    index += 1
                    break
                body.append(lines[index])
                index += 1
            lang, label, ranges, flags = _parse_fence_info(info)
            blocks.append((lang, label, "\n".join(body), ranges, flags))

        if not blocks:
            return ""

        tabs = []
        panels = []
        for position, (lang, label, body, ranges, flags) in enumerate(blocks):
            name = label or (lang.upper() if lang else "Code")
            active = " active" if position == 0 else ""
            tabs.append(
                '<button class="vp-code-tab%s" type="button" role="tab" '
                'aria-selected="%s" data-index="%d">%s</button>'
                % (active, "true" if position == 0 else "false", position, _escape(name))
            )
            panels.append(
                '<div class="vp-code-panel%s" data-index="%d">%s</div>'
                % (active, position, render_code_block(body, lang, "", ranges, flags, self.options))
            )

        return (
            '<div class="vp-code-group"><div class="vp-code-tabs" role="tablist">%s</div>'
            '<div class="vp-code-panels">%s</div></div>'
            % ("".join(tabs), "".join(panels))
        )


# ---------------------------------------------------------------------------
# Math (rendered in the browser by the bundled KaTeX runtime)
# ---------------------------------------------------------------------------

class MathBlockProcessor(BlockProcessor):
    """Turn ``$$ ... $$`` blocks into display math containers."""

    def test(self, parent, block):
        return self._extract(block) is not None

    def run(self, parent, blocks):
        tex = self._extract(blocks.pop(0))
        parent.append(_math_element(tex, True))
        return True

    @staticmethod
    def _extract(block):
        lines = block.strip("\n").split("\n")
        if not lines or not lines[0].startswith("$$"):
            # Four spaces (or a tab) make it an indented code block instead.
            return None
        first = lines[0].strip()
        # Single line block: $$ ... $$
        if len(first) > 4 and first.endswith("$$"):
            if any(line.strip() for line in lines[1:]):
                return None
            return first[2:-2].strip() or None
        # The opening $$ may carry the first line of the formula already.
        collected = [first[2:]] if first[2:].strip() else []
        closing = None
        for index, line in enumerate(lines[1:], start=1):
            stripped = line.strip()
            if stripped.endswith("$$"):
                before = stripped[:-2]
                if before.strip():
                    collected.append(before)
                closing = index
                break
            collected.append(line)
        if closing is None:
            return None
        if any(line.strip() for line in lines[closing + 1:]):
            return None
        tex = "\n".join(collected).strip()
        return tex or None


class MathInlineProcessor(InlineProcessor):
    """Match ``$...$`` (or ``$$...$$``) inside a paragraph."""

    def __init__(self, pattern, display=False):
        InlineProcessor.__init__(self, pattern)
        self.display = display

    def handleMatch(self, match, data):
        tex = (match.group(1) or "").strip()
        if not tex:
            return None, None, None
        element = _math_element(tex, self.display, tag="span")
        return element, match.start(0), match.end(0)


def _math_element(tex, display, tag=None):
    element = etree.Element(tag or ("div" if display else "span"))
    element.set("class", "vp-math " + ("vp-math-display" if display else "vp-math-inline"))
    element.set("data-tex", tex)
    # The raw TeX stays as visible fallback until KaTeX renders it.
    element.text = tex
    return element


# ---------------------------------------------------------------------------
# Custom containers
# ---------------------------------------------------------------------------

_CONTAINER_TYPES = {
    "tip": "tip",
    "info": "info",
    "warning": "warning",
    "danger": "danger",
    "details": "details",
    "raw": "raw",
    # A plain wrapper that centres its content (images, text, ...).
    "center": "center",
}

_CONTAINER_ICONS = {
    "tip": '<svg class="vp-block-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">'
           '<path fill="currentColor" d="M12 2a7 7 0 0 0-4 12.7V17a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1v-2.3A7 7 0 0 0 12 2Zm-2 18h4v1a2 2 0 0 1-4 0v-1Z"/></svg>',
    "info": '<svg class="vp-block-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">'
            '<path fill="currentColor" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm0 5a1.4 1.4 0 1 1 0 2.8A1.4 1.4 0 0 1 12 7Zm1.5 10h-3v-1.4h.9v-3.2h-.9V11h2.1v4.6h.9V17Z"/></svg>',
    "warning": '<svg class="vp-block-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">'
               '<path fill="currentColor" d="M12 2 1.6 20.5h20.8L12 2Zm-.9 6.3h1.8l-.3 7h-1.2l-.3-7Zm.9 11.2a1.2 1.2 0 1 1 0-2.4 1.2 1.2 0 0 1 0 2.4Z"/></svg>',
    "danger": '<svg class="vp-block-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">'
              '<path fill="currentColor" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm-1 5h2v7h-2V7Zm0 9h2v2h-2v-2Z"/></svg>',
}


class ContainerProcessor(BlockProcessor):
    """``::: tip`` / ``::: warning`` / ``::: details`` blocks."""

    def test(self, parent, block):
        first = block.lstrip("\n").split("\n", 1)[0]
        match = re.match(r"^\s*(:{3,})\s*([A-Za-z][\w-]*)?(.*)$", first)
        if not match:
            return False
        kind = (match.group(2) or "").lower()
        return kind in _CONTAINER_TYPES or kind == "code-group"

    def run(self, parent, blocks):
        block = blocks.pop(0)
        lines = block.split("\n")
        header = lines[0]
        match = re.match(r"^\s*(:{3,})\s*([A-Za-z][\w-]*)?\s*(.*)$", header)
        fence = match.group(1)
        kind = (match.group(2) or "tip").lower()
        title = match.group(3).strip()

        body, leftover = self._collect(lines[1:], blocks, len(fence))
        leftover = [line for line in leftover if line.strip()]
        if leftover:
            blocks.insert(0, "\n".join(leftover))

        content_blocks = self._to_blocks(body)
        if kind == "code-group":
            # Fences are already stashed by the time containers run.
            div = etree.SubElement(parent, "div")
            div.set("class", "vp-code-group")
            self.parser.parseBlocks(div, content_blocks)
            return

        if kind == "details":
            details = etree.SubElement(parent, "details")
            details.set("class", "custom-block details")
            summary = etree.SubElement(details, "summary")
            summary.text = title or "Details"
            wrapper = etree.SubElement(details, "div")
            wrapper.set("class", "details-content")
            self.parser.parseBlocks(wrapper, content_blocks)
            return

        if kind == "center":
            # No background or border, just centred content.
            wrapper = etree.SubElement(parent, "div")
            wrapper.set("class", "center-block")
            self.parser.parseBlocks(wrapper, content_blocks)
            return

        div = etree.SubElement(parent, "div")
        div.set("class", "custom-block " + kind)
        if kind != "raw":
            header_p = etree.SubElement(div, "p")
            header_p.set("class", "custom-block-title")
            label = title or kind.capitalize()
            icon = _CONTAINER_ICONS.get(kind)
            if icon:
                header_p.append(etree.fromstring(icon))
            label_span = etree.SubElement(header_p, "span")
            label_span.text = label
        self.parser.parseBlocks(div, content_blocks)

    def _collect(self, first_lines, blocks, fence_length):
        """Collect container body lines until the matching closing fence.

        Returns ``(body_lines, leftover_lines)``; the leftover lines belong to
        whatever follows the container inside the same Markdown block.
        """
        closing = re.compile(r"^\s*:{%d,}\s*$" % fence_length)
        body = []
        pending = list(first_lines)
        while True:
            for index, line in enumerate(pending):
                if closing.match(line):
                    return body, pending[index + 1:]
                body.append(line)
            if not blocks:
                return body, []
            body.append("")
            pending = blocks.pop(0).split("\n")

    @staticmethod
    def _to_blocks(lines):
        text = "\n".join(lines).strip("\n")
        if not text.strip():
            return []
        return re.split(r"\n[ \t]*\n", text)


# ---------------------------------------------------------------------------
# Inline extensions
# ---------------------------------------------------------------------------

class ListIndentPreprocessor(Preprocessor):
    """Accept 2-space nested lists, the style VitePress users are used to.

    Python-Markdown expects four spaces per nesting level.  Rather than
    changing its global ``tab_length`` (which would also change code blocks),
    the indentation of list markers is normalised here.
    """

    _MARKER_RE = re.compile(r"^( *)([-*+]|\d{1,3}[.)])(\s+)")

    def run(self, lines):
        output = []
        stack = []  # [(source_indent, normalised_indent)]
        for line in lines:
            match = self._MARKER_RE.match(line)
            if not match:
                output.append(line)
                continue

            indent = len(match.group(1))
            while stack and stack[-1][0] >= indent:
                stack.pop()
            if not stack:
                if indent > 3:  # indented code block, leave it alone
                    output.append(line)
                    continue
                normalised = 0
            else:
                parent_source, parent_normalised = stack[-1]
                if indent - parent_source > 4:
                    normalised = indent
                else:
                    normalised = parent_normalised + 4
            stack.append((indent, normalised))
            output.append(" " * normalised + line[indent:])
        return output


class BadgePreprocessor(Preprocessor):
    """Turn the self-closing ``<Badge>`` component into plain HTML."""

    _RE = re.compile(
        r"<Badge\b([^>]*?)/?>", re.IGNORECASE
    )

    def run(self, lines):
        text = "\n".join(lines)
        if "<Badge" not in text and "<badge" not in text:
            return lines
        return self._RE.sub(self._replace, text).split("\n")

    @staticmethod
    def _replace(match):
        attrs = match.group(1) or ""
        kind = re.search(r'type\s*=\s*["\']([^"\']+)["\']', attrs)
        text = re.search(r'text\s*=\s*["\']([^"\']*)["\']', attrs)
        kind_value = (kind.group(1) if kind else "tip").lower()
        label = text.group(1) if text else ""
        return '<span class="vp-badge %s">%s</span>' % (_attr(kind_value), _escape(label))


class TocPreprocessor(Preprocessor):
    """Replace ``[[toc]]`` with a placeholder filled in after conversion."""

    def run(self, lines):
        return [TOC_MARKER if line.strip().lower() == "[[toc]]" else line for line in lines]


# ---------------------------------------------------------------------------
# Tree processors
# ---------------------------------------------------------------------------

class DocTreeprocessor(Treeprocessor):
    """Add heading anchors, rewrite links, wrap tables, expand emoji."""

    SKIP_EMOJI_TAGS = ("code", "pre", "script", "style", "a-code")

    def __init__(self, md, options):
        Treeprocessor.__init__(self, md)
        self.options = options
        self.resolve = options.get("resolve")
        self.external_new_tab = options.get("externalLinksNewTab", True)
        self.emoji = options.get("emoji", True)

    def run(self, root):
        parents = {child: parent for parent in root.iter() for child in parent}

        for element in list(root.iter()):
            tag = element.tag
            if tag in HEADING_TAGS[1:] and element.get("id"):
                anchor = etree.SubElement(element, "a")
                anchor.set("class", "header-anchor")
                anchor.set("href", "#" + element.get("id"))
                anchor.set("aria-hidden", "true")
                anchor.set("tabindex", "-1")
                anchor.text = "#"
                element.set("tabindex", "-1")
            elif tag == "a":
                self._rewrite_link(element)
            elif tag == "img":
                self._rewrite_image(element)
            elif tag == "table":
                parent = parents.get(element)
                if parent is not None:
                    position = list(parent).index(element)
                    parent.remove(element)
                    wrapper = etree.Element("div")
                    wrapper.set("class", "vp-table-wrap")
                    wrapper.append(element)
                    parent.insert(position, wrapper)
        if self.emoji:
            self._expand_emoji(root)
        return root

    def _expand_emoji(self, root):
        pattern = re.compile(r":([a-z0-9_+-]+):")

        def replace(text):
            if not text or ":" not in text:
                return text

            def substitute(match):
                char = EMOJI.get(match.group(1))
                return char if char else match.group(0)

            return pattern.sub(substitute, text)

        for element in root.iter():
            if element.tag in self.SKIP_EMOJI_TAGS:
                continue
            if "vp-math" in (element.get("class") or "").split():
                continue
            element.text = replace(element.text)
            element.tail = replace(element.tail)

    def _rewrite_link(self, element):
        href = element.get("href")
        if not href:
            return
        if self.resolve:
            element.set("href", self.resolve(href, "link"))
        href = element.get("href") or ""
        if self.external_new_tab and re.match(r"^(?:https?:)?//", href):
            element.set("target", "_blank")
            element.set("rel", "noopener noreferrer")

    def _rewrite_image(self, element):
        src = element.get("src")
        if src and self.resolve:
            element.set("src", self.resolve(src, "asset"))
        if not element.get("alt") and element.get("aria-label"):
            element.set("alt", element.get("aria-label"))


class TaskListTreeprocessor(Treeprocessor):
    """Turn ``- [ ] text`` / ``- [x] text`` into checkbox lists (GFM)."""

    _MARKER_RE = re.compile(r"^\[([ xX])\]\s+")

    def run(self, root):
        for parent in root.iter():
            if parent.tag not in ("ul", "ol"):
                continue
            total = 0
            converted = 0
            for item in list(parent):
                if item.tag != "li":
                    continue
                total += 1
                if self._convert_item(item):
                    converted += 1
            # Only a list made entirely of tasks loses its bullets; a mixed
            # list keeps the normal markers for the plain items.
            if converted and converted == total:
                self._add_class(parent, "vp-task-list")
        return root

    def _convert_item(self, item):
        # A tight list keeps the text on <li>, a loose one wraps it in <p>.
        target = None
        if item.text and self._MARKER_RE.match(item.text.lstrip()):
            target = item
        else:
            for child in item:
                if (child.tag == "p" and child.text
                        and self._MARKER_RE.match(child.text.lstrip())):
                    target = child
                    break
        if target is None:
            return False

        text = target.text.lstrip()
        match = self._MARKER_RE.match(text)
        checked = match.group(1).lower() == "x"

        box = etree.Element("input")
        box.set("type", "checkbox")
        box.set("class", "vp-task-checkbox")
        box.set("disabled", "disabled")
        if checked:
            box.set("checked", "checked")
        box.tail = text[match.end():]

        target.text = None
        target.insert(0, box)
        self._add_class(item, "vp-task-item")
        return True

    @staticmethod
    def _add_class(element, name):
        classes = (element.get("class") or "").split()
        if name not in classes:
            classes.append(name)
        element.set("class", " ".join(classes).strip())


# ---------------------------------------------------------------------------
# Extension bundle
# ---------------------------------------------------------------------------

class LynkDocExtension(Extension):
    def __init__(self, options):
        Extension.__init__(self)
        self.options = options

    def extendMarkdown(self, md):
        md.registerExtension(self)
        config = self.options
        # Priorities sit between `normalize_whitespace` (30) and `html_block`
        # (20): the source is normalised first, but fences are consumed before
        # raw HTML extraction so that HTML inside code is never touched.
        md.preprocessors.register(CodeGroupPreprocessor(md, config), "lynk-code-group", 27)
        md.preprocessors.register(FencePreprocessor(md, config), "lynk-fence", 26)
        md.preprocessors.register(TocPreprocessor(md), "lynk-toc", 25)
        md.preprocessors.register(BadgePreprocessor(md), "lynk-badge", 24)
        md.preprocessors.register(ListIndentPreprocessor(md), "lynk-list-indent", 19)
        # ``~~text~~`` -> <del>: the built-in delimiter engine handles nesting
        # (bold inside strikethrough, etc.) while leaving single ``~`` alone.
        if md.delimiters is not None:
            md.delimiters.add("~", "del", double=True)
        md.parser.blockprocessors.register(
            ContainerProcessor(md.parser), "lynk-container", 75
        )
        md.parser.blockprocessors.register(
            MathBlockProcessor(md.parser), "lynk-math-block", 85
        )
        # Math runs after code spans (190) but before backslash escaping (180),
        # so TeX such as ``\_`` or ``\{`` reaches KaTeX untouched.
        md.inlinePatterns.register(
            MathInlineProcessor(r"(?<!\\)\$\$(?!\$)([\s\S]+?)(?<!\\)\$\$", display=True),
            "lynk-math-display",
            186,
        )
        md.inlinePatterns.register(
            MathInlineProcessor(
                r"(?<!\\)\$(?!\$)(?!\s)((?:\\.|[^\\$])+?)(?<!\s)(?<!\\)\$(?!\$)(?!\d)"
            ),
            "lynk-math-inline",
            185,
        )
        md.treeprocessors.register(DocTreeprocessor(md, config), "lynk-doc", 0)
        md.treeprocessors.register(TaskListTreeprocessor(md), "lynk-task-list", 5)


class MarkdownRenderer(object):
    """Render one Markdown document into HTML plus outline data."""

    def __init__(self, options):
        self.options = options
        self.md = Markdown(
            extensions=[
                "markdown.extensions.extra",
                "markdown.extensions.sane_lists",
                TocExtension(slugify=slugify, toc_depth="1-6", permalink=False),
                LynkDocExtension(options),
            ],
            output_format="html5",
        )
        self.md.stripTopLevelTags = True

    def set_resolver(self, resolve):
        """Point the renderer at another page (the instance is reused)."""
        for processor in self.md.treeprocessors:
            if isinstance(processor, DocTreeprocessor):
                processor.resolve = resolve

    def render(self, text):
        self.md.reset()
        html = self.md.convert(text)
        tokens = getattr(self.md, "toc_tokens", []) or []
        if TOC_MARKER in html:
            html = html.replace(TOC_MARKER, self._render_toc(tokens))
        return html, tokens

    def _render_toc(self, tokens, levels=(2, 3)):
        """Render a nested ``[[toc]]`` list, skipping the page title itself."""
        tree = self._prune_toc(tokens, levels)
        if not tree:
            return ""

        def render(nodes):
            parts = []
            for node in nodes:
                parts.append(
                    '<li><a class="toc-link level-%d" href="#%s">%s</a>'
                    % (
                        int(node.get("level", 2)),
                        _attr(node.get("id", "")),
                        _escape(node.get("name", "")),
                    )
                )
                children = node.get("children") or []
                if children:
                    parts.append(render(children))
                parts.append("</li>")
            return '<ul class="toc-list">%s</ul>' % "".join(parts)

        return '<div class="vp-toc-inline">%s</div>' % render(tree)

    @staticmethod
    def _prune_toc(nodes, levels):
        pruned = []
        for node in nodes or []:
            children = MarkdownRenderer._prune_toc(node.get("children") or [], levels)
            if int(node.get("level", 2)) in levels:
                item = dict(node)
                item["children"] = children
                pruned.append(item)
            else:
                pruned.extend(children)
        return pruned


# ---------------------------------------------------------------------------
# Emoji short codes (a practical subset)
# ---------------------------------------------------------------------------
EMOJI = {
    "+1": "👍", "-1": "👎", "100": "💯", "alien": "👽", "angry": "😠", "apple": "🍎",
    "arrow_down": "⬇️", "arrow_left": "⬅️", "arrow_right": "➡️", "arrow_up": "⬆️",
    "balloon": "🎈", "beer": "🍺", "bell": "🔔", "birthday": "🎂", "blush": "😊",
    "boom": "💥", "book": "📖", "books": "📚", "bookmark": "🔖", "bug": "🐛",
    "bulb": "💡", "cake": "🍰", "calendar": "📆", "camera": "📷", "cat": "🐱",
    "chart": "📈", "chart_up": "📈", "chart_down": "📉", "check": "✅", "checkered_flag": "🏁",
    "clap": "👏", "clipboard": "📋", "clock": "🕐", "cloud": "☁️", "clown_face": "🤡",
    "coffee": "☕", "cold_sweat": "😰", "computer": "💻", "confetti": "🎊", "confused": "😕",
    "construction": "🚧", "cowboy": "🤠", "crab": "🦀", "cry": "😢", "crystal_ball": "🔮",
    "cupid": "💘", "dart": "🎯", "dash": "💨", "date": "📅", "detective": "🕵️",
    "dizzy": "💫", "dog": "🐶", "dolphin": "🐬", "doughnut": "🍩", "dragon": "🐉",
    "earth_asia": "🌏", "email": "✉️", "exclamation": "❗", "eyes": "👀", "facepalm": "🤦",
    "fire": "🔥", "fish": "🐟", "fist": "✊", "flag": "🏳️", "flashlight": "🔦",
    "flushed": "😳", "four_leaf_clover": "🍀", "free": "🆓", "frog": "🐸", "gear": "⚙️",
    "gem": "💎", "ghost": "👻", "gift": "🎁", "globe_with_meridians": "🌐", "goat": "🐐",
    "green_heart": "💚", "grey_question": "❔", "grin": "😁", "grinning": "😀", "guard": "💂",
    "hammer": "🔨", "hand": "✋", "handshake": "🤝", "heart": "❤️", "heart_eyes": "😍",
    "heavy_check_mark": "✔️", "herb": "🌿", "high_brightness": "🔆", "hooray": "🎉", "horse": "🐴",
    "hourglass": "⌛", "house": "🏠", "hugs": "🤗", "information_source": "ℹ️", "innocent": "😇",
    "iphone": "📱", "joy": "😂", "key": "🔑", "keyboard": "⌨️", "kiss": "💋",
    "laughing": "😆", "leaves": "🍃", "link": "🔗", "lion": "🦁", "lipstick": "💄",
    "lock": "🔒", "lollipop": "🍭", "loud_sound": "🔊", "mag": "🔍", "mailbox": "📫",
    "mega": "📣", "memo": "📝", "microphone": "🎤", "milky_way": "🌌", "moneybag": "💰",
    "monkey": "🐒", "moon": "🌙", "mortar_board": "🎓", "muscle": "💪", "mushroom": "🍄",
    "nerd_face": "🤓", "new": "🆕", "newspaper": "📰", "no_entry": "⛔", "notebook": "📓",
    "o": "⭕", "ok_hand": "👌", "ok": "🆗", "open_book": "📖", "package": "📦",
    "page_facing_up": "📄", "paintbrush": "🖌️", "paperclip": "📎", "partying_face": "🥳", "pencil": "📝",
    "penguin": "🐧", "pensive": "😔", "phone": "☎️", "pig": "🐷", "pill": "💊",
    "pizza": "🍕", "plane": "✈️", "point_down": "👇", "point_left": "👈", "point_right": "👉",
    "point_up": "☝️", "pray": "🙏", "printer": "🖨️", "purple_heart": "💜", "pushpin": "📌",
    "question": "❓", "rabbit": "🐰", "rainbow": "🌈", "raised_hands": "🙌", "relaxed": "☺️",
    "relieved": "😌", "repeat": "🔁", "rocket": "🚀", "rofl": "🤣", "rose": "🌹",
    "rotating_light": "🚨", "santa": "🎅", "satellite": "📡", "satisfied": "😆", "scream": "😱",
    "see_no_evil": "🙈", "shamrock": "☘️", "shield": "🛡️", "ship": "🚢", "shrug": "🤷",
    "skull": "💀", "sleeping": "😴", "sleepy": "😪", "slightly_smiling_face": "🙂", "smile": "😄",
    "smiley": "😃", "smiling_imp": "😈", "smirk": "😏", "snail": "🐌", "snake": "🐍",
    "snowflake": "❄️", "sob": "😭", "sparkles": "✨", "sparkling_heart": "💖", "speak_no_evil": "🙊",
    "star": "⭐", "star2": "🌟", "stuck_out_tongue": "😛", "sunny": "☀️", "sunglasses": "😎",
    "sweat": "😓", "sweat_smile": "😅", "tada": "🎉", "target": "🎯", "tent": "⛺",
    "thinking": "🤔", "thought_balloon": "💭", "thumbsdown": "👎", "thumbsup": "👍", "tiger": "🐯",
    "timer_clock": "⏲️", "tired_face": "😫", "tm": "™️", "tongue": "👅", "tools": "🛠️",
    "top": "🔝", "train": "🚆", "triangular_flag_on_post": "🚩", "trophy": "🏆", "truck": "🚚",
    "tulip": "🌷", "tv": "📺", "twisted_rightwards_arrows": "🔀", "umbrella": "☔", "unlock": "🔓",
    "upside_down_face": "🙃", "v": "✌️", "video_camera": "📹", "warning": "⚠️", "wave": "👋",
    "weary": "😩", "wheelchair": "♿", "white_check_mark": "✅", "win": "🏆", "wing": "🪽",
    "wink": "😉", "woman": "👩", "man": "👨", "worried": "😟", "wrench": "🔧",
    "x": "❌", "yum": "😋", "zap": "⚡", "zzz": "💤", "earth_americas": "🌎",
    "earth_africa": "🌍", "speech_balloon": "💬", "label": "🏷️", "construction_worker": "👷",
    "closed_book": "📕", "blue_book": "📘", "orange_book": "📙", "green_book": "📗",
}
