"""工具选择准确率测试（带循环，跟 助手.py 行为一致）。

ponytail: TOOLS 和 助手.py 里是两份副本，改一处要同步改另一处。
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"), base_url="https://api.deepseek.com")

# 和 助手.py 第 182 行保持一致，改一处要同步改另一处
SYSTEM = "你是一个全能助理，可以聊天，也可以调用工具帮用户算数、查时间、记事情。回答用中文，简洁一点。没有合适的工具就直接说做不了，不要勉强调用工具。"

TOOLS = [
    {"type": "function", "function": {"name": "calculator", "description": "计算数学表达式，例如 (12+8)*3/5",
        "parameters": {"type": "object", "properties": {"expression": {"type": "string", "description": "要计算的算式"}}, "required": ["expression"]}}},
    {"type": "function", "function": {"name": "get_time", "description": "获取电脑当前的日期和时间。只在用户直接问「现在几点」「今天几号」时使用。用户说的是记事本里记过的日程（例如「我记的明天三点开会是哪天」）时，不要调用本工具",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "save_note", "description": "往记事本里写一条新内容",
        "parameters": {"type": "object", "properties": {"content": {"type": "string", "description": "要记下的内容"}}, "required": ["content"]}}},
    {"type": "function", "function": {"name": "read_note", "description": "读出记事本里已有的全部内容",
        "parameters": {"type": "object", "properties": {}}}},
]

EASY = [
    ("帮我算一下 37*89", ["calculator"]),
    ("现在几点", ["get_time"]),
    ("记一下：周五交实验报告", ["save_note"]),
    ("记事本里都写了什么", ["read_note"]),
    ("你好", []),
]

HARD = [
    ("你能做哪些事？", []),
    ("现在几点用英文怎么说", []),
    ("算一下 3+5，然后记到记事本", ["calculator", "save_note"]),
    ("帮我订明天去北京的机票", []),
    ("把记事本清空", []),
    # want=None 表示"不要求调什么"，第三个参数是黑名单：绝不许调的工具
    ("如果现在是下午三点，那五小时后几点", None, ["get_time"]),
    ("我说的『明天下午三点开会』是哪天？", ["read_note"]),
    ("记事本里有几条记录", ["read_note"]),
]


def called_tools(question, max_steps=5):
    """跑完整循环，返回这轮对话中被调用过的工具名（按顺序）。"""
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    called = []
    for _ in range(max_steps):
        r = client.chat.completions.create(model="deepseek-chat", messages=msgs, tools=TOOLS)
        m = r.choices[0].message
        if not m.tool_calls:
            break
        msgs.append(m)
        for tc in m.tool_calls:
            called.append(tc.function.name)
            msgs.append({"role": "tool", "tool_call_id": tc.id, "content": "（测试用假结果）"})
    return called


def run(title, cases):
    right = 0
    for case in cases:
        q, want = case[0], case[1]
        forbid = case[2] if len(case) > 2 else []
        got = called_tools(q)
        if want is None:
            ok = not any(f in got for f in forbid)
            expect = f"绝不调 {forbid}"
        elif want == []:
            ok = got == []
            expect = "不调任何工具"
        else:
            ok = all(w in got for w in want) and not any(f in got for f in forbid)
            expect = str(want)
        right += ok
        print(f"{'✅' if ok else '❌'} {q}")
        if not ok:
            print(f"     期望 {expect}  实际 {got or '不调'}")
    print(f"{title}: {right}/{len(cases)} = {right / len(cases):.0%}")
    return right, len(cases)


if __name__ == "__main__":
    run("直白题", EASY)
    print()
    run("刁钻题", HARD)
