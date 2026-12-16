#!/usr/bin/env python3
"""Build the GitHub Pages site for the AI 新闻监控 daily briefings.

The briefs live next to this script as YYYY-MM-DD.md.  This script turns them
into a small editorial site in _site/ (index, issue pages, RSS, JSON index).
"""

from __future__ import annotations

import html
import json
import re
import shutil
import xml.sax.saxutils as saxutils
from datetime import date, datetime, timezone
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
BRIEF_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")
SITE_TITLE = "AI 新闻监控"
SITE_DESCRIPTION = "每天 09:00（北京时间）自动更新的中文 AI 新闻简报，聚焦模型与产品发布、应用与落地案例。"
SITE_URL = "https://lattechen925.github.io/ai-news-monitor/"
REPO_URL = "https://github.com/lattechen925/ai-news-monitor"
WEEKDAYS = "一二三四五六日"


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def cn_date(iso_date: str) -> str:
    year, month, day = map(int, iso_date.split("-"))
    weekday = WEEKDAYS[date(year, month, day).weekday()]
    return f"{year} 年 {month} 月 {day} 日（周{weekday}）"


def split_sections(text: str):
    matches = list(re.finditer(r"(?m)^##\s+(.+?)\s*$", text))
    sections = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections.append((match.group(1).strip(), text[match.end():end].strip()))
    return sections


def get_summary(sections) -> str:
    for heading, body in sections:
        if "今日总览" in heading:
            return re.split(r"\n\s*\n", body.strip())[0].strip().replace("\n", " ")
    return ""


def load_brief(path: Path):
    text = path.read_text(encoding="utf-8")
    iso_date = path.name[:10]
    year, month, day = map(int, iso_date.split("-"))
    weekday = WEEKDAYS[date(year, month, day).weekday()]

    meta_match = re.search(r"(?m)^\*\*(.+?)\*\*", text)
    date_label = meta_match.group(1).strip() if meta_match else cn_date(iso_date)
    issue_match = re.search(r"第\s*(\d+)\s*期", text)
    issue_no = f"{int(issue_match.group(1)):02d}" if issue_match else "00"
    window_match = re.search(r"统计窗口：([^·\n]+)", text)
    window = window_match.group(1).strip() if window_match else ""
    note_lines = [line[2:].strip() for line in text.splitlines() if line.startswith("> ")]
    note = " ".join(note_lines).strip()

    sections = split_sections(text)
    summary = get_summary(sections)
    content_sections = [(h, b) for h, b in sections if "信息来源" not in h]
    headline_matches = []
    for heading, body in content_sections:
        for match in re.finditer(r"(?m)^\*\*(\d+)\.\s*(.+?)\*\*\s*$", body):
            headline_matches.append({"number": int(match.group(1)), "title": match.group(2).strip()})

    brief_count = 0
    for heading, body in content_sections:
        brief_count += len(re.findall(r"(?m)^-\s+", body))

    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    word_count = len(re.findall(r"[A-Za-z0-9]+", text))
    reading_min = max(1, round((cjk_count + 2 * word_count) / 500))

    # Markdown body without the masthead, metadata line and pull-quote note.
    lines = text.splitlines()
    body_lines = []
    for index, line in enumerate(lines):
        if index == 0 and line.startswith("# "):
            continue
        if line.startswith("> "):
            continue
        if index < 16 and line.startswith("**") and "统计窗口" in line:
            continue
        body_lines.append(line)
    body_md = "\n".join(body_lines).strip()

    return {
        "iso": iso_date,
        "year": f"{year}",
        "month_day": f"{month:02d}.{day:02d}",
        "weekday": f"周{weekday}",
        "date_label": date_label,
        "issue_no": issue_no,
        "window": window,
        "note": note,
        "summary": summary,
        "headlines": headline_matches,
        "story_count": len(headline_matches),
        "brief_count": brief_count,
        "reading_min": reading_min,
        "body_md": body_md,
    }


def issue_stats(issue) -> str:
    return f"{issue['story_count']} 条精读 · {issue['brief_count']} 条简讯 · 约 {issue['reading_min']} 分钟"


def short_text(text: str, limit: int = 120) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def html_head(title: str, description: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="theme-color" content="#f2eee3" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#11110e" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{SITE_URL}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="AI 新闻监控 · 每日简报" href="feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Manrope:wght@400;600;700;800&family=Noto+Serif+SC:wght@500;600;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
</head>"""


def site_header() -> str:
    return """<a class="skip-link" href="#main">跳到正文</a>
<header class="site-header">
  <div class="shell header-inner">
    <a class="brand" href="./" aria-label="AI 新闻监控首页">
      <span class="brand-mark" aria-hidden="true"><span></span></span>
      <span class="brand-words"><span class="brand-name">AI 新闻监控</span><span class="brand-sub">DAILY SIGNAL</span></span>
    </a>
    <nav class="site-nav" aria-label="站点导航">
      <a href="./#latest">最新一期</a>
      <a href="./#archive">往期存档</a>
      <a href="feed.xml">RSS</a>
    </nav>
  </div>
</header>"""


def site_footer() -> str:
    return f"""<footer class="site-footer">
  <div class="shell footer-main">
    <div>
      <p class="footer-brand">AI 新闻监控</p>
      <p class="footer-line">把 AI 的噪音，筛成每日信号。</p>
    </div>
    <div class="footer-links">
      <a href="{REPO_URL}">GitHub</a>
      <a href="feed.xml">RSS</a>
      <a href="./#archive">往期存档</a>
    </div>
  </div>
  <div class="shell footer-small">每天 09:00（北京时间）更新 · 自动生成 · 原文链接均标注来源</div>
</footer>"""


def progress_markup() -> str:
    return '<div class="read-progress" id="read-progress" aria-hidden="true"></div>'


def progress_script() -> str:
    return """<script>
(() => {
  const bar = document.getElementById('read-progress');
  if (!bar) return;
  const update = () => {
    const root = document.documentElement;
    const max = root.scrollHeight - root.clientHeight;
    bar.style.transform = 'scaleX(' + (max > 0 ? Math.min(root.scrollTop / max, 1) : 0) + ')';
  };
  window.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  update();
})();
</script>"""


def home_page(issues) -> str:
    latest = issues[0]
    latest_url = f"{latest['iso']}.html"
    feature_headlines = "".join(
        f'<li><span class="headline-num">{headline["number"]:02d}</span><span>{esc(headline["title"])}</span></li>'
        for headline in latest["headlines"][:3]
    )
    archive_rows = []
    for issue in issues:
        archive_rows.append(
            f'''<a class="archive-row" href="{issue['iso']}.html">
  <span class="archive-date"><span class="archive-month">{issue['month_day'].split('.')[0]}</span><span class="archive-day">{issue['month_day'].split('.')[1]}</span></span>
  <span class="archive-copy">
    <span class="archive-top"><span class="archive-issue">NO. {issue['issue_no']}</span><span class="archive-when">{issue['year']} · {issue['weekday']}</span></span>
    <span class="archive-title">{esc(issue['headlines'][0]['title'] if issue['headlines'] else issue['date_label'])}</span>
    <span class="archive-summary">{esc(short_text(issue['summary'], 120))}</span>
  </span>
  <span class="archive-arrow" aria-hidden="true">→</span>
</a>'''
        )

    body = f'''{html_head(SITE_TITLE + ' · 每日 AI 简报', SITE_DESCRIPTION)}
<body class="home-page">
{site_header()}
<main id="main" class="shell home">
  <section class="hero" aria-labelledby="hero-title">
    <div class="hero-copy">
      <p class="eyebrow"><span class="pulse-dot" aria-hidden="true"></span>DAILY AI BRIEFING · 每日 09:00 更新</p>
      <h1 id="hero-title">把 AI 的噪音，<br><span class="display-accent">筛成每日信号。</span></h1>
      <p class="hero-lede">每天一份中文简报，读完过去 24 小时最值得关注的两类 AI 动态：<strong>模型与产品发布</strong>、<strong>应用与落地案例</strong>。</p>
      <div class="hero-actions">
        <a class="btn btn-solid" href="{latest_url}">阅读最新一期 <span class="btn-arrow" aria-hidden="true">→</span></a>
        <a class="btn btn-line" href="#archive">浏览往期</a>
      </div>
    </div>
    <div class="signal-art" aria-hidden="true">
      <div class="art-rail art-rail-top"><span>LIVE SIGNAL</span><span>ISSUE {latest['issue_no']}</span></div>
      <div class="radar">
        <span class="ring ring-one"></span><span class="ring ring-two"></span><span class="ring ring-three"></span>
        <span class="radar-sweep"></span><span class="radar-dot"></span>
      </div>
      <div class="art-rail art-rail-bottom"><span>{latest['month_day']} · {latest['weekday']}</span><span>BEIJING · UTC+8</span></div>
    </div>
  </section>

  <section class="block" id="latest" aria-labelledby="latest-title">
    <header class="block-head">
      <div><p class="kicker">01 / LATEST ISSUE</p><h2 id="latest-title">最新一期</h2></div>
      <p class="block-aside">每天 09:00（北京时间）自动更新</p>
    </header>
    <article class="feature-card">
      <a class="feature-cover" href="{latest_url}" tabindex="-1" aria-hidden="true">
        <span class="cover-top"><span>AI NEWS MONITOR</span><span>ISSUE {latest['issue_no']}</span></span>
        <span class="cover-date">{latest['month_day']}</span>
        <span class="cover-bottom"><span>{latest['year']} · {latest['weekday']}</span><span>24H BRIEFING</span></span>
      </a>
      <div class="feature-body">
        <p class="kicker">TODAY'S LEAD · 本期头条</p>
        <h3 class="feature-title"><a href="{latest_url}">{esc(latest['headlines'][0]['title'])}</a></h3>
        <p class="feature-summary">{esc(latest['summary'])}</p>
        <ol class="headline-list">{feature_headlines}</ol>
        <div class="feature-footer"><span class="feature-stats">{issue_stats(latest)}</span><a class="text-link" href="{latest_url}">打开本期 <span aria-hidden="true">↗</span></a></div>
      </div>
    </article>
  </section>

  <section class="block" id="archive" aria-labelledby="archive-title">
    <header class="block-head">
      <div><p class="kicker">02 / ARCHIVE</p><h2 id="archive-title">全部简报</h2></div>
      <p class="block-aside">共 {len(issues)} 期 · 按时间倒序</p>
    </header>
    <div class="archive-list">
{''.join(archive_rows)}
    </div>
  </section>
</main>
{site_footer()}
</body>
</html>
'''
    return body


def render_issue_body(issue):
    """Return (html_body, toc_tokens) for one issue."""
    md = markdown.Markdown(
        extensions=["extra", "sane_lists", "toc"],
        extension_configs={"toc": {"toc_depth": "2-2"}},
    )
    raw = md.convert(issue["body_md"])
    toc_tokens = md.toc_tokens
    raw = re.sub(r"(<h2[^>]*>)\s*[一二三四五六七八九十]+、\s*", r"\1", raw)

    counter = 0

    def story_title(match):
        nonlocal counter
        counter += 1
        return (
            f'<h3 class="story-title" id="story-{counter}">'
            f'<span class="story-num">{int(match.group(1)):02d}</span>'
            f'<span class="story-title-text">{match.group(2).strip()}</span></h3>'
        )

    raw = re.sub(r"<p><strong>(\d+)\.\s*(.+?)</strong></p>", story_title, raw)
    raw = re.sub(
        r"<p><strong>(更多[^<]*)</strong></p>",
        r'<h3 class="briefs-title"><span aria-hidden="true">+</span> \1</h3>',
        raw,
    )
    raw = re.sub(
        r"<p><strong>值得关注</strong>：",
        '<p class="takeaway"><strong class="takeaway-label">值得关注</strong>：',
        raw,
    )
    raw = re.sub(r"<p>(?=<a href=\"[^\"]+\">原文)", '<p class="source-line">', raw)

    overview = re.search(r'<h2[^>]*id="([^"]+)"[^>]*>今日总览</h2>\s*(.*?)(?=<h2)', raw, re.S)
    if overview:
        wrapped = (
            f'<section class="overview" id="{overview.group(1)}">'
            '<p class="kicker">TODAY\'S TAKE</p>'
            '<h2 class="overview-heading">今日总览</h2>'
            f'<div class="overview-text">{overview.group(2).strip()}</div>'
            "</section>\n"
        )
        raw = raw[: overview.start()] + wrapped + raw[overview.end():]

    return raw, toc_tokens


def toc_markup(toc_tokens) -> str:
    rows = []
    for token in toc_tokens:
        if token.get("level") != 2:
            continue
        label = re.sub(r"^[一二三四五六七八九十]+、\s*", "", token["name"]).strip()
        rows.append(f'<a class="toc-link" href="#{esc(token["id"])}">{esc(label)}</a>')
    if not rows:
        return ""
    return (
        '<nav class="toc" aria-label="本期目录"><p class="toc-title">本期目录</p>'
        + "".join(rows)
        + "</nav>"
    )


def issue_page(issue, older, newer) -> str:
    body_html, toc_tokens = render_issue_body(issue)
    toc = toc_markup(toc_tokens)
    description = f"{issue['date_label']} AI 新闻简报：{issue['summary']}"

    older_link = ""
    newer_link = ""
    if older:
        older_link = f'<a class="pager-link pager-older" href="{older["iso"]}.html"><span class="pager-label">← 上一期</span><span class="pager-title">{older["month_day"]} · 第 {older["issue_no"]} 期</span></a>'
    if newer:
        newer_link = f'<a class="pager-link pager-newer" href="{newer["iso"]}.html"><span class="pager-label">下一期 →</span><span class="pager-title">{newer["month_day"]} · 第 {newer["issue_no"]} 期</span></a>'

    page = f'''{html_head(f"{issue['date_label']} · AI 新闻监控", description)}
<body class="issue-page">
{progress_markup()}
{site_header()}
<main id="main" class="shell issue">
  <p class="crumb"><a href="./">← 返回首页</a></p>
  <header class="issue-header">
    <div class="issue-topline"><span class="kicker">ISSUE {issue['issue_no']} / DAILY BRIEFING</span><span class="issue-topdate">{issue['date_label']}</span></div>
    <h1 class="issue-title">AI 新闻监控<span class="title-slash">/</span><span class="issue-title-sub">每日简报</span></h1>
    <div class="issue-facts">
      <span>统计窗口 · {esc(issue['window'])}</span>
      <span>{issue['story_count']} 条精读 · {issue['brief_count']} 条简讯</span>
      <span>约 {issue['reading_min']} 分钟</span>
    </div>
    <p class="issue-note">{esc(issue['note'])}</p>
  </header>
  <div class="issue-layout">
    <aside class="issue-side">
      {toc}
      <div class="side-card">
        <p class="side-card-title">每天 09:00</p>
        <p>一份中文简报，尽览过去 24 小时的 AI 信号。</p>
        <a href="./#archive">浏览全部期数 →</a>
      </div>
    </aside>
    <article class="prose">
{body_html}
    </article>
  </div>
  <nav class="issue-pager" aria-label="上下期导航">{"".join(x for x in [newer_link, '<a class="pager-link pager-home" href="./">全部简报</a>', older_link] if x)}</nav>
</main>
{site_footer()}
{progress_script()}
</body>
</html>
'''
    return page


def build_feed(issues):
    items = []
    for issue in issues:
        pub = datetime.combine(date.fromisoformat(issue["iso"]), datetime.min.time(), tzinfo=timezone.utc)
        pub = pub.replace(hour=1)  # 09:00 Asia/Shanghai
        items.append(
            "    <item>\n"
            f"      <title>{saxutils.escape(issue['date_label'])} · 每日 AI 简报</title>\n"
            f"      <link>{SITE_URL}{issue['iso']}.html</link>\n"
            f"      <guid isPermaLink=\"true\">{SITE_URL}{issue['iso']}.html</guid>\n"
            f"      <pubDate>{pub.strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate>\n"
            f"      <description>{saxutils.escape(issue['summary'])}</description>\n"
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n  <channel>\n'
        f"    <title>{SITE_TITLE}</title>\n"
        f"    <link>{SITE_URL}</link>\n"
        f"    <description>{SITE_DESCRIPTION}</description>\n"
        "    <language>zh-CN</language>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


def build() -> None:
    OUT.mkdir(exist_ok=True)
    paths = sorted(
        (path for path in ROOT.iterdir() if path.is_file() and BRIEF_RE.match(path.name)),
        key=lambda p: p.name,
        reverse=True,
    )
    if not paths:
        raise SystemExit("No dated Markdown briefs found.")

    issues = [load_brief(path) for path in paths]

    for old in OUT.glob("*.html"):
        old.unlink()

    (OUT / "index.html").write_text(home_page(issues), encoding="utf-8")

    for index, issue in enumerate(issues):
        newer = issues[index - 1] if index > 0 else None
        older = issues[index + 1] if index + 1 < len(issues) else None
        (OUT / f"{issue['iso']}.html").write_text(issue_page(issue, older, newer), encoding="utf-8")

    (OUT / "feed.xml").write_text(build_feed(issues), encoding="utf-8")
    (OUT / "issues.json").write_text(
        json.dumps(
            {
                "title": SITE_TITLE,
                "site": SITE_URL,
                "issues": [
                    {
                        "date": issue["iso"],
                        "issue": issue["issue_no"],
                        "summary": issue["summary"],
                        "url": f"{issue['iso']}.html",
                        "stories": issue["story_count"],
                    }
                    for issue in issues
                ],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    shutil.copy2(ROOT / "style.css", OUT / "style.css")
    shutil.copy2(ROOT / "favicon.svg", OUT / "favicon.svg")
    print(f"Built {len(issues)} issue page(s) into {OUT}")


if __name__ == "__main__":
    build()
