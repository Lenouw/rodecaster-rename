"""Genere l'icone de l'app RodeCaster Rename."""
from PIL import Image, ImageDraw, ImageFont
import subprocess
import os
import tempfile

SIZE = 1024

img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Fond rond avec gradient simule
cx, cy = SIZE // 2, SIZE // 2
radius = 460

# Cercle de fond (bleu fonce)
draw.ellipse(
    [cx - radius, cy - radius, cx + radius, cy + radius],
    fill=(26, 26, 46, 255),
)

# Cercle interieur (bleu moyen)
r2 = 400
draw.ellipse(
    [cx - r2, cy - r2, cx + r2, cy + r2],
    fill=(15, 52, 96, 255),
)

# Icone micro stylisee (rectangle arrondi + pied)
mic_w, mic_h = 140, 240
mic_x = cx - mic_w // 2
mic_y = cy - 180

# Corps du micro
draw.rounded_rectangle(
    [mic_x, mic_y, mic_x + mic_w, mic_y + mic_h],
    radius=70,
    fill=(233, 69, 96, 255),  # Rouge/rose
)

# Grille du micro (lignes horizontales)
for i in range(4):
    y = mic_y + 50 + i * 45
    draw.line(
        [(mic_x + 25, y), (mic_x + mic_w - 25, y)],
        fill=(200, 50, 80, 255),
        width=4,
    )

# Arc du support micro
arc_w = 220
draw.arc(
    [cx - arc_w // 2, mic_y + mic_h - 80, cx + arc_w // 2, mic_y + mic_h + 120],
    start=0, end=180,
    fill=(78, 204, 163, 255),  # Vert
    width=12,
)

# Pied du micro
draw.line(
    [(cx, mic_y + mic_h + 60), (cx, mic_y + mic_h + 140)],
    fill=(78, 204, 163, 255),
    width=12,
)

# Base du pied
draw.line(
    [(cx - 60, mic_y + mic_h + 140), (cx + 60, mic_y + mic_h + 140)],
    fill=(78, 204, 163, 255),
    width=12,
)

# Fleche de renommage (en bas a droite)
arrow_x = cx + 120
arrow_y = cy + 100
# Fleche courbe symbolisant le renommage
draw.text(
    (cx - 40, cy + 180),
    "ABC",
    fill=(100, 100, 140, 180),
    font=None,
)

# Texte "R" stylise
try:
    font_large = ImageFont.truetype("/System/Library/Fonts/SFCompact-Bold.otf", 180)
except Exception:
    try:
        font_large = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 180)
    except Exception:
        font_large = ImageFont.load_default()

# Ombre du R
draw.text((cx + 100, cy - 100), "R", fill=(0, 0, 0, 80), font=font_large, anchor="mm")
# R principal
draw.text((cx + 96, cy - 104), "R", fill=(78, 204, 163, 255), font=font_large, anchor="mm")

# Sauvegarder le PNG
script_dir = os.path.dirname(os.path.abspath(__file__))
png_path = os.path.join(script_dir, "icon.png")
img.save(png_path, "PNG")
print(f"PNG sauvegarde : {png_path}")

# Creer l'iconset pour macOS
iconset_dir = os.path.join(tempfile.mkdtemp(), "AppIcon.iconset")
os.makedirs(iconset_dir, exist_ok=True)

sizes = [16, 32, 64, 128, 256, 512, 1024]
for s in sizes:
    resized = img.resize((s, s), Image.LANCZOS)
    resized.save(os.path.join(iconset_dir, f"icon_{s}x{s}.png"))
    if s <= 512:
        resized2x = img.resize((s * 2, s * 2), Image.LANCZOS)
        resized2x.save(os.path.join(iconset_dir, f"icon_{s}x{s}@2x.png"))

# Convertir en .icns
icns_path = os.path.join(script_dir, "icon.icns")
result = subprocess.run(
    ["iconutil", "-c", "icns", iconset_dir, "-o", icns_path],
    capture_output=True, text=True,
)
if result.returncode == 0:
    print(f"ICNS sauvegarde : {icns_path}")
else:
    print(f"Erreur iconutil : {result.stderr}")
