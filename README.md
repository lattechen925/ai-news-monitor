# AI 新闻监控 · 每日简报

每天 09:00（北京时间）自动生成过去 24 小时的 AI 新闻简报，并自动发布到 GitHub Pages。

**在线站点：** https://lattechen925.github.io/ai-news-monitor/

## 简报存档

- [2026-12-16 · 第 2 期](./2026-12-16.md)
- [2026-12-17 · 第 3 期](./2026-12-17.md)
- [2026-12-18 · 第 4 期](./2026-12-18.md)
- [2026-12-19 · 第 5 期](./2026-12-19.md)
- [2026-12-20 · 第 6 期](./2026-12-20.md)
- [2026-12-21 · 第 7 期](./2026-12-21.md)
- [2026-12-22 · 第 8 期](./2026-12-22.md)
- [2026-12-23 · 第 9 期](./2026-12-23.md)
- [2026-12-24 · 第 10 期](./2026-12-24.md)
- [2026-12-25 · 第 11 期](./2026-12-25.md)
- [2026-12-26 · 第 12 期](./2026-12-26.md)
- [2026-12-27 · 第 13 期](./2026-12-27.md)
- [2026-12-28 · 第 14 期](./2026-12-28.md)
- [2026-12-29 · 第 15 期](./2026-12-29.md)
- [2026-12-15 · 第 1 期](./2026-12-15.md)

## 自动发布流程

1. 定时任务把当天的简报保存为 `YYYY-MM-DD.md`。
2. 运行 `./publish.sh YYYY-MM-DD`，提交并 push 到 `main` 分支。
3. push 自动触发 [`.github/workflows/pages.yml`](./.github/workflows/pages.yml)，构建 `_site/` 并部署到 GitHub Pages。

也可以手动触发部署（GitHub Actions 页面的「Deploy GitHub Pages」→ Run workflow）。

## 本地预览

```bash
python3 -m pip install -r requirements.txt
python3 build_site.py
# 用浏览器打开 _site/index.html
```

## 结构

- `YYYY-MM-DD.md`：每日简报 Markdown 源文件
- `build_site.py`：把 Markdown 简报生成为静态 HTML 站点
- `style.css`：站点样式
- `.github/workflows/pages.yml`：GitHub Actions 的 Pages 构建与部署工作流
- `publish.sh`：把当天简报提交并推送到 GitHub 的辅助脚本
