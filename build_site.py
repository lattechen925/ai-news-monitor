#!/usr/bin/env python3
"""Build the static GitHub Pages site for the AI 新闻监控 daily briefings."""

from __future__ import annotations

import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
BRIEF_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")
WEEKDAYS = "一二三四五六日"


def cn_date(iso_date: str) -> str:
    year, month, day = map(int, iso_date.split("-"))
    weekday = WEEKDAYS[date(year, month, day).weekday()]
    return f"{year} 年 {month} 月 {day} 日（周{weekday}）"


def summary_of(text: str) -> str:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == "## 今日总览":
            for candidate in lines[index + 1 :]:
                value = candidate.strip()
                if value:
                    return value if len(value) <= 150 else value[:149].rstrip() + "…"
    return ""


def issue_card(iso_date: str, text: str) -> str:
    summary = html.escape(summary_of(text) or "点击查看本期 AI 新闻简报。")
    return f'''<article class="issue-card">
  <a class="issue-date" href="{iso_date}.html">{html.escape(cn_date(iso_date))}</a>
  <p>{summary}</p>
  <a class="read-link" href="{iso_date}.html">阅读本期 →</a>
</article>'''


def build() -> None:
    OUT.mkdir(exist_ok=True)
    briefs = sorted(
        (path for path in ROOT.iterdir() if path.is_file() and BRIEF_RE.match(path.name)),
        reverse=True,
    )
    if not briefs:
        raise SystemExit("No dated Markdown briefs found.")

    cards: list[str] = []
    feed: list[dict] = []
    for path in briefs:
        iso_date = path.name[:10]
        text = path.read_text(encoding="utf-8")
        body = markdown.markdown(text, extensions=["extra", "sane_lists"])
        page = (
            "<!doctype html>\n"
            '<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{html.escape(iso_date)} · AI 新闻监控</title>\n"
            '<link rel="stylesheet" href="style.css">\n'
            "</head>\n<body>\n"
            '<header class="site-header"><a class="brand" href="./">AI 新闻监控</a>'
            '<span class="tagline">每日 AI 简报</span></header>\n'
            '<main class="wrap">\n'
            '<nav class="crumbs"><a href="./">← 所有简报</a></nav>\n'
            f'<article class="brief">\n{body}\n</article>\n'
            '<nav class="bottom-nav"><a href="./">← 返回所有简报</a></nav>\n'
            "</main>\n"
            '<footer class="site-footer">数据来自公开来源 · 由 AI 新闻监控定时任务自动生成</footer>\n'
            "</body>\n</html>\n"
        )
        (OUT / f"{iso_date}.html").write_text(page, encoding="utf-8")
        cards.append(issue_card(iso_date, text))
        feed.append({"date": iso_date, "url": f"{iso_date}.html", "summary": summary_of(text)})

    index = (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>AI 新闻监控 · 每日 AI 简报</title>\n"
        '<link rel="stylesheet" href="style.css">\n'
        "</head>\n<body>\n"
        '<header class="site-header"><a class="brand" href="./">AI 新闻监控</a>'
        '<span class="tagline">每日 AI 简报</span></header>\n'
        '<main class="wrap">\n'
        '<section class="hero">\n'
        '<p class="eyebrow">DAILY AI BRIEFING</p>\n'
        "<h1>每天读懂 AI 的新变化</h1>\n"
        "<p>每天 09:00（北京时间）更新 · 精选过去 24 小时的模型与产品发布、应用与落地案例</p>\n"
        "</section>\n"
        '<section class="issue-list">\n'
        + "\n".join(cards)
        + "\n</section>\n</main>\n"
        '<footer class="site-footer">由 AI 新闻监控定时任务自动生成 · 原文链接均已标注来源</footer>\n'
        "</body>\n</html>\n"
    )
    (OUT / "index.html").write_text(index, encoding="utf-8")
    (OUT / "issues.json").write_text(
        json.dumps({"title": "AI 新闻监控", "issues": feed}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    shutil.copy2(ROOT / "style.css", OUT / "style.css")
    print(f"Built {len(briefs)} issue page(s) into {OUT}")


if __name__ == "__main__":
    build()
