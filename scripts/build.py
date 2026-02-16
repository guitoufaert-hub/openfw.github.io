#!/usr/bin/env python3
import json
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
POSTS_DIR = ROOT / "posts"
SECTIONS = [
    ("碎碎念", "thoughts"),
    ("网络技术", "network"),
    ("经济玩卡", "finance"),
    ("羊毛合集", "deals"),
    ("设计案例", "design"),
]


def parse_iso(dt: str) -> datetime:
    return datetime.fromisoformat(dt)


def fmt_rfc2822(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def render_post_html(site: dict, post: dict) -> str:
    title = escape(post["title"])
    summary = escape(post["summary"])
    section = escape(post["section"])
    date = parse_iso(post["date"]).strftime("%Y-%m-%d")
    content_html = "\n".join(f"        <p>{escape(p)}</p>" for p in post.get("content", []))

    return f"""<!doctype html>
<html lang=\"{site.get('language', 'zh-CN')}\">
<head>
  <meta charset=\"UTF-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
  <title>{title} · OpenFW</title>
  <meta name=\"description\" content=\"{summary}\" />
  <meta name=\"robots\" content=\"index,follow\" />
  <meta property=\"og:title\" content=\"{title}\" />
  <meta property=\"og:description\" content=\"{summary}\" />
  <meta property=\"og:type\" content=\"article\" />
  <link rel=\"stylesheet\" href=\"../styles.css\" />
</head>
<body>
  <header class=\"site-header\">
    <div class=\"wrap\">
      <h1>OpenFW</h1>
      <p>{section}</p>
      <nav>
        <a href=\"../index.html\">首页</a>
        <a href=\"../sections/thoughts.html\">碎碎念</a>
        <a href=\"../sections/network.html\">网络技术</a>
        <a href=\"../sections/finance.html\">经济玩卡</a>
        <a href=\"../sections/deals.html\">羊毛合集</a>
        <a href=\"../sections/design.html\">设计案例</a>
      </nav>
    </div>
  </header>
  <main class=\"wrap\">
    <section class=\"panel\">
      <a class=\"back-link\" href=\"../index.html\">← 返回首页</a>
      <div class=\"post-meta\">{section} · {date}</div>
      <h2 class=\"post-title\">{title}</h2>
      <p class=\"post-summary\">{summary}</p>
      <article class=\"article-body\">
{content_html}
      </article>
    </section>
  </main>
  <footer class=\"site-footer\"><div class=\"wrap\">© {datetime.now().year} OpenFW</div></footer>
</body>
</html>
"""


def build_posts(site: dict, posts: list):
    ensure_dir(POSTS_DIR)
    for post in posts:
        slug = post.get("slug")
        if not slug:
            raise ValueError(f"post missing slug: {post.get('id')}")
        html = render_post_html(site, post)
        (POSTS_DIR / f"{slug}.html").write_text(html, encoding="utf-8")


def build_sitemap(site: dict, posts: list):
    base = site["baseUrl"].rstrip("/")
    urls = [f"{base}/", f"{base}/index.html"]
    urls += [f"{base}/sections/{slug}.html" for _, slug in SECTIONS]
    urls += [f"{base}/posts/{p['slug']}.html" for p in posts]

    xml = [
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
        "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">",
    ]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for u in urls:
        xml.append("  <url>")
        xml.append(f"    <loc>{escape(u)}</loc>")
        xml.append(f"    <lastmod>{now}</lastmod>")
        xml.append("  </url>")
    xml.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")


def build_rss(site: dict, posts: list):
    base = site["baseUrl"].rstrip("/")
    sorted_posts = sorted(posts, key=lambda p: parse_iso(p["date"]), reverse=True)

    lines = [
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
        "<rss version=\"2.0\">",
        "<channel>",
        f"  <title>{escape(site['siteName'])}</title>",
        f"  <link>{escape(base + '/')}</link>",
        f"  <description>{escape(site['description'])}</description>",
        "  <language>zh-cn</language>",
    ]

    for p in sorted_posts[:20]:
        link = f"{base}/posts/{p['slug']}.html"
        pub = fmt_rfc2822(parse_iso(p["date"]))
        content = "\n".join(p.get("content", []))
        lines += [
            "  <item>",
            f"    <title>{escape(p['title'])}</title>",
            f"    <link>{escape(link)}</link>",
            f"    <guid>{escape(link)}</guid>",
            f"    <pubDate>{pub}</pubDate>",
            f"    <description>{escape(p['summary'])}</description>",
            f"    <content:encoded><![CDATA[{content}]]></content:encoded>",
            "  </item>",
        ]

    lines += ["</channel>", "</rss>"]
    # add content namespace manually
    rss = "\n".join(lines).replace(
        "<rss version=\"2.0\">",
        '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">'
    ) + "\n"
    (ROOT / "rss.xml").write_text(rss, encoding="utf-8")


def build_robots(site: dict):
    base = site["baseUrl"].rstrip("/")
    txt = f"""User-agent: *
Allow: /

Sitemap: {base}/sitemap.xml
"""
    (ROOT / "robots.txt").write_text(txt, encoding="utf-8")


def validate_posts(posts: list):
    required = {"id", "slug", "section", "title", "date", "summary"}
    seen = set()
    for p in posts:
        miss = required - set(p.keys())
        if miss:
            raise ValueError(f"post {p.get('id')} missing fields: {sorted(miss)}")
        if p["id"] in seen:
            raise ValueError(f"duplicate id: {p['id']}")
        seen.add(p["id"])
        parse_iso(p["date"])


def main():
    site = load_json(DATA_DIR / "site.json")
    posts = load_json(DATA_DIR / "posts.json")
    validate_posts(posts)
    build_posts(site, posts)
    build_sitemap(site, posts)
    build_rss(site, posts)
    build_robots(site)
    (ROOT / ".nojekyll").write_text("\n", encoding="utf-8")
    print(f"Built {len(posts)} posts + sitemap/rss/robots")


if __name__ == "__main__":
    main()
