#!/usr/bin/env python3
"""表达教练 hook：强制模式。

三个事件：
  UserPromptSubmit  闸门 A：需求类消息没有英文成分 -> 直接拦下这条消息，逼用户用英文再说一遍。
  PreToolUse        闸门 B：动手类命令（写文件、提交、部署）之前，本轮必须已经用英文表达过。
  Stop              记录本轮统计，作为学习证据。

状态文件：/Users/csb/.codex/.english-drill/state.json
日志：    /Users/csb/.codex/.english-drill/logs/YYYY-MM-DD.md

测试：
    python3 english_drill.py --test "Sortie 和 LoopForge 我该怎么选"
    echo '{"hook_event_name":"UserPromptSubmit","prompt":"帮我部署一下"}' | python3 english_drill.py
"""

import datetime
import errno
import fcntl
import json
import os
import re
import sys

START_DATE = "2026-12-14"  # 训练第 1 天


def _data_dir():
    """插件数据目录：插件安装时用 PLUGIN_DATA，手动安装时落在 ~/.codex/english-drill。"""
    for key in ("PLUGIN_DATA", "CLAUDE_PLUGIN_DATA"):
        value = os.environ.get(key)
        if value:
            return value
    return os.path.expanduser("~/.codex/english-drill")


BASE = _data_dir()
STATE = os.path.join(BASE, "state.json")
LOG_DIR = os.path.join(BASE, "logs")
PHRASEBOOK = os.path.join(BASE, "phrasebook.md")


# ---------------------------------------------------------------- 判定规则

STRONG = re.compile(
    r"(练(?:一?下)?(?:英语|英文)|学(?:一?下)?(?:英语|英文)|用英文说|英语怎么说|英文怎么说"
    r"|练口语|practice english|^/en\b)",
    re.I,
)
ACK = re.compile(
    r"^(?:好的?|收到|明白|知道了|嗯+|哦+|好嘞|ok|okay|thanks|谢谢|对|是|行|可以|继续|go|嗯嗯)"
    r"[。！!.,，\s]*$",
    re.I,
)
ONLY = re.compile(r"只(?:回复|回答|说)")
CONT = re.compile(r"^(继续|接着|下一步|然后呢|下一个|开始吧|干活|go on|continue)\b")
PASTE = re.compile(
    r"(Another language model started|^任务：|^你是 .*worker|^【Matrix】|^base_url:"
    r"|^# |^T0\d |^读\s*/Users/|^读\s+/Users/|^```|\[answer to your card|[Ff]rom DM ·"
    r"|MCP client for|User-selected capability|Running without the shared background server"
    r"|^-{3,})"
)
QUESTION = re.compile(
    r"(怎么|怎样|如何|为什么|为啥|干嘛|能不能|可不可以|有没有|是不是|哪个|哪种|区别|对比"
    r"|推荐|建议|靠谱|值得|优缺点|原理|机制|方案|思路|评价|评估|该不该|该选|怎么选|值不值"
    r"|有必要|够不够|重要吗|是什么|什么是|怎么办|怎么回事|啥东西|哪些地方)"
)
INTENT = re.compile(
    r"(我想|我需要|我希望|我要|目标是|问题是|困扰|卡在|不懂|没搞懂|不明白|没看懂|迷糊"
    r"|纠结|担心|我怕|犹豫|帮我判断|我的想法|我的需求|我有点|帮我|给我|替我)"
)
JUDGE = re.compile(
    r"(好不好|行不行|靠谱吗|靠谱么|值不值|有必要吗|够用吗|重要吗|合适吗|可不可以|应该吗"
    r"|对不对|是吗|到底)"
)
SOFT = re.compile(
    r"(到底该|怎么选|哪个更好|区别是|原理是|为什么会|我是不是|对不对|理解错|没看懂|迷糊)"
)

ESCAPE = re.compile(r"(/noskill|中文就行|别练了|不练了|skip english)", re.I)

FUNCTION_WORDS = set(
    """a an the to of in on for with and or but is are was were be been being do does did
    can could should would will shall may might must i we you it they he she this that these
    those my our your their me us them not no please need needs want wants have has had let lets
    how what why which where who when then if so as by from into about than more most some any
    each every other another such only own same too very just also get got make made""".split()
)

WRITE_HINTS = re.compile(
    r"(^|[;&|]\s*|\s)(rm\s|mv\s|cp\s|rsync\s|mkdir\s|touch\s|chmod\s|chown\s|ln\s|dd\s|"
    r"tee\s|truncate\s|install\s|brew\s|npm\s+i|npm\s+install|pnpm\s+(add|install|remove)|"
    r"yarn\s+(add|install|remove)|pip\s+install|apt(-get)?\s|git\s+(commit|push|checkout|switch|"
    r"merge|rebase|reset|apply|am|tag|stash|clean|rm)|docker\s|kubectl\s|helm\s|terraform\s|"
    r"systemctl\s|launchctl\s|kill\s|pkill\s|killall\s|ssh\s|scp\s|sftp\s|defaults\s+write|"
    r"osascript\s|open\s+-a|sed\s+-i|>\s*[^&]|>>\s*[^&]|codex\s+(exec|app-server|plugin))"
)


def en_words(text):
    """统计像英文单词的 token。"""
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\S*/\S*", " ", text)
    text = re.sub(r"\S*\.\S{1,}", " ", text)
    text = re.sub(r"\S*_\S*", " ", text)
    tokens = re.findall(r"[A-Za-z][A-Za-z'\-]*", text)
    good = []
    for token in tokens:
        if len(token) < 2:
            continue
        if token.isupper() and len(token) <= 3:
            continue
        good.append(token.lower())
    return good


def zh_len(text):
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def function_words(words):
    return [word for word in words if word in FUNCTION_WORDS]


def is_english(text, level):
    words = en_words(text)
    chinese = zh_len(text)
    count = len(words)
    functions = function_words(words)
    looks_english = len(functions) >= 2 or (count >= 8 and len(functions) / count >= 0.12)
    if level == 1:
        return count >= 6 and looks_english
    if level == 2:
        return count >= 10 and looks_english
    if level == 3:
        return count >= 8 and looks_english and count * 2 >= chinese
    return count >= 8 and looks_english and count * 3 >= chinese * 2


def classify_intent(text):
    text = (text or "").strip()
    if STRONG.search(text):
        return "strong"
    if ONLY.search(text) or ACK.match(text) or CONT.match(text) or PASTE.search(text):
        return "off"
    if len(text) < 18:
        return "off"
    score = 0
    if QUESTION.search(text):
        score += 1
    if INTENT.search(text):
        score += 1
    if JUDGE.search(text):
        score += 1
    if SOFT.search(text):
        score += 2
    if "?" in text or "？" in text:
        score += 1
    return "soft" if score >= 2 else "off"


def level_for(days):
    if days <= 7:
        return 1
    if days <= 14:
        return 2
    if days <= 21:
        return 3
    return 4


def level_requirement(level):
    return {
        1: "用英文说一句你要做什么（至少 6 个英文词），中文可以保留。",
        2: "用英文把需求完整说出来（至少 10 个英文词，动作、对象、约束都要有）。",
        3: "本轮以英文为主（英文词数至少是中文的两倍），中文只做必要对照。",
        4: "全英文表达需求，不要写中文。",
    }[level]


def output_language(level):
    return {
        1: "回答用中文。",
        2: "回答用中文。",
        3: "回答主体用英文，中文只做必要对照。",
        4: "全英文回答。",
    }[level]


# ---------------------------------------------------------------- 状态与日志

def now():
    return datetime.datetime.now()


def load_state():
    try:
        with open(STATE, "r") as handle:
            return json.load(handle)
    except Exception:
        return {"start_date": START_DATE, "sessions": {}, "daily": {}}


def save_state(state):
    os.makedirs(BASE, exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE)


def lock():
    os.makedirs(BASE, exist_ok=True)
    handle = open(BASE + "/.lock", "w")
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
    return handle


def bump(state, session_id, key, amount=1):
    sessions = state.setdefault("sessions", {})
    entry = sessions.setdefault(session_id, {})
    entry[key] = entry.get(key, 0) + amount
    entry["last_ts"] = now().isoformat(timespec="seconds")
    return entry


def bump_daily(state, key, amount=1):
    daily = state.setdefault("daily", {})
    today = now().strftime("%Y-%m-%d")
    entry = daily.setdefault(today, {})
    entry[key] = entry.get(key, 0) + amount
    return entry


def train_day(state):
    start = datetime.datetime.strptime(state.get("start_date", START_DATE), "%Y-%m-%d")
    return (now().date() - start.date()).days + 1


def append_log(line):
    os.makedirs(LOG_DIR, exist_ok=True)
    path = os.path.join(LOG_DIR, now().strftime("%Y-%m-%d") + ".md")
    with open(path, "a") as handle:
        handle.write(line + "\n")


# ---------------------------------------------------------------- 各事件处理

def handle_prompt(payload, state):
    prompt = ""
    for key in ("prompt", "user_prompt", "message"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            prompt = value.strip()
            break
    if not prompt:
        return 0

    session_id = payload.get("session_id", "unknown")
    day = train_day(state)
    level = level_for(day)
    entry = state.setdefault("sessions", {}).setdefault(session_id, {})
    entry["level"] = level

    intent = classify_intent(prompt)
    english = is_english(prompt, level)
    entry["pending_en"] = bool(english)
    entry["pending_intent"] = intent

    bump(state, session_id, "prompts")
    bump_daily(state, "prompts")

    if english:
        bump(state, session_id, "en_prompts")
        bump_daily(state, "en_prompts")

    if ESCAPE.search(prompt):
        bump(state, session_id, "bailouts")
        bump_daily(state, "bailouts")
        entry["pending_en"] = True
        append_log("- %s | 破戒放行 | %s" % (now().strftime("%H:%M"), prompt[:60].replace("\n", " ")))
        save_state(state)
        return 0

    if intent == "off" and not english:
        save_state(state)
        return 0

    if not english:
        bump(state, session_id, "blocks")
        bump_daily(state, "blocks")
        append_log("- %s | 拦截 | %s" % (now().strftime("%H:%M"), prompt[:60].replace("\n", " ")))
        save_state(state)
        reason = (
            "训练第 %d 天（强度 L%d）。这条消息被表达教练拦下了：%s "
            "请用英文重发一遍。紧急情况可以在这条消息里写 /noskill 放行。"
            % (day, level, level_requirement(level))
        )
        sys.stdout.write(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
        return 0

    context = (
        "【表达教练·强制模式 L%d】用户这轮已经用英文表达了需求。%s "
        "回答里给出他这句话的地道英文升级版（只改表达，不改意思），并把原句和新句记进 %s。"
        "全篇只问一个问题。"
        % (level, output_language(level), PHRASEBOOK)
    )
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": context,
                }
            },
            ensure_ascii=False,
        )
    )
    return 0


def handle_pre_tool(payload, state):
    tool_name = payload.get("tool_name", "")
    if tool_name.lower() in ("agent", "spawn_agent"):
        return 0
    tool_input = payload.get("tool_input") or {}
    command = ""
    if isinstance(tool_input, dict):
        command = tool_input.get("command") or ""
    is_edit = tool_name.lower() in ("apply_patch", "edit", "write")
    if not command and not is_edit:
        return 0
    if not is_edit and not WRITE_HINTS.search(command):
        return 0

    session_id = payload.get("session_id", "unknown")
    entry = state.setdefault("sessions", {}).setdefault(session_id, {})
    if entry.get("pending_en"):
        return 0

    bump(state, session_id, "tool_blocks")
    bump_daily(state, "tool_blocks")
    append_log("- %s | 拦工具 | %s" % (now().strftime("%H:%M"), command[:70].replace("\n", " ")))
    save_state(state)
    day = train_day(state)
    level = level_for(day)
    reason = (
        "训练第 %d 天（强度 L%d）：动手之前，先用英文说清楚你要做什么。%s "
        "说完我立刻执行。"
        % (day, level, level_requirement(level))
    )
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            },
            ensure_ascii=False,
        )
    )
    return 0


def handle_stop(payload, state):
    session_id = payload.get("session_id", "unknown")
    entry = state.setdefault("sessions", {}).setdefault(session_id, {})
    append_log(
        "- %s | 轮次结束 | 本轮英文=%s | 累计拦截=%d"
        % (
            now().strftime("%H:%M"),
            "是" if entry.get("pending_en") else "否",
            entry.get("blocks", 0) + entry.get("tool_blocks", 0),
        )
    )
    save_state(state)
    return 0


def main():
    if "--test" in sys.argv:
        index = sys.argv.index("--test")
        sample = " ".join(sys.argv[index + 1:])
        state = load_state()
        level = level_for(train_day(state))
        print(
            json.dumps(
                {
                    "intent": classify_intent(sample),
                    "day": train_day(state),
                    "level": level,
                    "english": is_english(sample, level),
                    "words": len(en_words(sample)),
                    "zh": zh_len(sample),
                },
                ensure_ascii=False,
            )
        )
        return 0

    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    event = payload.get("hook_event_name", "")
    handle = lock()
    try:
        state = load_state()
        if event == "UserPromptSubmit":
            return handle_prompt(payload, state)
        if event == "PreToolUse":
            return handle_pre_tool(payload, state)
        if event == "Stop":
            return handle_stop(payload, state)
    finally:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            handle.close()
        except OSError as error:
            if error.errno != errno.EBADF:
                raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
