"""
ExpoAI Multi-Agent — FastAPI 后端
提供 SSE 流式接口，供前端实时展示多 Agent 协作过程
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import base64
from typing import AsyncGenerator, Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# ── 路径修正 ───────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

from agents.base import Bus, Message, has_valid_key
from agents.team import build_team, ALL_AGENTS
from services import (
    save_company_material, list_company_materials, get_material_content,
    delete_material, analyze_card, list_cards, get_card, generate_followup_email,
    export_cards_csv,
)

# ── 初始化 ────────────────────────────────────────────────────────────────────
app = FastAPI(title="ExpoAI Multi-Agent API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

bus  = Bus()
team = build_team(bus)

# ── 请求模型 ──────────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    target: str = "auto"
    session_id: str = "default"


# ── 意图路由 ──────────────────────────────────────────────────────────────────
INTENT_MAP = [
    (["知识库", "产品资料", "参数整理", "整理资料", "建知识库"],  "知识库专员"),
    (["物料", "策划", "卖点", "展前", "清单", "物料清单"],        "参展准备顾问"),
    (["-de", "-ja", "-ko", "-zh", "技术问题", "买家问", "现场"],  "现场技术顾问"),
    (["开发信", "展后", "跟进邮件", "follow", "写邮件"],          "展后跟进专家"),
]


def detect_intent(text: str) -> Optional[str]:
    for keywords, agent in INTENT_MAP:
        if any(kw in text for kw in keywords):
            return agent
    return None


# ── SSE 生成器 ────────────────────────────────────────────────────────────────
async def sse_stream(agent_name: str, user_input: str, session_id: str = "default") -> AsyncGenerator[str, None]:
    """以 SSE 格式流式输出某个 Agent 的回复"""
    ag_info = ALL_AGENTS.get(agent_name, {})

    meta = json.dumps({
        "type": "agent_start",
        "agent": agent_name,
        "avatar": ag_info.get("avatar", "🤖"),
        "color":  ag_info.get("color", "#6366f1"),
    }, ensure_ascii=False)
    yield f"data: {meta}\n\n"

    agent = team[agent_name]
    loop  = asyncio.get_event_loop()

    chunk_queue: asyncio.Queue = asyncio.Queue()

    def run_stream():
        try:
            for chunk in agent.handle_stream(user_input, session_id=session_id):
                loop.call_soon_threadsafe(chunk_queue.put_nowait, chunk)
        except Exception as e:
            loop.call_soon_threadsafe(
                chunk_queue.put_nowait, f"⚠️ 错误：{e}"
            )
        finally:
            loop.call_soon_threadsafe(chunk_queue.put_nowait, None)

    future = loop.run_in_executor(None, run_stream)

    while True:
        chunk = await chunk_queue.get()
        if chunk is None:
            break
        payload = json.dumps({
            "type": "chunk",
            "agent": agent_name,
            "text": chunk,
        }, ensure_ascii=False)
        yield f"data: {payload}\n\n"

    await future

    done = json.dumps({"type": "agent_done", "agent": agent_name}, ensure_ascii=False)
    yield f"data: {done}\n\n"


async def full_pipeline_stream(user_input: str, session_id: str = "default") -> AsyncGenerator[str, None]:
    """完整 Pipeline：展总管分析 → 调度子 Agent"""
    gm_reply = ""
    async for event in sse_stream("展总管", user_input, session_id):
        if '"type": "chunk"' in event:
            try:
                data = json.loads(event[6:])
                gm_reply += data.get("text", "")
            except Exception:
                pass
        yield event

    dispatch_match = re.search(r"\[DISPATCH:(.+?)\]", gm_reply)
    target = dispatch_match.group(1).strip() if dispatch_match else detect_intent(user_input)

    if target == "ALL":
        for sub in ["知识库专员", "参展准备顾问"]:
            async for event in sse_stream(sub, user_input, session_id):
                yield event
    elif target and target in team:
        async for event in sse_stream(target, user_input, session_id):
            yield event

    yield f"data: {json.dumps({'type': 'pipeline_done'})}\n\n"


# ── API 路由 ──────────────────────────────────────────────────────────────────

@app.get("/api/agents")
def get_agents():
    """返回所有 Agent 元数据"""
    return [
        {"name": k, "avatar": v["avatar"], "color": v["color"], "desc": v["desc"]}
        for k, v in ALL_AGENTS.items()
    ]


@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest):
    """SSE 流式对话接口"""
    user_input = req.message.strip()
    if not user_input:
        raise HTTPException(400, "消息不能为空")

    sse_headers = {
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
        "Connection": "keep-alive",
    }

    if req.target != "auto" and req.target in team:
        return StreamingResponse(
            sse_stream(req.target, user_input, req.session_id),
            media_type="text/event-stream",
            headers=sse_headers,
        )
    else:
        return StreamingResponse(
            full_pipeline_stream(user_input, req.session_id),
            media_type="text/event-stream",
            headers=sse_headers,
        )


# ── 展前资料 API ──────────────────────────────────────────────────────────────

@app.post("/api/materials/upload")
async def upload_material(
    file: UploadFile = File(...),
    material_type: str = Form("other"),
):
    """上传公司或产品资料"""
    content = await file.read()
    text_content = content.decode("utf-8", errors="replace")

    meta = save_company_material(
        file_name=file.filename,
        content=text_content,
        material_type=material_type,
    )
    return {"status": "ok", "material": meta}


@app.get("/api/materials")
def get_materials():
    """列出所有已上传的资料"""
    return {"materials": list_company_materials()}


@app.delete("/api/materials/{material_id}")
def remove_material(material_id: str):
    """删除资料"""
    ok = delete_material(material_id)
    if not ok:
        raise HTTPException(404, "资料不存在")
    return {"status": "ok"}


@app.post("/api/materials/analyze")
def analyze_materials():
    """让知识库专员分析已上传的所有资料"""
    materials = list_company_materials()
    if not materials:
        return {"status": "ok", "message": "暂无资料", "summary": ""}

    summaries = []
    for m in materials:
        content = get_material_content(m["id"])
        if content:
            summary = content[:500].replace("\n", " ").strip()
            summaries.append(f"[{m['name']}] {summary}")

    combined = "\n\n".join(summaries)

    agent = team["知识库专员"]
    result = agent.handle(f"请整理以下资料，生成结构化的产品知识库：\n\n{combined[:3000]}")

    return {
        "status": "ok",
        "message": f"已分析 {len(materials)} 份资料",
        "summary": result,
    }


# ── 展后名片 API ──────────────────────────────────────────────────────────────

@app.post("/api/cards/upload")
async def upload_card(
    file: UploadFile = File(...),
    notes: str = Form(""),
):
    """上传客户名片"""
    content = await file.read()
    is_image = file.filename.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))

    if is_image:
        text_content = f"[Business Card Image: {file.filename}]\nNotes: {notes}"
    else:
        text_content = content.decode("utf-8", errors="replace")

    card = analyze_card(file_name=file.filename, content=text_content, notes=notes)
    return {"status": "ok", "card": card}


class CardTextRequest(BaseModel):
    content: str
    notes: str = ""


@app.post("/api/cards/analyze-text")
def analyze_card_text(req: CardTextRequest):
    """直接提交文本内容分析名片"""
    card = analyze_card(file_name="manual_input", content=req.content, notes=req.notes)
    return {"status": "ok", "card": card}


@app.get("/api/cards")
def get_cards(grade: str = Query(None)):
    """列出名片档案"""
    cards = list_cards(grade=grade)
    total = len(cards)
    a_count = sum(1 for c in cards if c["grade"] == "A")
    b_count = sum(1 for c in cards if c["grade"] == "B")
    c_count = sum(1 for c in cards if c["grade"] == "C")
    return {
        "cards": cards,
        "stats": {"total": total, "A": a_count, "B": b_count, "C": c_count}
    }


@app.get("/api/cards/{card_id}")
def get_card_detail(card_id: str):
    """获取名片详情"""
    card = get_card(card_id)
    if not card:
        raise HTTPException(404, "名片不存在")
    return card


@app.post("/api/cards/{card_id}/email")
def get_card_email(card_id: str, email_type: str = "initial"):
    """为名片生成个性化跟进邮件"""
    card = get_card(card_id)
    if not card:
        raise HTTPException(404, "名片不存在")

    email = generate_followup_email(card, email_type=email_type)
    return email


@app.get("/api/cards/export/csv")
def export_cards():
    """导出名片为 CSV"""
    csv = export_cards_csv()
    if not csv:
        raise HTTPException(404, "暂无名片数据")

    return Response(
        content=csv,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=cards_export.csv"},
    )


# ── 记忆管理 API ──────────────────────────────────────────────────────────────

@app.get("/api/memory/{agent_name}")
def get_memory(agent_name: str):
    """查看某 Agent 的长期记忆"""
    agent = team.get(agent_name)
    if not agent:
        raise HTTPException(404, f"Agent '{agent_name}' 不存在")
    return {"agent": agent_name, "memory": agent.memory.all()}


@app.delete("/api/memory/{agent_name}")
def clear_memory(agent_name: str):
    """清除某 Agent 的对话历史"""
    agent = team.get(agent_name)
    if not agent:
        raise HTTPException(404, f"Agent '{agent_name}' 不存在")
    agent.reset()
    return {"status": "ok", "message": f"{agent_name} 对话历史已清除"}


# ── 健康检查 ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    mode = "llm" if has_valid_key() else "demo"
    model = os.getenv("ZHANYING_MODEL", "qwen-max") if has_valid_key() else "demo"
    return {
        "status": "ok",
        "mode": mode,
        "model": model,
        "agents": list(team.keys()),
        "features": ["chat", "materials_upload", "card_analysis", "voice"],
    }


# ── 静态文件（前端）────────────────────────────────────────────────────────────
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(FRONTEND_DIR):
    static_dir = os.path.join(FRONTEND_DIR, "static")
    if os.path.isdir(static_dir):
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/")
    def index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


# ── 开发启动 ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
