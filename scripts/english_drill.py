#!/usr/bin/env python3
"""表达教练：强制你在真实工作对话里用英文说需求。

hook 事件：
  SessionStart      开会话时说明：需求必须用英文表达
  UserPromptSubmit  需求类消息里没有英文 -> 整条拦下，逼你用英文重说；
                     已经用英文 -> 注入"给地道升级版"的指令
  PreToolUse        本轮还没用英文表达 -> 写操作（改文件、部署、提交）被拒

不记日志、不做统计、不出复习题、不攒句库。
只留一个极简状态文件，记"本轮是否已经用英文表达过"。

命令行：
  english_drill.py test "文本"    看某句话会被怎么判
"""

import datetime
import errno
import fcntl
import json
import os
import re
import sys


def _data_dir():
    for key in ("PLUGIN_DATA", "CLAUDE_PLUGIN_DATA"):
        value = os.environ.get(key)
        if value:
            return value
    return os.path.expanduser("~/.english-drill")


BASE = _data_dir()
STATE = os.path.join(BASE, "state.json")

# 唯一一档，最高要求：英文词数不能少于中文字数
MIN_WORDS = 8


# ---------------------------------------------------------------- 判定规则

STRONG = re.compile(
    r"(练(?:一?下)?(?:英语|英文)|学(?:一?下)?(?:英语|英文)|用英文说|英语怎么说|英文怎么说"
    r"|practice english|^/en\b)",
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
SOFT = re.compile(r"(到底该|怎么选|哪个更好|区别是|原理是|为什么会|我是不是|对不对|理解错|没看懂|迷糊)")
ESCAPE = re.compile(r"(/noskill|中文就行|别练了|不练了|skip english)", re.I)

FUNCTION_WORDS = set(
    """a an the to of in on for with and or but is are was were be been being do does did
    can could should would will shall may might must i we you it they he she this that these
    those my our your their me us them not no please need needs want wants have has had let lets
    how what why which where who when then if so as by from into about than more most some any
    each every other another such only own same too very just also get got make made""".split()
)

READ_ONLY = set(
    """ls cat head tail wc grep rg find fd pwd echo which whoami id date stat df du ps top
    jq yq awk sed sort uniq cut diff tree file env printenv basename dirname realpath sleep
    type command history man help clear printf readlink md5 shasum sw_vers uname uptime""".split()
)
READ_ONLY_GIT = set(
    "status log diff show branch remote ls-files blame describe rev-parse shortlog tag".split()
)
READ_ONLY_DOCKER = set(
    "ps images logs inspect version info top stats port events search".split()
)
READ_ONLY_KUBECTL = set(
    "get describe logs top explain version api-resources api-versions".split()
)

REQUIREMENT = (
    "用英文把这条需求说完整：英文词数不少于 %d 个、不能少于中文字数，动作、对象、约束都要有。"
    % MIN_WORDS
)


# ---------------------------------------------------------------- 基础工具

def en_words(text):
    """统计像英文单词的 token，先剔除路径、URL、版本号等碎片。"""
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


def is_english(text):
    """唯一标准：英文词数够多、像英文句子、英文比中文多。"""
    words = en_words(text)
    chinese = zh_len(text)
    count = len(words)
    if count < MIN_WORDS:
        return False
    if len(function_words(words)) < 2:
        return False
    return count >= chinese


def classify_intent(text):
    """这条消息是不是"在提需求"。不是需求的（继续、粘贴的任务单、闲聊）不拦。"""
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


def normalize(text):
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9' ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------- 状态

def load_state():
    try:
        with open(STATE) as handle:
            state = json.load(handle)
    except Exception:
        state = {}
    if not isinstance(state, dict):
        state = {}
    state.setdefault("sessions", {})
    return state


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


def unlock(handle):
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        handle.close()
    except OSError as error:
        if error.errno != errno.EBADF:
            raise


def session_entry(state, session_id):
    return state.setdefault("sessions", {}).setdefault(session_id, {})


# ---------------------------------------------------------------- 命令判定

def split_segments(command):
    segments = []
    current = ""
    quote = None
    for char in command:
        if quote:
            current += char
            if char == quote:
                quote = None
            continue
        if char in "\"'":
            quote = char
            current += char
            continue
        if char in ";\n":
            if current.strip():
                segments.append(current.strip())
            current = ""
            continue
        if char == "&" and current.rstrip().endswith("&"):
            current = current.rstrip()[:-1]
            if current.strip():
                segments.append(current.strip())
            current = ""
            continue
        if char == "|":
            if current.strip():
                segments.append(current.strip())
            current = ""
            continue
        current += char
    if current.strip():
        segments.append(current.strip())
    return segments


def segment_is_write(segment):
    if re.search(r"(^|\s)>{1,2}(\s|$)", segment) or "tee " in segment:
        return True
    tokens = segment.split()
    if not tokens:
        return False
    index = 0
    while index < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[index]):
        index += 1
    if index >= len(tokens):
        return False
    command = os.path.basename(tokens[index])
    rest = tokens[index + 1:]
    if command in ("sudo", "doas"):
        return True
    if command in READ_ONLY:
        return False
    if command == "git":
        sub = rest[0] if rest else ""
        return sub not in READ_ONLY_GIT
    if command == "docker":
        if rest and rest[0] == "compose":
            sub = rest[1] if len(rest) > 1 else ""
            if sub in ("ps", "logs", "config", "images", "top", "port"):
                return False
            return True
        sub = rest[0] if rest else ""
        return sub not in READ_ONLY_DOCKER
    if command == "kubectl":
        sub = rest[0] if rest else ""
        return sub not in READ_ONLY_KUBECTL
    if command in ("curl", "wget"):
        for token in rest:
            if token in ("-o", "--output", "-O", "-P"):
                return True
        return False
    if command == "ssh":
        quoted = re.search(r"'([^']*)'|\"([^\"]*)\"", segment)
        if quoted:
            remote = quoted.group(1) or quoted.group(2)
            return any(segment_is_write(part) for part in split_segments(remote))
        return True
    if command in ("npm", "pnpm", "yarn", "pip", "pip3", "brew", "go", "cargo", "uv"):
        sub = rest[0] if rest else ""
        if sub in ("list", "ls", "view", "info", "outdated", "show"):
            return False
        return True
    return True


def is_write_command(command):
    for segment in split_segments(command):
        if segment_is_write(segment):
            return True
    return False


# ---------------------------------------------------------------- hook 处理

def handle_session_start():
    context = (
        "【表达教练】用户必须用英文表达需求：需求类消息里没有英文成分，整条会被拦下。"
        "他用英文表达之后，回答里给出他这句话的地道英文升级版（只改表达，不改意思），全篇只问一个问题。"
        "不要出题、不要布置练习、不要让他复述题库。"
    )
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "SessionStart",
                    "additionalContext": context,
                }
            },
            ensure_ascii=False,
        )
    )
    return 0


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
    entry = session_entry(state, session_id)
    intent = classify_intent(prompt)
    english = is_english(prompt)

    if ESCAPE.search(prompt):
        entry["en"] = True
        save_state(state)
        return 0

    if intent == "off" and not english:
        save_state(state)
        return 0

    if not english:
        entry["en"] = False
        save_state(state)
        reason = (
            "表达教练：这条消息被拦下了。%s "
            "请用英文重发一遍；紧急情况在这条消息里写 /noskill 放行。" % REQUIREMENT
        )
        sys.stdout.write(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
        return 0

    entry["en"] = True
    save_state(state)
    context = (
        "【表达教练】用户这轮已经用英文表达了需求。回答用英文。"
        "回答里给出他这句话的地道英文升级版（只改表达，不改意思），全篇只问一个问题。"
        "不要出题、不要布置练习、不要让他复述题库。"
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
    if not is_edit and not is_write_command(command):
        return 0

    session_id = payload.get("session_id", "unknown")
    entry = session_entry(state, session_id)
    if entry.get("en"):
        return 0

    save_state(state)
    reason = (
        "表达教练：动手之前，先用英文说清楚你要做什么。%s "
        "说完我立刻执行。" % REQUIREMENT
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


# ---------------------------------------------------------------- 命令行

def command_test(text):
    print(
        json.dumps(
            {
                "intent": classify_intent(text),
                "english": is_english(text),
                "words": len(en_words(text)),
                "chinese": zh_len(text),
                "function_words": len(function_words(en_words(text))),
                "write_command": is_write_command(text),
            },
            ensure_ascii=False,
        )
    )
    return 0


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "test":
        return command_test(" ".join(sys.argv[2:]))

    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    event = payload.get("hook_event_name", "")
    handle = lock()
    try:
        state = load_state()
        if event == "SessionStart":
            return handle_session_start()
        if event == "UserPromptSubmit":
            return handle_prompt(payload, state)
        if event == "PreToolUse":
            return handle_pre_tool(payload, state)
    finally:
        unlock(handle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
