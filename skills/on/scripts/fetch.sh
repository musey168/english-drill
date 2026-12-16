#!/usr/bin/env bash
# 拉上游词库原文到 .cache/，供深挖细节时查阅。幂等，有网络才跑。
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$DIR/.cache"
REPO="https://github.com/mattpocock/dictionary-of-ai-coding.git"

if [ -d "$DEST/dictionary" ]; then
  echo "已有缓存：$DEST/dictionary"
  exit 0
fi

mkdir -p "$DEST"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

git clone --depth 1 "$REPO" "$tmp/repo"
mv "$tmp/repo/dictionary" "$DEST/dictionary"
echo "已拉到：$DEST/dictionary（$(ls "$DEST/dictionary" | wc -l | tr -d ' ') 条）"

