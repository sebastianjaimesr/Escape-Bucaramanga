"""Personajes de la versión 2.0: rig por partes con sombreado automático.

Cada cuadro se dibuja primero como un mapa de materiales (qué parte del cuerpo
ocupa cada píxel) y luego se colorea con tres tonos por material:
  luz (borde superior), base y sombra (bordes derecho e inferior y zonas tapadas),
más un contorno selectivo (tono oscuro del material vecino, no negro puro) y una
luz de borde fría que separa la silueta del fondo nocturno.

Todo es original y procedural. Ver docs/RECURSOS.md.
"""
import math

from PIL import Image

from .palette import hexc, ramp, mix

FRAME = 32
# [nombre, cuadros, fps, bucle]: el orden es el de las filas del spritesheet.
# scripts/systems/sprite_factory.gd usa la misma tabla.
ANIMS = [
    ("idle", 6, 6.0, True),
    ("walk", 8, 12.0, True),
    ("run", 8, 16.0, True),
    ("jump", 3, 10.0, False),
    ("fall", 2, 8.0, True),
    ("hurt", 3, 12.0, False),
    ("interact", 4, 8.0, True),
    ("land", 3, 18.0, False),
    ("death", 6, 9.0, False),
]
COLS = max(a[1] for a in ANIMS)

SKIN = "#c98a5e"

CHARACTERS = {
    # Sebas: camiseta roja amplia con estampado, jeans azules rotos, tenis blancos
    # con rojo, mochila negra, pulsera dorada y cabello corto oscuro.
    "protagonist": dict(
        hair="#1d1517", hair_style="short", shirt="#d7263d", print="#f6f1e9", pants="#3b6fb6",
        rips="#a9c6ea", shoes="#f1f1f4", shoe_detail="#d7263d", backpack="#1e1e24",
        bracelet="#f2c14e", skin=SKIN),
    # Buitrago: trigueño, gorra verde hacia atrás, buzo verde, joggers negros.
    "friend_gorra": dict(
        hair="#2a1d14", hair_style="short", shirt="#2f8f5b", print="#9fe2bf", pants="#2a2a34",
        shoes="#a3a3b0", shoe_detail="#2f8f5b", skin="#9c6640", cap="#1f6b43", hood=True),
    # Diaz: alto, piel blanca, cabello rizado, camiseta amarilla, bermuda beige.
    "friend_rulos": dict(
        hair="#3a2418", hair_style="curly", shirt="#f2c14e", print="#e07a1f", pants="#c8b28a",
        shoes="#2b2b2b", shoe_detail="#f4f4f4", skin="#f1cfae", shorts=True, tall=True),
    # Gordo: corpulento, camiseta azul amplia, gafas y cabello corto.
    "friend_gafas": dict(
        hair="#2a1d14", hair_style="short", shirt="#2e5fa8", print="#f2c14e", pants="#3a3a46",
        shoes="#f1f1f4", shoe_detail="#2e5fa8", skin="#d9a27a", glasses=True, heavy=True),
}

# Policía ficticio: uniforme verde, chaleco reflectivo y gorra con visera.
POLICE = dict(
    hair="#1b1414", hair_style="short", shirt="#2f5d3a", print="#d8ff3d", pants="#24432c",
    shoes="#15161c", shoe_detail="#15161c", skin="#b77b52", cap="#1f3d28", cap_forward=True, vest=True)

RIM = (170, 200, 255)


# ---------------------------------------------------------------------------
# Lienzo de materiales
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, s=1):
        self.w, self.h, self.s = w, h, s
        self.m = [[None] * w for _ in range(h)]

    def put(self, x, y, mat):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.m[y][x] = mat

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.m[y][x]
        return None

    # Coordenadas lógicas (rig de 32 px) -> píxeles reales con escala s.
    def rect(self, x0, y0, x1, y1, mat):
        s = self.s
        for y in range(int(round(y0 * s)), int(round((y1 + 1) * s))):
            for x in range(int(round(x0 * s)), int(round((x1 + 1) * s))):
                self.put(x, y, mat)

    def px(self, x, y, mat):
        self.rect(x, y, x, y, mat)

    def line(self, p0, p1, mat, width):
        s = self.s
        x0, y0 = p0[0] * s, p0[1] * s
        x1, y1 = p1[0] * s, p1[1] * s
        w = width * s
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        r = w / 2.0
        for i in range(steps + 1):
            t = i / steps
            cx = x0 + (x1 - x0) * t + 0.5 * s
            cy = y0 + (y1 - y0) * t + 0.5 * s
            for yy in range(int(math.floor(cy - r)), int(math.ceil(cy + r))):
                for xx in range(int(math.floor(cx - r)), int(math.ceil(cx + r))):
                    if (xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 <= r * r + 0.3 * s:
                        self.put(xx, yy, mat)

    def poly(self, pts, mat):
        s = self.s
        P = [((x + 0.5) * s, (y + 0.5) * s) for x, y in pts]
        ys = [p[1] for p in P]
        for yy in range(int(min(ys)) - 1, int(max(ys)) + 2):
            cy = yy + 0.5
            xs = []
            for i in range(len(P)):
                ax, ay = P[i]
                bx, by = P[(i + 1) % len(P)]
                if (ay <= cy < by) or (by <= cy < ay):
                    xs.append(ax + (cy - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for xx in range(int(math.floor(xs[k])), int(math.ceil(xs[k + 1]))):
                    if xs[k] <= xx + 0.5 <= xs[k + 1]:
                        self.put(xx, yy, mat)

    def ellipse(self, cx, cy, rx, ry, mat):
        s = self.s
        cx, cy, rx, ry = (cx + 0.5) * s, (cy + 0.5) * s, rx * s, ry * s
        for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((xx + 0.5 - cx) / max(rx, 0.01)) ** 2 + ((yy + 0.5 - cy) / max(ry, 0.01)) ** 2 <= 1.0:
                    self.put(xx, yy, mat)


def render(canvas, palettes, rim=True, flat=()):
    """Colorea el mapa de materiales: luz arriba, sombra a la derecha/abajo,
    contorno selectivo y luz de borde fría a la izquierda."""
    w, h = canvas.w, canvas.h
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    m = canvas.m
    for y in range(h):
        for x in range(w):
            k = m[y][x]
            if k is None:
                continue
            hi, base, sh, _ = palettes[k]
            if k in flat:
                c = base
            else:
                up = canvas.get(x, y - 1)
                right = canvas.get(x + 1, y)
                down = canvas.get(x, y + 1)
                c = base
                if down != k or right != k:
                    c = sh
                if up != k:
                    c = hi
            px[x, y] = c + (255,) if len(c) == 3 else c
    # Línea interior: el brazo delantero se separa del torso con un trazo oscuro.
    front = ("arm_f", "hand_f", "bracelet")
    for y in range(h):
        for x in range(w):
            k = m[y][x]
            if k is None or k in front or k in ("eye", "eyew", "mouth"):
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if canvas.get(x + dx, y + dy) in front:
                    _, _, sh, ol = palettes[k]
                    px[x, y] = mix(sh, ol, 0.55) + (255,)
                    break
    # Contorno selectivo y luz de borde
    out = img.copy()
    opx = out.load()
    for y in range(h):
        for x in range(w):
            if m[y][x] is not None:
                if rim and canvas.get(x - 1, y) is None and y < h * 0.8:
                    r, g, b, a = px[x, y]
                    rr, gg, bb = mix((r, g, b), RIM, 0.32)
                    opx[x, y] = (rr, gg, bb, a)
                continue
            best = None
            for dx, dy in ((0, 1), (-1, 0), (1, 0), (0, -1)):
                k = canvas.get(x + dx, y + dy)
                if k is not None:
                    best = k
                    break
            if best is not None:
                ol = palettes[best][3]
                opx[x, y] = ol + (255,)
    return out


def make_palettes(spec):
    p = {}

    def add(key, color, back=False):
        c = hexc(color) if isinstance(color, str) else color
        hi, base, sh, ol = ramp(c)
        if back:
            hi, base, sh, ol = ramp(tuple(int(v * 0.74) for v in c), cool=0.18)
        p[key] = (hi, base, sh, ol)

    for part in ("skin", "hair", "shirt", "print", "pants", "shoes", "shoe_detail"):
        if spec.get(part) is None:
            continue
        add(part, spec[part])
        add(part + "_b", spec[part], back=True)
    add("arm_f", spec["shirt"])
    add("hand_f", spec["skin"])
    add("arm_b", spec["shirt"], back=True)
    add("hand_b", spec["skin"], back=True)
    add("leg_f", spec["pants"])
    add("leg_b", spec["pants"], back=True)
    add("shin_f", spec["skin"])
    add("shin_b", spec["skin"], back=True)
    if spec.get("backpack"):
        add("backpack", spec["backpack"])
        add("strap", "#2c2c36")
    if spec.get("cap"):
        add("cap", spec["cap"])
        add("visor", tuple(int(v * 0.75) for v in hexc(spec["cap"])))
    if spec.get("rips"):
        add("rips", spec["rips"])
    if spec.get("bracelet"):
        add("bracelet", spec["bracelet"])
    if spec.get("vest"):
        add("vest", spec["print"])
        add("reflect", "#e8ecf2")
    add("belt", "#2a2230")
    add("hood", tuple(int(v * 0.85) for v in hexc(spec["shirt"])))
    p["eye"] = ((22, 16, 24), (22, 16, 24), (22, 16, 24), (12, 8, 16))
    p["eyew"] = ((250, 248, 240), (250, 248, 240), (250, 248, 240), (40, 30, 40))
    p["brow"] = tuple([tuple(int(v * 0.6) for v in hexc(spec["hair"]))] * 3 + [(10, 8, 12)])
    p["mouth"] = ((120, 40, 40), (120, 40, 40), (90, 30, 30), (40, 10, 10))
    p["blush"] = tuple([mix(hexc(spec["skin"]), (220, 90, 90), 0.3)] * 3 + [(60, 30, 30)])
    p["glass"] = ((200, 235, 255), (150, 205, 245), (110, 160, 210), (20, 20, 30))
    p["frame"] = ((40, 40, 52), (24, 24, 32), (16, 16, 22), (8, 8, 12))
    p["skin_sh"] = tuple([ramp(hexc(spec["skin"]))[2]] * 3 + [ramp(hexc(spec["skin"]))[3]])
    return p


# ---------------------------------------------------------------------------
# Poses
# ---------------------------------------------------------------------------

def base_pose():
    return dict(bob=0, lean=0, head_dx=0, head_dy=0,
                arm_f=(10, 15), arm_b=(-10, 15),    # (ángulo del brazo, flexión del codo) en grados
                foot_f=(2, 0), foot_b=(-2, 0),      # (desplazamiento x, elevación)
                face="normal", tint=None, rot=0, crouch=0, squash=0)


def pose_for(anim, i):
    p = base_pose()
    if anim == "idle":
        breath = [0, 0, 1, 1, 1, 0][i]
        p["bob"] = breath
        p["head_dy"] = 0
        p["arm_f"] = (8 + breath * 2, 12)
        p["arm_b"] = (-8 - breath * 2, 12)
        p["foot_f"] = (2, 0)
        p["foot_b"] = (-3, 0)
        p["face"] = "blink" if i == 4 else "normal"
    elif anim in ("walk", "run"):
        n = 8
        t = i / n * math.tau
        s, c = math.sin(t), math.cos(t)
        if anim == "walk":
            amp, lift, swing, elbow = 4.5, 2.5, 30, 20
            p["bob"] = 0 if abs(s) > 0.7 else -1
        else:
            amp, lift, swing, elbow = 6.5, 4.0, 60, 85
            p["lean"] = 2
            p["head_dx"] = 1
            p["bob"] = -1 if abs(s) < 0.75 else 0
        p["foot_f"] = (amp * s, max(0.0, c) * lift)
        p["foot_b"] = (-amp * s, max(0.0, -c) * lift)
        p["arm_f"] = (-swing * s, elbow)
        p["arm_b"] = (swing * s, elbow)
        if anim == "run":
            p["face"] = "determined"
    elif anim == "jump":
        p["bob"] = [-1, -2, -2][i]
        p["foot_f"] = [(3, 3), (3, 6), (2, 5)][i]
        p["foot_b"] = [(-3, 0), (-2, 4), (-3, 3)][i]
        p["arm_f"] = [(-150, 10), (-165, 20), (-140, 40)][i]
        p["arm_b"] = [(150, 20), (130, 30), (110, 40)][i]
        p["face"] = "open"
    elif anim == "fall":
        p["bob"] = -1
        p["foot_f"] = [(3, 2), (3, 3)][i]
        p["foot_b"] = [(-2, 4), (-3, 3)][i]
        p["arm_f"] = [(-120, 30), (-100, 40)][i]
        p["arm_b"] = [(-150, 20), (-135, 30)][i]
        p["face"] = "worried"
    elif anim == "land":
        p["crouch"] = [3, 2, 1][i]
        p["bob"] = p["crouch"]
        p["foot_f"] = [(4, 0), (3, 0), (3, 0)][i]
        p["foot_b"] = [(-4, 0), (-3, 0), (-3, 0)][i]
        p["arm_f"] = [(45, 50), (30, 40), (18, 25)][i]
        p["arm_b"] = [(-40, 40), (-25, 30), (-15, 20)][i]
    elif anim == "hurt":
        p["lean"] = -2
        p["head_dx"] = -1
        p["foot_f"] = (4, 1)
        p["foot_b"] = (-1, 0)
        p["arm_f"] = (-70, 50)
        p["arm_b"] = (-120, 30)
        p["face"] = "hurt"
        p["tint"] = [(255, 255, 255, 0.85), (255, 70, 80, 0.45), None][i]
    elif anim == "interact":
        p["arm_f"] = [(-130, 30), (-160, 10), (-130, 30), (-110, 50)][i]
        p["bob"] = [0, 0, 1, 0][i]
        p["face"] = "talk" if i % 2 == 0 else "smile"
    elif anim == "death":
        p["lean"] = -2
        p["foot_f"] = (4, 2)
        p["foot_b"] = (-1, 3)
        p["arm_f"] = (-150, 20)
        p["arm_b"] = (-110, 20)
        p["face"] = "ko"
        p["rot"] = [0, 25, 70, 120, 165, 180][i]
        if i == 0:
            p["tint"] = (255, 255, 255, 0.7)
    return p


# ---------------------------------------------------------------------------
# Dibujo de un cuadro
# ---------------------------------------------------------------------------

def two_bone(hip, foot, a, b, forward=1.0):
    hx, hy = hip
    fx, fy = foot
    dx, dy = fx - hx, fy - hy
    d = max(0.01, math.hypot(dx, dy))
    d2 = min(d, a + b - 0.05)
    cos_a = max(-1.0, min(1.0, (a * a + d2 * d2 - b * b) / (2 * a * d2)))
    ang = math.acos(cos_a)
    base = math.atan2(dy, dx)
    k1 = (hx + math.cos(base - ang) * a, hy + math.sin(base - ang) * a)
    k2 = (hx + math.cos(base + ang) * a, hy + math.sin(base + ang) * a)
    knee = k1 if (k1[0] - k2[0]) * forward > 0 else k2
    return knee, (hx + dx / d * min(d, a + b), hy + dy / d * min(d, a + b))


def draw_frame(spec, pose, s=1):
    cv = Canvas(FRAME * s, FRAME * s, s)
    tall = spec.get("tall", False)
    heavy = spec.get("heavy", False)
    leg_len = 10.0 if tall else 8.4
    thigh, shin = leg_len * 0.5, leg_len * 0.55
    ground = 29.0
    hip_y = ground - leg_len + pose["bob"]
    if pose["crouch"]:
        hip_y = ground - leg_len + pose["crouch"] + 0.5
    lean = pose["lean"]
    hip = (16.0, hip_y)
    torso_h = 9 if not tall else 10
    torso_top = hip_y - torso_h + 1
    sh_x = 16 + lean
    shoulder = (sh_x, torso_top + 2)
    tw = 5 if heavy else 4  # media anchura del torso

    def leg(foot_off, front):
        fx, lift = foot_off
        foot = (16 + fx, ground - lift)
        knee, foot = two_bone(hip, foot, thigh, shin, 1.0)
        lw = 3.6 if heavy else 3.0
        mat_leg = "leg_f" if front else "leg_b"
        if spec.get("shorts"):
            cv.line(hip, knee, mat_leg, lw)
            cv.line(knee, foot, "shin_f" if front else "shin_b", 2.0)
        else:
            cv.line(hip, knee, mat_leg, lw)
            cv.line(knee, foot, mat_leg, lw - 0.4)
            if spec.get("rips") and front:
                cv.px(knee[0] + 0.5, knee[1], "rips")
        # Tenis: puntera hacia adelante, suela marcada
        sm = "shoes" if front else "shoes_b"
        fx2, fy2 = int(round(foot[0])), int(round(foot[1]))
        cv.rect(fx2 - 1, fy2, fx2 + 2, fy2 + 1, sm)
        cv.px(fx2 + 3, fy2 + 1, sm)
        cv.px(fx2, fy2, "shoe_detail" if front else "shoe_detail_b")
        cv.rect(fx2 - 1, fy2 + 2, fx2 + 3, fy2 + 2, "belt" if front else "belt")
        return knee

    def arm(angles, front):
        a1, bend = angles
        r1 = math.radians(a1)
        up_len, fore_len = 3.6, 3.8
        sx, sy = shoulder[0] - (0 if front else 1), shoulder[1] + 0.5
        elbow = (sx + math.sin(r1) * up_len, sy + math.cos(r1) * up_len)
        r2 = math.radians(a1 + bend)
        hand = (elbow[0] + math.sin(r2) * fore_len, elbow[1] + math.cos(r2) * fore_len)
        cv.line((sx, sy), elbow, "arm_f" if front else "arm_b", 3.0 if not heavy else 3.4)
        cv.line(elbow, hand, "hand_f" if front else "hand_b", 2.0)
        if front and spec.get("bracelet"):
            wx = elbow[0] + math.sin(r2) * 1.8
            wy = elbow[1] + math.cos(r2) * 1.8
            cv.px(wx, wy, "bracelet")
        # puño
        cv.ellipse(hand[0], hand[1], 1.1, 1.1, "hand_f" if front else "hand_b")

    # --- capas traseras ---
    arm(pose["arm_b"], False)
    leg(pose["foot_b"], False)
    if spec.get("backpack"):
        bx = sh_x - tw - 3
        cv.rect(bx, torso_top + 1, bx + 3, torso_top + 8, "backpack")
        cv.rect(bx + 1, torso_top + 5, bx + 2, torso_top + 6, "strap")
    leg(pose["foot_f"], True)

    # --- torso ---
    top_l, top_r = sh_x - tw, sh_x + tw - 1
    bot_l, bot_r = 16 - tw, 16 + tw - 1
    pts = [(top_l + 1, torso_top), (top_r - 1, torso_top), (top_r, torso_top + 1),
           (bot_r + (1 if heavy else 0), hip_y - 2), (bot_r, hip_y), (bot_l, hip_y), (bot_l - (0 if not heavy else 1), hip_y - 2),
           (top_l, torso_top + 1)]
    cv.poly(pts, "shirt")
    if heavy:  # barriga
        cv.ellipse(bot_r - 1, hip_y - 3, 2.2, 2.6, "shirt")
    if spec.get("hood"):
        cv.rect(top_l, torso_top, top_l + 2, torso_top + 1, "hood")
        cv.px(top_r - 1, torso_top + 3, "print")
        cv.px(top_r - 1, torso_top + 4, "print")
    # Cinturón / borde del pantalón
    cv.rect(bot_l, hip_y - 1, bot_r, hip_y, "leg_f" if not spec.get("shorts") else "leg_f")
    cv.rect(bot_l, hip_y - 1, bot_r, hip_y - 1, "belt")
    if spec.get("vest"):
        cv.rect(top_l + 1, torso_top + 1, top_r - 1, hip_y - 3, "vest")
        cv.rect(top_l + 1, torso_top + 5, top_r - 1, torso_top + 5, "reflect")
    elif not spec.get("hood"):
        # estampado en el pecho
        cx = sh_x + 1
        cv.rect(cx, torso_top + 3, cx + 2, torso_top + 5, "print")
        cv.px(cx + 1, torso_top + 4, "shirt")
    if spec.get("backpack"):
        cv.line((top_l + 1, torso_top), (bot_l + 1, hip_y - 2), "strap", 1.0)

    # --- cabeza ---
    hx = 12 + lean + pose["head_dx"] + (0 if not heavy else 0)
    hy = torso_top - 8 + pose["head_dy"]
    # cuello
    cv.rect(sh_x - 1, torso_top - 1, sh_x + 1, torso_top, "skin_sh")
    cv.poly([(hx, hy + 1), (hx + 1, hy), (hx + 7, hy), (hx + 8, hy + 1), (hx + 8, hy + 6), (hx + 7, hy + 8),
             (hx + 2, hy + 8), (hx, hy + 6)], "skin")
    if heavy:
        cv.rect(hx + 1, hy + 7, hx + 7, hy + 8, "skin")
        cv.rect(hx + 3, hy + 8, hx + 6, hy + 8, "skin_sh")
    # oreja
    cv.rect(hx + 3, hy + 4, hx + 3, hy + 5, "skin_sh")
    face = pose["face"]
    ex, ey = hx + 6, hy + 3
    # ojos y cejas
    if face == "blink":
        cv.rect(ex, ey + 1, ex + 1, ey + 1, "eye")
    elif face in ("hurt", "ko"):
        cv.px(ex, ey, "eye")
        cv.px(ex + 1, ey + 1, "eye")
        cv.px(ex, ey + 2, "eye")
    else:
        if s >= 2:
            cv.rect(ex - 0.5, ey, ex + 1, ey + 1.5, "eyew")
            cv.rect(ex + 0.5, ey + 0.5, ex + 1, ey + 1.5, "eye")
        else:
            cv.rect(ex, ey, ex, ey + 1, "eye")
    brow_y = ey - 1
    if face == "determined":
        cv.line((ex - 1, brow_y), (ex + 1, brow_y + 0.6), "brow", 1.0)
    elif face == "worried":
        cv.line((ex - 1, brow_y + 0.6), (ex + 1, brow_y - 0.2), "brow", 1.0)
    elif face not in ("hurt", "ko"):
        cv.rect(ex - 1, brow_y, ex + 1, brow_y, "brow")
    # boca
    my = hy + 6
    if face in ("open", "hurt", "talk", "ko", "worried"):
        cv.rect(hx + 6, my, hx + 7, my + (1 if face != "worried" else 0), "mouth")
    elif face == "smile":
        cv.rect(hx + 6, my, hx + 7, my, "mouth")
    else:
        cv.px(hx + 7, my, "skin_sh")
    if s >= 2 and face in ("normal", "smile", "talk"):
        cv.px(hx + 5, hy + 5, "blush")
    # cabello
    hair_style = spec["hair_style"]
    if hair_style == "short":
        cv.poly([(hx - 1, hy + 1), (hx + 1, hy - 1), (hx + 7, hy - 1), (hx + 8, hy), (hx + 8, hy + 1),
                 (hx + 6, hy + 2), (hx + 4, hy + 2), (hx + 3, hy + 3), (hx + 2, hy + 6), (hx, hy + 6), (hx - 1, hy + 3)], "hair")
        cv.px(hx + 7, hy + 2, "hair")
    elif hair_style == "curly":
        for (cx, cy, r) in [(0, 0, 2.0), (2.5, -1.5, 2.0), (5.0, -1.6, 2.0), (7.4, -0.4, 1.7), (-0.4, 2.6, 1.8),
                            (0.6, 5.0, 1.5), (8.2, 1.6, 1.0)]:
            cv.ellipse(hx + cx, hy + cy, r, r, "hair")
    # gorra
    if spec.get("cap"):
        cv.poly([(hx - 1, hy + 1), (hx + 1, hy - 2), (hx + 7, hy - 2), (hx + 8, hy), (hx + 8, hy + 1)], "cap")
        if spec.get("cap_forward"):
            cv.rect(hx + 7, hy + 1, hx + 10, hy + 1, "visor")
            cv.px(hx + 4, hy - 1, "bracelet" if "bracelet" in spec else "visor")
        else:
            cv.rect(hx - 3, hy + 1, hx, hy + 1, "visor")
    if spec.get("glasses"):
        cv.rect(hx + 5, ey, hx + 8, ey + 1, "glass")
        cv.rect(hx + 3, ey, hx + 4, ey, "frame")
        cv.rect(hx + 5, ey - 0.0, hx + 8, ey - 0.0, "frame")

    # --- brazo delantero ---
    arm(pose["arm_f"], True)
    return cv


def frame_image(spec, pose, s=1, palettes=None):
    pal = palettes or make_palettes(spec)
    cv = draw_frame(spec, pose, s)
    img = render(cv, pal, flat=("eye", "eyew", "mouth", "blush", "brow", "frame"))
    if pose["tint"] is not None:
        tr, tg, tb, k = pose["tint"]
        p = img.load()
        for y in range(img.height):
            for x in range(img.width):
                r, g, b, a = p[x, y]
                if a:
                    p[x, y] = (int(r + (tr - r) * k), int(g + (tg - g) * k), int(b + (tb - b) * k), a)
    if pose["rot"]:
        # Gira alrededor de la cadera (cuadro de muerte: voltereta hacia atrás).
        img = img.rotate(pose["rot"], resample=Image.NEAREST, center=(16 * s, 21 * s))
    return img


def make_sheet(spec):
    pal = make_palettes(spec)
    sheet = Image.new("RGBA", (FRAME * COLS, FRAME * len(ANIMS)), (0, 0, 0, 0))
    for row, (anim, count, _fps, _loop) in enumerate(ANIMS):
        for i in range(count):
            sheet.paste(frame_image(spec, pose_for(anim, i), 1, pal), (i * FRAME, row * FRAME))
    return sheet


def make_portrait(spec):
    """Retrato 80x80 con el doble de detalle (ojos con brillo, rubor)."""
    pal = make_palettes(spec)
    pose = pose_for("idle", 0)
    pose["face"] = "smile"
    big = frame_image(spec, pose, 2, pal)
    # Encuadre: cabeza y hombros.
    top = 0 if spec.get("tall") else 2 * 2
    crop = big.crop((12, top, 52, top + 40))
    portrait = crop.resize((80, 80), Image.NEAREST)
    return portrait


def generate(path_fn):
    for name, spec in CHARACTERS.items():
        make_sheet(spec).save(path_fn("characters", name + ".png"))
        make_portrait(spec).save(path_fn("characters", name + "_portrait.png"))
    # Policía: fila 0 = caminar (8 cuadros), fila 1 = alto/hablar (4 cuadros)
    pal = make_palettes(POLICE)
    sheet = Image.new("RGBA", (FRAME * 8, FRAME * 2), (0, 0, 0, 0))
    for i in range(8):
        sheet.paste(frame_image(POLICE, pose_for("walk", i), 1, pal), (i * FRAME, 0))
    for i in range(4):
        pose = pose_for("interact", i)
        pose["face"] = "talk"
        sheet.paste(frame_image(POLICE, pose, 1, pal), (i * FRAME, FRAME))
    sheet.save(path_fn("sprites", "police.png"))
    return pal
