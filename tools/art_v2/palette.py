"""Colores y rampas de sombreado compartidas por el arte de la versión 2.0."""


def hexc(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def clamp(v):
    return max(0, min(255, int(round(v))))


def mix(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ramp(c, cool=0.12):
    """Tres tonos y contorno con desplazamiento de matiz: las luces van hacia el
    amarillo cálido y las sombras hacia el violeta frío (técnica de pixel art)."""
    c = c[:3]
    hi = mix(tuple(clamp(v * 1.22 + 10) for v in c), (255, 240, 200), 0.12)
    sh = mix(tuple(clamp(v * 0.7) for v in c), (40, 30, 90), cool)
    ol = mix(tuple(clamp(v * 0.32) for v in c), (16, 10, 30), 0.45)
    return hi, c, sh, ol


def rgba(c, a=255):
    return (c[0], c[1], c[2], a)
