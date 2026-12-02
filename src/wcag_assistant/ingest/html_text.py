"""Render W3C HTML fragments into readable plain text.

The W3C Understanding pages and the normative ``content`` fields in
``wcag.json`` are HTML. Retrieval works on text, so we convert block structure
(headings, paragraphs, lists, definition lists, code) into newline-separated
text while keeping it close to the original wording.
"""

from __future__ import annotations

import re

from bs4 import BeautifulSoup, NavigableString, Tag

_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
_SKIP = {"script", "style", "noscript"}
_INLINE = {
    "a",
    "abbr",
    "b",
    "cite",
    "code",
    "dfn",
    "em",
    "i",
    "kbd",
    "mark",
    "q",
    "samp",
    "small",
    "span",
    "strong",
    "sub",
    "sup",
    "time",
    "var",
}
_BLOCK = {
    "p",
    "div",
    "section",
    "article",
    "aside",
    "header",
    "footer",
    "main",
    "blockquote",
    "figure",
    "figcaption",
    "ul",
    "ol",
    "li",
    "dl",
    "dt",
    "dd",
    "table",
    "thead",
    "tbody",
    "tfoot",
    "tr",
    "td",
    "th",
    "pre",
    "br",
} | _HEADINGS


def _clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).rstrip() for line in text.split("\n")]
    result: list[str] = []
    blank = False
    for line in lines:
        if not line.strip():
            if result and not blank:
                result.append("")
            blank = True
        else:
            result.append(line)
            blank = False
    return "\n".join(result).strip()


def _inline_text(node: Tag) -> str:
    parts: list[str] = []
    for child in node.children:
        if isinstance(child, NavigableString):
            parts.append(str(child))
        elif isinstance(child, Tag):
            if child.name in _SKIP:
                continue
            if child.name == "br":
                parts.append("\n")
            elif child.name == "code":
                parts.append(f"`{child.get_text(' ', strip=True)}`")
            elif child.name in _BLOCK:
                parts.append("\n" + _render(child) + "\n")
            else:
                parts.append(_inline_text(child))
    return re.sub(r"[ \t]+", " ", "".join(parts))


def _render(node: Tag | NavigableString) -> str:
    if isinstance(node, NavigableString):
        return str(node)
    if not isinstance(node, Tag):
        return ""
    name = node.name
    if name in _SKIP:
        return ""
    if name == "br":
        return "\n"
    if name == "pre":
        return f"\n\n```\n{node.get_text().strip()}\n```\n\n"
    if name == "code":
        return f"`{node.get_text(' ', strip=True)}`"
    if name in _HEADINGS:
        return f"\n\n{_inline_text(node).strip()}\n\n"
    if name == "li":
        return f"\n- {_inline_text(node).strip()}"
    if name == "dt":
        return f"\n{_inline_text(node).strip()}"
    if name == "dd":
        return f"\n  {_inline_text(node).strip()}"
    if name in ("p", "blockquote", "figcaption"):
        return f"\n\n{_inline_text(node).strip()}\n\n"
    if name in ("td", "th"):
        return f" {_inline_text(node).strip()} | "
    if name == "tr":
        return "\n" + "".join(_render(child) for child in node.children) + "\n"
    if name in ("ul", "ol", "dl", "table", "thead", "tbody", "tfoot"):
        return "".join(_render(child) for child in node.children)
    if name in _INLINE:
        return _inline_text(node)
    return "".join(_render(child) for child in node.children)


def html_to_text(html: str) -> str:
    """Convert an HTML fragment to cleaned plain text."""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup.find_all(list(_SKIP)):
        tag.decompose()
    body = soup.body or soup
    return _clean("".join(_render(child) for child in body.children))
