#!/usr/bin/env python3
"""
generate_label.py

Usage:
    python generate_label.py data.json output.pdf

Produces a shipping label PDF from JSON input.
"""

import sys
import json
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A6, portrait
from reportlab.lib.units import mm
from reportlab.lib.colors import black
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.graphics.barcode import code128
import qrcode
from PIL import Image

# Register a TTF font (DejaVu is commonly available; fallback to built-in if not)
try:
    pdfmetrics.registerFont(TTFont("DejaVuSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    FONT_NAME = "DejaVuSans"
except Exception:
    FONT_NAME = "Helvetica"

PAGE_SIZE = portrait(A6)  # Good approximate label size; change if needed


def make_qr_image(data, size=120):
    qr = qrcode.QRCode(border=1, box_size=4)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    # Resize while keeping square
    img = img.resize((size, size), Image.LANCZOS)
    return img


def draw_wrapped_text(c, x, y, text, max_width, leading=10, fontSize=8):
    # simple wrap by spaces
    words = text.split()
    line = ""
    lines = []
    for w in words:
        test = (line + " " + w).strip()
        if c.stringWidth(test, FONT_NAME, fontSize) <= max_width:
            line = test
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)
    for i, ln in enumerate(lines):
        c.drawString(x, y - i * leading, ln)
    return len(lines)


def draw_label(data, out_pdf_path):
    # out_pdf_path may be a file path (str) or a file-like object (BytesIO)
    c = canvas.Canvas(out_pdf_path, pagesize=PAGE_SIZE)
    width, height = PAGE_SIZE

    margin = 6 * mm

    # Top: carrier logo and QR
    c.setFont(FONT_NAME, 14)
    c.drawString(margin, height - margin - 2, "J&T EXPRESS")
    c.setFont(FONT_NAME, 10)
    c.drawString(margin, height - margin - 16, data.get("sender_phone", "(000) 0000000"))

    # Big centered "EZ" like sample
    c.setFont(FONT_NAME, 36)
    c.drawCentredString(width / 2, height - margin - 40, "EZ")

    # QR on top-right
    qr_data = data.get("qr_data", data.get("tracking", ""))
    qr_img = make_qr_image(qr_data, size=120)
    qr_buf = BytesIO()
    qr_img.save(qr_buf, format="PNG")
    qr_buf.seek(0)
    qr_reader = ImageReader(qr_buf)
    qr_size = 28 * mm
    c.drawImage(qr_reader, width - margin - qr_size, height - margin - qr_size, qr_size, qr_size)

    # Sender and Receiver boxes
    box_w = (width - margin * 3) / 2
    box_h = 42 * mm

    # Sender box (left)
    sx = margin
    sy = height - margin - 90
    c.rect(sx, sy - box_h, box_w, box_h, stroke=1, fill=0)
    c.setFont(FONT_NAME, 7)
    c.drawString(sx + 4, sy - 12, "Pengirim / Sender:")
    c.setFont(FONT_NAME, 9)
    c.drawString(sx + 4, sy - 24, data.get("sender_name", ""))
    c.drawString(sx + 4, sy - 36, data.get("sender_phone", ""))
    draw_wrapped_text(c, sx + 4, sy - 48, data.get("sender_address", ""), box_w - 8, leading=9, fontSize=8)

    # Receiver box (right)
    rx = margin + box_w + margin
    ry = sy
    c.rect(rx, ry - box_h, box_w, box_h, stroke=1, fill=0)
    c.setFont(FONT_NAME, 7)
    c.drawString(rx + 4, ry - 12, "Penerima / Receiver:")
    c.setFont(FONT_NAME, 9)
    c.drawString(rx + 4, ry - 24, data.get("receiver_name", ""))
    c.drawString(rx + 4, ry - 36, data.get("receiver_phone", ""))
    draw_wrapped_text(c, rx + 4, ry - 48, data.get("receiver_address", ""), box_w - 8, leading=9, fontSize=8)

    # COD band
    band_y = sy - box_h - 10
    band_h = 14 * mm
    c.setFillColor(black)
    c.rect(margin, band_y - band_h, width - 2 * margin, band_h, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont(FONT_NAME, 12)
    c.drawCentredString(width / 2, band_y - band_h / 2 + 4, "COD")
    c.setFillColorRGB(0, 0, 0)

    # Title under COD
    title_y = band_y - band_h - 6
    c.setFont(FONT_NAME, 12)
    title_text = data.get("title", data.get("product_title", ""))
    c.drawCentredString(width / 2, title_y, title_text)

    # Main big barcode area
    barcode_y_top = title_y - 18
    tracking = data.get("tracking", "JY1153203354")
    # draw barcode (Code128)
    barcode = code128.Code128(tracking, barHeight=28 * mm, barWidth=0.5)
    bc_w = barcode.width
    # center barcode
    barcode_x = (width - bc_w) / 2
    barcode.drawOn(c, barcode_x, barcode_y_top - 28 * mm)

    # Tracking text
    c.setFont(FONT_NAME, 10)
    c.drawCentredString(width / 2, barcode_y_top - 28 * mm - 12, tracking)

    # Order ID (small barcode under)
    order_id = data.get("order_id", "")
    if order_id:
        small_bar = code128.Code128(order_id, barHeight=10 * mm, barWidth=0.4)
        small_x = (width - small_bar.width) / 2
        small_bar.drawOn(c, small_x, barcode_y_top - 28 * mm - 36)
        c.setFont(FONT_NAME, 7)
        c.drawCentredString(width / 2, barcode_y_top - 28 * mm - 44, f"Order Id: {order_id}")

    # Products table-like area
    prod_y = barcode_y_top - 28 * mm - 64
    c.setFont(FONT_NAME, 8)
    c.drawString(margin, prod_y, "Product Name")
    c.drawRightString(width - margin - 40, prod_y, "SKU")
    c.drawRightString(width - margin, prod_y, "Qty")

    prod_y -= 12
    for item in data.get("items", []):
        name = item.get("name", "")[:60]
        sku = item.get("sku", "")
        qty = str(item.get("qty", 1))
        c.setFont(FONT_NAME, 7.5)
        draw_wrapped_text(c, margin, prod_y, name, width - margin * 2 - 80, leading=9, fontSize=7.5)
        c.drawRightString(width - margin - 40, prod_y, sku)
        c.drawRightString(width - margin, prod_y, qty)
        prod_y -= 14

    # Footer brand (e.g., tokopedia/shop)
    footer_y = margin + 6
    c.setFont(FONT_NAME, 7)
    c.drawString(margin, footer_y, data.get("marketplace", "tokopedia"))
    c.drawRightString(width - margin, footer_y, f"Printed: {data.get('printed_at', '')}")

    c.showPage()
    c.save()


def main():
    if len(sys.argv) < 3:
        print("Usage: python generate_label.py data.json output.pdf")
        sys.exit(1)
    data_file = sys.argv[1]
    out_pdf = sys.argv[2]
    with open(data_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    draw_label(data, out_pdf)
    print("Wrote", out_pdf)


if __name__ == "__main__":
    main()
