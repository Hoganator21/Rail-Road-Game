from PIL import Image, ImageDraw, ImageFont
bg = Image.open("/tmp/title_final.png").convert("RGBA")
W, H = bg.size
grad = Image.new("RGBA", (W, H))
d = ImageDraw.Draw(grad)
for y in range(H):
    for x in range(0, W, 4):
        a = int(min(1.0, max(0, 1 - x / (W * 0.6)) ** 1.2 * max(0.0, 1 - y / (H * 0.62)) ** 0.8 * 1.25) * 215)
        d.line([(x, y), (x + 3, y)], fill=(10, 8, 6, a))
for k in "ABCD":
    im = bg.copy()
    im.alpha_composite(grad)
    lg = Image.open("/tmp/logo/logo_%s.png" % k)
    s = min(820 / lg.size[0], 330 / lg.size[1])
    lg = lg.resize((int(lg.size[0] * s), int(lg.size[1] * s)), Image.LANCZOS)
    im.alpha_composite(lg, (90, 90))
    im.convert("RGB").save("/tmp/logo/title_%s.jpg" % k, quality=90)
sheet = Image.new("RGB", (W, H), (20, 20, 20))
f = ImageFont.truetype("/tmp/logo/BarlowCondensed-SemiBold.ttf", 46)
for i, k in enumerate("ABCD"):
    t = Image.open("/tmp/logo/title_%s.jpg" % k).resize((W // 2 - 6, H // 2 - 6))
    x, y = (i % 2) * (W // 2) + 3, (i // 2) * (H // 2) + 3
    sheet.paste(t, (x, y))
    ImageDraw.Draw(sheet).text((x + 22, y + H // 2 - 70), k, font=f, fill=(255, 214, 133))
sheet.save("/tmp/logo/options.jpg", quality=90)
