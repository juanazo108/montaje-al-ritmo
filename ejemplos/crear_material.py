"""Crea el material libre de los ejemplos: fotos de mentira, cartas, un sujeto con su máscara, un vídeo corto,
una batería sintetizada, un silbato y, para las escenas, azulejos, cartas de mosaico y banderines recortados. Todo sale de este código, así que no tiene derechos de nadie.

    python ejemplos/crear_material.py
"""
import os, subprocess
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__)); M = os.path.join(AQUI, 'material'); os.makedirs(M, exist_ok=True)
FUENTE = os.path.join(AQUI, '..', 'fuentes', 'ArchivoBlack-Regular.ttf')
rng = np.random.default_rng(3)
SR = 44100
# la paleta de todos los ejemplos: crema, verde oliva, naranja, azul petróleo, mostaza y un marrón casi negro
CREMA, OLIVA, NARANJA, PETROLEO, MOSTAZA, TINTA = (241, 233, 214), (107, 122, 58), (224, 118, 43), (31, 92, 99), (214, 165, 42), (43, 38, 32)


def degradado(w, h, c1, c2):
    t = np.linspace(0, 1, h)[:, None, None]
    return Image.fromarray((np.array(c1) * (1 - t) + np.array(c2) * t).repeat(w, axis=1).astype(np.uint8))


def escena(nombre, cielo, suelo, sol):
    """Un paisaje abstracto: cielo en degradado, un sol, montañas y un suelo con rayas."""
    w, h = 1200, 1600; im = degradado(w, h, cielo[0], cielo[1]); d = ImageDraw.Draw(im)
    d.ellipse([w * 0.55, h * 0.12, w * 0.85, h * 0.12 + w * 0.3], fill=sol)
    for k, c in enumerate([(48, 52, 40), (36, 38, 30)]):
        pts = [(0, h * 0.55)] + [(x, h * (0.42 + 0.08 * k) + int(rng.integers(-80, 80))) for x in range(0, w + 150, 150)] + [(w, h * 0.62), (w, h), (0, h)]
        d.polygon(pts, fill=c)
    for k in range(10):
        y = int(h * 0.62 + k * 70); d.rectangle([0, y, w, y + 35], fill=suelo if k % 2 else tuple(max(0, v - 30) for v in suelo))
    im.save(os.path.join(M, nombre))


def carta(nombre, fondo, numero, rotulo):
    w, h = 900, 1100; im = Image.new('RGB', (w, h), fondo); d = ImageDraw.Draw(im)
    d.text((w // 2, h * 0.42), numero, font=ImageFont.truetype(FUENTE, 420), fill=CREMA, anchor='mm')
    d.text((w // 2, h * 0.82), rotulo, font=ImageFont.truetype(FUENTE, 90), fill=CREMA, anchor='mm')
    im.save(os.path.join(M, nombre))


def sujeto():
    """Una figura (cabeza y hombros) sobre un fondo, y su máscara: para el texto detrás del sujeto."""
    w, h = 1080, 1920; im = degradado(w, h, MOSTAZA, NARANJA); m = Image.new('L', (w, h), 0)
    for capa, color in [(im, TINTA), (m, 255)]:
        d = ImageDraw.Draw(capa)
        d.ellipse([340, 700, 740, 1100], fill=color); d.rounded_rectangle([180, 1050, 900, 1920], radius=260, fill=color)
    im.save(os.path.join(M, 'sujeto.jpg')); m.save(os.path.join(M, 'sujeto-mascara.png'))


def video():
    """3 s de vídeo vertical: un círculo que da vueltas sobre un degradado."""
    w, h, fps = 1080, 1920, 30; base = np.asarray(degradado(w, h, PETROLEO, (14, 40, 44)))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', os.path.join(M, 'clip.mp4')], stdin=subprocess.PIPE)
    for i in range(3 * fps):
        im = Image.fromarray(base.copy()); d = ImageDraw.Draw(im); a = i / fps * 2.2
        x, y = w / 2 + 300 * np.cos(a), 1250 + 300 * np.sin(a); d.ellipse([x - 140, y - 140, x + 140, y + 140], fill=MOSTAZA)
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()


def bombo():
    t = np.arange(int(0.35 * SR)) / SR; f = 120 * np.exp(-t * 18) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def caja():
    t = np.arange(int(0.22 * SR)) / SR
    return (rng.standard_normal(len(t)) * 0.7 + np.sin(2 * np.pi * 190 * t) * 0.5) * np.exp(-t * 22)


def charles(largo=0.05):
    t = np.arange(int(largo * SR)) / SR; n = np.diff(rng.standard_normal(len(t)), prepend=0)
    return n * np.exp(-t * (60 if largo < 0.1 else 2.5)) * 0.35


def bateria():
    """16 s a 120 ppm: 2 s solo con charles (arranque suave), entrada con bombo y caja, un parón en el 7,
    un redoble y un golpe final con platillo que se apaga."""
    dur = 16.0; out = np.zeros(int(dur * SR)); pulso = 0.5

    def pon(s, t, g=1.0):
        i = int(t * SR); n = min(len(s), len(out) - i)
        if n > 0: out[i:i + n] += s[:n] * g
    for k in range(int(dur / (pulso / 2))):
        t = k * pulso / 2
        if t >= 13.0: break
        if 7.0 <= t < 8.0: continue                          # el parón
        pon(charles(), t, 0.6 if t < 2 else 0.8)
        if t >= 2.0 and k % 4 == 0: pon(bombo(), t, 1.0)
        if t >= 2.0 and k % 4 == 2: pon(caja(), t, 0.8)
        if t >= 2.0 and k % 8 == 7: pon(bombo(), t, 0.7)
    for k in range(8): pon(caja(), 13.0 + k * pulso / 4, 0.5 + 0.06 * k)   # redoble
    pon(bombo(), 14.0, 1.2); pon(charles(2.5), 14.0, 1.5)                 # golpe final con platillo
    out /= np.abs(out).max() * 1.1
    sf.write(os.path.join(M, 'bateria.wav'), np.stack([out, out]).T, SR)


def silbato():
    t = np.arange(int(0.6 * SR)) / SR; f = 2800 + 120 * np.sin(2 * np.pi * 35 * t)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t * 40) * np.minimum(1, (0.6 - t) * 20) * 0.5
    sf.write(os.path.join(M, 'silbato.wav'), np.stack([s, s]).T, SR)


def azulejo(nombre, tinta, acento):
    """Un azulejo geométrico: cuartos de círculo en las esquinas (al juntar azulejos forman círculos),
    un rombo con un cuadrado dentro y cuatro puntos, sobre crema."""
    w = 400; im = Image.new('RGB', (w, w), CREMA); d = ImageDraw.Draw(im); c = w / 2
    for k in range(4):
        x, y = (k % 2) * w, (k // 2) * w
        d.ellipse([x - 120, y - 120, x + 120, y + 120], fill=tinta); d.ellipse([x - 70, y - 70, x + 70, y + 70], fill=CREMA)
        d.ellipse([x - 34, y - 34, x + 34, y + 34], fill=acento)
    d.polygon([(c, c - 120), (c + 120, c), (c, c + 120), (c - 120, c)], fill=acento)
    d.rectangle([c - 44, c - 44, c + 44, c + 44], fill=tinta)
    for a, b in [(c, 34), (c, w - 34), (34, c), (w - 34, c)]:
        d.ellipse([a - 14, b - 14, a + 14, b + 14], fill=tinta)
    im.save(os.path.join(M, nombre))


def carta_mosaico(nombre, k):
    """Una carta pequeña para el mosaico: un degradado, una forma y un número. Fotos de mentira."""
    paletas = [(TINTA, PETROLEO), (TINTA, OLIVA), (TINTA, NARANJA), (TINTA, MOSTAZA), (PETROLEO, OLIVA), (OLIVA, MOSTAZA)]
    a, b = paletas[k % len(paletas)]; w = 400; im = degradado(w, w, a, b); d = ImageDraw.Draw(im)
    forma = k % 3
    if forma == 0: d.ellipse([110, 70, 290, 250], fill=CREMA)
    elif forma == 1: d.polygon([(200, 60), (320, 260), (80, 260)], fill=CREMA)
    else: d.rectangle([100, 90, 300, 250], fill=CREMA)
    d.text((w // 2, 330), f'{k + 1:02d}', font=ImageFont.truetype(FUENTE, 70), fill=CREMA, anchor='mm')
    im.save(os.path.join(M, nombre))


def banderin(nombre, color, raya):
    """Un banderín recortado (PNG con transparencia): así se usan recortes en «escenario»."""
    w, h = 300, 380; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(10, 10), (w - 10, 10), (w // 2, h - 10)], fill=color + (255,))
    d.polygon([(10, 10), (w - 10, 10), (w - 30, 60), (30, 60)], fill=raya + (255,))
    im.save(os.path.join(M, nombre))


if __name__ == '__main__':
    escena('paisaje-1.jpg', [PETROLEO, NARANJA], OLIVA, CREMA)
    escena('paisaje-2.jpg', [(14, 40, 44), PETROLEO], MOSTAZA, CREMA)
    escena('paisaje-3.jpg', [(150, 190, 180), CREMA], NARANJA, (255, 248, 230))
    for k, (c, n, r) in enumerate([(NARANJA, '1', 'UNO'), (PETROLEO, '2', 'DOS'), (MOSTAZA, '3', 'TRES'),
                                   (OLIVA, '4', 'CUATRO'), ((150, 80, 40), '5', 'CINCO'), (TINTA, '6', 'SEIS')]):
        carta(f'carta-{k + 1}.png', c, n, r)
    escena('paisaje-4.jpg', [MOSTAZA, NARANJA], PETROLEO, CREMA)
    sujeto(); video(); bateria(); silbato()
    for k, (c, a) in enumerate([(PETROLEO, MOSTAZA), (OLIVA, NARANJA), (PETROLEO, NARANJA)]):
        azulejo(f'azulejo-{k + 1}.png', c, a)
    for k in range(12):
        carta_mosaico(f'mosaico-{k + 1:02d}.png', k)
    for k, (c, r) in enumerate([(NARANJA, PETROLEO), (MOSTAZA, OLIVA), (CREMA, NARANJA)]):
        banderin(f'banderin-{k + 1}.png', c, r)
    print('material creado en', M)
