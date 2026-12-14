#!/usr/bin/env python3
"""表达教练：强制你在真实工作对话里用英文说需求。

hook 事件：
  SessionStart      开会话时说明：需求必须用英文表达
  UserPromptSubmit  中文需求 -> 注入"这句话英文该怎么输入"的指令，并给出意块库骨架；
                     英文需求 -> 注入"给地道升级版"的指令
  PreToolUse        本轮还没用英文表达 -> 动手被拒，理由里给出英文骨架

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
CHUNKS_MD = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "skills",
    "english-drill",
    "references",
    "意块库.md",
)

# 唯一一档，最高要求：英文词数不能少于中文字数
MIN_WORDS = 8
CJK = re.compile(r"[\u4e00-\u9fff]")
PUNCT_MAP = {"，": ",", "。": ".", "？": "?", "！": "!", "：": ":", "；": ";", "、": ","}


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
    r"(我需要|我希望|我想要|我要|目标是|问题是|困扰|卡在|不懂|没搞懂|不明白|没看懂|迷糊"
    r"|纠结|担心|我怕|犹豫|帮我判断|我的想法|我的需求|我有点|帮我|给我|替我|麻烦你|请帮)"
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

REQUIREMENT = (
    "用英文把这条需求说完整：英文词数不少于 %d 个、不能少于中文字数，动作、对象、约束都要有。"
    % MIN_WORDS
)

# 这几个只是内部的计划/任务工具，跟"动手"无关，放行
ALLOWED_TOOLS = {"update_plan"}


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
        # "帮我…""我要…"这种就是需求本身，不用再攒分
        return "soft"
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


# ---------------------------------------------------------------- 意块库骨架

def load_chunks():
    """意块库：| 中文 | 英文（常用） | 备选 |，按中文长度倒序，最长优先匹配。"""
    chunks = []
    try:
        with open(CHUNKS_MD) as handle:
            lines = handle.readlines()
    except OSError:
        return chunks
    for line in lines:
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        zh, en = cells[0], cells[1]
        if zh in ("中文", "---") or en.startswith("---") or not re.search(r"[A-Za-z]", en):
            continue
        chunks.append((zh, en))
    chunks.sort(key=lambda item: -len(item[0]))
    return chunks


def build_draft(text):
    """把中文句子拼成英文骨架。返回 (骨架, 意块库没覆盖的中文片段)。"""
    chunks = load_chunks()
    parts = []
    missing = []
    index = 0
    length = len(text)
    while index < length:
        hit = None
        for zh, en in chunks:
            if text.startswith(zh, index):
                hit = (zh, en)
                break
        if hit:
            parts.append(hit[1])
            index += len(hit[0])
            continue
        if CJK.match(text[index]):
            end = index
            while end < length and CJK.match(text[end]):
                end += 1
            missing.append(text[index:end])
            index = end
            continue
        end = index
        while end < length and not CJK.match(text[end]):
            end += 1
        parts.append(text[index:end])
        index = end

    skeleton = " ".join(part.strip() for part in parts if part.strip())
    skeleton = re.sub(r"\s+([,.:;?!])", r"\1", skeleton)
    for zh, en in PUNCT_MAP.items():
        skeleton = skeleton.replace(zh, en)
    skeleton = skeleton.strip().strip(",;: ").strip()
    return skeleton, missing


def draft_text(text):
    """给人看的版本：命中部分用英文，没命中的中文标出来。"""
    skeleton, missing = build_draft(text)
    if not skeleton and not missing:
        return ""
    lines = []
    if skeleton:
        lines.append("英文骨架：%s" % skeleton)
    if missing:
        lines.append("意块库没覆盖：%s" % "、".join(missing))
    return "\n".join(lines)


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
        entry["prompt"] = prompt
        save_state(state)
        context = (
            "【表达教练】用户这次用中文表达了需求。这一轮不要执行任何操作、不要调用任何工具，"
            "你的任务只有一个：告诉他这句话用英文该怎么输入。\n"
            "1. 先给一版 1-2 句的英文改写，用地道说法；"
            "保留他的约束（不要动、先别提交、别影响其他服务）、路径、端口、版本号和数字；\n"
            "2. 参考下面的意块库骨架，意块库没覆盖的中文用你自己的英语补齐；\n"
            "3. 再用一行中文说明他这句话到底要做什么；\n"
            "4. 最后只问一个问题：要不要用英文重发一遍？\n"
            "%s" % draft_text(prompt)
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
    tool_name = (payload.get("tool_name") or "").lower()
    if tool_name in ALLOWED_TOOLS:
        return 0

    session_id = payload.get("session_id", "unknown")
    entry = session_entry(state, session_id)
    if entry.get("en"):
        return 0

    save_state(state)
    reason = (
        "表达教练：动手之前先说英文。这一轮还没有英文表达，所以我拦下了。\n"
        "%s\n"
        "请先用英文把这条需求说完整：%s "
        "紧急情况在这条消息里写 /noskill 放行。"
        % (draft_text(entry.get("prompt", "")), REQUIREMENT)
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
                "draft": build_draft(text)[0],
                "missing": build_draft(text)[1],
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
