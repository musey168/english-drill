#!/bin/sh
# 手动安装（不走插件市场）：把脚本和 skill 装进对应智能体的目录，并合并用户级 hooks。
#
#   ./install.sh codex    # Codex（~/.codex）
#   ./install.sh claude   # Claude Code（~/.claude）
#   ./install.sh all      # 两个都装
#
set -e

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
TARGET="${1:-codex}"
DATA_HOME="${ENGLISH_DRILL_HOME:-$HOME/.english-drill}"

if [ "$TARGET" = "codex" ]; then
  if codex plugin list 2>/dev/null | grep -q "english-drill@"; then
    echo "english-drill 插件已安装，hook 由插件提供，无需手动安装。"
    echo "要卸载插件：codex plugin remove english-drill@english-drill"
    exit 0
  fi
fi

install_for() {
  AGENT="$1"
  case "$AGENT" in
    codex)  HOME_DIR="$HOME/.codex" ;;
    claude) HOME_DIR="$HOME/.claude" ;;
    *) echo "未知目标：$AGENT（可选 codex / claude / all）"; exit 1 ;;
  esac

  echo "==> [$AGENT] 安装脚本到 $HOME_DIR/hooks"
  mkdir -p "$HOME_DIR/hooks"
  cp "$ROOT/scripts/english_drill.py" "$HOME_DIR/hooks/english_drill.py"
  chmod +x "$HOME_DIR/hooks/english_drill.py"

  echo "==> [$AGENT] 安装 skill 到 $HOME_DIR/skills/english-drill"
  mkdir -p "$HOME_DIR/skills/english-drill/references"
  cp "$ROOT/skills/english-drill/SKILL.md" "$HOME_DIR/skills/english-drill/SKILL.md"
  cp "$ROOT/skills/english-drill/references/"*.md "$HOME_DIR/skills/english-drill/references/"

  if [ "$AGENT" = "codex" ]; then
    SETTINGS="$HOME_DIR/hooks.json"
  else
    SETTINGS="$HOME_DIR/settings.json"
  fi

  echo "==> [$AGENT] 合并用户级 hooks（$SETTINGS）"
  SETTINGS="$SETTINGS" HOOK_CMD="/usr/bin/python3 $HOME_DIR/hooks/english_drill.py" /usr/bin/python3 - <<'PY'
import json
import os

path = os.environ["SETTINGS"]
command = os.environ["HOOK_CMD"]

try:
    with open(path) as handle:
        config = json.load(handle)
except Exception:
    config = {}

hooks = config.setdefault("hooks", {})
entries = [
    ("UserPromptSubmit", None),
    ("PreToolUse", "Bash|apply_patch"),
    ("Stop", None),
]
for event, matcher in entries:
    group = {"hooks": [{"type": "command", "command": command, "timeout": 5}]}
    if matcher:
        group["matcher"] = matcher
    buckets = hooks.setdefault(event, [])
    buckets[:] = [item for item in buckets if "english_drill.py" not in json.dumps(item)]
    buckets.append(group)

with open(path, "w") as handle:
    json.dump(config, handle, ensure_ascii=False, indent=2)
print("hooks 已写入", path)
PY
}

case "$TARGET" in
  codex)  install_for codex ;;
  claude) install_for claude ;;
  all)    install_for codex; install_for claude ;;
  *) echo "未知目标：$TARGET（可选 codex / claude / all）"; exit 1 ;;
esac

echo "==> 准备数据目录 $DATA_HOME"
mkdir -p "$DATA_HOME/logs"
if [ ! -f "$DATA_HOME/phrasebook.md" ] && [ -f "$HOME/.codex/english-phrasebook.md" ]; then
  cp "$HOME/.codex/english-phrasebook.md" "$DATA_HOME/phrasebook.md"
  echo "    已迁移旧句库"
fi

echo "==> 完成。重启对应智能体后生效。"
