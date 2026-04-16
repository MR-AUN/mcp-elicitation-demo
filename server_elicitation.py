import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from fastmcp import Context, FastMCP

mcp = FastMCP("MCP Bookstore (Elicitation Demo)")

# Pre-populated "database" 

BOOKS: dict[str, dict[str, float]] = {
    "เซเปียนส์ ประวัติย่อมนุษยชาติ (Sapiens)": {"price": 530.00, "weight_kg": 0.85},
    "จิตวิทยาสายดาร์ก (Dr. Hiro)": {"price": 250.00, "weight_kg": 0.32},
    "Atomic Habits เพราะชีวิตดีได้กว่าที่เป็น": {"price": 285.00, "weight_kg": 0.40},
    "ปีศาจ (เสนีย์ เสาวพงศ์)": {"price": 320.00, "weight_kg": 0.45},
    "วิชาธุรกิจที่ชีวิตจริงเป็นคนสอน": {"price": 265.00, "weight_kg": 0.38},
    "พ่อรวยสอนลูก (Rich Dad Poor Dad)": {"price": 280.00, "weight_kg": 0.42},
    "ลงทุนแมน 1.0": {"price": 250.00, "weight_kg": 0.35},
    "เรื่องเล่าจากร่างกาย (นพ.ชัชพล)": {"price": 295.00, "weight_kg": 0.40},
    "แฮร์รี่ พอตเตอร์ กับศิลาอาถรรพ์": {"price": 495.00, "weight_kg": 0.65},
    "เพราะเป็นวัยรุ่นจึงเจ็บปวด": {"price": 230.00, "weight_kg": 0.30},
    "เวทมนตร์แห่งการจัดบ้าน": {"price": 220.00, "weight_kg": 0.32},
    "วันพีซ (One Piece) เล่ม 105": {"price": 75.00, "weight_kg": 0.15},
    "มหาเวทย์ผนึกมาร (Jujutsu Kaisen) เล่ม 20": {"price": 85.00, "weight_kg": 0.15},
    "สปาย x แฟมิลี (SPY x FAMILY) เล่ม 10": {"price": 95.00, "weight_kg": 0.18},
    "ดาบพิฆาตอสูร (Demon Slayer) เล่ม 23": {"price": 85.00, "weight_kg": 0.15},
}

# Shipping zones 
# cost = base + per_kg * weight_kg
# eta_days = (min_days, max_days)
LOCATIONS: dict[str, dict[str, float | tuple[int, int]]] = {
    "กรุงเทพฯ และปริมณฑล": {"base": 40.00, "per_kg": 10.00, "eta_days": (1, 2)},
    "ภาคกลาง": {"base": 50.00, "per_kg": 15.00, "eta_days": (2, 3)},
    "ภาคเหนือ (เชียงใหม่/เชียงราย)": {"base": 60.00, "per_kg": 20.00, "eta_days": (2, 4)},
    "ภาคใต้ (ภูเก็ต/หาดใหญ่)": {"base": 60.00, "per_kg": 20.00, "eta_days": (2, 4)},
    "ภาคอีสาน (ขอนแก่น/โคราช)": {"base": 55.00, "per_kg": 18.00, "eta_days": (2, 3)},
    "พื้นที่ห่างไกล/เกาะ": {"base": 100.00, "per_kg": 25.00, "eta_days": (3, 7)},
}

LOCATIONS_LITERAL = Literal[
    "กรุงเทพฯ และปริมณฑล",
    "ภาคกลาง",
    "ภาคเหนือ (เชียงใหม่/เชียงราย)",
    "ภาคใต้ (ภูเก็ต/หาดใหญ่)",
    "ภาคอีสาน (ขอนแก่น/โคราช)",
    "พื้นที่ห่างไกล/เกาะ",
]


def _normalize_title(title: str) -> str:
    title = title.strip().lower()
    # exact match by case-insensitive key
    for k in BOOKS.keys():
        if k.lower() == title:
            return k
    # simple fallback: prefix/substring match
    for k in BOOKS.keys():
        if title in k.lower():
            return k
    return ""


def _format_money(num: float) -> str:
    return f"{num:,.2f} บาท"


def _eta_from_today(min_days: int, max_days: int) -> str:
    today = date.today()
    start = today + timedelta(days=min_days)
    end = today + timedelta(days=max_days)
    return f"{start.strftime('%d/%m/%Y')} - {end.strftime('%d/%m/%Y')}"


def _shipping_quote(location_name: str, weight_kg: float) -> dict[str, str | float]:
    loc = LOCATIONS[location_name]
    base = float(loc["base"])
    per_kg = float(loc["per_kg"])
    min_d, max_d = loc["eta_days"]  # type: ignore
    ship_cost = base + per_kg * weight_kg
    eta_str = _eta_from_today(int(min_d), int(max_d))
    return {
        "location": location_name,
        "shipping_cost": round(ship_cost, 2),
        "eta": eta_str,
    }


# Tools


@mcp.tool
async def list_books(ctx: Context) -> dict:
    catalog = [{"title": k, **v} for k, v in BOOKS.items()]
    catalog.sort(key=lambda x: x["title"])
    return {"currency": "THB", "items": catalog}

# * ขั้นตอนการ elicitation:
# * 1) ค้นหาราคาหนังสือ และขอคำอนุมัติจากผู้ใช้
# * 2) สอบถามสถานที่จัดส่ง (จากตัวเลือก) คำนวณค่าจัดส่ง + วันที่คาดว่าจะถึง
# *    และแสดงยอดรวมทั้งหมด จากนั้นขอคำยืนยันขั้นสุดท้ายเพื่อ "สั่งซื้อ"
@mcp.tool
async def buy_book(ctx: Context, title: str) -> dict | str:
    # Resolve the book
    resolved = _normalize_title(title)
    if not resolved:
        # Helpful failure: include a short catalog slice.
        top = sorted(BOOKS.keys())[:8]
        return {
            "ok": False,
            "message": f"ไม่พบหนังสือชื่อ '{title}' ลองเลือกจากรายการเหล่านี้ครับ: {', '.join(top)}",
        }

    book = BOOKS[resolved]
    price = float(book["price"])
    weight = float(book["weight_kg"])

    # Step 1: price approval
    price_msg = (
        f"ราคาสำหรับ **{resolved}** คือ {_format_money(price)} (น้ำหนัก {weight:.2f} กก.)\n"
        "กดยอมรับเพื่อเลือกสถานที่จัดส่ง"
    )
    price_ok = await ctx.elicit(price_msg, response_type=None)
    if not price_ok.action == "accept":
        return "ผู้ใช้ปฏิเสธราคา"

    # Step 2: choose shipping location
    locations = list(LOCATIONS.keys())

    @dataclass
    class ShippingLocationResponse:
        location: LOCATIONS_LITERAL

    loc_resp = await ctx.elicit(
        "โปรดเลือกสถานที่จัดส่ง",
        response_type=ShippingLocationResponse,
    )
    if not loc_resp.action == "accept":
        return "ผู้ใช้ปฏิเสธสถานที่จัดส่ง"

    chosen_location = loc_resp.data.location
    if chosen_location not in locations:
        return f"สถานที่จัดส่งไม่ถูกต้อง กรุณาเลือกจาก: {locations}"

    quote = _shipping_quote(chosen_location, weight)

    # Total (pretend taxes included in book price; shipping is extra)
    shipping_cost = float(quote["shipping_cost"])
    total = round(price + shipping_cost, 2)
    eta = str(quote["eta"])

    # Step 3: total cost + ETA
    final_msg = (
        f"**สรุปการสั่งซื้อ**\n"
        f"- หนังสือ: {resolved} — {_format_money(price)}\n"
        f"- จัดส่งไปยัง: {chosen_location}\n"
        f"- ค่าจัดส่ง: {_format_money(shipping_cost)} (ถึงภายใน {eta})\n"
        f"**ยอดรวมทั้งสิ้น: {_format_money(total)}**\n\n"
        "กดยืนยันเพื่อสั่งซื้อ"
    )
    final_ok = await ctx.elicit(final_msg, response_type=None)
    if not final_ok.action == "accept":
        return "ผู้ใช้ยกเลิกการสั่งซื้อ"

    order_id = str(uuid.uuid4())[:8].upper()
    return {
        "ok": True,
        "message": "สั่งซื้อเรียบร้อยแล้วครับ ขอบคุณที่ใช้บริการ",
        "order": {
            "id": order_id,
            "title": resolved,
            "price": round(price, 2),
            "shipping_cost": shipping_cost,
            "total": total,
            "ship_to": chosen_location,
            "eta": eta,
            "currency": "THB",
        },
    }


if __name__ == "__main__":
    mcp.run()