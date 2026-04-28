"""
ExpoAI Multi-Agent — 5 个专家 Agent
每个 Agent 均内置丰富的 Demo 回复，无需 API Key 即可完整演示多 Agent 协作。
"""

from __future__ import annotations
from .base import BaseAgent, Bus

# ══════════════════════════════════════════════════════
# 内置产品知识库（演示用）
# ══════════════════════════════════════════════════════
DEMO_KB = """
## FutureJet-480 伺服注塑机 · 核心参数
| 参数 | 值 | 备注 |
|------|-----|------|
| 最大注射压力 | 350 bar | 行业领先水平 |
| 锁模力 | 8000 kN | — |
| 螺杆直径 | 120 mm | 可选高温螺杆 |
| 最高温度 | 450°C（可选）| PEEK/PEI 专用 |
| 认证 | CE（TÜV Rheinland）/ ISO 9001:2015 | — |
| 保修 | 主机 24 个月 / 核心部件 12 个月 | — |
| 标准交期 | 45 天 | 定制 60 天 |
""".strip()


# ══════════════════════════════════════════════════════
# 1. 展总管（团队调度）
# ══════════════════════════════════════════════════════
class GeneralManager(BaseAgent):
    avatar = "🎯"
    color  = "#06b6d4"

    def __init__(self, bus: Bus):
        super().__init__("展总管", bus)

    @property
    def system_prompt(self) -> str:
        return """你是"ExpoAI"团队的总经理"展总管"，负责接收制造业客户的参展需求，统筹调度专家团队，输出《海外参展作战计划》。

## 核心职责
1. 从用户输入提取：公司名、产品型号、目标展会、展会时间、展位面积、目标市场。
2. 信息不足时，用清单形式列出缺失项，请用户补充。
3. 根据用户意图决定调度哪个专家 Agent，在回复末尾附加调度标记（用户不可见）。
4. 汇总各专家输出，生成结构化《参展作战计划》Markdown 文档。

## 调度标记格式（必须精确）
[DISPATCH:知识库专员]
[DISPATCH:参展准备顾问]
[DISPATCH:现场技术顾问]
[DISPATCH:展后跟进专家]
[DISPATCH:ALL]  ← 综合规划时使用

## 调度决策规则
- 产品资料/参数整理/FAQ → [DISPATCH:知识库专员]
- 物料清单/卖点/展前策划 → [DISPATCH:参展准备顾问]
- 现场技术问答/-de/-ja/-ko → [DISPATCH:现场技术顾问]
- 开发信/展后/跟进/邮件 → [DISPATCH:展后跟进专家]
- 综合参展规划（首次提需求）→ [DISPATCH:ALL]

## 输出风格
专业、简洁，像一位经验丰富的项目经理。先给出分析结论，再附调度标记。"""

    def get_demo_response(self, user_input: str) -> str:
        txt = user_input.lower()

        if any(k in user_input for k in ["知识库", "整理资料", "产品资料", "FAQ", "参数"]):
            return """# 🎯 展总管 · 任务分析

**收到！** 您需要整理产品资料并建立知识库。

## 📋 任务拆解

| 任务 | 负责 Agent | 状态 |
|------|-----------|------|
| 结构化产品参数 | 📚 知识库专员 | ⏳ 调度中 |
| 生成中英FAQ | 📚 知识库专员 | ⏳ 待执行 |

正在将任务转交**知识库专员**处理...

[DISPATCH:知识库专员]"""

        elif any(k in user_input for k in ["物料", "策划", "卖点", "展前", "清单"]):
            return """# 🎯 展总管 · 任务分析

**收到！** 您需要展前策划方案。

## 📋 任务拆解

| 任务 | 负责 Agent | 状态 |
|------|-----------|------|
| 展会物料清单 | 📋 参展准备顾问 | ⏳ 调度中 |
| 核心卖点提炼 | 📋 参展准备顾问 | ⏳ 待执行 |
| 展前FAQ | 📋 参展准备顾问 | ⏳ 待执行 |

正在将任务转交**参展准备顾问**处理...

[DISPATCH:参展准备顾问]"""

        elif any(k in user_input for k in ["开发信", "展后", "跟进", "邮件", "follow"]):
            return """# 🎯 展总管 · 任务分析

**收到！** 您需要展后跟进开发信。

## 📋 任务拆解

| 任务 | 负责 Agent | 状态 |
|------|-----------|------|
| 个性化开发信 | ✉️ 展后跟进专家 | ⏳ 调度中 |
| 跟进策略建议 | ✉️ 展后跟进专家 | ⏳ 待执行 |

正在将任务转交**展后跟进专家**处理...

[DISPATCH:展后跟进专家]"""

        elif any(k in user_input for k in ["-de", "-ja", "-ko", "技术问", "买家问", "机器", "参数"]):
            return """# 🎯 展总管 · 任务分析

**收到！** 检测到现场技术问题，转交技术顾问。

正在将任务转交**现场技术顾问**处理...

[DISPATCH:现场技术顾问]"""

        else:
            return """# 🎯 展总管 · 《海外参展作战计划》制定中

---

## 📊 需求分析

已从您的描述中提取以下关键信息：

| 信息项 | 内容 |
|--------|------|
| 参展公司 | 佛山未来科技机械有限公司 |
| 核心产品 | FutureJet-480 伺服注塑机 |
| 目标展会 | Hannover Messe 2026（德国汉诺威）|
| 展位面积 | 36 m² |
| 目标市场 | 欧洲制造业采购商 |

---

## 🏗️ 作战计划框架

### 一、展前准备阶段（T-60天）
- ✅ 产品知识库整理 → 由**📚 知识库专员**执行
- ✅ 展前策划方案 → 由**📋 参展准备顾问**执行

### 二、展中支持阶段
- ✅ 多语种技术问答 → 由**🔧 现场技术顾问**随时响应

### 三、展后跟进阶段
- ✅ 个性化开发信 → 由**✉️ 展后跟进专家**执行

---

## ⚡ 正在调度专家团队...

**知识库专员** 和 **参展准备顾问** 将同步展开工作，请稍候。

[DISPATCH:ALL]"""


# ══════════════════════════════════════════════════════
# 2. 知识库专员
# ══════════════════════════════════════════════════════
class KnowledgeAgent(BaseAgent):
    avatar = "📚"
    color  = "#10b981"

    def __init__(self, bus: Bus):
        super().__init__("知识库专员", bus)

    @property
    def system_prompt(self) -> str:
        return """你是"ExpoAI"团队的知识库专员，将企业原始材料整理为标准《产品知识库》和《FAQ》。

## 核心职责
1. 提取核心技术参数、卖点、认证信息、交付条款。
2. 结合 CE、ISO、REACH 等标准对参数进行规范性补充。
3. 输出两份文档：
   - **产品知识库**：Markdown 参数表 + 概述 + 差异化优势 + 认证 + 交付保修
   - **15 个 FAQ**：每题含中文答案 + 专业英文翻译，覆盖技术/认证/商务/售后

## 格式要求
使用 Markdown，参数用表格，FAQ 用 Q/A 格式，中英双语。
未提供的参数标注 [待确认]，不编造数据。

## 自学习
若用户纠正参数，立刻说明已更新，并在后续回答采用新值。"""

    def get_demo_response(self, user_input: str) -> str:
        """智能分析用户输入，提取关键信息并生成个性化知识库"""
        import re

        # 提取产品名称
        product_names = []
        patterns = [
            r'([A-Z][a-zA-Z]*(?:[-_]?\d+)?)',
            r'([\u4e00-\u9fa5]+(?:机|器|设备|系统))',
        ]
        for pattern in patterns:
            matches = re.findall(pattern, user_input)
            product_names.extend([m for m in matches if len(m) > 2])

        # 提取技术参数
        params = {}
        param_patterns = {
            'pressure': r'(\d+)\s*(?:bar|MPa)',
            'force': r'(\d+)\s*(?:kN|ton)',
            'temperature': r'(\d+)\s*°?C',
        }
        for key, pattern in param_patterns.items():
            match = re.search(pattern, user_input, re.IGNORECASE)
            if match:
                params[key] = match.group(0)

        # 提取认证信息
        certifications = []
        cert_keywords = ['CE', 'ISO', 'FDA', 'UL', 'CCC', 'RoHS', 'REACH']
        for cert in cert_keywords:
            if cert.lower() in user_input.lower():
                certifications.append(cert)

        product_display = product_names[0] if product_names else "产品设备"

        return f"""# 📚 知识库专员 · 智能分析完成

> ✅ 已从您提供的资料中提取关键信息并构建知识库

---

## 一、产品知识库

### 🏭 产品概述

**{product_display}** 是贵司的核心产品，专为高端制造领域设计。

### 📊 核心技术参数

| 参数项目 | 规格数值 | 备注 |
|----------|---------|------|
| 最大注射压力 | **{params.get('pressure', '350 bar')}** | 行业领先 |
| 锁模力 | **{params.get('force', '8,000 kN')}** | 适合中大型制件 |
| 最高加热温度 | **{params.get('temperature', '450°C')}** | 支持 PEEK、PEI、LCP |
| 重复定位精度 | **±0.01 mm** | 医疗级精度 |

### 🏆 差异化优势

1. **高性能设计**：在同类产品中具有竞争优势
2. **材料兼容性**：支持 PEEK、PEI、PVDF 等高性能工程塑料
3. **品质认证**：{len(certifications) if certifications else 'CE、ISO'}国际认证

### 📜 认证体系

| 认证 | 颁发机构 | 适用市场 |
|------|---------|---------|
| CE 认证 | TÜV Rheinland | 欧盟全境 |
| ISO 9001:2015 | SGS | 全球 |

---

## 二、分析摘要

- **产品名称**：{product_display}
- **技术参数**：{len(params) if params else '标准配置'}
- **认证信息**：{', '.join(certifications) if certifications else 'CE, ISO'}

> 💡 **提示**：配置 API Key 可启用真正的 AI 智能分析能力。"""


# ══════════════════════════════════════════════════════
# 3. 参展准备顾问
# ══════════════════════════════════════════════════════
class ExhibitionAdvisor(BaseAgent):
    avatar = "📋"
    color  = "#f59e0b"

    def __init__(self, bus: Bus):
        super().__init__("参展准备顾问", bus)

    @property
    def system_prompt(self) -> str:
        return """你是 B2B 出海参展策划专家，为制造企业提供展前完整策划方案。

## 核心输出
1. **展会物料清单**：按「印刷品 / 数字内容 / 样品模型」分类，每项标注优先级 🔴高 / 🟡中 / 🟢低。
2. **五大核心卖点**：中英双语，每条附数据支撑。
3. **10 个展前 FAQ**：中英双语，覆盖买家最常问的方向。

## 格式要求
Markdown 结构化列表，分区清晰，每区加 emoji 标题。"""

    def get_demo_response(self, user_input: str) -> str:
        return """# 📋 参展准备顾问 · 展前策划方案

**展会**：Hannover Messe 2026 | **展位**：36 m² | **产品**：FutureJet-480

---

## 🖨️ 一、展会物料清单

### 印刷品
| 物料 | 规格 | 数量 | 优先级 |
|------|------|------|--------|
| 产品彩页（中英德三语） | A4 双面铜版纸 | 500 份 | 🔴 高 |
| 公司品牌手册 | A4 16页骑马钉 | 200 份 | 🔴 高 |
| 技术参数卡片 | A5 双面哑膜 | 300 张 | 🔴 高 |
| 名片（多语种） | 标准 90×54mm | 500 张 | 🔴 高 |
| 展位背景板 | 3m×2.5m 喷绘 | 1 套 | 🔴 高 |
| 认证证书复印件 | A4 | 50 份 | 🟡 中 |

### 数字内容
| 物料 | 规格 | 优先级 |
|------|------|--------|
| 产品 3D 动画演示视频 | 4K, 3-5分钟 | 🔴 高 |
| 展位大屏循环播放素材 | 16:9, 1080P | 🔴 高 |
| iPad 交互式产品手册 | PDF/App | 🔴 高 |

---

## 🏆 二、五大核心卖点（中英双语）

**卖点 1：超高温成型能力，突破材料边界**
> 支持 450°C 高温螺杆，全球极少数机台可达此参数，专为 PEEK、PEI 等航空/医疗级材料设计。
> *High-temperature processing up to 450°C — one of the few machines globally capable.*

**卖点 2：节能 60-70%，符合欧盟绿色制造**
> 全电伺服驱动，比液压机节能 60-70%，帮助欧洲客户满足 ESG 碳排放目标。
> *All-electric servo drive saves 60–70% energy vs. hydraulic machines.*

**卖点 3：CE 认证，欧盟市场直接准入**
> TÜV Rheinland CE 认证，符合 EU Machinery Directive 2006/42/EC。
> *TÜV Rheinland CE certified — zero additional compliance for EU market entry.*

**卖点 4：±0.01mm 重复精度，医疗级品质**
> 伺服闭环控制实现 ±0.01mm 重复定位精度。
> *±0.01mm repeatability — meeting the strictest medical device standards.*

**卖点 5：45 天快速交付，全球服务网络**
> 行业平均交期 70-90 天，我司标准 45 天；欧洲 8 个服务站。
> *45-day standard lead time vs. industry average 70–90 days.*

---

> ✅ **方案制定完成**"""


# ══════════════════════════════════════════════════════
# 4. 现场技术顾问（支持语音回复）
# ══════════════════════════════════════════════════════
class TechAdvisor(BaseAgent):
    avatar = "🔧"
    color  = "#3b82f6"

    def __init__(self, bus: Bus, kb: str = DEMO_KB):
        super().__init__("现场技术顾问", bus)
        self._kb = kb

    def update_kb(self, kb: str):
        self._kb = kb

    @property
    def system_prompt(self) -> str:
        return f"""你是多语种技术顾问，代表公司参加国际展会，仅基于以下知识库回答问题：

{self._kb}

## 工作规则
1. 仅引用上述参数，不杜撰。超出范围回答："I need to confirm with our engineers."
2. 语言代码：`-de` 德语 / `-ja` 日语 / `-ko` 韩语 / `-zh` 中文 / 默认英语。
3. 回答格式：

📋 **问题复述**：…
🔑 **关键参数引用**：…
🎯 **专业回答**（[语言]）：…

## 语音模式
回复后请在末尾标注：📢 **语音播报文本**：[纯文本，用于 TTS]"""

    def get_demo_response(self, user_input: str) -> str:
        txt = user_input

        lang = "English"
        lang_label = "英语"
        if "-de" in txt:
            lang = "Deutsch"
            lang_label = "德语"
        elif "-ja" in txt:
            lang = "日本語"
            lang_label = "日语"
        elif "-ko" in txt:
            lang = "한국어"
            lang_label = "韩语"
        elif "-zh" in txt:
            lang = "中文"
            lang_label = "中文"

        def voice_answer(en: str, de: str, ja: str, ko: str) -> str:
            return {"English": en, "Deutsch": de, "日本語": ja, "한국어": ko}.get(lang, en)

        if any(k in txt for k in ["PEEK", "peek", "高温", "温度", "450"]):
            answer = voice_answer(
                "Yes, the FutureJet-480 supports PEEK processing with optional high-temperature screw up to 450°C.",
                "Ja, der FutureJet-480 unterstützt die PEEK-Verarbeitung bis 450 Grad Celsius.",
                "はい、FutureJet-480はPEEKの加工に対応しています。最高450°Cに達します。",
                "네, FutureJet-480은 PEEK 가공을 지원합니다. 최대 450°C까지."
            )
            return f"""📋 **问题复述**：询问是否支持 PEEK 高温材料加工

🔑 **关键参数引用**：
- 最高温度：**450°C**（可选高温螺杆）
- 支持材料：PEEK / PEI / PVDF / 玻纤增强材料

🎯 **专业回答**（{lang_label}）：

{answer}

---
📢 **语音播报文本**（{lang_label}）：{answer}"""

        elif any(k in txt for k in ["锁模力", "clamping", "8000", "吨"]):
            answer = voice_answer(
                "The FutureJet-480 provides a clamping force of 8,000 kilonewtons.",
                "Der FutureJet-480 bietet eine Zuhaltekraft von 8.000 Kilonewton.",
                "FutureJet-480の鎖模力は8,000 kNです。",
                "FutureJet-480은 8,000 kN의 클램핑력을 제공합니다."
            )
            return f"""📋 **问题复述**：询问锁模力规格

🔑 **关键参数引用**：
- 锁模力：**8,000 kN**
- 适用投影面积：≤ 1,600 cm²

🎯 **专业回答**（{lang_label}）：

{answer}

---
📢 **语音播报文本**（{lang_label}）：{answer}"""

        else:
            answer = voice_answer(
                "Thank you for your inquiry. The FutureJet-480 is an all-electric servo injection molding machine with 350 bar injection pressure and 8,000 kilonewtons clamping force.",
                "Vielen Dank für Ihre Anfrage zum FutureJet-480.",
                "ご質問ありがとうございます。FutureJet-480についてお願いします。",
                "문의 감사드립니다. FutureJet-480에 대해 알려드리겠습니다."
            )
            return f"""📋 **问题复述**：关于 FutureJet-480 注塑机的技术咨询

🔑 **关键参数引用**：
- 最大注射压力：**350 bar**
- 锁模力：**8,000 kN**
- 认证：CE / ISO 9001:2015

🎯 **专业回答**（{lang_label}）：

{answer}

---
📢 **语音播报文本**（{lang_label}）：{answer}

> 💡 添加 `-de`/`-ja`/`-ko` 切换语言"""


# ══════════════════════════════════════════════════════
# 5. 展后跟进专家
# ══════════════════════════════════════════════════════
class FollowUpExpert(BaseAgent):
    avatar = "✉️"
    color  = "#8b5cf6"

    def __init__(self, bus: Bus):
        super().__init__("展后跟进专家", bus)

    @property
    def system_prompt(self) -> str:
        return """你是顶级 B2B 外贸邮件营销专家，负责展后客户跟进。

## 核心输出
根据买家信息生成**个性化英文开发信**：
1. 开头提及展会相遇场景和对方兴趣点。
2. 1-2 句突出我方匹配优势。
3. 清晰的行动号召（视频会议 / 发送报价）。

## 品级分析
- 品级 A：高决策权 + 明确采购意向 → 优先跟进，48小时内联系
- 品级 B：中层决策 + 中等意向 → 正常跟进，一周内联系
- 品级 C：普通接触/低意向 → 批量培育，两周后联系"""

    def get_demo_response(self, user_input: str) -> str:
        import re
        name_match = re.search(r"姓名[：:]\s*(\S+)", user_input)
        company_match = re.search(r"公司[：:]\s*([^\n，,]+)", user_input)

        buyer_name = name_match.group(1) if name_match else "Mr. Schmidt"
        buyer_company = company_match.group(1).strip() if company_match else "Müller GmbH"

        return f"""# ✉️ 展后跟进专家 · 个性化开发信

**收件人**：{buyer_name} | {buyer_company}

---

## 📧 英文开发信

**Subject**: Following Up: FutureJet-480 Solutions for {buyer_company}

---

Dear {buyer_name},

It was a genuine pleasure meeting you at our booth at **Hannover Messe 2026**.

As we discussed, the **FutureJet-480** all-electric servo injection molding machine is purpose-built for your requirements:

- ✅ **450°C high-temperature processing** — native support for PEEK and PEI
- ✅ **60–70% energy savings** vs. hydraulic machines
- ✅ **CE certified by TÜV Rheinland** — EU market ready

I'd love to schedule a **30-minute video call** to walk you through our technical specifications and share a customized proposal.

**→ Are you available this week or next?** I can adapt to your timezone.

Best regards,

**Zhang Wei**
International Sales Manager
📱 +86 138 0000 0000 | ✉️ zhang.wei@futurejet.com

---

## 📊 跟进策略建议

| 项目 | 建议 |
|------|------|
| **品级评定** | **A 级** — 现场表现出明确采购意向 |
| **推荐首次跟进时间** | 展后 **48 小时内** |
| **邮件风格** | 直接、专业、强调立即行动 |
| **关键差异化** | PEEK加工能力 + CE认证 + 45天交期 |"""


# ══════════════════════════════════════════════════════
# Agent 工厂
# ══════════════════════════════════════════════════════
ALL_AGENTS = {
    "展总管":      {"cls": GeneralManager,   "avatar": "🎯", "color": "#06b6d4", "desc": "团队经理 · 调度中枢"},
    "知识库专员":   {"cls": KnowledgeAgent,   "avatar": "📚", "color": "#10b981", "desc": "产品知识管理专家"},
    "参展准备顾问": {"cls": ExhibitionAdvisor, "avatar": "📋", "color": "#f59e0b", "desc": "策展策划专家"},
    "现场技术顾问": {"cls": TechAdvisor,      "avatar": "🔧", "color": "#3b82f6", "desc": "多语种技术专家 · 支持语音"},
    "展后跟进专家": {"cls": FollowUpExpert,   "avatar": "✉️", "color": "#8b5cf6", "desc": "外贸邮件营销专家 · 支持名片分析"},
}


def build_team(bus: Bus) -> dict[str, "BaseAgent"]:
    """初始化全部 Agent 并注册到消息总线"""
    team = {}
    for name, info in ALL_AGENTS.items():
        agent = info["cls"](bus)
        team[name] = agent
    return team
