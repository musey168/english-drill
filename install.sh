#!/bin/sh
# 不走 plugin 的手动安装：把脚本和 skill 装进 ~/.codex，并合并用户级 hooks。
set -e

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
CODEX_HOME="${CODEX_HOME:-$HOME/.codex}"

if codex plugin list 2>/dev/null | grep -q "english-drill@"; then
  echo "注意：english-drill 插件已安装，hook 会由插件提供。"
  echo "      继续执行会再装一份用户级 hook，两边会重复拦截。"
  echo "      如需卸载插件：codex plugin remove english-drill@english-drill"
  exit 1
fi

echo "==> 安装脚本到 $CODEX_HOME/hooks"
mkdir -p "$CODEX_HOME/hooks"
cp "$ROOT/scripts/english_drill.py" "$CODEX_HOME/hooks/english_drill.py"
chmod +x "$CODEX_HOME/hooks/english_drill.py"

echo "==> 安装 skill 到 $CODEX_HOME/skills/english-drill"
mkdir -p "$CODEX_HOME/skills/english-drill/references"
cp "$ROOT/skills/english-drill/SKILL.md" "$CODEX_HOME/skills/english-drill/SKILL.md"
cp "$ROOT/skills/english-drill/references/"*.md "$CODEX_HOME/skills/english-drill/references/"

echo "==> 合并用户级 hooks（$CODEX_HOME/hooks.json）"
HOOK_CMD="/usr/bin/python3 $CODEX_HOME/hooks/english_drill.py"
CODEX_HOME="$CODEX_HOME" HOOK_CMD="$HOOK_CMD" /usr/bin/python3 - <<'PY'
import json
import os

path = os.path.join(os.environ["CODEX_HOME"], "hooks.json")
command = os.environ["HOOK_CMD"]

try:
    with open(path) as handle:
        config = json.load(handle)
except Exception:
    config = {"hooks": {}}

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
print("hooks.json 已更新")
PY

echo "==> 准备数据目录 $CODEX_HOME/english-drill"
mkdir -p "$CODEX_HOME/english-drill/logs"
if [ ! -f "$CODEX_HOME/english-drill/phrasebook.md" ] && [ -f "$CODEX_HOME/english-phrasebook.md" ]; then
  cp "$CODEX_HOME/english-phrasebook.md" "$CODEX_HOME/english-drill/phrasebook.md"
  echo "    已迁移旧句库 $CODEX_HOME/english-phrasebook.md"
fi

echo "==> 完成。重启 Codex 后生效；首次运行会提示信任 hook，在 CLI 里敲 /hooks 即可。"
