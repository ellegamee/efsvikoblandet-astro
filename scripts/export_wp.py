# -*- coding: utf-8 -*-
"""Export WordPress content (UpdraftPlus SQL dump) into Tina/Astro MDX.

Facts and decisions: docs/design-wordpress-to-astro.md,
docs/decisions-wordpress-to-astro.md.

Usage (venv with sqlglot + pyyaml installed):

    updraft/.venv/bin/python scripts/export_wp.py updraft/backup_db.sql \
        updraft/extracted/backup_...-uploads/uploads

Outputs:
- src/content/page/*.mdx        exported pages as Tina page documents
- src/content/blog/*.mdx        nyhetsbrev posts (blog collection)
- public/wp-content/uploads/**  copied media, original filenames
- updraft-export-report.txt     mapped / skipped / unmapped audit trail

Upload URLs `https://efsvikbolandet.se/wp-content/uploads/...` are rewritten
to `/wp-content/uploads/...`. hw_events, revisions and WPForms are not
migrated (decision log).
"""
from __future__ import annotations

import html as html_mod
import json
import os
import re
import shutil
import sys
import unicodedata

import sqlglot
from sqlglot import expressions as exp

try:
    import yaml
except ImportError as e:  # pragma: no cover
    raise SystemExit("pyyaml krävs: pip install pyyaml") from e

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

UPLOADS_URL_PREFIX = "https://efsvikbolandet.se/wp-content/uploads/"
UPLOADS_LOCAL_PREFIX = "/wp-content/uploads/"

REPORT_LINES: list[str] = []

# Tekniska/plugin-genererade sidor från WP som inte är riktigt innehåll
EXCLUDED_SLUGS = {
    "exempelsida", "user", "login", "logout", "account",
    "password-reset", "members", "newsletter",
}


def report(line: str) -> None:
    REPORT_LINES.append(line)
    print(line)


# ---------------------------------------------------------------------------
# SQL parsing (wp_posts rows, same parsing approach as updraft/inventory2.py)
# ---------------------------------------------------------------------------

# wp_posts column order: 0=ID 2=post_date 4=post_content 5=post_title
# 6=post_excerpt 7=post_status 11=post_name 17=post_parent 18=guid 20=post_type
COL_ID, COL_DATE, COL_CONTENT, COL_TITLE, COL_EXCERPT, COL_STATUS, COL_SLUG, COL_PARENT, COL_GUID, COL_TYPE = 0, 2, 4, 5, 6, 7, 11, 17, 18, 20

WpRow = list[str]


def wp_posts_rows(sql_path: str) -> list[WpRow]:
    sql = open(sql_path, encoding="utf-8", errors="replace").read()
    return wp_posts_rows_from_sql(sql)


def wp_posts_rows_from_sql(sql: str) -> list[WpRow]:
    start = sql.find("INSERT INTO `wp_posts`")
    end = sql.find("# End of data contents of table `wp_posts`", start)
    chunk = sql[start:end] if end > start else sql[start:]

    st = sqlglot.parse_one(chunk, dialect="mysql")
    rows: list[WpRow] = []
    for inner in st.expressions:
        if not isinstance(inner, exp.Insert):
            continue
        table = inner.this
        table_name = table.this.this if isinstance(table, exp.Table) else None
        if table_name != "wp_posts":
            continue
        values = inner.expression
        for row in values.expressions if isinstance(values, exp.Values) else []:
            cols = [c.name if isinstance(c, exp.Literal) else str(c) for c in row.expressions]
            if len(cols) > COL_TYPE:
                rows.append(cols)
    return rows


# ---------------------------------------------------------------------------
# Gutenberg parsing
# ---------------------------------------------------------------------------

# attrs-gruppen tillåter kapslade objekt: {"layout":{"type":"flex"}}
BLOCK_RE = re.compile(r"<!--\s*(/?)wp:([a-z0-9\-/_]+)\s*(\{[\s\S]*?\})?\s*-->")


class GBlock:
    def __init__(self, name: str, attrs: dict | None = None):
        self.name = name
        self.attrs = attrs or {}
        self.html = ""
        self.children: list[GBlock] = []


def parse_gutenberg(content: str) -> list[GBlock]:
    """Parse WP block comments into a flat-ish tree (one nesting level)."""
    root: list[GBlock] = []
    stack: list[GBlock] = []
    pos = 0
    for m in BLOCK_RE.finditer(content):
        closing = m.group(1) == "/"
        name = m.group(2)
        before = content[pos:m.start()]
        if stack:
            stack[-1].html += before
        elif before.strip():
            root.append(GBlock("html"))
            root[-1].html = before
        pos = m.end()
        if closing:
            if not stack:  # obalanserat — tolereras rapportfritt
                continue
            block = stack.pop()
            (stack[-1].children if stack else root).append(block)
        elif name != "html":  # wp:html-block innehåller rå HTML, behandlas som helhet
            stack.append(GBlock(name, parse_attrs(m.group(3))))
    tail = content[pos:]
    if stack:
        stack[-1].html += tail
    elif tail.strip():
        root.append(GBlock("html"))
        root[-1].html = tail
    return root


def parse_attrs(json_blob: str | None) -> dict:
    if not json_blob:
        return {}
    try:
        return json.loads(json_blob)
    except Exception:
        return {}


# ---------------------------------------------------------------------------
# Markup helpers
# ---------------------------------------------------------------------------

def strip_tags(html: str) -> str:
    text = re.sub(r"<script[\s\S]*?</script>", "", html)
    text = re.sub(r"<[^>]+>", "", text)
    return unicodedata.normalize("NFKC", text).strip()


HEADING_MARKS = {1: "#", 2: "##", 3: "###", 4: "####", 5: "####", 6: "#####"}


def html_to_markdown(html: str) -> str:
    # dekodad HTML-entities (&lt;/div&gt; med mera) innan konverteringen
    html = html_mod.unescape(html)
    md = re.sub(r"<script[\s\S]*?</script>", "", html)
    md = re.sub(r"<br\s*/?>", "\n", md)
    md = re.sub(r"</p>\s*<p[^>]*>", "\n\n", md)
    for level, mark in HEADING_MARKS.items():
        md = re.sub(
            rf"<h{level}[^>]*>(.*?)</h{level}>",
            lambda m, hm=mark: f"\n{hm} {strip_tags(m.group(1))}\n",
            md,
            flags=re.S,
        )
    md = re.sub(r"<li[^>]*>(.*?)</li>", lambda m: f"\n- {strip_tags(m.group(1))}", md, flags=re.S)
    md = re.sub(r"<em>(.*?)</em>", r"*\1*", md, flags=re.S)
    md = re.sub(r"<strong>(.*?)</strong>", r"**\1**", md, flags=re.S)
    md = re.sub(r"<img[^>]*src=\"([^\"]+)\"[^>]*/?>", lambda m: f"![Bild]({m.group(1)})", md)
    md = re.sub(r"<a[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>", lambda m: f"[{strip_tags(m.group(2))}]({m.group(1)})", md, flags=re.S)
    md = re.sub(r"<[^>]+>", "", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip()


# ---------------------------------------------------------------------------
# Exporter
# ---------------------------------------------------------------------------

def collect_upload_paths(content: str) -> list[str]:
    """Local /wp-content/uploads/... paths (content is pre-rewritten)."""
    return sorted(set(re.findall(r"/wp-content/uploads/[^\s\"'<>)]+", content)))


def find_ical_url(sql: str) -> str:
    """Leta upp Google Calendar iCal-URL (r34ics/nyckelfejen option i wp_options)."""
    m = re.search("https://calendar[.]google[.]com/calendar/ical/[^\"\\s]+basic[.]ics", sql)
    return m.group(0) if m else ""


class Exporter:
    def __init__(self, sql_path: str, uploads_dir: str | None):
        self.sql_path = sql_path
        self.ical_url = find_ical_url(open(sql_path, encoding="utf-8", errors="replace").read())
        self.rows = wp_posts_rows(sql_path)
        self.usable = [
            r for r in self.rows
            if r[COL_STATUS] == "publish"
            and r[COL_TYPE] in ("page", "post")
            and r[COL_SLUG] not in EXCLUDED_SLUGS
        ]
        self.attachment_guid: dict[int, str] = {
            int(r[COL_ID]): r[COL_GUID] for r in self.rows if r[COL_TYPE] == "attachment"
        }
        self.attachment_parent: dict[int, int] = {
            int(r[COL_ID]): int(r[COL_PARENT]) for r in self.rows if r[COL_TYPE] == "attachment"
        }
        self.uploads_dir = uploads_dir

    # --- media ---------------------------------------------------------
    def copy_media(self, upload_paths: list[str]) -> None:
        if not self.uploads_dir:
            report("  [media] ingen uploads-mapp angiven — media kopieras ej")
            return
        for path in upload_paths:
            rel = path[len(UPLOADS_LOCAL_PREFIX):].split("?")[0]
            src = os.path.join(self.uploads_dir, *rel.split("/"))
            dst = os.path.join(REPO, "public", UPLOADS_LOCAL_PREFIX.lstrip("/"), *rel.split("/"))
            if not os.path.exists(src):
                report(f"  [media saknas] {rel}")
                continue
            if os.path.exists(dst):
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)

    # --- page mapping ----------------------------------------------------
    WRAPPERS = ("buttons", "button", "column", "group", "row", "stack")

    def map_blocks(self, page: WpRow) -> list[dict]:
        content = page[COL_CONTENT].replace(UPLOADS_URL_PREFIX, UPLOADS_LOCAL_PREFIX)
        out: list[dict] = []
        for gb in parse_gutenberg(content):
            out.extend(self.map_one(page, gb))
        return out

    def map_one(self, page: WpRow, gb: "GBlock") -> list[dict]:
        """Mappa ett Gutenberg-block (rekursivt för wrappers) till Tina-block."""
        html = gb.html.strip()
        name = gb.name
        if name == "spacer":
            return []
        if not html and not gb.children and gb.attrs.get("url") is None:
            return []
        out: list[dict] = []
        if name in ("paragraph", "heading", "list", "quote", "table"):
            md = html_to_markdown(html)
            if md:
                out.append({"_template": "content", "background": "light", "body": md})
        elif name == "html":
            if "bibeln.se" in html:
                out.append({"_template": "bibelord", "background": "light", "heading": "Dagens bibelord"})
            elif md := html_to_markdown(html):
                out.append({"_template": "content", "background": "light", "body": md})
            elif html and strip_tags(html) == "":
                # rå markup utan synlig text (iframes/script) — behålls som HTML
                out.append({"_template": "content", "background": "light", "body": html})
        elif name == "cover":
            url = gb.attrs.get("url") or (re.search(r'src="([^"]+)"', html) or type("M", (), {"group": lambda s, g: ""})()).group(1)
            h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
            ptag = re.search(r"<p[^>]*>(.*?)</p>", html, re.S)
            hero: dict = {
                "_template": "hero",
                "background": "navy",
                "headline": strip_tags(h1.group(1)) if h1 else (page[COL_TITLE] or "Välkommen"),
                "tagline": strip_tags(ptag.group(1)) if ptag else "",
                "starfield": False,
            }
            if url:
                hero["image"] = {"src": url, "alt": page[COL_TITLE] or ""}
            out.append(hero)
        elif name == "columns":
            img_urls = collect_upload_paths(html)[:3]
            links = re.findall(r"<a[^>]*href=\"([^\"]+)\"", html)
            alts = re.findall(r"<img[^>]*alt=\"([^\"]*)\"", html)
            if len(img_urls) >= 2 and links:
                items = []
                for i, u in enumerate(img_urls):
                    items.append({
                        "image": u,
                        "alt": alts[i] if i < len(alts) else "",
                        "title": alts[i] or (links[i].rsplit("/", 1)[-1] if i < len(links) else "Läs mer"),
                        "link": links[i] if i < len(links) else "#",
                    })
                out.append({"_template": "linkcard", "background": "light", "heading": "", "items": items})
            elif gb.children:
                # varje WP-kolumn mappas separat (t ex kontaktkort på /kontakt)
                for child in gb.children:
                    out.extend(self.map_one(page, child))
            else:
                md = html_to_markdown(html)
                if md:
                    out.append({"_template": "content", "background": "light", "body": md})
        elif name == "image":
            m = re.search(r'src="([^"]+)"', html)
            if m:
                link = re.search(r'href="([^"]+)"', html)
                out.append({
                    "_template": "linkcard",
                    "background": "light",
                    "heading": "",
                    "items": [{
                        "image": m.group(1),
                        "alt": "",
                        "title": page[COL_TITLE] or "",
                        "link": link.group(1) if link else "#",
                    }],
                })
        elif name in ("buttons", "button"):
            # knappar -> ett enda content-block med [text](länk) per knapp
            pairs = []
            for href, label in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, flags=re.S):
                text = strip_tags(html_mod.unescape(label))
                if href and text and href != text:
                    pairs.append(f"[{text}]({href})")
            if pairs:
                out.append({"_template": "content", "background": "light", "body": "\n".join(pairs)})
        elif name in ("column", "group", "row", "stack"):
            for child in gb.children:
                out.extend(self.map_one(page, child))
            # synligt textinnehåll i wrapperns egen markup tar vi också med
            md = html_to_markdown(html)
            if md:
                out.append({"_template": "content", "background": "light", "body": md})
        elif name == "shortcode":
            cal = re.search(r"\[calendar[^]]*id=\"?(\d+)", html)
            if cal or "kalender.efsvikbolandet.se" in html or re.search(r"<iframe", html):
                out.append({
                    "_template": "calendar",
                    "background": "light",
                    "heading": "På gång",
                    "icalUrl": self.ical_url,
                })
                report(f"  [kalender] shortcode id {cal.group(1) if cal else '?'} i {page[COL_SLUG]} — icalUrl sätts från wp_options")
            else:
                report(f"  [shortcode okänd] {html[:80]!r} i {page[COL_SLUG]}")
        elif html:
            # Generös fallback: allt annat -> Content (markdown)
            report(f"  [omappat block: {name}] i {page[COL_SLUG]} -> Content")
            md = html_to_markdown(html)
            if md:
                out.append({"_template": "content", "background": "light", "body": md})
        return out


# ---------------------------------------------------------------------------
# Dokument-export
# ---------------------------------------------------------------------------

def frontmatter(meta: dict) -> str:
    clean = {k: v for k, v in meta.items() if v not in ("", None, [], {})}
    dumped = yaml.safe_dump(clean, allow_unicode=True, sort_keys=False)
    return "---\n" + dumped + "---\n"


def export_page(ex: Exporter, row: WpRow) -> tuple[str, str, list[str]] | None:
    blocks = ex.map_blocks(row)
    if not blocks:
        report(f"  [tom] {row[COL_SLUG]} — hoppas över")
        return None
    meta = {"seoTitle": row[COL_TITLE] or row[COL_SLUG], "blocks": blocks}
    path = os.path.join(REPO, "src", "content", "page", f"{row[COL_SLUG]}.mdx")
    return path, frontmatter(meta), collect_upload_paths("\n".join(json.dumps(b) for b in blocks))


def _norm(s: str) -> str:
    return s.lower().replace("ä", "a").replace("å", "a").replace("ö", "o")


def find_utsikrift_variant(pdf_path: str, ex: Exporter) -> str | None:
    """Hitta utskrifts-PDF:n till en skärm-PDF via filnamnet (skarmversion <-> utskriftversion)."""
    norm_name = os.path.basename(_norm(pdf_path))
    if "skarmversion" not in norm_name and "utskriftversion" not in norm_name:
        return None
    # -1-suffixet (dubblett i uploads) tas bort så både XX.pdf och XX-1.pdf går att matcha
    base = re.sub(r"(-\d+)?\.pdf$", "", norm_name)
    marker = "skarmversion" if "skarmversion" in base else "utskriftversion"
    other = "utskriftversion" if marker == "skarmversion" else "skarmversion"
    other_base = base.replace(marker, other)
    variants = {
        UPLOADS_LOCAL_PREFIX + os.path.basename(g)
        for g in ex.attachment_guid.values()
        if g.lower().endswith(".pdf")
        and re.sub(r"(-\d+)?\.pdf$", "", os.path.basename(_norm(g))) == other_base
    }
    return next(iter(sorted(variants)), None)


def export_blog_post(ex: Exporter, row: WpRow) -> tuple[str, str, list[str]]:
    post_id = int(row[COL_ID])
    pdf_path = None
    content = row[COL_CONTENT].replace(UPLOADS_URL_PREFIX, UPLOADS_LOCAL_PREFIX)
    post_pdfs = []
    for att_id, parent in ex.attachment_parent.items():
        if parent != post_id:
            continue
        guid = ex.attachment_guid.get(att_id, "")
        if guid.endswith(".pdf"):
            post_pdfs.append(UPLOADS_LOCAL_PREFIX + guid.split("uploads/")[-1])
    pdf_path = next(iter(collect_upload_paths(content)), None)
    if pdf_path and not pdf_path.lower().endswith(".pdf"):
        pdf_path = None
    if pdf_path:
        post_pdfs.append(pdf_path)
    if len(post_pdfs) > 1:
        # föredra skärmversionen som huvud-PDF
        screen = [p for p in post_pdfs if "skarmversion" in _norm(p) or "skärmversion" in p.lower()]
        pdf_path = screen[0] if screen else post_pdfs[0]
    elif post_pdfs:
        pdf_path = post_pdfs[0]
    if not pdf_path:
        body = strip_tags(row[COL_EXCERPT]) or "Nyhetsbrevet publiceras nedan som nedladdningsbar fil i den gamla sajten."
        report(f"  [nyhetsbrev saknar pdf] {row[COL_SLUG]}")
    elif pdf_path.lower().endswith(".pdf"):
        # PDF:n renderas som inbäddad förhandsvisning av BlogBody-listingen;
        # body behåller en klickbar länk för nedladdning/utskrift.
        body = f"[Ladda ner {row[COL_TITLE] or 'Nyhetsbrev'}]({pdf_path})"
    else:
        body = strip_tags(row[COL_EXCERPT]) or ""
    meta = {
        "title": row[COL_TITLE],
        "pubDate": row[COL_DATE].replace(" ", "T")[:19] + ".000Z",
        "description": strip_tags(row[COL_EXCERPT]) or f"Nyhetsbrev {row[COL_DATE][:7]}",
    }
    if pdf_path:
        meta["pdf"] = pdf_path
        utskrift = find_utsikrift_variant(pdf_path, ex)
        if utskrift and utskrift != pdf_path:
            meta["pdfUtskrift"] = utskrift
    path = os.path.join(REPO, "src", "content", "blog", f"{row[COL_SLUG]}.mdx")
    uploads = collect_upload_paths(body)
    return path, frontmatter(meta) + body + "\n", uploads


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    sql_path = sys.argv[1]
    uploads_dir = sys.argv[2] if len(sys.argv) > 2 else None
    ex = Exporter(sql_path, uploads_dir)
    report(f"publicerade sidor/inlägg: {len(ex.usable)}")

    pages_ok = 0
    for row in sorted(ex.usable, key=lambda r: int(r[COL_ID])):
        report(f"{row[COL_TYPE]:>5} #{row[COL_ID]} /{row[COL_SLUG]} — {row[COL_TITLE][:50]}")
        if row[COL_TYPE] == "post":
            doc = export_blog_post(ex, row)
        else:
            doc = export_page(ex, row)
        if doc is None:
            continue
        path, text, uploads = doc
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(text)
        ex.copy_media(uploads)
        pages_ok += 1

    redirect_path = os.path.join(REPO, "public", "_redirects")
    lines = []
    for row in sorted(ex.usable, key=lambda r: int(r[COL_ID])):
        if row[COL_TYPE] == "page":
            lines.append(f"/{row[COL_SLUG]}/ /{row[COL_SLUG]} 301")
    lines.append("/wp-content/uploads/* /wp-content/uploads/:splat 301")
    open(redirect_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    report(f"redirects: {redirect_path} ({len(lines)} rader)")

    report(f"\nexponerade dokument: {pages_ok}")
    report_path = os.path.join(REPO, "updraft-export-report.txt")
    open(report_path, "w", encoding="utf-8").write("\n".join(REPORT_LINES) + "\n")
    report(f"rapport: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
