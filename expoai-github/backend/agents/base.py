"""
ExpoAI Multi-Agent 系统 — Agent 基类 & 基础设施

支持两种运行模式：
  1. Demo 模式（无需 API Key）：内置丰富的结构化回复，可完整演示多 Agent 协作
  2. LLM 模式（需要 API Key）：接入 OpenAI / DeepSeek / 任意兼容接口
"""

from __future__ import annotations

import json
import os
import re
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Generator, Optional

# ─── 运行时配置 ────────────────────────────────────────────────────────────────
# 优先读取 BAILIAN_API_KEY（阿里百炼），否则读取 OPENAI_API_KEY
API_KEY   = os.getenv("BAILIAN_API_KEY", "") or os.getenv("OPENAI_API_KEY", "")
# 百炼API端点
BASE_URL  = os.getenv("BAILIAN_BASE_URL", "") or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
# 默认模型
MODEL     = os.getenv("ZHANYING_MODEL", "qwen-max")
MEM_DIR   = os.path.join(os.path.dirname(__file__), "..", "memory")
os.makedirs(MEM_DIR, exist_ok=True)

# 是否有效 API Key（demo/空/占位符 均视为无效）
_INVALID_KEYS = {"", "demo", "test", "your_key", "sk-xxx", "YOUR_API_KEY"}

def has_valid_key() -> bool:
    k = API_KEY.strip()
    return bool(k) and k not in _INVALID_KEYS and not k.startswith("demo")

def get_client():
    from openai import OpenAI
    return OpenAI(api_key=API_KEY, base_url=BASE_URL)


# ─── 持久化记忆 ────────────────────────────────────────────────────────────────
class Memory:
    """每个 Agent 独立的 JSON 持久化记忆"""

    def __init__(self, name: str):
        self._path = os.path.join(MEM_DIR, f"{name}.json")
        self._data: dict = self._load()

    def _load(self) -> dict:
        if os.path.exists(self._path):
            try:
                with open(self._path, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save(self):
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get(self, key: str, default=None):
        return self._data.get(key, default)

    def set(self, key: str, value):
        self._data[key] = value
        self._save()

    def append(self, key: str, item):
        lst = self._data.get(key, [])
        lst.append(item)
        self._data[key] = lst
        self._save()

    def all(self) -> dict:
        return dict(self._data)

    def summary(self) -> str:
        if not self._data:
            return "（暂无历史记忆）"
        lines = []
        for k, v in self._data.items():
            if isinstance(v, list):
                lines.append(f"- {k}: {'; '.join(str(i) for i in v[-3:])}")
            elif isinstance(v, dict):
                lines.append(f"- {k}: {json.dumps(v, ensure_ascii=False)[:100]}")
            else:
                lines.append(f"- {k}: {v}")
        return "\n".join(lines)


# ─── 消息总线 ──────────────────────────────────────────────────────────────────
class Message:
    def __init__(self, sender: str, recipient: str, content: str):
        self.sender = sender
        self.recipient = recipient
        self.content = content
        self.timestamp = datetime.now().isoformat()


class Bus:
    """同步消息总线"""

    def __init__(self):
        self._agents: dict[str, BaseAgent] = {}

    def register(self, agent: "BaseAgent"):
        self._agents[agent.name] = agent

    def send(self, msg: Message) -> str:
        agent = self._agents.get(msg.recipient)
        if not agent:
            return f"[错误] 未找到 Agent: {msg.recipient}"
        return agent.handle(msg.content)

    def send_stream(self, msg: Message) -> Generator[str, None, None]:
        agent = self._agents.get(msg.recipient)
        if not agent:
            yield f"[错误] 未找到 Agent: {msg.recipient}"
            return
        yield from agent.handle_stream(msg.content)

    @property
    def agent_names(self) -> list[str]:
        return list(self._agents.keys())


# ─── Agent 基类 ────────────────────────────────────────────────────────────────
class BaseAgent(ABC):

    def __init__(self, name: str, bus: Bus):
        self.name = name
        self.bus = bus
        self.memory = Memory(name)
        self._history: list[dict] = []           # 默认会话
        self._sessions: dict[str, list[dict]] = {}  # 多会话支持
        bus.register(self)

    @property
    @abstractmethod
    def system_prompt(self) -> str: ...

    @property
    def avatar(self) -> str:
        return "🤖"

    @property
    def color(self) -> str:
        return "#6366f1"

    def get_demo_response(self, user_input: str) -> str:
        """Demo 模式下内置回复 —— 子类覆盖"""
        return f"【{self.name} · Demo模式】\n\n已收到：「{user_input[:80]}」\n\n> 💡 当前离线演示模式，配置 API Key 可接入真实AI。"

    def _history_for(self, session_id: str) -> list[dict]:
        return self._sessions.get(session_id, self._history)

    def _set_history(self, session_id: str, hist: list):
        if session_id == "default":
            self._history = hist
        else:
            self._sessions[session_id] = hist

    def _messages(self, user_input: str, session_id: str = "default") -> list[dict]:
        sys_content = self.system_prompt + f"\n\n## 你的历史记忆\n{self.memory.summary()}"
        msgs = [{"role": "system", "content": sys_content}]
        msgs.extend(self._history_for(session_id)[-10:])
        msgs.append({"role": "user", "content": user_input})
        return msgs

    def handle(self, user_input: str, session_id: str = "default") -> str:
        """同步调用"""
        self._check_correction(user_input)
        if not has_valid_key():
            reply = self.get_demo_response(user_input)
        else:
            try:
                resp = get_client().chat.completions.create(
                    model=MODEL, messages=self._messages(user_input, session_id), temperature=0.7
                )
                reply = resp.choices[0].message.content
            except Exception as e:
                reply = f"⚠️ LLM 调用失败：{e}\n\n" + self.get_demo_response(user_input)
        hist = self._history_for(session_id)
        hist += [{"role": "user", "content": user_input}, {"role": "assistant", "content": reply}]
        self._set_history(session_id, hist)
        return reply

    def handle_stream(self, user_input: str, session_id: str = "default") -> Generator[str, None, None]:
        """流式调用（SSE）"""
        self._check_correction(user_input)
        full = ""
        if not has_valid_key():
            text = self.get_demo_response(user_input)
            for char in text:
                yield char
                full += char
                time.sleep(0.015)
        else:
            try:
                stream = get_client().chat.completions.create(
                    model=MODEL, messages=self._messages(user_input, session_id),
                    temperature=0.7, stream=True
                )
                for chunk in stream:
                    delta = chunk.choices[0].delta.content or ""
                    full += delta
                    yield delta
            except Exception as e:
                err_header = f"⚠️ LLM调用失败，已切换演示模式：\n\n"
                yield err_header
                full += err_header
                for char in self.get_demo_response(user_input):
                    yield char
                    full += char
                    time.sleep(0.01)
        hist = self._history_for(session_id)
        hist += [{"role": "user", "content": user_input}, {"role": "assistant", "content": full}]
        self._set_history(session_id, hist)

    def _check_correction(self, text: str):
        if any(kw in text for kw in ["不对", "错了", "正确是", "应该是", "纠正"]):
            self.memory.append("corrections", {
                "time": datetime.now().isoformat(), "content": text[:200]
            })

    def reset(self):
        self._history.clear()
        self._sessions.clear()
