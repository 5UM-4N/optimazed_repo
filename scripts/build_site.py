#!/usr/bin/env python3
"""Build a static documentation site from the Markdown tree without dependencies.

Converts README, docs/ and examples/ Markdown files to HTML with navigation,
prev/next links and a client-side search index. Output is a plain static site
suitable for GitHub Pages.
"""

from __future__ import annotations

import argparse
import html
import json
import posixpath
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "site"
CORPUS_FILES = ("README.md", "README.en.md", "CHANGELOG.md")
CORPUS_DIRS = ("docs", "examples")
SKIP_PARTS = {"__pycache__", "work", ".venv", "site", "node_modules", "reports", ".git", ".github", ".opencode", "harness2", "skills", "agents"}
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
TABLE_SPLIT = re.compile(r"^\s*\|[\s:|-]+\|\s*$")
LIST_ITEM = re.compile(r"^(\s*)([-*]|\d+[.)])\s+(.*)$")
FENCE = re.compile(r"^\s*(```|~~~)\s*([A-Za-z0-9_-]*)\s*$")
BLOCKQUOTE = re.compile(r"^\s*>\s?(.*)$")


def escape(text: str) -> str:
    return html.escape(text, quote=False)


def is_corpus(path: Path) -> bool:
    if any(part.startswith(".") or part in SKIP_PARTS for part in path.parts):
        return False
    if path.name in CORPUS_FILES:
        return True
    parts = path.parts
    return bool(parts) and parts[0] in CORPUS_DIRS and path.suffix == ".md"


def collect_corpus() -> list[Path]:
    files = [
        path.relative_to(ROOT)
        for path in sorted(ROOT.rglob("*.md"))
        if not path.is_symlink() and is_corpus(path.relative_to(ROOT))
    ]
    ordered = [Path(name) for name in CORPUS_FILES if (ROOT / name).is_file()]
    ordered.extend(path for path in files if path.as_posix() not in CORPUS_FILES)
    return ordered


def relative_url(url: str, page_dir: Path) -> str:
    base = page_dir.as_posix().strip("/") or "."
    return posixpath.relpath(url, base) if base != "." else url


def page_url(path: Path) -> str:
    if path.is_absolute():
        relative = path.resolve().relative_to(ROOT.resolve()).as_posix()
    else:
        relative = path.as_posix()
    if relative == "README.md":
        return "index.html"
    return relative[:-3] + ".html"


def rewrite_link(target: str, page_dir: Path) -> str:
    if "://" in target or target.startswith("#"):
        return target
    clean, _, anchor = target.partition("#")
    if not clean:
        return target
    path = Path(unquote(clean))
    if path.suffix != ".md":
        return target
    resolved = (ROOT / page_dir / path).resolve()
    if not resolved.is_relative_to(ROOT.resolve()):
        return target
    return relative_url(page_url(resolved), page_dir) + ("#" + anchor if anchor else "")


def inline(text: str, page_dir: Path) -> str:
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\s][^*]*?)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{escape(rewrite_link(m.group(2), page_dir))}">{m.group(1)}</a>', text)
    return text


def slug(text: str) -> str:
    value = re.sub(r"[^\wа-яёА-ЯЁ-]+", "-", text.lower()).strip("-")
    return value[:60] or "section"


def markdown_to_html(text: str, page_dir: Path) -> tuple[str, str]:
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                lines = lines[index + 1 :]
                break

    body: list[str] = []
    title = ""
    fence: str | None = None
    fence_buffer: list[str] = []
    list_stack: list[str] = []
    open_li = False
    paragraph: list[str] = []
    table: list[list[str]] = []

    def close_paragraph() -> None:
        if paragraph:
            body.append("<p>" + inline(" ".join(paragraph), page_dir) + "</p>")
            paragraph.clear()

    def close_table() -> None:
        if not table:
            return
        rows = table
        body.append("<table><tbody>")
        for row in rows:
            body.append("<tr>" + "".join(f"<td>{inline(cell, page_dir)}</td>" for cell in row) + "</tr>")
        body.append("</tbody></table>")
        table.clear()

    def close_list() -> None:
        nonlocal open_li
        while list_stack:
            if open_li:
                body.append("</li>")
                open_li = False
            body.append(f"</{list_stack.pop()}>")

    for line in lines:
        fence_match = FENCE.match(line)
        if fence_match:
            if fence is None:
                close_paragraph()
                close_table()
                close_list()
                fence, fence_buffer = fence_match.group(1), []
            else:
                body.append(
                    "<pre><code>"
                    + escape("\n".join(fence_buffer))
                    + "</code></pre>"
                )
                fence, fence_buffer = None, []
            continue
        if fence is not None:
            fence_buffer.append(line)
            continue

        heading = HEADING.match(line)
        if heading:
            close_paragraph()
            close_table()
            close_list()
            level = len(heading.group(1))
            title_text = heading.group(2).strip()
            if level == 1 and not title:
                title = title_text
            identifier = slug(title_text)
            body.append(
                f"<h{level} id=\"{identifier}\">{inline(title_text, page_dir)}</h{level}>"
            )
            continue

        if TABLE_ROW.match(line):
            close_paragraph()
            close_list()
            if TABLE_SPLIT.match(line):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            table.append(cells)
            continue
        close_table()

        quote = BLOCKQUOTE.match(line)
        if quote:
            close_paragraph()
            close_list()
            body.append("<blockquote><p>" + inline(quote.group(1), page_dir) + "</p></blockquote>")
            continue

        item = LIST_ITEM.match(line)
        if item:
            close_paragraph()
            indent, marker, content = item.groups()
            depth = min(len(indent) // 2, 1)
            tag = "ul" if marker in {"-", "*"} else "ol"
            while len(list_stack) > depth + 1:
                if open_li:
                    body.append("</li>")
                    open_li = False
                body.append(f"</{list_stack.pop()}>")
            if list_stack and len(list_stack) == depth + 1 and list_stack[-1] != tag:
                if open_li:
                    body.append("</li>")
                    open_li = False
                body.append(f"</{list_stack.pop()}>")
            if open_li:
                body.append("</li>")
                open_li = False
            if len(list_stack) < depth + 1:
                body.append(f"<{tag}>")
                list_stack.append(tag)
            body.append("<li>" + inline(content, page_dir))
            open_li = True
            continue
        close_list()

        if not line.strip():
            close_paragraph()
            continue
        paragraph.append(line.strip())

    close_paragraph()
    close_table()
    close_list()
    if fence is not None:
        body.append("<pre><code>" + escape("\n".join(fence_buffer)) + "</code></pre>")
    return "\n".join(body), title or "Без названия"


STYLE = """:root {
  --bg: #0f1117; --panel: #161a23; --text: #d7dae2; --muted: #9aa2b1;
  --accent: #6ea8fe; --border: #262b38; --code-bg: #1c2130;
}
* { box-sizing: border-box; }
body { margin: 0; font: 15px/1.65 -apple-system, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.layout { display: flex; min-height: 100vh; }
nav.sidebar { width: 280px; flex: 0 0 280px; background: var(--panel); border-right: 1px solid var(--border); padding: 16px; overflow-y: auto; position: sticky; top: 0; height: 100vh; }
nav.sidebar h1 { font-size: 16px; margin: 0 0 12px; }
nav.sidebar h1 a { color: var(--text); }
nav.sidebar .group { margin: 14px 0 6px; font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
nav.sidebar ul { list-style: none; margin: 0; padding: 0; }
nav.sidebar li { margin: 2px 0; }
nav.sidebar li a { display: block; padding: 4px 8px; border-radius: 6px; color: var(--text); font-size: 13.5px; }
nav.sidebar li a:hover { background: var(--border); text-decoration: none; }
nav.sidebar li a.active { background: var(--border); color: var(--accent); }
main { padding: 28px 40px; max-width: 980px; }
#search-box { width: 100%; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg); color: var(--text); font-size: 13.5px; }
#search-results { margin-top: 8px; }
#search-results .hit { padding: 6px 8px; border-radius: 6px; }
#search-results .hit:hover { background: var(--border); }
#search-results .hit .snippet { display: block; color: var(--muted); font-size: 12.5px; }
.content h1 { font-size: 26px; margin: 8px 0 16px; }
.content h2 { font-size: 20px; margin: 26px 0 10px; border-bottom: 1px solid var(--border); padding-bottom: 4px; }
.content h3 { font-size: 17px; margin: 20px 0 8px; }
.content pre { background: var(--code-bg); border: 1px solid var(--border); border-radius: 8px; padding: 12px; overflow-x: auto; font-size: 13px; }
.content code { background: var(--code-bg); border-radius: 4px; padding: 1px 5px; font-size: 13px; }
.content pre code { padding: 0; background: none; }
.content table { border-collapse: collapse; margin: 12px 0; display: block; overflow-x: auto; }
.content td { border: 1px solid var(--border); padding: 6px 10px; font-size: 14px; }
.content blockquote { border-left: 3px solid var(--accent); margin: 10px 0; padding: 4px 12px; color: var(--muted); }
.content ul, .content ol { padding-left: 24px; }
.pager { display: flex; justify-content: space-between; margin-top: 40px; border-top: 1px solid var(--border); padding-top: 14px; }
.pager span { color: var(--muted); font-size: 13px; display: block; }
footer.site { margin: 30px 0 0; color: var(--muted); font-size: 12.5px; }
@media (max-width: 900px) { .layout { flex-direction: column; } nav.sidebar { position: static; width: auto; height: auto; } }
"""

SEARCH_JS = """(function () {
  var box = document.getElementById('search-box');
  var out = document.getElementById('search-results');
  var index = null;
  function load() {
    if (index || !box) return;
    fetch(SITE_ROOT + 'search-index.json').then(function (r) { return r.json(); }).then(function (data) { index = data; if (box.value) run(); });
  }
  function run() {
    var query = box.value.trim().toLowerCase();
    if (!index) { load(); return; }
    if (query.length < 2) { out.innerHTML = ''; return; }
    var terms = query.split(/\\s+/).filter(Boolean);
    var scored = [];
    for (var i = 0; i < index.length; i++) {
      var page = index[i];
      var score = 0;
      for (var t = 0; t < terms.length; t++) {
        var term = terms[t];
        if (page.title.toLowerCase().indexOf(term) !== -1) score += 5;
        if (page.text.indexOf(term) !== -1) score += 1;
      }
      if (score > 0) scored.push([score, page]);
    }
    scored.sort(function (a, b) { return b[0] - a[0]; });
    var html = '';
    scored.slice(0, 10).forEach(function (item) {
      var page = item[1];
      var snippet = '';
      for (var t = 0; t < terms.length && !snippet; t++) {
        var at = page.text.indexOf(terms[t]);
        if (at !== -1) snippet = page.text.slice(Math.max(0, at - 40), at + 90);
      }
      html += '<a class="hit" href="' + SITE_ROOT + page.url + '">' + page.title +
        '<span class="snippet">' + snippet + '</span></a>';
    });
    out.innerHTML = html || '<span class="snippet">Ничего не найдено.</span>';
  }
  if (box) {
    box.addEventListener('input', run);
    box.addEventListener('focus', load);
  }
})();
"""


def strip_markdown(text: str) -> str:
    text = re.sub(r"```[a-zA-Z0-9_-]*\n.*?\n```", " ", text, flags=re.DOTALL)
    text = re.sub(r"```[a-zA-Z0-9_-]*.*", " ", text)
    text = re.sub(r"[|#>*`_]", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def build(out: Path, quiet: bool = False) -> dict:
    corpus = collect_corpus()
    if not corpus:
        raise ValueError("no markdown corpus found")
    if out.resolve() == ROOT.resolve():
        raise ValueError("output directory must not be the repository root")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    pages = []
    entries = []
    for path in corpus:
        raw = (ROOT / path).read_text(encoding="utf-8")
        body, fallback_title = markdown_to_html(raw, path.parent)
        title = fallback_title
        if path.name == "README.en.md":
            title = "AI SDLC Control Plane — English summary"
        url = page_url(path)
        target = out / url
        target.parent.mkdir(parents=True, exist_ok=True)
        pages.append({"path": path, "url": url, "title": title, "body": body, "source": raw})
        entries.append({"title": title, "url": url, "text": strip_markdown(raw).lower()})

    titles = {page["path"]: page["title"] for page in pages}
    for page in pages:
        page_dir = page["path"].parent
        site_root = relative_url("", page_dir) if False else (posixpath.relpath(".", page_dir.as_posix() or ".") if page_dir.as_posix() not in ("", ".") else "")
        groups: dict[str, list[tuple[str, str, str]]] = {}
        for candidate in corpus:
            url = page_url(candidate)
            label = titles[candidate]
            top = candidate.parts[0]
            section = "Документация" if top == "docs" else ("Примеры" if top == "examples" else "Обзор")
            groups.setdefault(section, []).append((label, url, str(candidate)))
        nav = ['<nav class="sidebar">', '<h1><a href="index.html">AI SDLC Control Plane</a></h1>']
        nav.append('<input id="search-box" type="search" placeholder="Поиск по документации..." autocomplete="off">')
        nav.append('<div id="search-results"></div>')
        for section in sorted(groups):
            nav.append(f'<div class="group">{escape(section)}</div>')
            nav.append("<ul>")
            for label, url, _ in groups[section]:
                active = " class=\"active\"" if url == page["url"] else ""
                nav.append(f'<li><a href="{relative_url(url, page_dir)}"{active}>{escape(label)}</a></li>')
            nav.append("</ul>")
        nav.append("</nav>")

        index = [item for item in corpus if item != page["path"]]
        prev_url = relative_url(page_url(index[0]), page_dir) if index else page["url"]
        next_url = relative_url(page_url(index[-1]), page_dir) if index else page["url"]
        prev_title = titles.get(index[0], "") if index else ""
        next_title = titles.get(index[-1], "") if index else ""

        html_page = TEMPLATE.format(
            title=escape(page["title"]),
            style=STYLE,
            nav="\n".join(nav),
            content=page["body"],
            site_root=site_root,
            prev_url=prev_url,
            prev_title=escape(prev_title),
            next_url=next_url,
            next_title=escape(next_title),
        )
        (out / page["url"]).write_text(html_page, encoding="utf-8")

    (out / "style.css").write_text(STYLE, encoding="utf-8")
    (out / "search.js").write_text(SEARCH_JS, encoding="utf-8")
    (out / "search-index.json").write_text(
        json.dumps(entries, ensure_ascii=False), encoding="utf-8"
    )
    (out / ".nojekyll").write_text("", encoding="utf-8")
    if not quiet:
        print(f"Built {len(pages)} pages into {out.relative_to(ROOT)}")
    return {"pages": len(pages), "out": str(out.relative_to(ROOT))}


TEMPLATE = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — AI SDLC Control Plane</title>
<style>{style}</style>
</head>
<body>
<div class="layout">
{nav}
<main>
<article class="content">
{content}
</article>
<div class="pager">
<div><span>Предыдущая</span><a href="{prev_url}">{prev_title}</a></div>
<div style="text-align:right"><span>Следующая</span><a href="{next_url}">{next_title}</a></div>
</div>
<footer class="site">Статическая документация, собранная scripts/build_site.py. Обновляется при изменении Markdown.</footer>
</main>
</div>
<script>var SITE_ROOT = "{site_root}";</script>
<script src="search.js"></script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = build(Path(args.out).expanduser().resolve(), quiet=args.quiet)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
