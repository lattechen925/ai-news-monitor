#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
DATE="${1:-$(date +%F)}"
REPO="lattechen925/ai-news-monitor"
BRANCH="main"

if [[ ! -f "${DATE}.md" ]]; then
  echo "❌ 找不到 ${DATE}.md" >&2
  exit 1
fi

# 基本格式校验
for needle in '^## 今日总览' '^## 一、模型与产品发布' '^## 二、应用与落地案例' '^## 信息来源'; do
  if ! grep -Eq "$needle" "${DATE}.md"; then
    echo "❌ ${DATE}.md 缺少必要的章节：$needle" >&2
    exit 1
  fi
done

if command -v python3 >/dev/null 2>&1 && python3 -c 'import markdown' 2>/dev/null; then
  python3 build_site.py >/dev/null
fi

git add -A
if git diff --cached --quiet; then
  echo "ℹ️ 没有待提交的变更，无需发布。"
  exit 0
fi

git commit -m "brief: ${DATE}"
git pull --rebase origin "${BRANCH}" || {
  echo "❌ git pull --rebase 失败，请先解决冲突" >&2
  exit 1
}
git push origin "${BRANCH}"

echo "✅ 已推送 ${DATE}，GitHub Actions 将自动构建并部署 GitHub Pages。"
echo "   查看运行： gh run list --repo ${REPO} --workflow pages.yml --limit 5"
