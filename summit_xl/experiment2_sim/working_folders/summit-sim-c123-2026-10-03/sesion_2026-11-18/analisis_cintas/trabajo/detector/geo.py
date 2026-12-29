"""Geometria comun: (1) rectas de las cintas sacadas de una foto con el MISMO codigo del detector;
(2) formulas del detector aplicadas a rectas con parametros supuestos (f, cx, cy, alabeo, W);
(3) modelo directo (camara estenopeica con cabeceo, guinada, alabeo y distorsion radial k1) para sintetizar."""
import math, os, sys
import numpy as np
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "datos")
sys.path.insert(0, D)
import detecta_carril as dc

def rectas_foto(ruta):
    """Repite _analiza hasta tener las dos rectas; devuelve [(s,b,Q)] ordenadas izq/der y (H,Wd)."""
    im = Image.open(ruta).convert("RGB")
    if im.size[0] != 1280:
        im = im.resize((1280, int(round(im.size[1] * 1280.0 / im.size[0]))))
    rgb = np.asarray(im); H, Wd = rgb.shape[:2]
    m = dc.candidatos(rgb); ys, xs = np.nonzero(m)
    P = np.stack([xs, ys], 1).astype(float)
    if len(P) > 9000:
        P = P[np.random.default_rng(0).choice(len(P), 9000, replace=False)]
    rng = np.random.default_rng(1); rectas = []; resto = P
    for _ in range(4):
        r = dc.ransac_recta(resto, rng)
        if r is None: break
        ok, c, d = r
        Q = resto[ok]; largo = float(np.ptp(Q @ d)); nrm = np.array([-d[1], d[0]])
        resto = resto[np.abs((resto - c) @ nrm) > 9.0]
        if len(Q) >= 120 and largo >= 110 and abs(d[1]) > 0.15:
            rectas.append((c, d, Q, largo))
        if len(rectas) == 2: break
    if len(rectas) < 2: return None, (H, Wd)
    L = []
    for c, d, Q, largo in rectas:
        if d[1] < 0: d = -d
        s = d[0] / d[1]; b = c[0] - s * c[1]
        L.append((s, b, Q))
    L.sort(key=lambda r: r[0] * (H - 1.0) + r[1])
    return L, (H, Wd)

def formulas(sL, bL, sR, bR, f=1200.0, W=0.78, cx=640.0, cy=360.0, roll_deg=0.0):
    """Las formulas del detector. roll_deg: alabeo que se CORRIGE (gira las rectas -roll en torno a (cx,cy))
    antes de aplicar las formulas; 0 = el detector tal cual."""
    if roll_deg:
        a = math.radians(-roll_deg); ca, sa = math.cos(a), math.sin(a)
        out = []
        for s, b in ((sL, bL), (sR, bR)):
            p = []
            for v in (0.0, 720.0):
                u = s * v + b; du, dv = u - cx, v - cy
                p.append((cx + ca * du - sa * dv, cy + sa * du + ca * dv))
            s2 = (p[1][0] - p[0][0]) / (p[1][1] - p[0][1]); out.append((s2, p[0][0] - s2 * p[0][1]))
        (sL, bL), (sR, bR) = out
    v0 = (bR - bL) / (sL - sR); u0 = sL * v0 + bL
    th = math.atan((cy - v0) / f); psi = math.atan((u0 - cx) * math.cos(th) / f)
    den = sR - sL
    c = W * (sL + sR + 2.0 * math.tan(psi) * math.sin(th)) / (2.0 * den)
    h = W * math.cos(th) / (math.cos(psi) * den)
    return dict(u0=u0, v0=v0, th=math.degrees(th), giro=math.degrees(psi), lat=c, h=h)

def proyecta(P, yc, h, psi_deg, th_deg, roll_deg=0.0, f=1200.0, cx=640.0, cy=360.0, k1=0.0):
    """P: puntos (X adelante, Y izquierda, Z arriba) en el marco del carril. Camara en (0, yc, h),
    girada psi a la IZQUIERDA del eje, cabeceo th hacia abajo, alabeo roll (horario visto desde atras)."""
    ps, th, ro = map(math.radians, (psi_deg, th_deg, roll_deg))
    fwd = np.array([math.cos(ps) * math.cos(th), math.sin(ps) * math.cos(th), -math.sin(th)])
    right = np.array([math.sin(ps), -math.cos(ps), 0.0])
    down = np.cross(fwd, right)
    r2 = math.cos(ro) * right + math.sin(ro) * down; d2 = -math.sin(ro) * right + math.cos(ro) * down
    Q = np.asarray(P, float) - np.array([0.0, yc, h])
    x, y, z = Q @ r2, Q @ d2, Q @ fwd
    xn, yn = x / z, y / z
    r_2 = xn * xn + yn * yn; g = 1.0 + k1 * r_2
    return np.stack([cx + f * xn * g, cy + f * yn * g], 1)

def cintas_sint(yc, h, psi_deg, th_deg, W=0.78, X0=1.3, L=1.0, n=60, **kw):
    """Rectas (s,b) ajustadas por minimos cuadrados a los puntos proyectados de las dos cintas."""
    out = []
    for Y in (+W / 2, -W / 2):                      # izquierda, derecha
        X = np.linspace(X0, X0 + L, n); P = np.stack([X, np.full(n, Y), np.zeros(n)], 1)
        uv = proyecta(P, yc, h, psi_deg, th_deg, **kw)
        A = np.stack([uv[:, 1], np.ones(n)], 1); s, b = np.linalg.lstsq(A, uv[:, 0], rcond=None)[0]
        out.append((s, b))
    out.sort(key=lambda r: r[0] * 719.0 + r[1])
    return out
