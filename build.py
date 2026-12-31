#!/usr/bin/env python3
"""Zero-dependency Markdown-to-HTML static site builder for berkeley.casa."""

from __future__ import annotations

import html
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"

APPLY_URL = "https://forms.gle/ZrSmDpgxxrLnLpK37"

NAV_ITEMS = [
    ("index", "Home", "index.html"),
    ("rooms", "Rooms", "rooms.html"),
    ("details", "Details", "details.html"),
    ("neighborhood", "Neighborhood", "neighborhood.html"),
    ("contact", "Contact", "contact.html"),
    ("jp", "日本語", "jp.html"),
]


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    raw_meta = text[4:end]
    body = text[end + 5 :]
    meta: dict[str, str] = {}
    for line in raw_meta.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        meta[k.strip()] = v
    return meta, body


def render_inline(text: str) -> str:
    # Escape HTML first
    s = html.escape(text)
    # Inline images ![alt](src)
    s = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: f'<img src="{m.group(2)}" alt="{m.group(1)}" loading="lazy" class="inline-photo lightbox-trigger">',
        s,
    )
    # Links [label](url)
    def _link(m: re.Match[str]) -> str:
        label, url = m.group(1), m.group(2)
        ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith("http") else ""
        return f'<a href="{url}"{ext}>{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, s)
    # Bold **text**
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    # Italic *text*
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    return s


def render_markdown_lines(lines: list[str]) -> str:
    out: list[str] = []
    in_ul = False
    para: list[str] = []

    def flush_para() -> None:
        nonlocal para
        if para:
            out.append(f"<p>{render_inline(' '.join(para))}</p>")
            para = []

    def close_ul() -> None:
        nonlocal in_ul
        if in_ul:
            out.append("</ul>")
            in_ul = False

    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            flush_para()
            close_ul()
            continue
        if stripped == "---":
            flush_para()
            close_ul()
            out.append('<hr class="section-divider">')
            continue
        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            flush_para()
            close_ul()
            level = len(m_h.group(1))
            out.append(f"<h{level}>{render_inline(m_h.group(2))}</h{level}>")
            continue
        if stripped.startswith("- ") or stripped.startswith("* "):
            flush_para()
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{render_inline(stripped[2:].strip())}</li>")
            continue
        if in_ul:
            close_ul()
        para.append(stripped)

    flush_para()
    close_ul()
    return "\n".join(out)


def render_body(body: str) -> str:
    lines = body.splitlines()
    out: list[str] = []
    buf: list[str] = []
    feature_idx = 0
    i = 0

    def flush_buf() -> None:
        nonlocal buf
        if buf:
            rendered = render_markdown_lines(buf)
            if rendered.strip():
                out.append(rendered)
            buf = []

    while i < len(lines):
        line = lines[i].strip()
        if line.startswith(":::") and len(line) > 3:
            flush_buf()
            header = line[3:].strip()
            block_lines: list[str] = []
            depth = 1
            i += 1
            while i < len(lines) and depth > 0:
                cur = lines[i].strip()
                if cur.startswith(":::") and len(cur) > 3:
                    depth += 1
                    block_lines.append(lines[i])
                elif cur == ":::":
                    depth -= 1
                    if depth > 0:
                        block_lines.append(lines[i])
                else:
                    block_lines.append(lines[i])
                i += 1

            if header.startswith("feature"):
                m_img = re.search(r'image="([^"]+)"', header)
                m_alt = re.search(r'alt="([^"]*)"', header)
                img_src = m_img.group(1) if m_img else ""
                img_alt = m_alt.group(1) if m_alt else "Quail House photo"
                rev = " feature--reverse" if feature_idx % 2 == 1 else ""
                feature_idx += 1
                inner = render_markdown_lines(block_lines)
                out.append(
                    f'<section class="feature{rev}">'
                    f'<div class="feature__media">'
                    f'<img src="{html.escape(img_src)}" alt="{html.escape(img_alt)}" loading="lazy" class="lightbox-trigger">'
                    f"</div>"
                    f'<div class="feature__body">{inner}</div>'
                    f"</section>"
                )
            elif header.startswith("gallery"):
                items: list[str] = []
                for gl in block_lines:
                    m = re.match(r"^\s*!\[([^\]]*)\]\(([^)]+)\)\s*$", gl)
                    if m:
                        alt, src = html.escape(m.group(1)), html.escape(m.group(2))
                        items.append(
                            f'<figure class="gallery__item">'
                            f'<img src="{src}" alt="{alt}" loading="lazy" class="lightbox-trigger">'
                            f"</figure>"
                        )
                cols = " gallery--two" if len(items) == 2 else ""
                out.append(f'<div class="gallery{cols}">{"".join(items)}</div>')
            elif header.startswith("badge"):
                variant = header.split()[1] if len(header.split()) > 1 else "info"
                label = " ".join(x.strip() for x in block_lines if x.strip())
                out.append(f'<p class="badge-wrap"><span class="badge badge--{html.escape(variant)}">{render_inline(label)}</span></p>')
            elif header.startswith("room"):
                inner = render_body("\n".join(block_lines))
                out.append(f'<article class="card room-card">{inner}</article>')
            elif header.startswith("card"):
                inner = render_body("\n".join(block_lines))
                out.append(f'<section class="card">{inner}</section>')
            elif header.startswith("grid"):
                cols_cls = " card-grid--two" if "2" in header else ""
                inner = render_body("\n".join(block_lines))
                out.append(f'<div class="card-grid{cols_cls}">{inner}</div>')
            elif header.startswith("tile"):
                m_kicker = re.search(r'kicker="([^"]+)"', header)
                kicker_html = f'<div class="tile__kicker">{html.escape(m_kicker.group(1))}</div>' if m_kicker else ""
                inner = render_body("\n".join(block_lines))
                out.append(f'<div class="tile">{kicker_html}{inner}</div>')
            elif header.startswith("highlights"):
                cards: list[str] = []
                for hl in block_lines:
                    parts = [p.strip() for p in hl.split("|")]
                    if len(parts) >= 2:
                        cards.append(
                            f'<div class="highlight-item">'
                            f'<div class="highlight-item__title">{html.escape(parts[0])}</div>'
                            f'<div class="highlight-item__sub">{html.escape(parts[1])}</div>'
                            f"</div>"
                        )
                out.append(f'<div class="highlight-grid">{"".join(cards)}</div>')
            elif header.startswith("checklist"):
                inner = render_markdown_lines(block_lines)
                out.append(f'<div class="checklist">{inner}</div>')
            elif header.startswith("scores"):
                cards: list[str] = []
                for sl in block_lines:
                    parts = [p.strip() for p in sl.split("|")]
                    if len(parts) >= 3:
                        cards.append(
                            f'<div class="score-card">'
                            f'<div class="score-card__num">{html.escape(parts[0])}</div>'
                            f'<div class="score-card__label">{html.escape(parts[1])}</div>'
                            f'<div class="score-card__sub">{html.escape(parts[2])}</div>'
                            f"</div>"
                        )
                out.append(f'<div class="score-grid">{"".join(cards)}</div>')
            elif header.startswith("cta"):
                inner = render_markdown_lines(block_lines)
                out.append(
                    f'<section class="cta-box">{inner}'
                    f'<div class="cta-box__actions">'
                    f'<a class="btn btn--primary" href="{APPLY_URL}" target="_blank" rel="noopener noreferrer">Apply / Request a Tour</a>'
                    f'<a class="btn btn--secondary" href="mailto:rent@berkeley.casa">Email rent@berkeley.casa</a>'
                    f"</div></section>"
                )
            elif header.startswith("map"):
                out.append(
                    '<div class="map-wrap">'
                    '<iframe title="Quail House — 1314 Cedar St, Berkeley, CA 94702" '
                    'src="https://www.google.com/maps?q=1314+Cedar+St,+Berkeley,+CA+94702&output=embed" '
                    'loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>'
                    "</div>"
                )
            else:
                out.append(render_markdown_lines(block_lines))
        else:
            buf.append(lines[i])
            i += 1

    flush_buf()
    return "\n".join(out)


def render_page(slug: str, meta: dict[str, str], body_html: str) -> str:
    lang = meta.get("lang", "en")
    title = meta.get("title", "Quail House")
    description = meta.get(
        "description",
        "Quail House — Furnished private rooms in North Berkeley near BART and UC Berkeley. Utilities and gigabit fiber included.",
    )
    hero_img = meta.get("hero_image", "assets/images/800822720.jpg")
    hero_title = meta.get("hero_title", title)
    hero_sub = meta.get("hero_subtitle", "")
    hero_sub2 = meta.get("hero_subtitle2", "")
    avail_title = meta.get("availability_title", "")
    avail_text = meta.get("availability_text", "")
    is_home = slug == "index"

    nav_links: list[str] = []
    for nav_slug, label, href in NAV_ITEMS:
        active = ' aria-current="page" class="nav__link is-active"' if nav_slug == slug else ' class="nav__link"'
        nav_links.append(f'<a href="{href}"{active}>{label}</a>')
    nav_links.append(
        f'<a href="{APPLY_URL}" class="nav__link nav__apply" target="_blank" rel="noopener noreferrer">'
        f'{"APPLY" if lang == "en" else "APPLY / 申込"}</a>'
    )

    avail_html = ""
    if avail_title or avail_text:
        avail_html = (
            '<div class="availability-banner">'
            '<div class="container availability-banner__inner">'
            f'<h2 class="availability-banner__title">{html.escape(avail_title)}</h2>'
            f'<p class="availability-banner__text">{html.escape(avail_text)}</p>'
            f'</div></div>'
        )

    hero_cls = "hero hero--home" if is_home else "hero"
    sub_html = f'<p class="hero__sub">{html.escape(hero_sub)}</p>' if hero_sub else ""
    sub2_html = f'<p class="hero__sub2">{html.escape(hero_sub2)}</p>' if hero_sub2 else ""

    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} — Quail House</title>
  <meta name="description" content="{html.escape(description)}">
  <meta property="og:title" content="{html.escape(title)} — Quail House">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://berkeley.casa/{'' if slug == 'index' else slug + '.html'}">
  <meta property="og:image" content="https://berkeley.casa/{html.escape(hero_img)}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600&family=Quattrocento+Sans:wght@400;700&family=Quattrocento:wght@400;700&display=swap" rel="stylesheet">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='10' fill='%23222222'/%3E%3Ctext x='50%25' y='54%25' dominant-baseline='middle' text-anchor='middle' font-family='Georgia,serif' font-weight='700' font-size='36' fill='%23ffffff'%3EQ%3C/text%3E%3C/svg%3E">
  <link rel="stylesheet" href="assets/style.css">
</head>
<body>
  <header class="site-header">
    <div class="container header__inner">
      <div class="header__top">
        <a href="index.html" class="brand">QUAIL HOUSE</a>
        <button class="nav-toggle" type="button" aria-label="Toggle menu" aria-expanded="false">
          <span></span><span></span><span></span>
        </button>
      </div>
      <nav class="site-nav" aria-label="Main navigation">
        {''.join(nav_links)}
      </nav>
    </div>
  </header>

  <div class="hero-wrap">
    <section class="{hero_cls}" style="background-image: url('{html.escape(hero_img)}');">
      <div class="hero__overlay"></div>
      <div class="hero__content">
        <h1>{html.escape(hero_title)}</h1>
        {sub_html}
        {sub2_html}
      </div>
    </section>
  </div>

  {avail_html}

  <main class="container main-content">
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container footer__inner">
      <div>
        <strong>Quail House</strong> · 1314 Cedar St, Unit B, Berkeley, CA 94702<br>
        <a href="tel:+16504693644">(650) 469-3644</a> · <a href="mailto:rent@berkeley.casa">rent@berkeley.casa</a> · English &amp; 日本語
      </div>
      <div class="footer__links">
        <a href="index.html">Home</a>
        <a href="rooms.html">Rooms</a>
        <a href="details.html">Details</a>
        <a href="neighborhood.html">Neighborhood</a>
        <a href="contact.html">Contact</a>
        <a href="jp.html">日本語</a>
        <a href="{APPLY_URL}" target="_blank" rel="noopener noreferrer">Apply</a>
      </div>
    </div>
  </footer>

  <div class="lightbox" id="lightbox" aria-hidden="true" role="dialog" aria-label="Photo viewer">
    <button class="lightbox__close" type="button" aria-label="Close">&times;</button>
    <button class="lightbox__prev" type="button" aria-label="Previous photo">&#8249;</button>
    <img class="lightbox__img" src="" alt="">
    <button class="lightbox__next" type="button" aria-label="Next photo">&#8250;</button>
    <div class="lightbox__caption"></div>
  </div>
  <script src="assets/site.js" defer></script>
</body>
</html>
"""


def main() -> None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")
    cname = ROOT / "CNAME"
    if cname.exists():
        shutil.copy2(cname, DIST_DIR / "CNAME")
    # Disable Jekyll on GitHub Pages
    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")

    for md_path in sorted(CONTENT_DIR.glob("*.md")):
        slug = md_path.stem
        meta, body = parse_frontmatter(md_path.read_text(encoding="utf-8"))
        body_html = render_body(body)
        page_html = render_page(slug, meta, body_html)
        out_path = DIST_DIR / f"{slug}.html"
        out_path.write_text(page_html, encoding="utf-8")
        print(f"Built {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
