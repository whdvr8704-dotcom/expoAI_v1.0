# ExpoAI · AI 出海参展服务系统

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green?logo=fastapi)
![Multi-Agent](https://img.shields.io/badge/Multi--Agent-5%20Experts-orange)
![License](https://img.shields.io/badge/License-MIT-purple)
![API](https://img.shields.io/badge/API-SSE%20Streaming-blue)

**🏆 Multi-Agent 智能系统 —— 覆盖展前·展中·展后全流程**

[📺 在线演示](#快速开始) · [🚀 5分钟启动](#快速开始) · [📖 完整文档](#项目结构) · [🔌 API](#api接口)

</div>

---

## 🎯 项目简介

**ExpoAI** 是一款面向制造业出海参展场景的 **Multi-Agent AI 协作系统**，通过 5 个专业 AI Agent 的智能协作，覆盖从展前策划到展后跟进的完整业务流程。

### 核心功能

| 功能模块 | 说明 |
|---------|------|
| 📚 **智能知识库** | 自动上传整理产品资料，生成中英双语参数表和 FAQ |
| 📋 **展前策划** | 生成带优先级的物料清单、五大核心卖点 |
| 🔧 **多语种技术问答** | 支持 德语/日语/韩语/英语 现场技术咨询 |
| ✉️ **个性化开发信** | 基于名片自动分析客户品级，生成个性化跟进邮件 |

---

## 👥 Agent 团队架构

```
                         ┌──────────────────┐
                         │   🎯 展总管       │  团队经理 · 智能调度
                         │  意图识别 + 路由   │
                         └────────┬─────────┘
                                  │ SSE 流式调度
         ┌────────────────────────┼────────────────────────┐
         │                        │                        │
┌────────▼─────────┐   ┌─────────▼──────────┐  ┌──────────▼──────────┐
│   📚 知识库专员    │   │   📋 参展准备顾问   │  │   🔧 现场技术顾问    │
│  产品知识管理专家  │   │   策展策划专家      │  │   多语种技术专家     │
└──────────────────┘   └────────────────────┘  └─────────────────────┘
                                  │
                       ┌──────────▼──────────┐
                       │   ✉️ 展后跟进专家    │  外贸邮件营销专家
                       └────────────────────┘
```

| Agent | 职责 | 核心能力 |
|-------|------|---------|
| 🎯 **展总管** | 意图识别、自动路由 | 《海外参展作战计划》 |
| 📚 **知识库专员** | 产品资料整理 | 双语参数表 + 15题FAQ |
| 📋 **参展准备顾问** | 展前策划 | 物料清单 + 五大卖点 |
| 🔧 **现场技术顾问** | 多语种问答 | 德/日/韩/英 精准回复 |
| ✉️ **展后跟进专家** | 客户跟进 | 个性化开发信 + 策略 |

---

## ✨ 技术亮点

### 1. 🚀 流式 Multi-Agent 协作（SSE）
- 展总管实时分析用户意图，动态路由到对应专家 Agent
- **Server-Sent Events** 实现流式输出，前端实时展示 Agent 协作过程
- Pipeline 可视化面板展示 Agent 激活状态

### 2. 🧠 持久化记忆与自学习
```python
# 每个 Agent 独立的 JSON 持久化记忆
class Memory:
    def set(self, key, value): ...   # 写入长期记忆
    def get(self, key): ...          # 读取历史记忆

# 用户纠错自动学习
用户: "不对，实际交期是35天"
Agent: 已更新记忆，下次回答将使用新值
```

### 3. 🌐 多语种实时支持
```
用户: What materials can this machine process? -de
Agent: Ja, die FutureJet-480 unterstützt PEEK-Verarbeitung...
```

### 4. 🔗 兼容所有 OpenAI 兼容接口
- ✅ OpenAI GPT-4o / GPT-4o-mini
- ✅ 阿里百炼 Qwen-Max / Qwen-Plus
- ✅ DeepSeek V3 / V2
- ✅ 任意 OpenAI 格式接口

---

## 🚀 快速开始

### 前置要求
- Python 3.10+
- API Key（阿里百炼 / OpenAI / DeepSeek）

### 方式一：一键启动（推荐）

```bash
# 克隆项目
git clone https://github.com/your-username/expoai.git
cd expoai

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的 API Key

# 启动服务
bash start.sh
```

浏览器访问 **http://localhost:8000** 即可使用！

### 方式二：Docker 部署

```bash
docker build -t expoai .
docker run -p 8000:8000 --env-file .env expoai
```

### 方式三：离线演示（无需 API Key）

系统内置 Demo 模式，无需配置 API Key 即可完整演示所有功能。

---

## 💡 使用示例

### 场景一：综合参展规划
```
输入: 我们是佛山未来科技，主打FutureJet-480伺服注塑机，
      准备参加德国K展2026，展位12平米，目标欧洲市场

展总管 → 分析意图，提取关键信息
参展准备顾问 → 生成物料清单 + 五大卖点
知识库专员 → 整理产品知识库
```

### 场景二：现场多语种技术问答
```
输入: @现场技术顾问 Can this machine process PEEK? -de

🔑 关键参数：最大注射压力350bar，高温螺杆450°C
🎯 Ja, die FutureJet-480 unterstützt PEEK-Verarbeitung...
```

### 场景三：展后客户跟进
```
输入: @展后跟进专家 买家：John Smith，BMW，
      采购总监，兴趣：PEEK高温加工

输出: 个性化英文开发信 + A级跟进策略
```

---

## 📁 项目结构

```
expoai/
├── backend/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py          # Agent基类、Memory、Bus、消息总线
│   │   └── team.py          # 5个专家Agent实现
│   ├── services/
│   │   └── __init__.py      # 业务服务层
│   ├── main.py              # FastAPI后端 + SSE流式接口
│   └── requirements.txt     # Python依赖
├── frontend/
│   └── index.html           # 单页面Web应用
├── docs/
│   └── architecture.md      # 架构设计文档
├── .env.example             # 环境变量模板
├── .gitignore
├── LICENSE
├── README.md
└── start.sh                 # 一键启动脚本
```

---

## 🔌 API 接口

启动后访问 **http://localhost:8000/docs** 查看完整 Swagger 文档。

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/chat/stream` | POST | SSE 流式对话（核心接口）|
| `/api/agents` | GET | 获取 Agent 元数据列表 |
| `/api/materials/upload` | POST | 上传产品资料 |
| `/api/cards/upload` | POST | 上传客户名片 |
| `/api/cards/{id}/email` | POST | 生成跟进邮件 |
| `/api/health` | GET | 健康检查 |

**请求示例：**
```bash
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "帮我整理FutureJet-480的产品知识库", "target": "知识库专员"}'
```

---

## 🏗️ 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.10+ / FastAPI / Uvicorn |
| AI 引擎 | OpenAI SDK（兼容所有 OpenAI 格式接口）|
| 记忆存储 | 本地 JSON 文件 |
| 前端 | 原生 HTML/CSS/JS + TailwindCSS |
| 部署 | Docker / 单进程 |

---

## 📈 Roadmap

- [ ] PDF/Word 产品手册自动解析
- [ ] 向量数据库 RAG 精准检索
- [ ] 展会现场实时语音问答
- [ ] 多公司/多产品切换
- [ ] 微信小程序端

---

## 📄 License

[MIT License](LICENSE) · 欢迎 Star 和 Fork！

---

<div align="center">
  <p>Made with ❤️ for Global Exhibition Excellence</p>
  <p><strong>ExpoAI</strong> · 让每一次出海参展都赢在起跑线</p>
</div>
