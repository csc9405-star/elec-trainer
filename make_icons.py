#!/usr/bin/env python3
"""Generate PWA icons for 전기기사 실기 트레이너 (1024 master → 512/192/180/maskable)."""
import pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent
S = 1024
FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
# 번개 모양 (elec-study 아이콘과 같은 비율의 원본 좌표)
BOLT = [(600, 100), (250, 572), (440, 572), (392, 920), (772, 412), (560, 412)]


def scaled(pts, scale, dy=0.0):
    c = S / 2
    return [(c + (x - c) * scale, c + (y - c) * scale + dy) for x, y in pts]


def make(scale=1.0):
    img = Image.new("RGB", (S, S), "#082A2B")
    d = ImageDraw.Draw(img)
    top, bottom = (7, 42, 44), (13, 150, 110)
    for y in range(S):
        t = (y / (S - 1)) ** 1.12
        d.line([(0, y), (S, y)],
               fill=(int(top[0] + (bottom[0] - top[0]) * t),
                     int(top[1] + (bottom[1] - top[1]) * t),
                     int(top[2] + (bottom[2] - top[2]) * t)))

    # 왼쪽 위에서 비치는 옅은 민트빛
    glow = Image.new("L", (S, S), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-S * .35, -S * .45, S * .75, S * .55], fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(S * .12))
    img = Image.composite(Image.new("RGB", (S, S), (70, 200, 170)), img, glow)

    # 희미한 격자
    step = S // 8
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(1, 8):
        x = i * step
        od.line([(x, 0), (x, S)], fill=(255, 255, 255, 12), width=2)
        od.line([(0, x), (S, x)], fill=(255, 255, 255, 12), width=2)
    img = Image.alpha_composite(img.convert("RGBA"), ov)

    # 번개 뒤 은은한 빛
    halo = Image.new("L", (S, S), 0)
    hd = ImageDraw.Draw(halo)
    hd.ellipse([S * .22, S * .14, S * .78, S * .82], fill=70)
    halo = halo.filter(ImageFilter.GaussianBlur(S * .09))
    img = Image.composite(Image.new("RGBA", (S, S), (140, 230, 205, 255)), img, halo)

    # 번개
    bolt = scaled(BOLT, scale * 0.68, -S * 0.075 * scale)
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.polygon([(x + 8, y + 14) for x, y in bolt], fill=(3, 25, 20, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img, sh)
    d = ImageDraw.Draw(img)
    d.polygon([(x + 5, y + 5) for x, y in bolt], fill=(251, 191, 36))
    d.polygon(bolt, fill=(255, 255, 255))

    # 아래 '실기' 배지
    fs = int(150 * scale)
    try:
        font = ImageFont.truetype(FONT, fs)
    except Exception:
        font = ImageFont.load_default()
    text = "실기"
    box = d.textbbox((0, 0), text, font=font, stroke_width=max(2, int(6 * scale)))
    tw, th = box[2] - box[0], box[3] - box[1]
    cx = S / 2 - tw / 2 - box[0]
    cy = S * 0.80 - th / 2 - box[1] + (scale - 1) * 40
    d.text((cx, cy), text, font=font, fill=(255, 255, 255),
           stroke_width=max(2, int(6 * scale)), stroke_fill=(255, 255, 255))

    return img.convert("RGB")


master = make(1.0)
master.resize((512, 512), Image.LANCZOS).save(ROOT / "icon-512.png", "PNG", optimize=True)
master.resize((192, 192), Image.LANCZOS).save(ROOT / "icon-192.png", "PNG", optimize=True)
master.resize((180, 180), Image.LANCZOS).save(ROOT / "apple-touch-icon.png", "PNG", optimize=True)
make(0.82).resize((512, 512), Image.LANCZOS).save(ROOT / "icon-maskable-512.png", "PNG", optimize=True)
print("icons written")
