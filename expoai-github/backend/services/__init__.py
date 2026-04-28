"""
ExpoAI Multi-Agent — 服务层
提供资料上传、名片分析、邮件生成等功能
"""

import os
import json
import uuid
import base64
from datetime import datetime
from pathlib import Path

# ─── 数据目录 ─────────────────────────────────────────────
DATA_DIR = Path(__file__).parent.parent / "data"
MATERIALS_DIR = DATA_DIR / "materials"
CARDS_DIR = DATA_DIR / "cards"

for d in [MATERIALS_DIR, CARDS_DIR]:
    d.mkdir(parents=True, exist_ok=True)


# ─── 资料管理 ─────────────────────────────────────────────

def save_company_material(file_name: str, content: str, material_type: str = "other") -> dict:
    """保存公司/产品资料"""
    material_id = uuid.uuid4().hex[:8]
    meta = {
        "id": material_id,
        "name": file_name,
        "type": material_type,
        "size": len(content.encode()),
        "created": datetime.now().isoformat(),
    }
    # 保存元数据
    meta_path = MATERIALS_DIR / f"{material_id}.meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    # 保存内容
    content_path = MATERIALS_DIR / f"{material_id}.content.txt"
    with open(content_path, "w", encoding="utf-8") as f:
        f.write(content)
    return meta


def list_company_materials() -> list:
    """列出所有资料"""
    materials = []
    for f in MATERIALS_DIR.glob("*.meta.json"):
        try:
            with open(f, encoding="utf-8") as fp:
                materials.append(json.load(fp))
        except Exception:
            pass
    return sorted(materials, key=lambda x: x.get("created", ""), reverse=True)


def get_material_content(material_id: str) -> str:
    """获取资料内容"""
    content_path = MATERIALS_DIR / f"{material_id}.content.txt"
    if content_path.exists():
        return content_path.read_text(encoding="utf-8")
    return None


def delete_material(material_id: str) -> bool:
    """删除资料"""
    meta_path = MATERIALS_DIR / f"{material_id}.meta.json"
    content_path = MATERIALS_DIR / f"{material_id}.content.txt"
    try:
        if meta_path.exists():
            meta_path.unlink()
        if content_path.exists():
            content_path.unlink()
        return True
    except Exception:
        return False


# ─── 名片管理 ─────────────────────────────────────────────

def analyze_card(file_name: str, content: str, notes: str = "") -> dict:
    """分析名片并评定品级"""
    import re

    # 提取信息
    name = ""
    company = ""
    title = ""
    email = ""

    name_match = re.search(r"([A-Z][a-z]+ [A-Z][a-z]+)", content)
    if name_match:
        name = name_match.group(1)

    company_match = re.search(r"([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*\s+(?:Ltd\.?|GmbH|Co\.?|Inc\.?|Corp\.?))", content)
    if company_match:
        company = company_match.group(1)

    title_match = re.search(r"(CEO|CTO|CFO|Manager|Director|Engineer|Purchasing|Procurement)", content, re.I)
    if title_match:
        title = title_match.group(1).title()

    email_match = re.search(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", content)
    if email_match:
        email = email_match.group(1)

    # 简单品级评定
    intent_score = 1
    if any(k in content.lower() for k in ["purchase", "procurement", "ceo", "cto", "decision"]):
        intent_score = 3
    elif any(k in content.lower() for k in ["manager", "director", "engineer"]):
        intent_score = 2

    grade = "C" if intent_score <= 1 else ("B" if intent_score == 2 else "A")

    # 提取兴趣
    interests = []
    if "PEEK" in content or "peek" in content.lower():
        interests.append("PEEK材料")
    if "injection" in content.lower() or "注塑" in content:
        interests.append("注塑成型")
    if "CE" in content or "certification" in content.lower():
        interests.append("产品认证")

    card = {
        "id": uuid.uuid4().hex[:8],
        "name": name or "未知",
        "company": company or "未知公司",
        "title": title or "未知职位",
        "email": email,
        "grade": grade,
        "intent_score": intent_score,
        "interests": interests or ["通用工业品"],
        "notes": notes,
        "created": datetime.now().isoformat(),
    }

    # 保存
    card_path = CARDS_DIR / f"{card['id']}.json"
    with open(card_path, "w", encoding="utf-8") as f:
        json.dump(card, f, ensure_ascii=False, indent=2)

    return card


def list_cards(grade: str = None) -> list:
    """列出名片"""
    cards = []
    for f in CARDS_DIR.glob("*.json"):
        try:
            with open(f, encoding="utf-8") as fp:
                card = json.load(fp)
                if grade is None or card.get("grade") == grade:
                    cards.append(card)
        except Exception:
            pass
    return sorted(cards, key=lambda x: x.get("created", ""), reverse=True)


def get_card(card_id: str) -> dict:
    """获取名片详情"""
    card_path = CARDS_DIR / f"{card_id}.json"
    if card_path.exists():
        return json.loads(card_path.read_text(encoding="utf-8"))
    return None


def generate_followup_email(card: dict, email_type: str = "initial") -> dict:
    """生成跟进邮件"""
    grade = card.get("grade", "C")
    interests = card.get("interests", ["产品咨询"])

    if grade == "A":
        subject = f"[Priority] Collaboration Opportunity with {card.get('company', 'Your Company')}"
        tone = "direct and urgent"
        follow_up = "Within 48 hours"
    elif grade == "B":
        subject = f"Following Up: Our Solutions for {card.get('company', 'Your Company')}"
        tone = "friendly and professional"
        follow_up = "Within one week"
    else:
        subject = f"FutureJet-480 Overview - Thought You Might Be Interested"
        tone = "informative and nurturing"
        follow_up = "Within two weeks"

    body = f"""Dear {card.get('name', 'Mr./Ms.')},

It was a pleasure meeting you at Hannover Messe 2026.

Based on your interest in {interests[0] if interests else 'our products'}, I believe the FutureJet-480 would be an excellent fit for your requirements.

Key highlights:
- 450°C high-temperature processing (PEEK, PEI compatible)
- 60-70% energy savings vs. hydraulic machines
- TÜV Rheinland CE certified

I'd welcome the opportunity to schedule a video call to discuss your specific needs and provide a customized proposal.

Are you available this week or next?

Best regards,
Zhang Wei
International Sales Manager
+86 138 0000 0000"""

    return {
        "subject": subject,
        "body": body,
        "grade": grade,
        "tone": tone,
        "recommended_send_time": follow_up,
    }


def export_cards_csv() -> str:
    """导出名片为 CSV"""
    cards = list_cards()
    if not cards:
        return ""

    lines = ["Name,Company,Title,Email,Grade,Interests,Notes\n"]
    for c in cards:
        lines.append(f"{c.get('name','')},{c.get('company','')},{c.get('title','')},{c.get('email','')},{c.get('grade','')},{';'.join(c.get('interests',[]))},{c.get('notes','')}\n")

    return "".join(lines)
