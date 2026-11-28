"""Weathered locomotive-lettering title options for 'SAND & 8'."""
import random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
random.seed(3)
D = "/tmp/logo/"
W, H = 1600, 560

def noise(w, h, scale, seed):
    r = random.Random(seed)
    small = Image.new("L", (max(1, w // scale), max(1, h // scale)))
    small.putdata([r.randint(0, 255) for _ in range(small.size[0] * small.size[1])])
    return small.resize((w, h), Image.BICUBIC)

def weather(mask, seed, chips=0.5, scratches=40):
    """Erode a white-on-black lettering mask: paint chips, scratches, worn edges."""
    w, h = mask.size
    n1 = noise(w, h, 18, seed).filter(ImageFilter.GaussianBlur(3))
    n2 = noise(w, h, 5, seed + 1)
    edge = mask.filter(ImageFilter.MinFilter(9))
    edge = ImageChops.subtract(mask, edge)                         # band along the letter edges
    th = int(255 - 45 * chips)
    chip = n1.point(lambda v: 255 if v > th else 0)
    chip_edge = ImageChops.multiply(edge, n2.point(lambda v: 255 if v > 205 else 0))
    holes = ImageChops.lighter(chip, chip_edge)
    d = ImageDraw.Draw(holes)
    r = random.Random(seed + 2)
    for _ in range(scratches):
        x, y = r.randint(0, w), r.randint(0, h)
        a = r.uniform(-0.35, 0.35)
        L = r.randint(30, 160)
        d.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], fill=170, width=1)
    holes = holes.filter(ImageFilter.GaussianBlur(0.8))
    return ImageChops.subtract(mask, holes)

def paint_layer(mask, rgb, seed, grime=0.35):
    w, h = mask.size
    g = noise(w, h, 40, seed + 5).filter(ImageFilter.GaussianBlur(6))
    streak = noise(w, max(2, h // 60), 1, seed + 6).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1))
    col = Image.new("RGB", (w, h), rgb)
    dark = Image.new("RGB", (w, h), tuple(int(c * 0.55) for c in rgb))
    m = ImageChops.lighter(g.point(lambda v: int(max(0, v - 120) * 2 * grime)), streak.point(lambda v: int(max(0, v - 150) * 2 * grime)))
    col = Image.composite(dark, col, m)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(col, (0, 0), mask)
    return out

def text_mask(txt, font, size, tracking=0, var=None):
    f = ImageFont.truetype(D + font, size)
    if var:
        f.set_variation_by_axes(var)
    widths = [f.getbbox(ch)[2] - f.getbbox(ch)[0] if ch != " " else size * 0.28 for ch in txt]
    total = int(sum(f.getlength(ch) for ch in txt) + tracking * (len(txt) - 1)) + 40
    asc, desc = f.getmetrics()
    m = Image.new("L", (total, asc + desc + 20), 0)
    d = ImageDraw.Draw(m)
    x = 20
    for ch in txt:
        d.text((x, 10), ch, font=f, fill=255)
        x += f.getlength(ch) + tracking
    return m.crop(m.getbbox())

def shadow(layer, off=(0, 6), blur=10, alpha=150):
    a = layer.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255)
    s = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    s.putalpha(a)
    return s

def compose(main, sub, sub_gap, band=None, align="left", name="x"):
    w = max(main.size[0], sub.size[0]) + 40
    h = main.size[1] + sub_gap + sub.size[1] + 60
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if band is not None:
        out.alpha_composite(band, (0, main.size[1] + 14))
    sh = shadow(main)
    out.alpha_composite(sh, (20, 26))
    out.alpha_composite(main, (20, 20))
    sx = 20 if align == "left" else (w - sub.size[0]) // 2
    out.alpha_composite(shadow(sub, (0, 3), 5, 160), (sx, 20 + main.size[1] + sub_gap + 3))
    out.alpha_composite(sub, (sx, 20 + main.size[1] + sub_gap))
    out.save(D + "logo_%s.png" % name)
    return out

def AX(wdth, wght):
    f = ImageFont.truetype(D + "Saira-Italic[wdth,wght].ttf", 20)
    names = [a["name"] if isinstance(a["name"], str) else a["name"].decode() for a in f.get_variation_axes()]
    return [wdth if n.lower().startswith(b"width".decode()) or n.lower().startswith("wid") else wght for n in names]


CREAM = (236, 216, 160)
YEL = (236, 182, 40)
WHITE = (236, 233, 222)

# A: classic railroad block lettering, wide tracking, cream paint
m = weather(text_mask("SAND & 8", "BarlowCondensed-Black.ttf", 300, 34), 11, 0.5, 25)
s = weather(text_mask("SWITCH  CHALLENGE", "BarlowCondensed-SemiBold.ttf", 74, 26), 12, 0.0, 0)
compose(paint_layer(m, CREAM, 1), paint_layer(s, YEL, 2), 6, name="A")

# B: stencil, like reporting marks sprayed on a hood
m = weather(text_mask("SAND & 8", "SairaStencilOne-Regular.ttf", 280, 18), 21, 0.5, 25)
s = weather(text_mask("SWITCH CHALLENGE", "SairaStencilOne-Regular.ttf", 70, 22), 22, 0.0, 0)
compose(paint_layer(m, WHITE, 3, 0.45), paint_layer(s, YEL, 4), 10, name="B")

# C: modern-retro extended italic 'speed lettering' with a nose stripe under it
m = weather(text_mask("SAND & 8", "Saira-Italic[wdth,wght].ttf", 260, 10, AX(125, 900)), 31, 0.5, 25)
s = weather(text_mask("SWITCH CHALLENGE", "Saira-Italic[wdth,wght].ttf", 64, 30, AX(112, 600)), 32, 0.0, 0)
bw = m.size[0] + 40
band = Image.new("L", (bw, 22), 0)
ImageDraw.Draw(band).polygon([(0, 0), (bw, 0), (bw - 18, 22), (0, 22)], fill=255)
band = paint_layer(weather(band, 33, 0.5, 10), YEL, 5)
compose(paint_layer(m, WHITE, 6, 0.4), paint_layer(s, CREAM, 7), 46, band=band, name="C")

# D: heavy grotesk on a painted band, like a road name on a locomotive side
m = weather(text_mask("SAND & 8", "ArchivoBlack-Regular.ttf", 230, 22), 41, 0.5, 25)
s = weather(text_mask("SWITCH  CHALLENGE", "BarlowCondensed-SemiBold.ttf", 66, 30), 42, 0.0, 0)
compose(paint_layer(m, YEL, 8, 0.4), paint_layer(s, WHITE, 9), 12, name="D")
print("ok")
