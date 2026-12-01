"""Tileset, enemigos, coleccionables, efectos y arte de interfaz de la versión 2.0.

Mantiene las cuadrículas que espera el código (tileset 8x7 de 16 px, drones en
tiras horizontales, corazones de 16 px) y añade hojas nuevas para efectos:
  sprites/fx_dust.png     polvo de aterrizaje/salto (6 cuadros de 16x16)
  sprites/fx_sparkle.png  destello de recogida (6 cuadros de 16x16)
  sprites/fx_ring.png     onda de impacto (5 cuadros de 32x32)
  sprites/shadow.png      sombra de contacto bajo los personajes
  sprites/glow_soft.png   halo suave para luces de neón y reflejos
  sprites/puddle.png      charco con reflejo (se anima en el juego)
  ui/hearts.png           corazón lleno, vacío y medio (16x16)
  ui/panel_frame.png      marco de 9 parches para paneles de la interfaz
"""
import math
import random

from PIL import Image, ImageDraw

from .palette import hexc, mix, ramp, rgba
from .characters import Canvas, render

T = 16
THEMES = ["calles", "comercial", "cai", "parque", "barrio", "viaducto", "final"]


def outline(img, color=(18, 12, 28, 255)):
    w, h = img.size
    src = img.load()
    out = img.copy()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 100:
                    dst[x, y] = color
                    break
    return out


# ---------------------------------------------------------------------------
# Tileset
# ---------------------------------------------------------------------------
TILE_STYLE = {
    # superficie, borde, relleno, mortero/juntas, acento
    "calles": dict(top="#8a8496", lip="#f2c14e", fill="#3c3448", joint="#2a2334", accent="#5a4e6a"),
    "comercial": dict(top="#d6c6a8", lip="#ff3b8d", fill="#4a3c58", joint="#362a44", accent="#7a64a0"),
    "cai": dict(top="#a2a8b8", lip="#2f9a5a", fill="#454c60", joint="#323848", accent="#e8ecf2"),
    "parque": dict(top="#46a554", lip="#7bd36a", fill="#4e3626", joint="#3a271b", accent="#6b4a32"),
    "barrio": dict(top="#cbc3b4", lip="#f2c14e", fill="#a24b36", joint="#d0b090", accent="#7a3b2a"),
    "viaducto": dict(top="#8e93a4", lip="#ff3b30", fill="#5a5e70", joint="#454858", accent="#8a5a33"),
    "final": dict(top="#9a8ab0", lip="#3dffa0", fill="#3e3756", joint="#2c2740", accent="#4e8a5a"),
}


def px_noise(d, x0, y0, w, h, base, rng, n=12, amt=0.1):
    for _ in range(n):
        x = x0 + rng.randint(0, w - 1)
        y = y0 + rng.randint(0, h - 1)
        f = 1 + rng.choice([-1, 1]) * amt
        d.point((x, y), fill=rgba(tuple(max(0, min(255, int(v * f))) for v in base)))


def fill_tile(d, x0, y0, theme, rng, dark=1.0, variant=0):
    st = TILE_STYLE[theme]
    fill = tuple(int(v * dark) for v in hexc(st["fill"]))
    joint = tuple(int(v * dark) for v in hexc(st["joint"]))
    hi = mix(fill, (255, 240, 220), 0.12)
    sh = mix(fill, (20, 10, 40), 0.3)
    d.rectangle([x0, y0, x0 + 15, y0 + 15], fill=rgba(fill))
    if theme in ("calles", "cai", "comercial", "final"):
        # sillares o bloques de piedra con luz arriba y sombra abajo
        bh = 8 if theme != "comercial" else 16
        for row in range(0, 16, bh):
            off = 0 if (row // bh) % 2 == 0 else 8
            for bx in range(-8 + off, 16, 16 if theme != "final" else 11):
                xa, xb = max(0, bx), min(15, bx + (15 if theme != "final" else 10))
                d.line([(x0 + xa, y0 + row), (x0 + xb, y0 + row)], fill=rgba(hi))
                d.line([(x0 + xa, y0 + row + bh - 1), (x0 + xb, y0 + row + bh - 1)], fill=rgba(sh))
                if bx >= 0:
                    d.line([(x0 + bx, y0 + row), (x0 + bx, y0 + row + bh - 1)], fill=rgba(joint))
        px_noise(d, x0, y0, 16, 16, fill, rng, 10, 0.12)
    elif theme == "parque":
        # tierra con piedras y raíces
        px_noise(d, x0, y0, 16, 16, fill, rng, 26, 0.14)
        for _ in range(2):
            sx, sy = rng.randint(1, 12), rng.randint(1, 12)
            d.rectangle([x0 + sx, y0 + sy, x0 + sx + 2, y0 + sy + 1], fill=rgba(mix(fill, (150, 140, 130), 0.5)))
            d.point((x0 + sx, y0 + sy), fill=rgba(mix(fill, (230, 220, 200), 0.5)))
    elif theme == "barrio":
        mortar = joint
        d.rectangle([x0, y0, x0 + 15, y0 + 15], fill=rgba(mortar))
        for row in range(4):
            by = y0 + row * 4
            off = 0 if row % 2 == 0 else -4
            for bx in range(off, 16, 8):
                c = tuple(int(v * dark * rng.uniform(0.9, 1.08)) for v in hexc(rng.choice(["#a8503a", "#9c4632", "#b35a40", "#8f402e"])))
                xa, xb = max(x0, x0 + bx), min(x0 + 15, x0 + bx + 6)
                if xb <= xa:
                    continue
                d.rectangle([xa, by, xb, by + 2], fill=rgba(c))
                d.line([(xa, by), (xb, by)], fill=rgba(mix(c, (255, 220, 190), 0.25)))
    elif theme == "viaducto":
        # concreto con encofrado, varillas y manchas de óxido
        px_noise(d, x0, y0, 16, 16, fill, rng, 20, 0.08)
        d.line([(x0, y0 + 7), (x0 + 15, y0 + 7)], fill=rgba(sh))
        d.line([(x0, y0 + 8), (x0 + 15, y0 + 8)], fill=rgba(hi))
        for bx in (3, 12):
            d.point((x0 + bx, y0 + 3), fill=rgba(sh))
            d.point((x0 + bx, y0 + 12), fill=rgba(sh))
        d.line([(x0 + 5, y0 + 9), (x0 + 5, y0 + 13)], fill=rgba(mix(fill, hexc("#8a4a23"), 0.6)))
    # variantes
    if variant == 1:  # grieta con musgo
        d.line([(x0 + 3, y0 + 2), (x0 + 6, y0 + 7), (x0 + 5, y0 + 11)], fill=rgba(mix(fill, (0, 0, 0), 0.45)))
        d.point((x0 + 7, y0 + 7), fill=(80, 150, 80, 255))
        d.point((x0 + 4, y0 + 12), fill=(60, 130, 70, 255))
    elif variant == 2:  # ventilación / reja metálica (raíces y musgo en zonas verdes)
        if theme in ("parque", "final"):
            for (vx, vy) in ((3, 2), (4, 3), (4, 4), (5, 5), (5, 6), (6, 7), (10, 3), (10, 4), (11, 5)):
                d.point((x0 + vx, y0 + vy), fill=(70, 140, 80, 255))
                d.point((x0 + vx + 1, y0 + vy), fill=(50, 110, 64, 255))
            d.point((x0 + 7, y0 + 8), fill=(255, 210, 90, 255))
        elif theme == "barrio":
            d.rectangle([x0 + 3, y0 + 3, x0 + 12, y0 + 12], fill=(58, 36, 24, 255))
            d.rectangle([x0 + 4, y0 + 4, x0 + 11, y0 + 11], fill=(255, 210, 122, 255))
            d.rectangle([x0 + 4, y0 + 4, x0 + 11, y0 + 5], fill=(255, 236, 176, 255))
            for gx in (6, 9):
                d.line([(x0 + gx, y0 + 4), (x0 + gx, y0 + 11)], fill=(43, 43, 43, 255))
        else:
            d.rectangle([x0 + 3, y0 + 4, x0 + 12, y0 + 11], fill=rgba(mix(fill, (0, 0, 0), 0.5)))
            for gy in range(5, 11, 2):
                d.line([(x0 + 4, y0 + gy), (x0 + 11, y0 + gy)], fill=rgba(mix(fill, (200, 200, 220), 0.35)))
    elif variant == 3:  # cartel / grafiti con los colores de la ciudad
        if theme == "barrio":
            d.rectangle([x0, y0 + 4, x0 + 15, y0 + 7], fill=(255, 205, 0, 255))
            d.rectangle([x0, y0 + 8, x0 + 15, y0 + 9], fill=(0, 56, 147, 255))
            d.rectangle([x0, y0 + 10, x0 + 15, y0 + 11], fill=(206, 17, 38, 255))
        else:
            c = rng.choice([(255, 90, 140), (80, 220, 200), (255, 200, 80)])
            d.line([(x0 + 2, y0 + 10), (x0 + 6, y0 + 5), (x0 + 9, y0 + 9), (x0 + 13, y0 + 4)], fill=rgba(mix(c, fill, 0.35)))
            d.point((x0 + 13, y0 + 4), fill=rgba(c))


def surface_tile(d, x0, y0, theme, rng):
    st = TILE_STYLE[theme]
    top, lip = hexc(st["top"]), hexc(st["lip"])
    fill_tile(d, x0, y0, theme, rng)
    th = 6
    if theme == "parque":
        # césped con briznas que cuelgan y florecitas
        d.rectangle([x0, y0 + 1, x0 + 15, y0 + 4], fill=rgba(top))
        for x in range(16):
            h = 1 + (x * 7 + 3) % 3
            d.line([(x0 + x, y0 + 4), (x0 + x, y0 + 4 + h)], fill=rgba(mix(top, (20, 40, 30), 0.3)))
            if x % 3 == 0:
                d.point((x0 + x, y0), fill=rgba(mix(top, (220, 255, 180), 0.4)))
        d.line([(x0, y0 + 1), (x0 + 15, y0 + 1)], fill=rgba(mix(top, (230, 255, 200), 0.35)))
        d.point((x0 + 5, y0), fill=(255, 122, 184, 255))
        d.point((x0 + 12, y0), fill=(242, 193, 78, 255))
        return
    if theme == "final":
        # sendero de piedra con musgo
        d.rectangle([x0, y0, x0 + 15, y0 + 4], fill=rgba(top))
        d.line([(x0, y0), (x0 + 15, y0)], fill=rgba(mix(top, (255, 255, 255), 0.35)))
        for x in (2, 7, 12):
            d.line([(x0 + x, y0 + 1), (x0 + x, y0 + 4)], fill=rgba(mix(top, (20, 10, 40), 0.35)))
        d.line([(x0, y0 + 5), (x0 + 15, y0 + 5)], fill=rgba(mix(top, (20, 10, 40), 0.5)))
        for x in range(0, 16, 2):
            if (x * 5) % 7 < 3:
                d.point((x0 + x, y0 + 5), fill=(78, 150, 96, 255))
                d.point((x0 + x, y0 + 6), fill=(60, 120, 80, 255))
        return
    # andén / tablero: losa clara con luz arriba, junta y bordillo pintado
    d.rectangle([x0, y0, x0 + 15, y0 + th - 1], fill=rgba(top))
    d.line([(x0, y0), (x0 + 15, y0)], fill=rgba(mix(top, (255, 255, 255), 0.4)))
    d.line([(x0, y0 + 1), (x0 + 15, y0 + 1)], fill=rgba(mix(top, (255, 250, 230), 0.15)))
    d.line([(x0 + 15, y0 + 1), (x0 + 15, y0 + th - 2)], fill=rgba(mix(top, (20, 10, 40), 0.3)))
    px_noise(d, x0, y0 + 2, 16, th - 3, top, rng, 5, 0.08)
    d.rectangle([x0, y0 + th - 1, x0 + 15, y0 + th], fill=rgba(lip))
    if theme == "calles":  # bordillo amarillo con franjas
        for x in range(0, 16, 8):
            d.rectangle([x0 + x + 4, y0 + th - 1, x0 + x + 7, y0 + th], fill=(40, 34, 46, 255))
    elif theme == "cai":  # bordillo verde y blanco
        for x in range(0, 16, 8):
            d.rectangle([x0 + x + 4, y0 + th - 1, x0 + x + 7, y0 + th], fill=(232, 236, 242, 255))
    elif theme == "comercial":  # baldosa con neón en el borde
        d.line([(x0 + 7, y0 + 1), (x0 + 7, y0 + th - 2)], fill=rgba(mix(top, (0, 0, 0), 0.15)))
        d.line([(x0, y0 + th), (x0 + 15, y0 + th)], fill=rgba(mix(lip, (255, 255, 255), 0.5)))
    elif theme == "viaducto":  # tablero con reflectores rojos
        d.rectangle([x0 + 6, y0 + th - 1, x0 + 8, y0 + th], fill=(255, 220, 200, 255))
    d.line([(x0, y0 + th + 1), (x0 + 15, y0 + th + 1)], fill=rgba(mix(hexc(st["fill"]), (0, 0, 0), 0.45)))


def oneway_tile(d, x0, y0, theme):
    st = TILE_STYLE[theme]
    lip = hexc(st["lip"])
    if theme in ("comercial", "final", "calles"):
        # toldo de rayas con borde festoneado
        stripe = lip if theme != "calles" else (210, 70, 60)
        for x in range(0, 16, 4):
            d.rectangle([x0 + x, y0, x0 + x + 1, y0 + 4], fill=rgba(stripe))
            d.rectangle([x0 + x + 2, y0, x0 + x + 3, y0 + 4], fill=(244, 240, 232, 255))
        d.line([(x0, y0), (x0 + 15, y0)], fill=rgba(mix(stripe, (255, 255, 255), 0.5)))
        for x in range(0, 16, 4):
            d.rectangle([x0 + x, y0 + 5, x0 + x + 2, y0 + 5], fill=rgba(mix(stripe, (0, 0, 0), 0.35)))
            d.point((x0 + x + 1, y0 + 6), fill=rgba(mix(stripe, (0, 0, 0), 0.35)))
    elif theme in ("parque", "barrio"):
        # tablón de madera con vetas y clavos
        d.rectangle([x0, y0, x0 + 15, y0 + 4], fill=(138, 90, 51, 255))
        d.line([(x0, y0), (x0 + 15, y0)], fill=(186, 134, 84, 255))
        d.line([(x0, y0 + 4), (x0 + 15, y0 + 4)], fill=(90, 56, 30, 255))
        d.line([(x0 + 3, y0 + 2), (x0 + 9, y0 + 2)], fill=(112, 72, 40, 255))
        d.point((x0 + 2, y0 + 1), fill=(200, 200, 210, 255))
        d.point((x0 + 13, y0 + 1), fill=(200, 200, 210, 255))
    else:
        # andamio metálico con cercha
        d.rectangle([x0, y0, x0 + 15, y0 + 3], fill=(107, 114, 135, 255))
        d.line([(x0, y0), (x0 + 15, y0)], fill=(178, 186, 206, 255))
        d.line([(x0, y0 + 3), (x0 + 15, y0 + 3)], fill=(64, 70, 90, 255))
        for x in range(0, 16, 6):
            d.line([(x0 + x, y0 + 4), (x0 + x + 4, y0 + 8)], fill=(74, 80, 100, 255))
            d.line([(x0 + x + 4, y0 + 4), (x0 + x, y0 + 8)], fill=(60, 66, 84, 255))


def crate_tile(d, x0, y0, theme):
    metal = theme in ("viaducto", "cai")
    base = hexc("#9a6a3a") if not metal else hexc("#5b6478")
    hi, b, sh, ol = ramp(base)
    d.rectangle([x0, y0, x0 + 15, y0 + 15], fill=rgba(b))
    d.rectangle([x0, y0, x0 + 15, y0 + 15], outline=rgba(ol))
    d.rectangle([x0 + 1, y0 + 1, x0 + 14, y0 + 2], fill=rgba(hi))
    d.rectangle([x0 + 1, y0 + 13, x0 + 14, y0 + 14], fill=rgba(sh))
    if metal:
        for y in (5, 9):
            d.line([(x0 + 2, y0 + y), (x0 + 13, y0 + y)], fill=rgba(sh))
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            d.point((x0 + x, y0 + y), fill=rgba(mix(hi, (255, 255, 255), 0.5)))
        d.rectangle([x0 + 5, y0 + 6, x0 + 10, y0 + 8], fill=(242, 193, 78, 255))
    else:
        d.line([(x0 + 2, y0 + 3), (x0 + 13, y0 + 12)], fill=rgba(sh))
        d.line([(x0 + 13, y0 + 3), (x0 + 2, y0 + 12)], fill=rgba(sh))
        d.line([(x0 + 2, y0 + 7), (x0 + 13, y0 + 7)], fill=rgba(hi))
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            d.point((x0 + x, y0 + y), fill=(60, 50, 50, 255))


def make_tileset(path_fn):
    img = Image.new("RGBA", (T * 8, T * len(THEMES)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(42)
    for row, theme in enumerate(THEMES):
        y = row * T
        surface_tile(d, 0, y, theme, rng)
        fill_tile(d, T, y, theme, rng)
        oneway_tile(d, 2 * T, y, theme)
        crate_tile(d, 3 * T, y, theme)
        for k in (1, 2, 3):
            fill_tile(d, (3 + k) * T, y, theme, rng, variant=k)
        fill_tile(d, 7 * T, y, theme, rng, dark=0.62)
    img.save(path_fn("tilesets", "tiles.png"))


# ---------------------------------------------------------------------------
# Enemigos
# ---------------------------------------------------------------------------

def make_patrol_drone(path_fn):
    """Dron patrulla ficticio: cuerpo blanco y azul con barra de luces, cabina,
    rotores con desenfoque de movimiento y foco inferior. 6 cuadros de 48x32."""
    w, h = 48, 32
    n = 6
    sheet = Image.new("RGBA", (w * n, h), (0, 0, 0, 0))
    for f in range(n):
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        bob = [0, 0, 1, 1, 1, 0][f]
        white, navy = (232, 236, 242), (29, 43, 83)
        # brazos
        d.line([(12, 13 + bob), (4, 9 + bob)], fill=rgba(navy), width=2)
        d.line([(36, 13 + bob), (44, 9 + bob)], fill=rgba(navy), width=2)
        d.rectangle([2, 9 + bob, 6, 10 + bob], fill=(60, 70, 100, 255))
        d.rectangle([41, 9 + bob, 45, 10 + bob], fill=(60, 70, 100, 255))
        # rotores (desenfoque translúcido que gira)
        for cx in (4, 43):
            span = [9, 6, 2, 6, 9, 4][f]
            d.line([(cx - span // 2 - 1, 7 + bob), (cx + span // 2 + 1, 7 + bob)], fill=(200, 210, 225, 170))
            d.line([(cx - 5, 7 + bob), (cx + 5, 7 + bob)], fill=(200, 210, 225, 60))
        # cuerpo con volumen
        d.rounded_rectangle([8, 12 + bob, 39, 25 + bob], radius=6, fill=rgba(white))
        d.rounded_rectangle([8, 12 + bob, 39, 15 + bob], radius=3, fill=(250, 252, 255, 255))
        d.rectangle([9, 19 + bob, 38, 22 + bob], fill=rgba(navy))
        d.line([(9, 19 + bob), (38, 19 + bob)], fill=(60, 90, 160, 255))
        d.rectangle([10, 23 + bob, 37, 25 + bob], fill=(190, 196, 210, 255))
        # cabina con reflejo
        d.rounded_rectangle([26, 14 + bob, 36, 18 + bob], radius=2, fill=(70, 170, 230, 255))
        d.line([(27, 15 + bob), (30, 15 + bob)], fill=(220, 245, 255, 255))
        # "ojo" sensor
        d.ellipse([14, 14 + bob, 18, 18 + bob], fill=(20, 24, 40, 255))
        d.point((16, 16 + bob), fill=(255, 80, 90, 255) if f % 3 else (255, 200, 200, 255))
        # barra de luces alterna rojo/azul
        red_on = f < 3
        d.rectangle([16, 9 + bob, 22, 11 + bob], fill=(255, 42, 61, 255) if red_on else (90, 16, 24, 255))
        d.rectangle([23, 9 + bob, 29, 11 + bob], fill=(61, 123, 255, 255) if not red_on else (16, 26, 90, 255))
        d.point((18, 9 + bob), fill=(255, 210, 210, 255) if red_on else (120, 40, 50, 255))
        d.point((26, 9 + bob), fill=(210, 225, 255, 255) if not red_on else (40, 50, 120, 255))
        # foco y patas
        d.rectangle([21, 26 + bob, 27, 27 + bob], fill=(255, 244, 176, 255))
        d.rectangle([11, 26 + bob, 13, 29 + bob], fill=rgba(navy))
        d.rectangle([34, 26 + bob, 36, 29 + bob], fill=rgba(navy))
        d.line([(10, 29 + bob), (14, 29 + bob)], fill=rgba(navy))
        d.line([(33, 29 + bob), (37, 29 + bob)], fill=rgba(navy))
        sheet.paste(outline(img), (f * w, 0))
    sheet.save(path_fn("sprites", "patrol_drone.png"))


def make_small_drone(path_fn):
    """Dron vigía: esfera con ojo rojo que parpadea y hélices. 4 cuadros de 16x16."""
    w = 16
    sheet = Image.new("RGBA", (w * 4, w), (0, 0, 0, 0))
    for f in range(4):
        img = Image.new("RGBA", (w, w), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        body = (58, 63, 85)
        d.ellipse([3, 5, 12, 12], fill=rgba(body))
        d.ellipse([4, 5, 10, 8], fill=rgba(mix(body, (200, 210, 240), 0.35)))
        d.line([(4, 11), (11, 11)], fill=rgba(mix(body, (0, 0, 0), 0.35)))
        eye = [(255, 59, 48), (255, 120, 100), (255, 59, 48), (120, 20, 20)][f]
        d.rectangle([7, 8, 9, 9], fill=rgba(eye))
        d.point((8, 8), fill=(255, 220, 210, 255))
        blade = (185, 194, 208, 210)
        spans = [(0, 6, 9, 15), (1, 5, 10, 14), (2, 4, 11, 13), (1, 5, 10, 14)][f]
        d.line([(spans[0], 3), (spans[1], 3)], fill=blade)
        d.line([(spans[2], 3), (spans[3], 3)], fill=blade)
        d.line([(4, 3), (4, 5)], fill=rgba(body))
        d.line([(11, 3), (11, 5)], fill=rgba(body))
        sheet.paste(outline(img), (f * w, 0))
    sheet.save(path_fn("sprites", "drone.png"))


# ---------------------------------------------------------------------------
# Coleccionables
# ---------------------------------------------------------------------------

def make_granizado(path_fn):
    """Granizado: vaso con capas de sirope, domo de hielo raspado, leche
    condensada y pitillo. 6 cuadros con brillo que recorre el vaso."""
    n = 6
    sheet = Image.new("RGBA", (16 * n, 16), (0, 0, 0, 0))
    for f in range(n):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.polygon([(4, 7), (11, 7), (10, 15), (5, 15)], fill=(214, 238, 252, 235))
        for y, c in ((8, (232, 37, 58)), (9, (232, 37, 58)), (10, (255, 160, 40)), (11, (255, 201, 40)),
                     (12, (255, 201, 40)), (13, (51, 199, 89)), (14, (40, 170, 80))):
            inset = 0 if y < 11 else 1
            d.line([(5 + inset, y), (10 - inset, y)], fill=c + (255,))
        d.line([(10, 8), (9, 14)], fill=(255, 255, 255, 120))
        d.ellipse([3, 2, 12, 9], fill=(255, 77, 109, 255))
        d.ellipse([4, 2, 9, 6], fill=(255, 209, 102, 255))
        d.point((10, 4), fill=(123, 234, 143, 255))
        d.point((6, 3), fill=(255, 245, 230, 255))
        d.line([(5, 7), (11, 7)], fill=(255, 250, 240, 255))  # leche condensada
        d.point((8, 8), fill=(255, 250, 240, 255))
        d.line([(10, 0), (9, 4)], fill=(255, 255, 255, 255))  # pitillo
        d.point((10, 0), fill=(240, 60, 90, 255))
        # brillo que recorre el vaso
        sx = 4 + f
        if sx <= 10:
            d.line([(sx, 9), (sx - 1, 13)], fill=(255, 255, 255, 200))
        sheet.paste(outline(img), (f * 16, 0))
    sheet.save(path_fn("sprites", "granizado.png"))


# ---------------------------------------------------------------------------
# Efectos
# ---------------------------------------------------------------------------

def make_fx(path_fn):
    # Polvo: nube que se expande y se desvanece
    n = 6
    sheet = Image.new("RGBA", (16 * n, 16), (0, 0, 0, 0))
    for f in range(n):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        t = f / (n - 1)
        a = int(230 * (1 - t) ** 0.8)
        r = 2 + t * 5
        for (ox, oy, k) in ((-3, 1, 1.0), (3, 1, 0.9), (0, -1, 0.8)):
            cx, cy = 8 + ox * (0.5 + t), 11 + oy - t * 4
            rr = r * k
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(226, 220, 236, a))
            d.ellipse([cx - rr, cy - rr, cx + rr * 0.3, cy], fill=(250, 248, 255, a))
        sheet.paste(img, (f * 16, 0))
    sheet.save(path_fn("sprites", "fx_dust.png"))
    # Destello de recogida: estrella de 4 puntas que crece y gira
    sheet = Image.new("RGBA", (16 * n, 16), (0, 0, 0, 0))
    for f in range(n):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        L = [2, 5, 7, 6, 4, 2][f]
        a = [255, 255, 255, 220, 160, 90][f]
        c = (255, 250, 220, a)
        if f % 2 == 0:
            d.line([(8 - L, 8), (8 + L, 8)], fill=c)
            d.line([(8, 8 - L), (8, 8 + L)], fill=c)
        else:
            k = int(L * 0.7)
            d.line([(8 - k, 8 - k), (8 + k, 8 + k)], fill=c)
            d.line([(8 - k, 8 + k), (8 + k, 8 - k)], fill=c)
        d.rectangle([7, 7, 9, 9], fill=(255, 255, 255, a))
        sheet.paste(img, (f * 16, 0))
    sheet.save(path_fn("sprites", "fx_sparkle.png"))
    # Onda de impacto
    n = 5
    sheet = Image.new("RGBA", (32 * n, 32), (0, 0, 0, 0))
    for f in range(n):
        img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        r = 3 + f * 3
        a = int(255 * (1 - f / n))
        d.ellipse([16 - r, 16 - r, 16 + r, 16 + r], outline=(255, 255, 255, a), width=2 if f < 3 else 1)
        sheet.paste(img, (f * 32, 0))
    sheet.save(path_fn("sprites", "fx_ring.png"))
    # Sombra de contacto (elipse con borde suave en trama)
    img = Image.new("RGBA", (24, 8), (0, 0, 0, 0))
    px = img.load()
    for y in range(8):
        for x in range(24):
            dd = ((x - 11.5) / 11.5) ** 2 + ((y - 3.5) / 3.5) ** 2
            if dd < 1.0:
                px[x, y] = (10, 6, 24, int(150 * (1 - dd) ** 0.6))
    img.save(path_fn("sprites", "shadow.png"))
    # Halo suave
    s = 64
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    px = img.load()
    for y in range(s):
        for x in range(s):
            dd = math.hypot(x - s / 2 + 0.5, y - s / 2 + 0.5) / (s / 2)
            if dd < 1:
                px[x, y] = (255, 255, 255, int(255 * (1 - dd) ** 2.2))
    img.save(path_fn("sprites", "glow_soft.png"))
    # Charco con reflejo
    img = Image.new("RGBA", (32, 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, 31, 3], fill=(120, 150, 210, 110))
    d.line([(6, 1), (14, 1)], fill=(220, 235, 255, 170))
    d.line([(18, 2), (22, 2)], fill=(220, 235, 255, 120))
    img.save(path_fn("sprites", "puddle.png"))
    # Gota de lluvia más visible (1x6 con cabeza brillante)
    img = Image.new("RGBA", (1, 7), (0, 0, 0, 0))
    for y in range(7):
        img.putpixel((0, y), (200, 220, 255, int(60 + 195 * y / 6)))
    img.save(path_fn("sprites", "raindrop.png"))
    # Salpicadura de lluvia (3 cuadros de 8x4)
    sheet = Image.new("RGBA", (24, 4), (0, 0, 0, 0))
    for f in range(3):
        d = ImageDraw.Draw(sheet)
        o = f * 8
        if f == 0:
            d.point((o + 4, 3), fill=(220, 235, 255, 220))
            d.point((o + 3, 2), fill=(220, 235, 255, 160))
            d.point((o + 5, 2), fill=(220, 235, 255, 160))
        elif f == 1:
            d.point((o + 2, 2), fill=(220, 235, 255, 160))
            d.point((o + 6, 2), fill=(220, 235, 255, 160))
            d.point((o + 1, 1), fill=(220, 235, 255, 120))
            d.point((o + 7, 1), fill=(220, 235, 255, 120))
        else:
            d.line([(o + 1, 3), (o + 7, 3)], fill=(200, 220, 255, 80))
    sheet.save(path_fn("sprites", "rain_splash.png"))
    # Polilla / murciélago (2 cuadros de 8x6)
    sheet = Image.new("RGBA", (16, 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(sheet)
    d.polygon([(0, 1), (3, 3), (4, 3), (7, 1), (6, 4), (4, 5), (3, 5), (1, 4)], fill=(30, 24, 40, 255))
    d.polygon([(8, 4), (11, 3), (12, 3), (15, 4), (12, 5), (11, 5)], fill=(30, 24, 40, 255))
    sheet.save(path_fn("sprites", "bat.png"))


# ---------------------------------------------------------------------------
# Interfaz
# ---------------------------------------------------------------------------

def make_ui(path_fn):
    # Corazones: lleno, vacío y destello (16x16 cada uno)
    sheet = Image.new("RGBA", (48, 16), (0, 0, 0, 0))

    def heart(ox, fill, hi, sh, empty=False):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        shape = [(2, 5), (3, 3), (5, 2), (7, 3), (8, 4), (9, 3), (11, 2), (13, 3), (14, 5), (14, 7), (8, 13), (2, 7)]
        d.polygon(shape, fill=fill)
        if not empty:
            d.polygon([(8, 13), (14, 7), (14, 5), (13, 6), (8, 11)], fill=sh)
            d.rectangle([4, 4, 5, 5], fill=hi)
            d.point((4, 6), fill=hi)
            d.point((6, 4), fill=(255, 255, 255, 255))
        else:
            d.polygon([(4, 5), (5, 4), (7, 5), (8, 6), (9, 5), (11, 4), (12, 5), (12, 7), (8, 11), (4, 7)],
                      fill=(30, 22, 44, 255))
        img = outline(img, (24, 10, 20, 255))
        sheet.paste(img, (ox, 0))

    heart(0, (235, 44, 70, 255), (255, 170, 180, 255), (170, 20, 50, 255))
    heart(16, (70, 56, 90, 255), None, None, empty=True)
    heart(32, (255, 255, 255, 255), (255, 255, 255, 255), (255, 220, 230, 255))
    sheet.save(path_fn("ui", "hearts.png"))


def generate(path_fn):
    make_tileset(path_fn)
    make_patrol_drone(path_fn)
    make_small_drone(path_fn)
    make_granizado(path_fn)
    make_fx(path_fn)
    make_ui(path_fn)
