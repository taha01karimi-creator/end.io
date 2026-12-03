import math
import os

from PIL import Image, ImageDraw, ImageFilter

SS = 2
W, H = 716, 1274
CW, CH = W * SS, H * SS
OUT = os.path.join("build", "cards")

CARD_W = 660 * SS
CARD_H = 1274 * SS
SHOTS = ["shot1", "shot2", "shot3", "shot4", "shot5"]


def _background():
    w, h = 96, 170
    img = Image.new("RGB", (w, h))
    px = img.load()
    glows = [
        (w * 0.88, h * 0.12, w * 0.65, (34, 200, 178), 30.0),
        (w * 0.10, h * 0.88, w * 0.60, (128, 124, 240), 18.0),
    ]
    for y in range(h):
        t = y / (h - 1)
        base = (10 + (4 - 10) * t, 21 + (8 - 21) * t, 20 + (7 - 20) * t)
        for x in range(w):
            r, g, b = base
            for cx, cy, rad, col, st in glows:
                d = math.hypot(x - cx, y - cy) / rad
                f = math.exp(-d * d * 2.2) * st
                r += col[0] * f / 255.0
                g += col[1] * f / 255.0
                b += col[2] * f / 255.0
            vx = (x / (w - 1) - 0.5) * 2
            vy = (y / (h - 1) - 0.5) * 2
            vig = 1.0 - 0.28 * min(1.0, math.hypot(vx * 0.85, vy * 0.8))
            px[x, y] = (max(0, min(255, int(r * vig))), max(0, min(255, int(g * vig))), max(0, min(255, int(b * vig))))
    return img.resize((CW, CH), Image.LANCZOS).convert("RGBA")


def _rmask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return m


def _cover(shot, bw, bh):
    sw, sh = shot.size
    scale = max(bw / sw, bh / sh)
    nw, nh = max(bw, round(sw * scale)), max(bh, round(sh * scale))
    shot = shot.resize((nw, nh), Image.LANCZOS)
    left = (nw - bw) // 2
    top = (nh - bh) // 2
    return shot.crop((left, top, left + bw, top + bh))


def shot_card(bg, path, out):
    canvas = bg.copy()
    shot = Image.open(path).convert("RGB")
    bw, bh = CARD_W, CARD_H
    shot = _cover(shot, bw, bh)
    x = (CW - bw) // 2
    y = (CH - bh) // 2
    rad = 22 * SS

    glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle([x - 14 * SS, y - 14 * SS, x + bw + 14 * SS, y + bh + 14 * SS], radius=rad, fill=(36, 205, 185, 72))
    glow = glow.filter(ImageFilter.GaussianBlur(30 * SS))
    canvas = Image.alpha_composite(canvas, glow)

    shadow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([x, y + 8 * SS, x + bw, y + bh + 16 * SS], radius=rad, fill=(0, 0, 0, 170))
    shadow = shadow.filter(ImageFilter.GaussianBlur(20 * SS))
    canvas = Image.alpha_composite(canvas, shadow)

    card = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    card.paste(shot, (0, 0), _rmask((bw, bh), rad))
    canvas.paste(card, (x, y), card)

    ImageDraw.Draw(canvas).rounded_rectangle([x, y, x + bw - 1, y + bh - 1], radius=rad, outline=(255, 255, 255, 44), width=SS)
    canvas.convert("RGB").save(out)


def logo_card(bg, out):
    canvas = bg.copy()
    src = Image.open(os.path.join("assets", "logo.webp")).convert("RGB")
    cx, cy, r = 223.5, 497.0, 142.0
    crop = src.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r)))

    d = 460 * SS
    crop = crop.resize((d, d), Image.LANCZOS)
    mask = Image.new("L", (d, d), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, d - 1, d - 1], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(SS * 0.7))

    px_ = (CW - d) // 2
    py_ = (CH - d) // 2 - 8 * SS

    glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([px_ - 34 * SS, py_ - 34 * SS, px_ + d + 34 * SS, py_ + d + 34 * SS], fill=(120, 255, 238, 66))
    glow = glow.filter(ImageFilter.GaussianBlur(48 * SS))
    canvas = Image.alpha_composite(canvas, glow)

    shadow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse([px_ + 10 * SS, py_ + 16 * SS, px_ + d - 10 * SS, py_ + d + 18 * SS], fill=(0, 0, 0, 140))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26 * SS))
    canvas = Image.alpha_composite(canvas, shadow)

    layer = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    layer.paste(crop, (0, 0), mask)
    canvas.paste(layer, (px_, py_), layer)
    canvas.convert("RGB").save(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    bg = _background()
    for i, name in enumerate(SHOTS, start=1):
        shot_card(bg, os.path.join("assets", f"{name}.webp"), os.path.join(OUT, f"c{i}.png"))
    logo_card(bg, os.path.join(OUT, "logo.png"))
    print("cards written to", OUT)


if __name__ == "__main__":
    main()
