"""Convert uploaded files into editable HTML for the editor."""

import re
from html import escape

from docx import Document as DocxDocument


class ImportError_(Exception):
    """Raised when a file cannot be turned into a document."""


def _inline_markdown(text):
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    return text


def markdown_to_html(source):
    """A deliberately small Markdown subset: headings, lists, quotes, rules, paragraphs."""
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    list_kind = None
    in_code = False
    code_buffer = []

    def close_list():
        nonlocal list_kind
        if list_kind:
            out.append(f"</{list_kind}>")
            list_kind = None

    for line in lines:
        if line.strip().startswith("```"):
            if in_code:
                out.append(f"<pre>{escape(chr(10).join(code_buffer))}</pre>")
                code_buffer = []
                in_code = False
            else:
                close_list()
                in_code = True
            continue
        if in_code:
            code_buffer.append(line)
            continue

        stripped = line.strip()
        if not stripped:
            close_list()
            continue

        heading = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if heading:
            close_list()
            level = len(heading.group(1))
            out.append(f"<h{level}>{_inline_markdown(heading.group(2))}</h{level}>")
            continue

        bullet = re.match(r"^[-*+]\s+(.*)$", stripped)
        numbered = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if bullet or numbered:
            wanted = "ul" if bullet else "ol"
            if list_kind != wanted:
                close_list()
                out.append(f"<{wanted}>")
                list_kind = wanted
            body = bullet.group(1) if bullet else numbered.group(1)
            out.append(f"<li>{_inline_markdown(body)}</li>")
            continue

        if stripped.startswith(">"):
            close_list()
            out.append(f"<blockquote>{_inline_markdown(stripped.lstrip('> ').strip())}</blockquote>")
            continue

        if re.match(r"^(-{3,}|\*{3,})$", stripped):
            close_list()
            out.append("<p></p>")
            continue

        close_list()
        out.append(f"<p>{_inline_markdown(stripped)}</p>")

    if in_code and code_buffer:
        out.append(f"<pre>{escape(chr(10).join(code_buffer))}</pre>")
    close_list()
    return "".join(out) or "<p></p>"


def plain_text_to_html(source):
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", source) if p.strip()]
    if not paragraphs:
        return "<p></p>"
    return "".join(
        f"<p>{escape(p).replace(chr(10), '<br>')}</p>" for p in paragraphs
    )


def _runs_to_html(paragraph):
    parts = []
    for run in paragraph.runs:
        text = escape(run.text)
        if not text:
            continue
        if run.bold:
            text = f"<strong>{text}</strong>"
        if run.italic:
            text = f"<em>{text}</em>"
        if run.underline:
            text = f"<u>{text}</u>"
        parts.append(text)
    if not parts:
        return ""
    return "".join(parts)


def docx_to_html(stream):
    """Map Word paragraphs and their run formatting onto the editor's tag set."""
    try:
        document = DocxDocument(stream)
    except Exception as exc:  # python-docx raises several types for bad input
        raise ImportError_("That .docx file could not be read. Try re-saving it from Word.") from exc

    out = []
    list_kind = None

    def close_list():
        nonlocal list_kind
        if list_kind:
            out.append(f"</{list_kind}>")
            list_kind = None

    for paragraph in document.paragraphs:
        style = (paragraph.style.name or "").lower() if paragraph.style is not None else ""
        inner = _runs_to_html(paragraph)
        if not inner:
            close_list()
            continue

        if style.startswith("heading"):
            close_list()
            digits = re.findall(r"\d", style)
            level = min(int(digits[0]), 3) if digits else 1
            out.append(f"<h{level}>{inner}</h{level}>")
        elif style.startswith("list bullet"):
            if list_kind != "ul":
                close_list()
                out.append("<ul>")
                list_kind = "ul"
            out.append(f"<li>{inner}</li>")
        elif style.startswith("list number"):
            if list_kind != "ol":
                close_list()
                out.append("<ol>")
                list_kind = "ol"
            out.append(f"<li>{inner}</li>")
        elif style.startswith("quote"):
            close_list()
            out.append(f"<blockquote>{inner}</blockquote>")
        else:
            close_list()
            out.append(f"<p>{inner}</p>")

    close_list()
    return "".join(out) or "<p></p>"


def title_from_filename(filename):
    stem = filename.rsplit(".", 1)[0] if "." in filename else filename
    stem = stem.replace("_", " ").replace("-", " ").strip()
    stem = re.sub(r"\s+", " ", stem)
    return (stem[:200] or "Imported document").capitalize()


def import_file(uploaded_file):
    """Return (html, title, extension) for a Django UploadedFile."""
    name = uploaded_file.name or "upload"
    ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
    raw = uploaded_file.read()

    if ext == ".docx":
        import io

        html = docx_to_html(io.BytesIO(raw))
    else:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("latin-1", errors="replace")
        html = markdown_to_html(text) if ext in (".md", ".markdown") else plain_text_to_html(text)

    return html, title_from_filename(name), ext
