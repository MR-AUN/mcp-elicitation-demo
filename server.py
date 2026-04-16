import uuid
from datetime import date, timedelta
from typing import Literal

from fastmcp import Context, FastMCP

mcp = FastMCP("MCP Bookstore (Common Demo)")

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


def _normalize_location(loc: str) -> str:
    loc = loc.strip().lower()
    # exact match
    for k in LOCATIONS.keys():
        if k.lower() == loc:
            return k
    # fallback: substring match
    for k in LOCATIONS.keys():
        if loc in k.lower() or k.lower() in loc:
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
    min_d, max_d = loc["eta_days"]  # ? type: ignore
    ship_cost = base + per_kg * weight_kg
    eta_str = _eta_from_today(int(min_d), int(max_d))
    return {
        "location": location_name,
        "shipping_cost": round(ship_cost, 2),
        "eta": eta_str,
    }


# Tools

# * แสดงรายชื่อหนังสือพร้อมราคาและน้ำหนัก
@mcp.tool
async def list_books(ctx: Context) -> dict:
    catalog = [{"title": k, **v} for k, v in BOOKS.items()]
    catalog.sort(key=lambda x: x["title"])
    return {"currency": "THB", "items": catalog}

# * การซื้อหนังสือ:ตรวจสอบราคาและน้ำหนักของหนังสือจากชื่อ พร้อมกับดึงรายการสถานที่จัดส่ง
# * นำข้อมูลนี้ไปแจ้งให้ผู้ใช้ทราบถึงราคา และถามผู้ใช้ว่าต้องการจัดส่งไปที่ไหนก่อนที่จะทำการสั่งซื้อจริงิง
@mcp.tool
async def check_book_price_and_shipping(ctx: Context, title: str) -> dict:
    resolved = _normalize_title(title)
    if not resolved:
        top = sorted(BOOKS.keys())[:8]
        return {
            "ok": False,
            "message": f"ไม่พบหนังสือชื่อ '{title}' ลองเลือกจากรายการเหล่านี้ครับ: {', '.join(top)}",
        }

    book = BOOKS[resolved]
    return {
        "ok": True,
        "title": resolved,
        "price": book["price"],
        "price_formatted": _format_money(book["price"]),
        "weight_kg": book["weight_kg"],
        "available_shipping_locations": list(LOCATIONS.keys()),
        "instruction_to_ai": "นำราคาของหนังสือและสถานที่จัดส่งที่เป็นไปได้ไปแจ้งลูกค้า ถัดจากนั้นให้ถามลูกค้าว่าจะนำส่งที่ไหน อย่าพึ่งทำการเรียก place_order ก่อนที่ลูกค้าจะตอบกลับระบุสถานที่ๆชัดเจน"
    }
# * ซื้อหนังสือ:ยื่นเรื่องสั่งซื้อหนังสือหลังจากที่ลูกค้าทราบราคาและยืนยันสถานที่จัดส่งที่ถูกต้องแล้ว
@mcp.tool
async def place_order(ctx: Context, title: str, location: str) -> dict:
    resolved_title = _normalize_title(title)
    if not resolved_title:
        return {"ok": False, "message": f"ไม่พบหนังสือชื่อ '{title}'"}

    resolved_loc = _normalize_location(location)
    if not resolved_loc:
        return {
            "ok": False,
            "message": f"สถานที่จัดส่ง '{location}' ไม่ถูกต้อง กรุณาเลือกจาก: {list(LOCATIONS.keys())}"
        }

    book = BOOKS[resolved_title]
    price = float(book["price"])
    weight = float(book["weight_kg"])

    quote = _shipping_quote(resolved_loc, weight)

    # คำนวณราคารวม
    shipping_cost = float(quote["shipping_cost"])
    total = round(price + shipping_cost, 2)
    eta = str(quote["eta"])

    order_id = str(uuid.uuid4())[:8].upper()
    return {
        "ok": True,
        "message": f"สั่งซื้อ '{resolved_title}' เรียบร้อยแล้วครับ ขอบคุณที่ใช้บริการ",
        "order": {
            "id": order_id,
            "title": resolved_title,
            "price": round(price, 2),
            "shipping_cost": shipping_cost,
            "total": total,
            "ship_to": resolved_loc,
            "eta": eta,
            "currency": "THB",
        },
    }


if __name__ == "__main__":
    mcp.run()