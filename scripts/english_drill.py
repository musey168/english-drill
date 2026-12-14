#!/usr/bin/env python3
"""表达教练：把你在真实工作对话里的中文，改成你能自己说出口的英文。

四层：
  教学层  任何中文消息 -> 注入教学上下文：模型这轮只给"这句英文母语者怎么说"
                        + 口语到精确术语的对照，然后请你用英文重发。不动手。
  强制层  本轮没有英文表达 -> 工具调用一律拒绝，理由里附上这句该怎么说的对照。
  英文层  你用英文重发 -> 正常干活，同时给你这句的地道升级版。
  例外层  短推进词、粘贴的任务单、纯代码日志 -> 不教不拦。

命令行：
  english_drill.py lang zh|mixed|en   回答语言（默认 zh）
  english_drill.py test "文本"        看某句话会被怎么判

数据目录：插件安装用 PLUGIN_DATA / CLAUDE_PLUGIN_DATA，手动安装用 ~/.english-drill
"""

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
    # 手动运行脚本时，插件装在 Codex 里，数据目录在插件数据区
    plugin_data = os.path.expanduser(
        "~/.codex/plugins/data/english-drill-english-drill"
    )
    if os.path.isdir(plugin_data):
        return plugin_data
    return os.path.expanduser("~/.english-drill")


def _plugin_root():
    for key in ("PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT"):
        value = os.environ.get(key)
        if value:
            return value
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


BASE = _data_dir()
STATE = os.path.join(BASE, "state.json")
CONFIG = os.path.join(BASE, "config.json")
LOCAL_CHUNKS = os.path.join(BASE, "新意块.md")
CHUNKS_MD = os.path.join(
    _plugin_root(), "skills", "english-drill", "references", "意块库.md"
)

LANGUAGES = ("zh", "mixed", "en")
DEFAULT_LANGUAGE = "zh"
MODES = ("on", "off")
DEFAULT_MODE = "on"

# 这些目录里跑的会话不打扰：编排器自动派活、worktree、临时目录
DEFAULT_QUIET_PATHS = (
    "~/.ao",
    "~/.codex/worktrees",
    "/tmp",
    "/private/tmp",
)

# 放行这些工具：只影响内部计划，不算动手
ALLOWED_TOOLS = {"update_plan"}

# 这些连接词没有教学价值，塞进对照表只是噪音
SKIP_CHUNKS = {"并且", "还有", "以及", "现在", "先", "然后", "顺便", "帮我"}


# ---------------------------------------------------------------- 判定规则

# 短推进词、应答词：没有可翻译的完整意思，不教不拦
SHORT_OK = re.compile(
    r"^(?:好的?|收到|明白|知道了|嗯+|哦+|好嘞|ok|okay|thanks|谢谢|对|是|行|可以|继续|接着|"
    r"下一步|然后呢|下一个|开始吧|干活|go on|continue|next|等等|不对|重来|先这样|嗯嗯|"
    r"go|yes|no|done|ok?k)[。！!.,，\s]*$",
    re.I,
)
# 粘贴的任务单、工单、日志
PASTE = re.compile(
    r"(Another language model started|^任务：|^你是 .*worker|^【Matrix】|^base_url:"
    r"|^<[a-z][a-z0-9-]*[ >]|^</[a-z]"
    r"|^# |^T0\d |^读\s*/Users/|^读\s+/Users/|^```|\[answer to your card|[Ff]rom DM ·"
    r"|MCP client for|User-selected capability|Running without the shared background server"
    r"|^-{3,})",
    re.M,
)
# 放弃练习的信号：这些消息放行，不教不拦
# 手动点名要练：即使全局关着，这一条也照练
FORCE_DRILL = re.compile(r"^\s*/en\b", re.I)
ESCAPE = re.compile(
    r"(/noskill|中文就行|别练了|不练了|skip english"
    r"|不用管我|别管我|不用管我|不管我|你不用管"
    r"|不用英语|不要英语|别用英文|不用改了|不用重发|不用教我|别教我"
    r"|你继续|继续做你的|你先做|你做你的|别管我|算了|不用)",
    re.I,
)

FUNCTION_WORDS = set(
    """a an the to of in on for with and or but is are was were be been being do does did
    can could should would will shall may might must i we you it they he she this that these
    those my our your their me us them not no please need needs want wants have has had let lets
    how what why which where who when then if so as by from into about than more most some any
    each every other another such only own same too very just also get got make made""".split()
)


# ---------------------------------------------------------------- 工具函数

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


def strip_code(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    return re.sub(r"`[^`]*`", " ", text)


def content_words(phrase):
    words = re.findall(r"[A-Za-z][A-Za-z'\-]*", phrase.lower())
    return [word for word in words if word not in FUNCTION_WORDS and len(word) > 1]


# ---------------------------------------------------------------- 意块库

def parse_chunk_file(path, into):
    try:
        with open(path) as handle:
            lines = handle.readlines()
    except OSError:
        return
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
        alt = cells[2] if len(cells) > 2 and not cells[2].startswith("---") else ""
        kind = cells[3] if len(cells) > 3 and cells[3] in ("动作", "约束", "描述") else "描述"
        into.append({"zh": zh, "en": en, "alt": alt, "kind": kind})


def load_chunks():
    chunks = []
    parse_chunk_file(CHUNKS_MD, chunks)
    parse_chunk_file(LOCAL_CHUNKS, chunks)
    return chunks


def matched_chunks(text, chunks=None):
    """这句话里命中了哪些意块（按中文长度倒序，先长后短）。"""
    chunks = chunks if chunks is not None else load_chunks()
    hits = []
    used = [False] * len(text)
    for chunk in sorted(chunks, key=lambda item: -len(item["zh"])):
        start = 0
        while True:
            index = text.find(chunk["zh"], start)
            if index < 0:
                break
            if not any(used[index:index + len(chunk["zh"])]):
                for offset in range(index, index + len(chunk["zh"])):
                    used[offset] = True
                hits.append((index, chunk))
            start = index + 1
    hits.sort(key=lambda item: item[0])
    return [chunk for _, chunk in hits]


def chunk_in_english(chunk, words):
    """这条意块的英文说法，在用户这句话里出现了没有。"""
    have = set(words)
    for phrase in (chunk["en"], chunk["alt"]):
        for word in content_words(phrase):
            if word in have:
                return True
    return False


def is_english(text, chunks=None):
    """判定标准：动作和约束必须是英文，背景描述可以留中文。"""
    chunks = chunks if chunks is not None else load_chunks()
    words = en_words(text)
    chinese = zh_len(text)
    if chinese == 0:
        return len(words) >= 2
    required = [c for c in matched_chunks(text, chunks) if c["kind"] in ("动作", "约束")]
    if required:
        if any(not chunk_in_english(chunk, words) for chunk in required):
            return False
        return len(words) >= 2
    return len(words) >= 5 and len(words) >= chinese


def is_exception(text):
    """例外层：短推进词、粘贴的任务单、几乎没有中文自然语言。"""
    stripped = text.strip()
    if not stripped:
        return True
    if SHORT_OK.match(stripped):
        return True
    if PASTE.search(stripped):
        return True
    plain = strip_code(stripped).strip()
    if zh_len(plain) <= 2:
        return True
    return False


def draft_lines(text, chunks=None):
    """给模型和用户看的意块对照。"""
    chunks = chunks if chunks is not None else load_chunks()
    hits = matched_chunks(text, chunks)
    if not hits:
        return []
    lines = []
    for chunk in hits:
        if chunk["zh"] in SKIP_CHUNKS:
            continue
        line = "- %s → %s" % (chunk["zh"], chunk["en"])
        if chunk["kind"] == "约束":
            line += "（约束，别漏）"
        lines.append(line)
    return lines


# ---------------------------------------------------------------- 状态与配置

def load_json(path, fallback):
    try:
        with open(path) as handle:
            data = json.load(handle)
    except Exception:
        return fallback
    return data if isinstance(data, type(fallback)) else fallback


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_state():
    state = load_json(STATE, {})
    state.setdefault("sessions", {})
    return state


def save_state(state):
    save_json(STATE, state)


def load_config():
    config = load_json(CONFIG, {})
    language = config.get("lang", DEFAULT_LANGUAGE)
    if language not in LANGUAGES:
        language = DEFAULT_LANGUAGE
    mode = config.get("mode", DEFAULT_MODE)
    if mode not in MODES:
        mode = DEFAULT_MODE
    paths = list(DEFAULT_QUIET_PATHS) + [
        item for item in config.get("quiet_paths", []) if item not in DEFAULT_QUIET_PATHS
    ]
    return {"lang": language, "mode": mode, "quiet_paths": paths}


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


# 路径里带这些字样的，多半是编排器或自动化在跑，不打扰
QUIET_HINTS = ("orchestrator", "worktree", "/.ao/", ".herdr", "/automation")


def in_quiet_path(payload, quiet_paths):
    """编排器自动派活、worktree 里的会话，不打扰。"""
    candidates = [payload.get("cwd") or "", payload.get("transcript_path") or ""]
    for candidate in candidates:
        if not candidate:
            continue
        lowered = candidate.lower()
        if any(hint in lowered for hint in QUIET_HINTS):
            return True
        for quiet in quiet_paths:
            prefix = os.path.expanduser(quiet)
            if candidate == prefix or candidate.startswith(prefix.rstrip("/") + "/"):
                return True
    return False


def session_entry(state, session_id):
    return state.setdefault("sessions", {}).setdefault(session_id, {})


# ---------------------------------------------------------------- hook 处理

def context_for(prompt, language):
    """教学层：告诉模型这轮该怎么回答。"""
    lines = [
        "【表达教练】用户这次用中文表达了需求。这一轮不要执行任何操作、不要调用任何工具，"
        "你的任务只有一个：告诉他这句话用英文该怎么输入。",
        "1. 先给 1-2 句完整、地道的英文，母语者会这么写，不要让他自己拼；",
        "2. 保留他的约束（不要动、先别提交、别影响其他服务）、路径、端口、版本号和数字；",
        "3. 再给一张对照表：他用的口语词 → 精确术语（口语的“改一下”是 refactor，"
        "“卡住了”是 blocked，“先这样”是 for now 这种）；",
        "4. 最后只问一个问题：要不要用英文重发一遍？不要问第二个问题。",
    ]
    if language == "en":
        lines.append("这一轮用英文回答。")
    elif language == "mixed":
        lines.append("这一轮正文用中文，术语和句子标上英文。")
    else:
        lines.append("这一轮用中文回答。")
    lines.append("下面是从意块库匹配到的对照，可以直接用；不要去读文件。")
    lines.extend(draft_lines(prompt))
    return "\n".join(lines)


def upgrade_context(language):
    lines = [
        "【表达教练】用户这轮已经用英文表达了需求。正常干活。",
        "回答里顺带给两样东西：",
        "1. 他这句话的地道英文升级版（只改表达，不改意思），1-2 句；",
        "2. 他用的词里口语和精确术语不一致的地方，一行一个。",
        "全篇只问一个问题，不要出题、不要布置练习、不要让他复述题库。",
    ]
    if language == "en":
        lines.append("整个回答用英文。")
    elif language == "mixed":
        lines.append("正文用中文，术语和句子标上英文。")
    else:
        lines.append("正文用中文。")
    return "\n".join(lines)


def handle_session_start(payload=None):
    config = load_config()
    if config["mode"] == "off":
        return 0
    if payload and in_quiet_path(payload, config["quiet_paths"]):
        return 0
    context = (
        "【表达教练】用户用中文表达需求时，这一轮先别动手：只给他“这句话英文母语者怎么说”"
        "（1-2 句完整英文）加一张口语到精确术语的对照表，然后请他用英文重发一遍。"
        "他用英文重发之后正常干活，并顺带给他那句的地道英文升级版。"
        "不要出题、不要布置练习、不要做统计。"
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
    config = load_config()
    language = config["lang"]
    chunks = load_chunks()

    quiet = in_quiet_path(payload, config["quiet_paths"])
    if quiet and not FORCE_DRILL.search(prompt):
        entry["en"] = True
        save_state(state)
        return 0

    if config["mode"] == "off" and not FORCE_DRILL.search(prompt):
        # 免打扰模式：这个 Agent 全自动跑，不教不拦
        entry["en"] = True
        save_state(state)
        return 0

    if ESCAPE.search(prompt):
        entry["en"] = True
        save_state(state)
        return 0

    if is_english(prompt, chunks):
        entry["en"] = True
        entry["prompt"] = prompt
        save_state(state)
        sys.stdout.write(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "UserPromptSubmit",
                        "additionalContext": upgrade_context(language),
                    }
                },
                ensure_ascii=False,
            )
        )
        return 0

    if is_exception(prompt):
        save_state(state)
        return 0

    entry["en"] = False
    entry["prompt"] = prompt
    save_state(state)
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": context_for(prompt, language),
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
    config = load_config()
    if config["mode"] == "off":
        return 0
    if in_quiet_path(payload, config["quiet_paths"]):
        return 0

    save_state(state)
    prompt = entry.get("prompt", "")
    lines = [
        "表达教练：动手之前先用英文说一遍。这一轮还没有英文表达，所以拦下了。",
    ]
    lines.extend(draft_lines(prompt))
    lines.append(
        "请把上面这条需求用英文重发一遍（动作和约束必须是英文，路径、端口、版本号照抄）。"
        "紧急情况在这条消息里写 /noskill 放行。"
    )
    reason = "\n".join(lines)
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

def command_mode(mode):
    if mode not in MODES:
        print("用法：mode on|off")
        return 1
    config = load_json(CONFIG, {})
    config["mode"] = mode
    save_json(CONFIG, config)
    print("表达教练已", "开启" if mode == "on" else "关闭（不再打扰，全自动干活）")
    return 0


def command_quiet(path):
    config = load_json(CONFIG, {})
    paths = config.get("quiet_paths", [])
    if path in ("list", ""):
        for item in list(DEFAULT_QUIET_PATHS) + paths:
            print(" ", item)
        return 0
    expanded = os.path.expanduser(path)
    if expanded not in paths:
        paths.append(expanded)
        config["quiet_paths"] = paths
        save_json(CONFIG, config)
    print("已加入安静目录：", expanded)
    return 0


def command_status():
    config = load_config()
    print("模式 %s | 回答语言 %s" % (config["mode"], config["lang"]))
    print("安静目录（这些地方不打扰）：")
    for item in config["quiet_paths"]:
        print("  %s" % item)
    return 0


def command_lang(language):
    if language not in LANGUAGES:
        print("用法：lang zh|mixed|en")
        return 1
    config = load_json(CONFIG, {})
    config["lang"] = language
    save_json(CONFIG, config)
    print("回答语言已设为", language)
    return 0


def command_test(text):
    chunks = load_chunks()
    print(
        json.dumps(
            {
                "english": is_english(text, chunks),
                "exception": is_exception(text),
                "escape": bool(ESCAPE.search(text)),
                "words": len(en_words(text)),
                "chinese": zh_len(text),
                "chunks": [chunk["zh"] for chunk in matched_chunks(text, chunks)],
                "missing": [
                    chunk["zh"]
                    for chunk in matched_chunks(text, chunks)
                    if chunk["kind"] in ("动作", "约束")
                    and not chunk_in_english(chunk, en_words(text))
                ],
            },
            ensure_ascii=False,
        )
    )
    return 0


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "test":
        return command_test(" ".join(sys.argv[2:]))
    if len(sys.argv) > 2 and sys.argv[1] == "lang":
        return command_lang(sys.argv[2])
    if len(sys.argv) > 2 and sys.argv[1] == "mode":
        return command_mode(sys.argv[2])
    if len(sys.argv) > 1 and sys.argv[1] == "status":
        return command_status()
    if len(sys.argv) > 2 and sys.argv[1] == "quiet":
        return command_quiet(sys.argv[2])

    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    event = payload.get("hook_event_name", "")
    handle = lock()
    try:
        state = load_state()
        if event == "SessionStart":
            return handle_session_start(payload)
        if event == "UserPromptSubmit":
            return handle_prompt(payload, state)
        if event == "PreToolUse":
            return handle_pre_tool(payload, state)
    finally:
        unlock(handle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
