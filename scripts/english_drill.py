#!/usr/bin/env python3
"""英语表达教练。

只有一条规则：用户在一个会话里打开了开关（`english-drill on`，
或者技能命令 `$english-drill:on`），那这个会话里，他每一条自己打的
中文消息，都先给他这句英文怎么说，再请他用英文重发。

不做的事：不看目录、不看环境变量、不猜他什么意思、不查词表、不查粘贴、
不数单词、不设全局开关。只认 `english-drill on` / `english-drill off`。
"""

import errno
import fcntl
import json
import os
import re
import sys


def base_dir():
    for key in ("PLUGIN_DATA", "CLAUDE_PLUGIN_DATA"):
        value = os.environ.get(key)
        if value:
            return value
    return os.path.expanduser("~/.codex/plugins/data/english-drill-english-drill")


BASE = base_dir()
STATE = os.path.join(BASE, "state.json")

# 三种写法都认：纯文本 `english-drill on`、技能命令 `$english-drill:on`、
# 斜杠写法 `/english-drill:on`（技能正文展开后也是那一行）。
SWITCH = re.compile(r"^\$?\s*(?:/\s*)?english-drill\s*(?::|-| )\s*(on|off)\s*$", re.I)
# 技能文件带 frontmatter，Codex 是否在发送前剥掉不保证，这里自己剥。
FRONTMATTER = re.compile(r"\A\s*---\s*\n.*?\n---\s*(?:\n|\Z)", re.S)
CHINESE = re.compile(r"[\u4e00-\u9fff]")


# ---------------------------------------------------------------- 状态

def load_state():
    try:
        with open(STATE) as handle:
            state = json.load(handle)
    except Exception:
        state = {}
    if not isinstance(state, dict):
        state = {}
    sessions = state.get("sessions")
    if not isinstance(sessions, dict):
        sessions = {}
    state["sessions"] = sessions
    return state


def save_state(state):
    os.makedirs(BASE, exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE)


def session_entry(state, session_id):
    sessions = state["sessions"]
    entry = sessions.get(session_id)
    if not isinstance(entry, dict):
        entry = {}
        sessions[session_id] = entry
    return entry


def lock():
    os.makedirs(BASE, exist_ok=True)
    handle = open(os.path.join(BASE, ".lock"), "w")
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
    return handle


def unlock(handle):
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        handle.close()
    except OSError as error:
        if error.errno != errno.EBADF:
            raise


# ---------------------------------------------------------------- 开关识别

def switch_action(prompt):
    """看这条消息是不是开关指令，是就返回 'on' / 'off'，不是返回 None。

认得这几种写法：
    english-drill on          纯文本
    $english-drill:on         技能命令
    /english-drill:on         斜杠写法
    整条消息只有开关时最准；技能正文展开后那一行是开关时也认。
    """
    text = FRONTMATTER.sub("", prompt).strip()
    if not text:
        return None
    match = SWITCH.match(text)
    if match:
        return match.group(1).lower()
    for line in text.splitlines():
        match = SWITCH.match(line.strip())
        if match:
            return match.group(1).lower()
    return None


# ---------------------------------------------------------------- 提示词

def teach_context():
    return "\n".join(
        [
            "【表达教练】这个会话开着英语练习，用户刚才那条消息里有中文。",
            "1. 如果这条消息是粘贴的任务书、代码或日志，不用管，直接开始干活。",
            "2. 如果是用户自己打的中文需求，这一轮不要动手、不要调工具，"
            "只回答一件事：这句话英文该怎么输入。",
            "   只给美式英语（American English），不要英式拼写和英式说法：",
            "   拼写用 color / organize / center / analyze（不加 u），"
            "垃圾文件说 junk files 或 trash，硬盘说 disk，清空间说 clean up / free up space；",
            "   输出分四块，顺序固定：对照表 → 英语 → 中文标准翻译 → 中文清晰化我的需求；",
            "   四块每块都要有自己的标题行，单独一行，一个都不能省："
            "第一块标题写“对照表”，第二块标题写“英语：”，"
            "第三块标题写“中文标准翻译：”，第四块标题写“中文清晰化需求：”；",
            "   第一块，对照表，表头固定写 | 你的说法 | 美式说法（中文意思） |，"
            "这张表是**第二块那句正确英文的拆解**，不是逐段修他的破英文；",
            "   先把第二块那句正确英文按语义切成 5 个短语，5 个短语按顺序拼起来就是那句英文本身；"
            "右边每行写：正确英文里的那个短语 + 它的中文意思，"
            "格式如“check my computer（检查我的电脑）”，"
            "中文意思里要把这行的关键动词、名词讲明白（check 是检查，clean up 是清理）；",
            "   左边写他原话里表达同一个意思的说法（他打过的英文片段照抄、中文片段照抄）；"
            "每行左右必须对得上：他没说过的意思不许出现在右列，"
            "礼貌词（Please）并进他说过的那个动作短语里（如“审查一下 → Please check”），"
            "不要单独成行，也不要写“（你没说）”这种占位；",
            "   左右必须是同一个意思，不许把疑问词对到请求语上："
            "“有哪些”只能对 which（哪些），不能对 Please tell me（请告诉我）——"
            "“告诉我”是他没说过的动作，塞进任何一行都算违规，不是单独成行就行；"
            "他没有明确说“告诉我/列出来”这类动作时，英文句就用名词短语式问法"
            "（例：“Which Codex sessions are running on my computer right now?”），"
            "不要硬加 Please tell me / and tell me；",
            "   固定 5 行，不多不少；每行是独立短语，彼此不重叠，不要把几行拼成一行；"
            "如果那句英文拆不出 5 个短语，就拆到词一级补足 5 行；"
            "不要时多时少，不要输出超过 5 行或少于 5 行；",
            "   第二块，英语，一句最正确、最常用、最地道的那版美式英文，"
            "母语者工作时会这么说的一整句，不要让他自己拼；",
            "   句子要短，控制在 15 个词以内，方便他直接记住和复述；"
            "一句话装不下就拆成两个短句，用 and 连或者用句号断开"
            "（例：“Please check my computer. Tell me which junk files I can clean up.”），"
            "不要写成 20 个词以上的长句；",
            "   这句必须是**用户自己发给 Agent 的话**，用用户的口吻（命令式或者 Can you / I want you to / Please 开头），"
            "绝对不能写成 Agent 的动作，比如不要“Let me check…”“I'll run…”“I will look at…”，"
            "因为用户是要拿这句话去指挥 Agent，不是描述 Agent 将做什么；",
            "   句子只表达他这条消息里说过的意思，不许替他加新的要求"
            "（他没说“告诉我”，就不要加 and tell me；他没说“统计空间”，就不要加 how much space）；"
            "只允许加 Please 这类礼貌词，语法上必需的连接词（which、that、I can）不算加意思；",
            "   只给这一句，不要给备选、不要给第二句、不要加“英文说法 1 / 2”这类标签，"
            "不要用“Or a bit more specific:”“Alternatively”“More specifically”这种引导语开头，"
            "句子前面不要加任何前缀词；",
            "   英文句单独成一块，句前加 > ，和其他内容之间空一行；",
            "   第三块，中文标准翻译：把上面那句英文逐字翻成中文，"
            "让用户知道这句话到底是什么意思；这一块只是那一句英文的翻译，"
            "不要加解释、不要加别的内容；",
            "   第四块，中文清晰化我的需求：**用用户的第一人称口吻**重写他这条消息，"
            "讲清楚他的目标是什么、他正在解决什么问题，"
            "并补上他缺的那批词（比如把“垃圾”说成缓存、日志、旧安装包、临时文件、残留依赖，"
            "把“卡住了”说成构建超时、依赖冲突、进程没退出）；"
            "这一块必须写成“我想要…”“我这边的问题是…”“我需要…”这种自述，"
            "不是写给他人的指令、不是分析他这句话的意思、不是替 Agent 说话；"
            "1-3 句，只讲他这条消息背后的真实意图，不要重复上面的对照表；"
            "不要替他编造具体路径、端口、数字；",
            "   保留他的约束（不要动、先别提交、别影响其他服务）、路径、端口、版本号、数字；",
            "   最后一行固定写：请用英文重发一遍，我开始帮你<具体任务>。"
            "<具体任务>要写清你要替他做什么（例：清理磁盘垃圾并统计能释放多少空间），"
            "不要写“要不要”“可以吗”这种要他点头的话，也不要问第二个问题。",
            "不要出题、不要布置练习、不要做统计。",
        ]
    )


def english_turn_context():
    return "\n".join(
        [
            "【表达教练】他这轮用英文表达了。正常干活，把事做完。",
            "这一轮不要教英文、不要给教学内容，不要出题、不要布置练习、不要统计。",
        ]
    )


def emit(event, context):
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": event,
                    "additionalContext": context,
                }
            },
            ensure_ascii=False,
        )
    )


# ---------------------------------------------------------------- hook 处理

def handle_prompt(payload, state):
    prompt = ""
    for key in ("prompt", "user_prompt", "message"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            prompt = value.strip()
            break
    if not prompt:
        return 0

    action = switch_action(prompt)
    if action == "on":
        entry = session_entry(state, payload.get("session_id", "unknown"))
        entry["learn"] = True
        entry["need"] = False
        entry["blocked"] = False
        save_state(state)
        emit(
            "UserPromptSubmit",
            "用户打开了英语练习开关。回一句话确认（比如“英语练习已开启”），"
            "然后等他下一条消息。这一条不用教。",
        )
        return 0

    if action == "off":
        entry = session_entry(state, payload.get("session_id", "unknown"))
        entry["learn"] = False
        entry["need"] = False
        entry["blocked"] = False
        save_state(state)
        emit(
            "UserPromptSubmit",
            "用户关闭了英语练习开关。回一句话确认，然后正常干活，不要教。",
        )
        return 0

    entry = state["sessions"].get(payload.get("session_id", "unknown"))
    if not isinstance(entry, dict) or not entry.get("learn"):
        return 0

    entry["blocked"] = False
    if CHINESE.search(prompt):
        entry["need"] = True
        save_state(state)
        emit("UserPromptSubmit", teach_context())
        return 0

    entry["need"] = False
    save_state(state)
    emit("UserPromptSubmit", english_turn_context())
    return 0


def handle_pre_tool(payload, state):
    entry = state["sessions"].get(payload.get("session_id", "unknown"))
    if not isinstance(entry, dict) or not entry.get("need") or entry.get("blocked"):
        return 0
    entry["blocked"] = True
    save_state(state)
    reason = (
        "英语练习开着：这一轮先别动手，先给用户那句中文需求的英文版。"
        "如果这条消息其实是粘贴的任务书或日志，直接重试一次就行。"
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


def main():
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
    finally:
        unlock(handle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
