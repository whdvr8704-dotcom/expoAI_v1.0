# ExpoAI Multi-Agent 系统 · 架构设计文档

## 1. 系统架构总览

```
┌─────────────────────────────────────────────────────────────┐
│                        用户浏览器                             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Web 前端 (index.html)                                │   │
│  │  · Pipeline 可视化面板                                 │   │
│  │  · Agent 对话气泡（流式渲染）                           │   │
│  │  · 语音识别 + TTS 语音合成                              │   │
│  └─────────────────────┬────────────────────────────────┘   │
└────────────────────────┼────────────────────────────────────┘
                         │ SSE (text/event-stream)
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI 后端 (main.py)                      │
│                                                             │
│  POST /api/chat/stream                                      │
│         │                                                   │
│         ▼                                                   │
│  ┌─────────────────┐    ┌──────────────────────────────┐   │
│  │  意图路由引擎     │    │         消息总线 (Bus)         │   │
│  │  · 关键词匹配    │───▶│  register / send / send_stream│   │
│  │  · LLM 路由      │    └──────────────┬───────────────┘   │
│  └─────────────────┘                   │                    │
│                            ┌───────────┼───────────┐        │
│                            ▼           ▼           ▼        │
│                      [展总管]   [知识库专员]  [...其他]        │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                 Agent 层 (agents/)                           │
│                                                             │
│  BaseAgent                                                  │
│  ├── Memory (JSON 持久化)                                   │
│  ├── _history (对话短期记忆, 最近10条)                       │
│  ├── handle() 同步调用                                       │
│  └── handle_stream() 流式调用                               │
│                                                             │
│  团队成员:                                                    │
│  GeneralManager  KnowledgeAgent  ExhibitionAdvisor          │
│  TechAdvisor     FollowUpExpert                             │
└─────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              LLM 接口层 (OpenAI SDK)                         │
│  · 阿里百炼 Qwen-Max / Qwen-Plus                           │
│  · OpenAI GPT-4o / GPT-4o-mini                             │
│  · DeepSeek API                                             │
│  · 任意 OpenAI 兼容接口                                      │
└─────────────────────────────────────────────────────────────┘
```

## 2. 核心数据流

### 2.1 用户发起对话（Auto 模式）

```
用户输入 → POST /api/chat/stream (target="auto")
  │
  ▼
full_pipeline_stream()
  │
  ├─ Step 1: sse_stream("展总管", user_input)
  │     展总管 LLM 输出流 → 实时推送给前端
  │     收集完整回复，解析 [DISPATCH:xxx] 标记
  │
  ├─ Step 2: 根据 dispatch 标记
  │     "ALL"     → sse_stream("知识库专员") + sse_stream("参展准备顾问")
  │     "知识库专员" → sse_stream("知识库专员")
  │     其他       → sse_stream(target)
  │
  └─ 发送 pipeline_done 事件
```

### 2.2 SSE 事件协议

```json
// Agent 开始
{"type": "agent_start", "agent": "展总管", "avatar": "🎯", "color": "#06b6d4"}

// 文本块（流式）
{"type": "chunk", "agent": "展总管", "text": "收到！分析你"}

// Agent 完成
{"type": "agent_done", "agent": "展总管"}

// 全流程完成
{"type": "pipeline_done"}
```

## 3. 记忆系统设计

### 3.1 三层记忆架构

```
┌─────────────────────────────────────────┐
│           记忆层次                        │
├─────────────────────────────────────────┤
│ 短期记忆 │ _history (对话上下文, 最近10条)  │
│          │ 进程内存，重启后清空             │
├─────────────────────────────────────────┤
│ 长期记忆 │ Memory (JSON 文件持久化)        │
│          │ 跨会话保留，重启后恢复           │
├─────────────────────────────────────────┤
│ 知识库   │ system_prompt 内嵌             │
│          │ 产品参数、规则、角色定义         │
└─────────────────────────────────────────┘
```

### 3.2 自学习机制

```python
# 用户纠错触发
用户: "不对，实际交期是35天"
      ↓
_check_correction() 检测关键词
      ↓
memory.append("corrections", {"time": ..., "content": "不对，实际交期是35天"})
      ↓
下次对话 summary() 注入 system_prompt
      ↓
Agent 自动采用纠正后的值
```

## 4. 前端技术说明

### 4.1 SSE 客户端实现

```javascript
const res = await fetch('/api/chat/stream', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({message, target}),
});
const reader = res.body.getReader();
// 逐块读取，解析 SSE 事件，实时渲染 Markdown
```

### 4.2 离线 Fallback

API 不可用时，前端自动切换到预置 Demo 数据，模拟打字机效果，
确保演示时不依赖网络环境。

## 5. 扩展指南

### 5.1 添加新 Agent

```python
class MyNewAgent(BaseAgent):
    avatar = "🆕"
    color  = "#ec4899"

    def __init__(self, bus: Bus):
        super().__init__("新Agent名", bus)

    @property
    def system_prompt(self) -> str:
        return "你是..."
```

### 5.2 接入向量数据库（RAG）

替换 `TechAdvisor.system_prompt` 中的内嵌知识库，
改为从 Chroma / Qdrant 检索相关文档片段，提升回答精度。

### 5.3 Docker 部署

```bash
docker build -t expoai .
docker run -p 8000:8000 --env-file .env expoai
```
