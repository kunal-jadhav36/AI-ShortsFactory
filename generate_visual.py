import os
import glob
import hashlib
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = r"D:\ShortsFactory"
SCRIPT_DIR = os.path.join(ROOT, "Scripts")
VISUAL_DIR = os.path.join(ROOT, "Visuals")

os.makedirs(VISUAL_DIR, exist_ok=True)

scripts = glob.glob(os.path.join(SCRIPT_DIR, "AI_Short_*.txt"))
if not scripts:
    raise FileNotFoundError("No script found")

script = max(scripts, key=os.path.getmtime)
name = os.path.splitext(os.path.basename(script))[0]

with open(script, "r", encoding="utf-8-sig") as f:
    content = f.read().strip()

seed = int(hashlib.md5(content.encode()).hexdigest(), 16) % (2**32)
random.seed(seed)

themes = [
    ((5, 12, 35), (0, 180, 255)),
    ((30, 5, 35), (255, 80, 180)),
    ((5, 30, 25), (0, 255, 160)),
    ((35, 18, 5), (255, 170, 40)),
    ((12, 10, 40), (150, 100, 255))
]

bg, accent = random.choice(themes)

W, H = 1080, 1920
img = Image.new("RGB", (W, H))
pixels = img.load()

for y in range(H):
    for x in range(W):
        glow = max(0, 1 - (((x-W/2)**2 + (y-H/2)**2)**0.5)/1500)
        pixels[x, y] = tuple(
            min(255, int(bg[i] + accent[i]*glow*0.35))
            for i in range(3)
        )

draw = ImageDraw.Draw(img, "RGBA")

for _ in range(100):
    x = random.randint(0, W)
    y = random.randint(0, H)
    r = random.randint(2, 9)
    draw.ellipse((x-r, y-r, x+r, y+r),
                 fill=(*accent, random.randint(50, 180)))

for _ in range(18):
    x1 = random.randint(0, W)
    y1 = random.randint(0, H)
    x2 = x1 + random.randint(-250, 250)
    y2 = y1 + random.randint(-250, 250)
    draw.line((x1, y1, x2, y2),
              fill=(*accent, 65), width=2)

try:
    font = ImageFont.truetype("arial.ttf", 66)
except OSError:
    font = ImageFont.load_default()

words = content.split()
title = " ".join(words[:7])

lines = []
current = ""
for word in title.split():
    test = current + " " + word if current else word
    if draw.textbbox((0, 0), test, font=font)[2] > 850:
        lines.append(current)
        current = word
    else:
        current = test

if current:
    lines.append(current)

y = 700
for line in lines:
    draw.text((90, y), line, font=font, fill="white",
              stroke_width=2, stroke_fill=(*accent, 180))
    y += 95

img = img.filter(ImageFilter.GaussianBlur(0.4))

output = os.path.join(VISUAL_DIR, name + ".png")
img.save(output)

print("SUCCESS:", output)