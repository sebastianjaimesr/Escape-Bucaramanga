"""Arte de la versión 2.0 (renovación visual).

Uso:  py tools/generate_art_v2.py

Se ejecuta DESPUÉS de generate_art.py y generate_landmarks.py: reemplaza
personajes, policía, drones, tileset, granizado y corazones, y añade fondos por
escenario (sky_/mountains_/city_far_/near_<tema>.png) y hojas de efectos (fx_*.png).
Todos los recursos son originales y procedurales (Pillow).
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from art_v2 import backgrounds, characters, world  # noqa: E402
from art_v2.characters import CHARACTERS, frame_image, make_palettes, pose_for  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")


def path(*parts):
    p = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def face_icon(size=16):
    spec = CHARACTERS["protagonist"]
    pose = pose_for("idle", 0)
    pose["face"] = "smile"
    img = frame_image(spec, pose, 1, make_palettes(spec))
    return img.crop((8, 0, 8 + size, size))


def make_icons():
    face_icon().save(path("ui", "life_icon.png"))
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    img.alpha_composite(face_icon())
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 9, 15, 15], radius=2, fill=(61, 255, 160, 255), outline=(10, 60, 30, 255))
    d.line([(10, 12), (13, 12)], fill=(10, 40, 20, 255))
    d.line([(11, 11), (11, 13)], fill=(10, 40, 20, 255))
    img.save(path("sprites", "life_pickup.png"))
    # Icono de la aplicación: Sebas corriendo sobre la luz roja y azul de la patrulla.
    icon = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(icon)
    d.rounded_rectangle([0, 0, 127, 127], radius=22, fill=(29, 22, 56, 255))
    for i in range(40):
        d.ellipse([-30 + i, -30 + i, 70 - i, 70 - i], fill=(255, 42, 61, 4 + i))
        d.ellipse([58 + i, -30 + i, 158 - i, 70 - i], fill=(61, 123, 255, 4 + i))
    d.rectangle([0, 104, 127, 127], fill=(42, 34, 60, 255))
    d.line([(0, 104), (127, 104)], fill=(242, 193, 78, 255), width=2)
    spec = CHARACTERS["protagonist"]
    runner = frame_image(spec, pose_for("run", 2), 1, make_palettes(spec)).resize((128, 128), Image.NEAREST)
    icon.alpha_composite(runner, (0, -10))
    mask = Image.new("L", (128, 128), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 127, 127], radius=22, fill=255)
    final = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    final.paste(icon, (0, 0), mask)
    final.save(os.path.join(ROOT, "icon.png"))


def make_logo():
    """Logotipo con relleno degradado (dorado a coral), extrusión 3D violeta,
    contorno doble y destellos. Mismo tamaño que el anterior (cabe en el menú)."""
    from pixelfont import draw_text, text_width
    line1, line2 = "ESCAPE DE", "BUCARAMANGA"
    s1, s2 = 4, 6
    w = text_width(line2) * s2 + 40
    h = 7 * s1 + 7 * s2 + 52
    mask = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x1 = (w - text_width(line1) * s1) // 2
    draw_text(mask, x1, 8, line1, (255, 255, 255, 255), scale=s1)
    draw_text(mask, 20, 46, line2, (255, 255, 255, 255), scale=s2)
    m = mask.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    o = out.load()
    depth = 5
    # extrusión
    for k in range(depth, 0, -1):
        for y in range(h):
            for x in range(w):
                if m[x, y][3] and 0 <= x + k // 2 < w and 0 <= y + k < h:
                    c = (58 - k * 4, 22, 92 - k * 6, 255)
                    o[x + k // 2, y + k] = c
    # relleno con degradado por línea de texto
    for y in range(h):
        for x in range(w):
            if not m[x, y][3]:
                continue
            if y < 46:
                t = (y - 8) / (7 * s1)
                top, bot = (255, 244, 214), (255, 190, 120)
            else:
                t = (y - 46) / (7 * s2)
                top, bot = (255, 226, 120), (255, 64, 96)
            t = max(0.0, min(1.0, t))
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            if not m[x, max(0, y - 1)][3]:  # brillo en el borde superior de cada trazo
                c = tuple(min(255, v + 40) for v in c)
            o[x, y] = c + (255,)
    # contorno oscuro y halo claro exterior
    def ring(img, color):
        src = img.load()
        res = img.copy()
        dst = res.load()
        for y in range(h):
            for x in range(w):
                if src[x, y][3]:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3]:
                        dst[x, y] = color
                        break
        return res
    out = ring(out, (22, 8, 34, 255))
    out = ring(out, (22, 8, 34, 255))
    out = ring(out, (255, 90, 120, 90))
    d = ImageDraw.Draw(out)
    for (sx, sy) in ((26, 50), (w - 30, 52), (x1 + 4, 12)):
        d.line([(sx - 3, sy), (sx + 3, sy)], fill=(255, 255, 255, 230))
        d.line([(sx, sy - 3), (sx, sy + 3)], fill=(255, 255, 255, 230))
    out.save(path("ui", "logo.png"))


def make_thumbnails():
    """Miniaturas de cada escenario para la selección de nivel (192x84)."""
    for theme in backgrounds.THEMES:
        img = Image.open(path("backgrounds", "sky_%s.png" % theme)).convert("RGBA")
        for layer in ("mountains_%s", "city_far_%s", "landmark_%s", "near_%s"):
            p = path("backgrounds", (layer % theme) + ".png")
            if not os.path.exists(p):
                continue
            src = Image.open(p).convert("RGBA")
            if src.width != img.width:
                # Encuadra el elemento principal de la capa de lugar (ver ParallaxBuilder.LANDMARKS).
                fx = {"cai": 675, "parque": 535, "barrio": 580, "final": 600}.get(theme, 240) - 240
                src = src.crop((fx, 0, fx + img.width, src.height))
            img.alpha_composite(src)
        thumb = img.crop((40, 150, 40 + 384, 150 + 168)).resize((192, 84), Image.NEAREST)
        thumb.save(path("ui", "thumb_%s.png" % theme))


def main():
    characters.generate(path)
    world.generate(path)
    backgrounds.generate(path)
    make_icons()
    make_logo()
    make_thumbnails()
    print("Arte 2.0 generado en", OUT)


if __name__ == "__main__":
    main()
