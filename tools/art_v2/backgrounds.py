"""Fondos de la versión 2.0: cielo, montañas, ciudad lejana y fachadas cercanas
con identidad propia para cada uno de los siete escenarios.

Archivos (480x360, se repiten en horizontal):
  backgrounds/sky_<tema>.png        cielo con degradado, estrellas, luna y nubes propias
  backgrounds/mountains_<tema>.png  cerros orientales teñidos por la luz del escenario
  backgrounds/city_far_<tema>.png   ciudad lejana con ventanas y antenas
  backgrounds/near_<tema>.png       fachadas cercanas muy detalladas

ParallaxBuilder usa estas versiones si existen; si no, cae en sky.png, etc.
"""
import math
import random

from PIL import Image, ImageDraw

from .palette import hexc, mix, rgba

BW, BH = 480, 360
THEMES = ["calles", "comercial", "cai", "parque", "barrio", "viaducto", "final"]

# Paleta de ambiente por escenario: degradado del cielo (arriba, medio, horizonte),
# color de cerros, de la ciudad lejana y de las luces dominantes.
AMBIENT = {
    "calles": dict(sky=("#0c0a24", "#2c1d58", "#c0584a"), moon=(380, 52, 15), mtn=("#3a2650", "#24183c"),
                   far="#251b44", lights=("#ffcf7a", "#ffb35c", "#ffe9b0")),
    "comercial": dict(sky=("#090722", "#2a1560", "#b8307a"), moon=None, mtn=("#3b2160", "#251443"),
                      far="#221548", lights=("#ff6fd8", "#7fe7ff", "#ffe9b0")),
    "cai": dict(sky=("#060b1e", "#15284a", "#3a6a7a"), moon=(120, 60, 12), mtn=("#1f3048", "#152236"),
                far="#172440", lights=("#a8d8ff", "#ffe9b0", "#7fffd0")),
    "parque": dict(sky=("#061016", "#123236", "#3d6a52"), moon=(330, 46, 22), mtn=("#1c3a36", "#122a26"),
                   far="#14302e", lights=("#fff0a8", "#c8ff8a", "#ffd27a")),
    "barrio": dict(sky=("#120a22", "#3c1d4c", "#e0784a"), moon=(90, 70, 10), mtn=("#4a2a4a", "#311c36"),
                   far="#2e1a3c", lights=("#ffd27a", "#ff9a5c", "#ffe9b0")),
    "viaducto": dict(sky=("#05060e", "#161a30", "#3c3a58"), moon=None, mtn=("#22243a", "#171828"),
                     far="#1a1b30", lights=("#ffe9a8", "#a8c8ff", "#ff9a6a")),
    "final": dict(sky=("#0a0c2a", "#3a2a6a", "#ff9a6a"), moon=(70, 40, 9), mtn=("#3a2c5a", "#251c40"),
                  far="#2a2048", lights=("#ffe9b0", "#ffcf7a", "#a8e8ff")),
}


def span(rng, x, lo, hi):
    """Ancho del siguiente edificio; el último ocupa todo lo que queda para que la
    imagen se repita sin huecos."""
    w = rng.randint(lo, hi)
    if BW - x - w < lo:
        w = BW - x
    return w


def path_bg(path_fn, name):
    return path_fn("backgrounds", name + ".png")


def gradient(img, stops, y0=0, y1=BH):
    px = img.load()
    cols = [hexc(c) for c in stops]
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0 - 1))
        if t < 0.55:
            c = mix(cols[0], cols[1], t / 0.55)
        else:
            c = mix(cols[1], cols[2], ((t - 0.55) / 0.45) ** 1.4)
        for x in range(BW):
            px[x, y] = rgba(c)


def dither_band(img, y0, y1, color, rng, density=0.5):
    """Banda con trama ordenada: degradados suaves sin perder el aspecto pixel art."""
    px = img.load()
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    for y in range(max(0, y0), min(BH, y1)):
        t = (y - y0) / max(1, y1 - y0)
        k = density * (1 - abs(t - 0.5) * 2)
        for x in range(BW):
            if bayer[y % 4][x % 4] / 16.0 < k:
                r, g, b, a = px[x, y]
                px[x, y] = rgba(mix((r, g, b), color, 0.35), a)


def stars(img, rng, n, y_max, theme):
    px = img.load()
    for _ in range(n):
        x, y = rng.randint(0, BW - 1), rng.randint(0, y_max)
        b = rng.randint(130, 255)
        tint = rng.choice([(1, 1, 1.1), (1.1, 1, 0.9), (0.9, 1, 1.15)])
        c = tuple(min(255, int(b * f)) for f in tint)
        px[x, y] = rgba(c)
        if b > 235 and rng.random() < 0.4:  # estrellas brillantes en cruz
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= x + dx < BW and 0 <= y + dy < BH:
                    r, g, bb, a = px[x + dx, y + dy]
                    px[x + dx, y + dy] = rgba(mix((r, g, bb), c, 0.5))


def moon(img, cx, cy, r, glow_color):
    px = img.load()
    for y in range(cy - r * 4, cy + r * 4):
        for x in range(cx - r * 4, cx + r * 4):
            if not (0 <= x < BW and 0 <= y < BH):
                continue
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                # sombreado de la luna con cráteres
                k = 1.0 - 0.25 * max(0.0, (x - cx + y - cy) / (2 * r))
                c = tuple(int(v * k) for v in (246, 238, 214))
                px[x, y] = rgba(c)
            elif d < r * 4:
                g = (1 - (d - r) / (r * 3)) ** 2 * 0.35
                rr, gg, bb, a = px[x, y]
                px[x, y] = rgba(mix((rr, gg, bb), glow_color, g))
    d = ImageDraw.Draw(img)
    for (ox, oy, rr) in ((-r // 3, -r // 4, max(1, r // 4)), (r // 4, r // 3, max(1, r // 5)), (r // 3, -r // 2, max(1, r // 6))):
        d.ellipse([cx + ox - rr, cy + oy - rr, cx + ox + rr, cy + oy + rr], fill=(222, 210, 185, 255))


def cloud_band(img, rng, y, color, alpha, count=7, scale=1.0):
    layer = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        x = rng.randint(0, BW)
        w = int(rng.randint(40, 110) * scale)
        for k in range(5):
            ex = x + rng.randint(-w // 2, w // 2)
            ey = y + rng.randint(-6, 6)
            rx, ry = rng.randint(w // 5, w // 3), rng.randint(4, 9)
            for off in (-BW, 0, BW):
                d.ellipse([ex - rx + off, ey - ry, ex + rx + off, ey + ry], fill=rgba(color, alpha))
                d.line([(ex - rx + 3 + off, ey - ry), (ex + rx - 3 + off, ey - ry)],
                       fill=rgba(mix(color, (255, 230, 220), 0.35), alpha))
    img.alpha_composite(layer)


def make_sky(theme, path_fn):
    amb = AMBIENT[theme]
    rng = random.Random(THEMES.index(theme) * 31 + 7)
    img = Image.new("RGBA", (BW, BH), (0, 0, 0, 255))
    gradient(img, amb["sky"])
    horizon = hexc(amb["sky"][2])
    dither_band(img, 150, 300, horizon, rng, 0.6)
    stars(img, rng, {"viaducto": 40, "comercial": 70, "cai": 120}.get(theme, 190), 200, theme)
    if amb["moon"]:
        mx, my, mr = amb["moon"]
        moon(img, mx, my, mr, mix(horizon, (255, 240, 210), 0.4))
    if theme == "comercial":
        # Haces de reflectores sobre las torres de Cabecera (se animan en el juego).
        cloud_band(img, rng, 120, (90, 40, 120), 120, 6)
    elif theme == "viaducto":
        cloud_band(img, rng, 40, (40, 42, 70), 230, 12, 1.6)
        cloud_band(img, rng, 90, (52, 52, 84), 200, 10, 1.3)
        cloud_band(img, rng, 140, (66, 62, 96), 150, 8)
    elif theme == "cai":
        cloud_band(img, rng, 80, (40, 70, 96), 110, 6)
    elif theme == "barrio":
        cloud_band(img, rng, 170, (210, 110, 110), 120, 6, 1.2)
        cloud_band(img, rng, 130, (120, 70, 130), 110, 5)
    elif theme == "final":
        cloud_band(img, rng, 200, (255, 160, 130), 110, 6, 1.4)
        cloud_band(img, rng, 160, (170, 110, 170), 90, 5)
        # primera luz del amanecer
        px = img.load()
        for y in range(210, BH):
            k = (y - 210) / (BH - 210)
            for x in range(BW):
                r, g, b, a = px[x, y]
                px[x, y] = rgba(mix((r, g, b), (255, 190, 120), 0.35 * k))
    elif theme == "calles":
        cloud_band(img, rng, 175, (190, 90, 90), 90, 5)
    elif theme == "parque":
        cloud_band(img, rng, 110, (60, 100, 90), 80, 5)
    img.save(path_bg(path_fn, "sky_" + theme))


def ridge(rng, base, amp, freq_list):
    phases = [rng.random() * math.tau for _ in freq_list]
    ys = []
    for x in range(BW):
        y = base
        for (f, a), ph in zip(freq_list, phases):
            y += a * amp * math.sin(math.tau * f * x / BW + ph)
        ys.append(int(y))
    return ys


def make_mountains(theme, path_fn):
    amb = AMBIENT[theme]
    rng = random.Random(11)
    img = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    px = img.load()
    far = ridge(rng, 165, 32, [(1, 1.0), (3, 0.5), (7, 0.2), (13, 0.06)])
    near = ridge(rng, 212, 26, [(2, 1.0), (5, 0.4), (11, 0.15), (23, 0.05)])
    c_far, c_near = hexc(amb["mtn"][0]), hexc(amb["mtn"][1])
    rim = mix(hexc(amb["sky"][2]), (255, 255, 255), 0.2)
    for x in range(BW):
        for y in range(far[x], BH):
            t = (y - far[x]) / 80.0
            c = mix(c_far, c_near, min(1.0, t * 0.5))
            if y == far[x]:
                c = mix(c_far, rim, 0.45)
            px[x, y] = rgba(c)
        for y in range(near[x], BH):
            c = c_near
            if y <= near[x] + 1:
                c = mix(c_near, rim, 0.3)
            px[x, y] = rgba(c)
    # árboles en la cresta cercana
    d = ImageDraw.Draw(img)
    for x in range(0, BW, 3):
        if rng.random() < 0.5:
            h = rng.randint(2, 5)
            d.line([(x, near[x] - h), (x, near[x])], fill=rgba(mix(c_near, (0, 0, 0), 0.15)))
    # luces de casas en la meseta
    lights = [hexc(c) for c in amb["lights"]]
    for _ in range(320 if theme not in ("parque", "final") else 180):
        x = rng.randint(0, BW - 1)
        y = rng.randint(near[x] + 3, BH - 1)
        if y < BH - 30:
            px[x, y] = rgba(rng.choice(lights))
    img.save(path_bg(path_fn, "mountains_" + theme))


def windows_grid(d, rng, x0, y0, x1, y1, lit_colors, chance, dark, sx=5, sy=6, ww=2, wh=3, curtains=True):
    for wy in range(y0, y1 - wh, sy):
        for wx in range(x0, x1 - ww, sx):
            if rng.random() < chance:
                c = rng.choice(lit_colors)
                d.rectangle([wx, wy, wx + ww - 1, wy + wh - 1], fill=rgba(c))
                if curtains and ww >= 2 and rng.random() < 0.4:
                    d.line([(wx, wy), (wx, wy + wh - 1)], fill=rgba(mix(c, (0, 0, 0), 0.35)))
                else:
                    d.point((wx, wy), fill=rgba(mix(c, (255, 255, 255), 0.4)))
            else:
                d.rectangle([wx, wy, wx + ww - 1, wy + wh - 1], fill=rgba(dark))


def make_city_far(theme, path_fn):
    amb = AMBIENT[theme]
    rng = random.Random(21 + THEMES.index(theme))
    img = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = hexc(amb["far"])
    lights = [hexc(c) for c in amb["lights"]]
    tall = {"comercial": (60, 150), "viaducto": (30, 90), "parque": (30, 80), "final": (20, 60)}.get(theme, (40, 115))
    x = 0
    while x < BW:
        w = rng.randint(18, 46)
        w = min(w, BW - x)
        h = rng.randint(*tall)
        top = 300 - h
        col = mix(base, (0, 0, 0), rng.uniform(0, 0.2))
        d.rectangle([x, top, x + w - 1, BH], fill=rgba(col))
        d.line([(x, top), (x + w - 1, top)], fill=rgba(mix(col, hexc(amb["sky"][2]), 0.4)))
        d.line([(x + w - 1, top), (x + w - 1, BH)], fill=rgba(mix(col, (0, 0, 0), 0.25)))
        windows_grid(d, rng, x + 3, top + 4, x + w - 2, BH - 8, lights, 0.2 if theme != "comercial" else 0.35,
                     mix(col, (0, 0, 0), 0.25), sx=4, sy=5, ww=1, wh=2, curtains=False)
        if rng.random() < 0.35 and w > 20:
            ax = x + w // 2
            d.line([(ax, top - 12), (ax, top)], fill=rgba(mix(col, (255, 255, 255), 0.15)))
            d.point((ax, top - 13), fill=(255, 60, 70, 255))
        if theme == "comercial" and rng.random() < 0.3:
            d.polygon([(x, top), (x + w // 2, top - 14), (x + w - 1, top)], fill=rgba(col))
        x += w
    img.save(path_bg(path_fn, "city_far_" + theme))


# ---------------------------------------------------------------------------
# Fachadas cercanas
# ---------------------------------------------------------------------------

def facade(d, rng, x, w, top, base_y, col, lights, style):
    """Edificio con cornisa, ventanas con marco y alféizar, y detalles por estilo."""
    hi = mix(col, (255, 240, 220), 0.18)
    sh = mix(col, (10, 5, 25), 0.35)
    d.rectangle([x, top, x + w - 1, base_y], fill=rgba(col))
    d.rectangle([x + w - 3, top, x + w - 1, base_y], fill=rgba(mix(col, (10, 5, 25), 0.18)))  # lado en sombra
    d.rectangle([x - 1, top - 2, x + w, top], fill=rgba(hi))  # cornisa
    d.line([(x - 1, top + 1), (x + w, top + 1)], fill=rgba(sh))
    dark = mix(col, (8, 6, 20), 0.55)
    floors = max(1, (base_y - top - 14) // 16)
    for f in range(floors):
        fy = top + 6 + f * 16
        n = max(1, (w - 6) // 11)
        gap = (w - n * 7) // (n + 1)
        for k in range(n):
            wx = x + gap + k * (7 + gap)
            lit = rng.random() < 0.45
            c = rng.choice(lights) if lit else dark
            # marco y vidrio
            d.rectangle([wx - 1, fy - 1, wx + 7, fy + 9], fill=rgba(sh))
            d.rectangle([wx, fy, wx + 6, fy + 8], fill=rgba(c))
            if lit:
                d.rectangle([wx, fy, wx + 6, fy + 2], fill=rgba(mix(c, (255, 255, 255), 0.35)))
                if rng.random() < 0.5:  # silueta de cortina o persona
                    d.rectangle([wx + 4, fy + 3, wx + 5, fy + 8], fill=rgba(mix(c, (40, 20, 30), 0.45)))
            else:
                d.point((wx + 1, fy + 1), fill=rgba(mix(dark, (120, 140, 200), 0.3)))
            d.line([(wx + 3, fy), (wx + 3, fy + 8)], fill=rgba(sh))
            d.line([(wx - 1, fy + 10), (wx + 7, fy + 10)], fill=rgba(hi))  # alféizar
            if style == "colonial":
                # balcón de madera con barandas
                if f < floors - 1 and rng.random() < 0.55:
                    d.rectangle([wx - 3, fy + 10, wx + 9, fy + 11], fill=(92, 52, 34, 255))
                    for bx in range(wx - 3, wx + 10, 2):
                        d.line([(bx, fy + 6), (bx, fy + 10)], fill=(110, 64, 40, 255))
                    d.line([(wx - 3, fy + 6), (wx + 9, fy + 6)], fill=(140, 86, 56, 255))
                    if rng.random() < 0.5:  # matera con flores
                        d.rectangle([wx + 1, fy + 4, wx + 5, fy + 5], fill=(60, 140, 70, 255))
                        d.point((wx + 2, fy + 4), fill=(255, 90, 140, 255))
                        d.point((wx + 4, fy + 4), fill=(255, 200, 70, 255))
            elif style == "modern" and rng.random() < 0.3:
                d.rectangle([wx + 7, fy + 2, wx + 9, fy + 5], fill=(150, 156, 170, 255))  # aire acondicionado
                d.point((wx + 8, fy + 6), fill=(90, 96, 110, 255))
    if style == "colonial":
        # alero de teja
        d.polygon([(x - 3, top - 2), (x + w + 2, top - 2), (x + w, top - 6), (x - 1, top - 6)], fill=(138, 60, 38, 255))
        for tx in range(x - 2, x + w + 1, 3):
            d.line([(tx, top - 6), (tx, top - 2)], fill=(104, 42, 26, 255))
        d.line([(x - 3, top - 2), (x + w + 2, top - 2)], fill=(182, 92, 58, 255))
        # puerta de madera
        dx = x + w // 2 - 4
        d.rectangle([dx, base_y - 14, dx + 8, base_y], fill=(78, 44, 28, 255))
        d.rectangle([dx + 1, base_y - 13, dx + 3, base_y], fill=(98, 56, 34, 255))
        d.rectangle([dx + 5, base_y - 13, dx + 7, base_y], fill=(98, 56, 34, 255))
        d.arc([dx, base_y - 18, dx + 8, base_y - 10], 180, 360, fill=rgba(hi))
    elif style == "modern":
        if rng.random() < 0.6:  # tanque de agua en la azotea
            tx = x + rng.randint(3, max(4, w - 12))
            d.rectangle([tx, top - 9, tx + 8, top - 3], fill=(80, 84, 100, 255))
            d.line([(tx, top - 9), (tx + 8, top - 9)], fill=(130, 136, 156, 255))
            d.line([(tx + 1, top - 3), (tx + 1, top)], fill=(60, 62, 76, 255))
            d.line([(tx + 7, top - 3), (tx + 7, top)], fill=(60, 62, 76, 255))
    return top


def lamp_post(d, x, base_y, h, glow):
    d.rectangle([x, base_y - h, x + 1, base_y], fill=(26, 24, 36, 255))
    d.line([(x, base_y - h), (x + 6, base_y - h - 3)], fill=(26, 24, 36, 255))
    d.rectangle([x + 5, base_y - h - 3, x + 8, base_y - h - 1], fill=rgba(glow))
    d.point((x + 6, base_y - h - 1), fill=(255, 255, 240, 255))


def cables(d, rng, y, color):
    for _ in range(2):
        y0 = y + rng.randint(-8, 8)
        sag = rng.randint(6, 14)
        prev = None
        for x in range(0, BW + 1, 4):
            t = (x % 120) / 120.0
            yy = y0 + int(sag * 4 * t * (1 - t))
            if prev:
                d.line([prev, (x, yy)], fill=rgba(color))
            prev = (x, yy)


def make_near(theme, path_fn):
    amb = AMBIENT[theme]
    rng = random.Random(THEMES.index(theme) * 97 + 5)
    img = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lights = [hexc(c) for c in amb["lights"]]
    base_y = 320
    if theme == "calles":
        # Centro: casas republicanas de dos y tres pisos en colores pastel con balcones.
        cols = ["#6b4a6a", "#4a5a7a", "#7a5a4a", "#5a6a5a", "#7a4a52", "#5a4a7a"]
        x = 0
        while x < BW:
            w = span(rng, x, 40, 64)
            h = rng.choice([48, 64, 64, 80])
            facade(d, rng, x, w, base_y - h, base_y, mix(hexc(rng.choice(cols)), (30, 20, 50), 0.35), lights, "colonial")
            x += w + rng.randint(0, 3)
        cables(d, rng, base_y - 92, (20, 16, 30))
        for lx in range(30, BW, 120):
            lamp_post(d, lx, base_y, 40, (255, 210, 130))
    elif theme == "comercial":
        # Cabecera: torres de vidrio, avisos luminosos y vallas.
        x = 0
        while x < BW:
            w = span(rng, x, 44, 70)
            h = rng.randint(90, 150)
            top = base_y - h
            col = mix(hexc(rng.choice(["#2a2a50", "#30285a", "#22304a"])), (0, 0, 0), 0.15)
            d.rectangle([x, top, x + w - 1, base_y], fill=rgba(col))
            # muro cortina: cuadrícula con reflejo diagonal
            for gy in range(top + 3, base_y - 4, 4):
                for gx in range(x + 2, x + w - 2, 4):
                    lit = rng.random() < 0.2
                    warm = rng.random() < 0.75
                    c = (rng.choice([(255, 214, 140), (255, 236, 190)]) if warm else rng.choice(lights)) if lit \
                        else mix(col, (90, 110, 180), 0.25 if (gx // 4 + gy // 4) % 3 else 0.1)
                    d.rectangle([gx, gy, gx + 2, gy + 2], fill=rgba(c))
            for k in range(0, w + h, 26):
                d.line([(x + k, top), (x + k - 20, top + 20)], fill=rgba(mix(col, (200, 220, 255), 0.18)))
            d.rectangle([x, top - 2, x + w - 1, top], fill=rgba(mix(col, (255, 255, 255), 0.2)))
            if w > 16 and rng.random() < 0.7:  # aviso de neón vertical u horizontal
                nc = rng.choice([hexc("#ff3b8d"), hexc("#3dffa0"), hexc("#3dc6ff"), hexc("#f2c14e")])
                ny = top + rng.randint(10, 40)
                d.rectangle([x + 4, ny, x + w - 5, ny + 6], fill=rgba(mix(nc, (0, 0, 0), 0.5)))
                d.rectangle([x + 5, ny + 1, x + w - 6, ny + 5], fill=rgba(nc))
                d.line([(x + 6, ny + 3), (x + w - 7, ny + 3)], fill=rgba(mix(nc, (255, 255, 255), 0.6)))
            if rng.random() < 0.5:
                d.line([(x + w // 2, top - 16), (x + w // 2, top)], fill=(80, 80, 100, 255))
                d.point((x + w // 2, top - 17), fill=(255, 60, 70, 255))
            x += w + rng.randint(2, 8)
        # valla publicitaria genérica
        d.rectangle([300, 196, 380, 226], fill=(30, 26, 46, 255))
        d.rectangle([302, 198, 378, 224], fill=(255, 120, 80, 255))
        d.rectangle([302, 198, 378, 206], fill=(255, 200, 120, 255))
        d.rectangle([306, 210, 340, 220], fill=(255, 245, 230, 255))
        d.line([(320, 226), (320, 260)], fill=(40, 36, 56, 255))
        d.line([(360, 226), (360, 260)], fill=(40, 36, 56, 255))
    elif theme == "cai":
        # San Pío: edificios de apartamentos medianos y árboles de barrio.
        x = 0
        while x < BW:
            w = span(rng, x, 46, 72)
            h = rng.randint(60, 110)
            facade(d, rng, x, w, base_y - h, base_y, mix(hexc(rng.choice(["#3a4a62", "#4a4a60", "#344a52"])), (0, 0, 0), 0.25),
                   lights, "modern")
            x += w + rng.randint(4, 14)
        for tx in range(20, BW, 96):
            for k in range(6):
                rx, ry = rng.randint(12, 18), rng.randint(10, 14)
                cx, cy = tx + rng.randint(-10, 10), 262 + rng.randint(-10, 6)
                d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=rgba(mix(hexc("#1f3a30"), (0, 0, 0), rng.uniform(0, 0.3))))
            d.rectangle([tx - 1, 268, tx + 2, base_y], fill=(34, 26, 30, 255))
        # torre de comunicaciones
        d.line([(440, 120), (432, 300)], fill=(70, 74, 96, 255))
        d.line([(440, 120), (448, 300)], fill=(70, 74, 96, 255))
        for y in range(130, 300, 12):
            d.line([(434 + (y - 120) // 40, y), (446 - (y - 120) // 40, y + 12)], fill=(60, 64, 84, 255))
        d.point((440, 118), fill=(255, 60, 70, 255))
    elif theme == "parque":
        # Parque San Pío: copas de árboles en capas con guayacanes florecidos.
        d.rectangle([0, 240, BW, BH], fill=(14, 30, 26, 255))
        for layer, (y0, shade_k) in enumerate([(232, 0.45), (252, 0.25), (272, 0.0)]):
            for tx in range(-20, BW + 20, 34):
                cx = tx + rng.randint(-8, 8)
                cy = y0 + rng.randint(-10, 6)
                yellow = layer == 1 and rng.random() < 0.35
                base_c = hexc("#c9a020") if yellow else hexc(rng.choice(["#1d4a32", "#225238", "#183f2a"]))
                base_c = mix(base_c, (8, 12, 30), shade_k)
                for k in range(5):
                    rx, ry = rng.randint(10, 18), rng.randint(8, 14)
                    ex, ey = cx + rng.randint(-12, 12), cy + rng.randint(-8, 6)
                    d.ellipse([ex - rx, ey - ry, ex + rx, ey + ry], fill=rgba(base_c))
                    d.arc([ex - rx, ey - ry, ex + rx, ey + ry], 200, 320, fill=rgba(mix(base_c, (255, 240, 170), 0.25)))
                if yellow:
                    for _ in range(14):
                        d.point((cx + rng.randint(-16, 16), cy + rng.randint(-12, 10)), fill=(255, 226, 90, 255))
                if layer == 2:
                    d.rectangle([cx - 1, cy + 6, cx + 2, base_y], fill=(40, 28, 24, 255))
        for lx in range(40, BW, 100):
            lamp_post(d, lx, base_y, 46, (255, 236, 160))
        # reja del parque
        for x in range(0, BW, 4):
            d.line([(x, 300), (x, base_y)], fill=(22, 26, 32, 255))
        d.line([(0, 302), (BW, 302)], fill=(30, 36, 44, 255))
    elif theme == "barrio":
        # García Rovira: casas apiladas en la ladera, tejas, ropa tendida y tanques.
        cols = ["#8a4a5a", "#4a6a8a", "#9a8a4a", "#5a4a8a", "#4a8a6a", "#a0603a"]
        for row, (by, hrange, k) in enumerate([(250, (24, 40), 0.45), (285, (30, 46), 0.25), (base_y, (36, 54), 0.0)]):
            x = rng.randint(-20, 0)
            while x < BW:
                w = rng.randint(30, 50)
                h = rng.randint(*hrange)
                top = by - h
                col = mix(hexc(rng.choice(cols)), (24, 14, 40), 0.3 + k)
                d.rectangle([x, top, x + w - 1, by], fill=rgba(col))
                d.rectangle([x + w - 2, top, x + w - 1, by], fill=rgba(mix(col, (0, 0, 0), 0.25)))
                peak = max(5, w // 5)
                d.polygon([(x - 2, top + 1), (x + w // 2, top - peak), (x + w + 1, top + 1)],
                          fill=rgba(mix(hexc("#9a4228"), (24, 14, 40), k)))
                d.line([(x + w // 2, top - peak), (x + w + 1, top + 1)], fill=rgba(mix(hexc("#c86a40"), (24, 14, 40), k)))
                for wy in range(top + 6, by - 8, 12):
                    for wx in range(x + 5, x + w - 7, 12):
                        lit = rng.random() < 0.5
                        c = rng.choice(lights) if lit else mix(col, (0, 0, 0), 0.5)
                        c = mix(c, (24, 14, 40), k * 0.6)
                        d.rectangle([wx, wy, wx + 4, wy + 5], fill=rgba(c))
                        d.line([(wx + 2, wy), (wx + 2, wy + 5)], fill=rgba(mix(col, (0, 0, 0), 0.4)))
                if row == 2 and rng.random() < 0.5:  # tanque azul en la terraza
                    tx = x + 4
                    d.rectangle([tx, top - peak - 6, tx + 5, top - peak + 2], fill=(50, 90, 160, 255))
                    d.line([(tx, top - peak - 6), (tx + 5, top - peak - 6)], fill=(110, 150, 220, 255))
                x += w + rng.randint(0, 4)
        # ropa tendida en cuerdas
        for cx in (60, 230, 390):
            y0 = 236 + rng.randint(-4, 4)
            d.line([(cx, y0), (cx + 60, y0 + 4)], fill=(30, 26, 36, 255))
            for k in range(6):
                px_ = cx + 4 + k * 9
                c = rng.choice([(220, 60, 70), (240, 210, 80), (80, 150, 230), (240, 240, 240), (120, 200, 120)])
                d.rectangle([px_, y0 + 1 + k * 4 // 6, px_ + 4, y0 + 7 + k * 4 // 6], fill=rgba(mix(c, (30, 20, 50), 0.35)))
    elif theme == "viaducto":
        # Viaducto de la Novena: ciudad iluminada en el fondo del cañón y el puente atirantado.
        for row, (by, k) in enumerate([(300, 0.4), (335, 0.15)]):
            x = 0
            while x < BW:
                w = rng.randint(14, 34)
                h = rng.randint(16, 60)
                col = mix(hexc("#2a2648"), (8, 8, 20), k)
                d.rectangle([x, by - h, x + w - 1, BH], fill=rgba(col))
                windows_grid(d, rng, x + 2, by - h + 3, x + w - 1, BH - 4, lights, 0.5, mix(col, (0, 0, 0), 0.3),
                             sx=4, sy=5, ww=2, wh=2, curtains=False)
                x += w + 1
        deck = 250
        # torres y tirantes
        for x0 in range(0, BW, 240):
            tx = x0 + 120
            d.polygon([(tx - 5, deck + 100), (tx - 2, 112), (tx + 2, 112), (tx + 5, deck + 100)], fill=(92, 96, 118, 255))
            d.line([(tx - 2, 112), (tx - 2, deck + 100)], fill=(130, 134, 160, 255))
            for k in range(1, 11):
                top_y = 120 + k * 4
                for side in (-1, 1):
                    d.line([(tx, top_y), (tx + side * k * 11, deck)], fill=(150, 156, 184, 255))
            d.ellipse([tx - 2, 108, tx + 2, 112], fill=(255, 60, 70, 255))
        d.rectangle([0, deck, BW, deck + 9], fill=(74, 78, 96, 255))
        d.line([(0, deck), (BW, deck)], fill=(150, 156, 180, 255))
        d.line([(0, deck + 9), (BW, deck + 9)], fill=(40, 42, 56, 255))
        for x in range(0, BW, 6):
            d.line([(x, deck - 4), (x, deck)], fill=(110, 116, 140, 255))
        d.line([(0, deck - 4), (BW, deck - 4)], fill=(150, 156, 180, 255))
        for x in range(4, BW, 16):
            d.point((x, deck + 4), fill=(255, 230, 160, 255))
        # pilas bajo el tablero
        for x in range(60, BW, 120):
            d.rectangle([x - 3, deck + 9, x + 3, BH], fill=(56, 58, 76, 255))
    elif theme == "final":
        # Cerro del Santísimo: ladera con vegetación, rocas y luces del sendero.
        ys = ridge(rng, 262, 14, [(2, 1.0), (5, 0.4)])
        for x in range(BW):
            for y in range(ys[x], BH):
                t = (y - ys[x]) / 60.0
                d.point((x, y), fill=rgba(mix(hexc("#2e2a4a"), hexc("#1a1830"), min(1.0, t))))
            d.point((x, ys[x]), fill=rgba(mix(hexc("#2e2a4a"), (255, 170, 130), 0.35)))
        for _ in range(26):
            x = rng.randint(0, BW)
            y = ys[min(BW - 1, x)]
            h = rng.randint(10, 26)
            # arbustos y árboles bajos de montaña
            c = mix(hexc(rng.choice(["#243a38", "#2a4232", "#203232"])), (10, 10, 30), 0.2)
            d.ellipse([x - h // 2, y - h, x + h // 2, y + 4], fill=rgba(c))
            d.arc([x - h // 2, y - h, x + h // 2, y + 4], 200, 300, fill=rgba(mix(c, (255, 180, 140), 0.25)))
        for x in range(10, BW, 40):  # luces del sendero
            y = ys[x] + 6
            d.rectangle([x, y - 6, x, y], fill=(40, 36, 56, 255))
            d.point((x, y - 7), fill=(255, 230, 170, 255))
        # baranda del mirador
        for x in range(0, BW, 8):
            d.line([(x, 300), (x, 312)], fill=(60, 56, 84, 255))
        d.line([(0, 300), (BW, 300)], fill=(120, 110, 150, 255))
    img.save(path_bg(path_fn, "near_" + theme))


def generate(path_fn):
    for theme in THEMES:
        make_sky(theme, path_fn)
        make_mountains(theme, path_fn)
        make_city_far(theme, path_fn)
        make_near(theme, path_fn)
