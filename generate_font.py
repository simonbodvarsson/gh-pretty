"""
One-shot script to generate a 5x7 bitmap font table from a system font.
Run this once, copy the output FONT dict into your main project.

Usage: python generate_font.py
"""

from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "/System/Library/Fonts/Menlo.ttc"
FONT_SIZE = 9
GRID_W, GRID_H = 5, 7
THRESHOLD = 64

CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 !?.-"

font = ImageFont.truetype(FONT_PATH, FONT_SIZE)

font_dict = {}

for ch in CHARS:
    img = Image.new("L", (GRID_W * 3, GRID_H * 2), 0)
    draw = ImageDraw.Draw(img)
    draw.text((0, -2), ch, fill=255, font=font)

    rows = []
    for y in range(GRID_H):
        row = ""
        for x in range(GRID_W):
            pixel = img.getpixel((x, y))
            row += "1" if pixel > THRESHOLD else "0"
        rows.append(row)
    font_dict[ch] = rows

# Manual fixes for characters the font renderer doesn't capture well at small sizes
font_dict["Q"] = [
    "01110",
    "10001",
    "10001",
    "10001",
    "10101",
    "10010",
    "01101",
]
font_dict["_"] = [
    "00000",
    "00000",
    "00000",
    "00000",
    "00000",
    "00000",
    "11111",
]

# Print as Python dict, ready to paste
print("FONT = {")
for ch, rows in font_dict.items():
    print(f"    {repr(ch)}: [")
    for row in rows:
        print(f"        '{row}',")
    print("    ],")
print("}")

# # Visual check — edit this string to preview any characters
# print("\n--- VISUAL CHECK ---")
# for ch in "ABCDEFGHIJKLMNOPQRSTUVXYZ":
#     if ch == " ":
#         print("\n[SPACE]")
#         continue
#     print(f"\n{ch}:")
#     for row in font_dict[ch]:
#         print(row.replace("1", "█").replace("0", "·"))