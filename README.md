# MCP Bookstore Demo

โปรเจกต์สาธิตการสร้างเซิร์ฟเวอร์ Model Context Protocol (MCP) สำหรับร้านหนังสือ โดยใช้ไลบรารี `fastmcp` (Python) เพื่อให้แสดงวิธีการทำงานของระบบที่มี 2 รูปแบบที่แตกต่างกันในการมีปฏิสัมพันธ์กับผู้ใช้:

1. **รูปแบบ Conventional (หลายขั้นตอน)**
2. **รูปแบบ Elicitation (ถาม-ตอบระหว่างการทำงานของเครื่องมือ)**

## โครงสร้างโปรเจกต์

- `server.py` : เสนอเครื่องมือแบบแยกส่วน โดย AI จะต้องใช้เครื่องมือเหล่านี้ตามลำดับเพื่อสรุปการสั่งซื้อ
  - `list_books`: แสดงรายชื่อหนังสือ
  - `check_book_price_and_shipping`: ตรวจสอบราคาหนังสือและรับข้อมูลสถานที่จัดส่ง
  - `place_order`: สั่งซื้อและคำนวณทั้งหมด
- `server_elicitation.py` : เสนอเครื่องมือรวมที่ใช้ `ctx.elicit()` เข้ามาช่วยให้สามารถถามรับข้อมูลจากหน้าจอผู้ใช้ได้โดยตรงระหว่างรันฟังก์ชัน
  - `list_books`: แสดงรายชื่อหนังสือ
  - `buy_book`: รวบยอดตั้งแต่ตรวจสอบราคา -> ขอคำยอมรับราคา -> ขอสถานที่จัดส่ง -> สรุปยอดรวม -> ยืนยันการซื้อทั้งหมดในเครื่องมือเดียว
- `requirements.txt` : รายชื่อ package ที่ใช้รันระบบ (ใช้ `fastmcp`)

## การติดตั้งและการรัน (Installation)

1. สร้าง Virtual Environment

   ```bash
   python -m venv .venv
   ```

2. เปิดใช้งาน Virtual Environment
   - สำหรับ Windows:

     ```bash
     .venv\Scripts\activate
     ```

3. ติดตั้ง Dependencies

   ```bash
   pip install -r requirements.txt
   ```

## การทดสอบและดีบัก (Testing & Debugging)

คุณสามารถจำลองและทดสอบการทำงานของทั้งสองเซิร์ฟเวอร์แบบอินเทอร์แอกทีฟบนหน้าเว็บเบราว์เซอร์ ผ่านเครื่องมือ **MCP Inspector** ได้โดยใช้คำสั่งด้านล่างนี้ใน Terminal:

- สำหรับทดสอบ `server_elicitation.py` (รูปแบบที่รวม Elicitation):

  ```bash
  npx @modelcontextprotocol/inspector python server_elicitation.py
  ```

- สำหรับทดสอบ `server.py` (รูปแบบ Conventional แยกส่วนเครื่องมือ):

  ```bash
  npx @modelcontextprotocol/inspector python server.py
  ```

หลังใช้คำสั่ง จะมีลิงก์ URL แสดงขึ้นมาบนหน้าจอ ให้เปิดบนเบราว์เซอร์เพื่อเข้าสู่หน้าจอ Inspector ซึ่งสามารถทดลองรัน Tools ต่างๆ (เช่น `buy_book` หรือ `list_books`) ได้โดยตรง

## การกำหนดค่า (Configuration) ใน MCP Client

ตัวอย่างสำหรับการตั้งค่าใน `mcp_config.json` ของ MCP Client (เช่น VS Code / Cursor / Cline):

```json
{
  "mcpServers": {
    "bookstore": {
      "command": "<path-to-repo>\\.venv\\Scripts\\python.exe",
      "args": [
        "<path-to-repo>\\server.py"
      ],
      "env": {
        "PYTHONUNBUFFERED": "1",
        "PYTHONIOENCODING": "utf-8"
      }
    },
    "bookstore_elicitation": {
      "command": "<path-to-repo>\\.venv\\Scripts\\python.exe",
      "args": [
        "<path-to-repo>\\server_elicitation.py"
      ],
      "env": {
        "PYTHONUNBUFFERED": "1",
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

*หมายเหตุ: แทนที่ `<path-to-repo>` ด้วยเส้นทาง (path) จริงของโปรเจกต์บนเครื่องของคุณ หรือใช้คำสั่ง fastmcp run/inspect ตามความเหมาะสม*

## ความแตกต่างหลักระหว่าง 2 เซิร์ฟเวอร์

| ฟีเจอร์ | `server.py` | `server_elicitation.py` |
| --- | --- | --- |
| **การจัดการสถานะ (State)** | AI/LLM เป็นผู้ควบคุมลำดับการคิดและเก็บสถานะทั้งหมด | Tool บนเครื่องเซิร์ฟเวอร์เป็นผู้ควบคุมและขอข้อมูลผ่าน Prompt กลับไปให้ผู้ใช้กรอก |
| **ความซับซ้อนของคำสั่ง** | AI ต้องเรียกใช้ Tool หลายครั้งตามลำดับ | AI เรียก Tool ครั้งเดียว (`buy_book`) |
| **ฟีเจอร์ Elicitation** | ไม่ได้ใช้ | ใช้ `ctx.elicit()` เพื่อบังคับผู้ให้อนุมัติ / เลือกสถานที่จัดส่ง |

## ตัวอย่างการทำงาน (Examples)

### รูปแบบ Conventional (หลายขั้นตอน)

ชุดภาพการทำงานของการเรียกใช้เครื่องมือตามลำดับจาก `server.py`

![ขั้นตอน 1](img/Conventional/1.png)
![ขั้นตอน 2](img/Conventional/2.png)
![ขั้นตอน 3](img/Conventional/3.png)
![ขั้นตอน 4](img/Conventional/4.png)

### รูปแบบ Elicitation (ถาม-ตอบในเครื่องมือเดียว)

ชุดภาพการทำงานของการใช้เครื่องมือเดียว (`buy_book`) ใน `server_elicitation.py` ซึ่งสามารถตอบโต้ขอข้อมูลเพิ่มเติมระหว่างรันสคริปต์ได้

![ขั้นตอน 1](img/Elicitation/1.png)
![ขั้นตอน 2](img/Elicitation/2.png)
![ขั้นตอน 3](img/Elicitation/3.png)
![ขั้นตอน 4](img/Elicitation/4.png)
