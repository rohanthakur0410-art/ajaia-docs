"""Small allowlist sanitiser for editor HTML.

The editor is the only source of document HTML, but the browser is not a trust
boundary: anything a client posts is treated as untrusted input and reduced to
the tags the toolbar can actually produce.
"""

from html import escape
from html.parser import HTMLParser

ALLOWED_TAGS = {
    "p", "br", "strong", "b", "em", "i", "u", "s", "h1", "h2", "h3",
    "ul", "ol", "li", "blockquote", "a", "span", "pre", "code",
}
VOID_TAGS = {"br"}
BLOCKED_CONTENT_TAGS = {"script", "style", "iframe", "object", "embed"}
ATTR_ALLOWLIST = {
    "a": {"href", "title", "rel", "target"},
    "p": {"class"},
    "h1": {"class"},
    "h2": {"class"},
    "h3": {"class"},
    "li": {"class"},
    "span": {"class"},
}


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.open_tags = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in BLOCKED_CONTENT_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth or tag not in ALLOWED_TAGS:
            return
        cleaned = []
        for name, value in attrs:
            if name.lower() not in ATTR_ALLOWLIST.get(tag, set()):
                continue
            if value is None:
                continue
            if name.lower() == "class":
                tokens = [t for t in value.split() if t.startswith("ql-")]
                if not tokens:
                    continue
                value = " ".join(tokens)
            if name.lower() == "href" and value.strip().lower().startswith(
                ("javascript:", "data:", "vbscript:")
            ):
                continue
            cleaned.append(f'{name.lower()}="{escape(value, quote=True)}"')
        suffix = (" " + " ".join(cleaned)) if cleaned else ""
        self.out.append(f"<{tag}{suffix}>")
        if tag not in VOID_TAGS:
            self.open_tags.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in BLOCKED_CONTENT_TAGS:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth:
            return
        if tag in self.open_tags:
            while self.open_tags:
                open_tag = self.open_tags.pop()
                self.out.append(f"</{open_tag}>")
                if open_tag == tag:
                    break

    def handle_data(self, data):
        if self.skip_depth:
            return
        self.out.append(escape(data, quote=False))

    def result(self):
        while self.open_tags:
            self.out.append(f"</{self.open_tags.pop()}>")
        return "".join(self.out).strip()


def clean_html(raw):
    if not raw:
        return ""
    parser = _Sanitizer()
    parser.feed(str(raw))
    return parser.result()
