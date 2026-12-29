import numpy as np
from PIL import Image, ImageDraw, ImageFont
# 24-nov-2026 · dibujo sobre el mapa del robot de dónde y cómo medir el paso sofá–caja camino de B
M = "/home/ros/summit_sesiones/prep_20261124_ajuste/principal/mapa_robot/rbk_2026_09_17_16_23_20.png"
im = np.array(Image.open(M).convert("L")); H, W = im.shape; res = 0.05; ox, oy = -3.16, -8.69
x0, x1, y0, y1 = -0.2, 3.2, -6.6, -2.9; K = 14


def px(x, y):
    return ((x - x0) / res * K, (y1 - y) / res * K)


c0 = int((x0 - ox) / res); c1 = int((x1 - ox) / res); r0 = H - 1 - int((y1 - oy) / res); r1 = H - 1 - int((y0 - oy) / res)
sub = im[r0:r1 + 1, c0:c1 + 1]
rgb = np.zeros(sub.shape + (3,), np.uint8)
rgb[sub > 250] = (255, 255, 255); rgb[sub < 100] = (40, 40, 40); rgb[(sub >= 100) & (sub <= 250)] = (205, 205, 205)
img = Image.fromarray(rgb).resize((sub.shape[1] * K, sub.shape[0] * K), Image.NEAREST); d = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
except Exception:
    f = fs = ImageFont.load_default()


def flecha(a, b, col, w=5):
    d.line([px(*a), px(*b)], fill=col, width=w)
    for p in (a, b):
        x, y = px(*p); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=col)


# robot en la salida (huella 0,72 x 0,61) y su camino hacia B
cx, cy = 1.79, -3.17; hx, hy = 0.3065, 0.361
d.rectangle([px(cx - hx, cy + hy), px(cx + hx, cy - hy)], outline=(0, 120, 255), width=4)
d.text(px(cx + 0.36, cy + 0.1), "robot start", font=fs, fill=(0, 120, 255))
d.line([px(1.75, -3.55), px(1.7, -4.9)], fill=(0, 120, 255), width=3)
d.line([px(1.65, -5.0), px(0.45, -6.0)], fill=(0, 120, 255), width=3)
xB, yB = px(0.362, -6.076); d.ellipse([xB - 12, yB - 12, xB + 12, yB + 12], outline=(0, 120, 255), width=5)
d.text((xB + 16, yB - 12), "B", font=f, fill=(0, 120, 255))
# la puerta
d.line([px(1.40, -4.27), px(2.15, -4.27)], fill=(0, 170, 0), width=6)
d.text(px(2.3, -4.1), "DOOR (door line)", font=f, fill=(0, 140, 0))
# medida 1: la recta más corta entre las dos esquinas del paso
A = (1.00, -5.17); S = (1.80, -5.35)
flecha(A, S, (220, 0, 0))
d.text(px(0.0, -5.6), "1) WIDTH: shortest straight line,\n    sofa corner to box corner (diagonal is fine)", font=f, fill=(220, 0, 0))
d.text(px(-0.15, -4.85), "sofa", font=f, fill=(150, 0, 0))
d.text(px(1.95, -5.6), "cardboard\nboxes", font=f, fill=(150, 0, 0))
# medida 2: de la línea de la puerta a la línea entre las dos esquinas, en la dirección en que avanza el robot
flecha((1.775, -4.27), (1.40, -5.26), (230, 120, 0))
d.text(px(2.3, -4.6), "2) DISTANCE:\nfrom the MIDDLE of the\ndoor line to the MIDDLE\nof the red line\n(straight line)", font=fs, fill=(200, 90, 0))
d.text((10, 8), "Robot map (17 Sep) · dark = wall/obstacle · grey = unknown · 1 small square = 5 cm", font=fs, fill=(0, 0, 0))
img.save("/home/ros/summit_sesiones/robot_b1_prueba/medir_paso_sofa_caja.png"); print(img.size)
