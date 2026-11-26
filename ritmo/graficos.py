"""Letras y piezas gráficas: carteles palabra a palabra, cartas para la cascada, fotos que cubren el cuadro."""
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BLANCO = (255, 255, 255, 255)


class Tipografia:
    """Una tipografía .ttf/.otf. `mayuscula` es la altura de la H respecto al cuerpo (se mide sola)."""
    def __init__(self, ruta):
        self.ruta = str(ruta)
        h = self.fuente(1000).getbbox('H'); self.mayuscula = (h[3] - h[1]) / 1000

    @lru_cache(maxsize=None)
    def fuente(self, n):
        return ImageFont.truetype(self.ruta, int(n))

    def ancho(self, s, n):
        b = self.fuente(n).getbbox(s); return b[2] - b[0]

    def cap(self, n):
        b = self.fuente(n).getbbox('H'); return b[3] - b[1]

    def talla_para(self, s, ancho, tope):
        """El cuerpo más grande (hasta `tope`) con el que `s` cabe en `ancho`."""
        n = int(tope)
        while n > 12 and self.ancho(s, n) > ancho: n -= 2
        return n

    @lru_cache(maxsize=4096)
    def palabra(self, s, n, color=BLANCO):
        """Imagen RGBA de la palabra y el hueco que hay sobre la línea de mayúsculas (acentos)."""
        f = self.fuente(n); b = f.getbbox(s); h = f.getbbox('H')
        arriba = min(b[1], h[1]); abajo = max(b[3], h[3])
        im = Image.new('RGBA', (b[2] - b[0] + 4, abajo - arriba + 4), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((2 - b[0], 2 - arriba), s, font=f, fill=color)
        return im, h[1] - arriba


def limpio(w):
    """«AZUL#2» → «AZUL»: el sufijo distingue la misma palabra dicha dos veces."""
    return w.split('#')[0]


class Cartel:
    """Unas pocas palabras en una caja, que entran cada una en su momento y se QUEDAN, como un cartel que se arma.
    lineas: [[(palabra, t), ...], ...]. Cada línea llena el ancho de la caja hasta su tope de tamaño;
    si no caben de alto, se encoge todo por igual. Cada palabra está en su sitio final desde el principio."""
    def __init__(self, tipo, lineas, caja, topes=420, alinea='centro', vert='centro', interlinea=0.18, medir_como=None):
        x0, y0, x1, y1 = caja; mc = medir_como or {}
        topes = topes if isinstance(topes, (list, tuple)) else [topes] * len(lineas)
        tallas = [tipo.talla_para(' '.join(mc.get(limpio(w), limpio(w)) for w, _ in L), x1 - x0, tp) for L, tp in zip(lineas, topes)]
        def tinta(L, n):          # lo que sobresale de la línea de mayúsculas: tildes y «¿» por arriba, colas por abajo
            arriba = max(tipo.palabra(limpio(w), n)[1] for w, _ in L)
            abajo = max(tipo.palabra(limpio(w), n)[0].height - 4 - tipo.palabra(limpio(w), n)[1] - tipo.cap(n) for w, _ in L)
            return max(0, arriba), max(0, abajo)

        def huecos(ts):           # separación entre cada línea y la anterior, para que nunca se pisen
            return [tinta(lineas[k - 1], ts[k - 1])[1] + int(tipo.cap(ts[k]) * interlinea) + tinta(lineas[k], ts[k])[0] for k in range(1, len(ts))]
        alto = lambda ts: sum(tipo.cap(n) for n in ts) + sum(huecos(ts))
        while alto(tallas) > (y1 - y0) and max(tallas) > 12: tallas = [int(n * 0.95) for n in tallas]
        y = y0 + {'arriba': 0, 'centro': (y1 - y0 - alto(tallas)) // 2, 'abajo': y1 - y0 - alto(tallas)}[vert]
        y += tinta(lineas[0], tallas[0])[0] if vert == 'arriba' else 0
        self.items = []; self.tipo = tipo; hs = huecos(tallas)
        for k, (L, n) in enumerate(zip(lineas, tallas)):
            if k: y += hs[k - 1]
            sp = tipo.ancho('A A', n) - tipo.ancho('AA', n)
            wl = sum(tipo.ancho(limpio(w), n) for w, _ in L) + sp * (len(L) - 1)
            x = {'izq': x0, 'centro': x0 + (x1 - x0 - wl) // 2, 'der': x1 - wl}[alinea]
            for w, t in L:
                self.items.append((limpio(w), n, x, y, t)); x += tipo.ancho(limpio(w), n) + sp
            y += tipo.cap(n)

    def pinta(self, F, t):
        for w, n, x, y, t0 in self.items:
            if t < t0: continue
            im, hueco = self.tipo.palabra(w, n); F.paste(im, (x - 2, y - hueco - 2), im)


def cubre(im, w, h, cx=0.5, cy=0.5, zoom=1.0):
    """Escala y recorta una imagen para que cubra w×h (como object-fit: cover)."""
    s = max(w / im.width, h / im.height) * zoom
    r = im.resize((max(w, int(im.width * s + 0.5)), max(h, int(im.height * s + 0.5))), Image.LANCZOS)
    x = int((r.width - w) * cx); y = int((r.height - h) * cy)
    return r.crop((x, y, x + w, y + h))


def oscurece_arriba(im, hasta, fundido=260):
    """Funde a negro la parte de arriba de una foto: una zona limpia para poner letras encima."""
    a = np.asarray(im.convert('RGB'), np.float32)
    g = np.clip((np.arange(im.height) - hasta) / fundido, 0, 1)[:, None, None]
    return Image.fromarray((a * g).astype(np.uint8))


def carta(im, ancho_max, alto_max, giro=0.0, radio=22, filo=70, sombra=0.62):
    """Una imagen convertida en carta: esquinas redondeadas, filo claro, giro leve y sombra corta.
    Devuelve RGBA con margen para la sombra."""
    s = min(ancho_max / im.width, alto_max / im.height)
    im = im.convert('RGB').resize((int(im.width * s), int(im.height * s)), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=radio, fill=255)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=radio, outline=(255, 255, 255, filo), width=3)
    im.putalpha(m); im = im.rotate(giro, resample=Image.BICUBIC, expand=True)
    out = Image.new('RGBA', (im.width + 60, im.height + 60), (0, 0, 0, 0))
    out.paste((0, 0, 0, 255), (40, 44), im.split()[3].point(lambda v: int(v * sombra)))
    out = out.filter(ImageFilter.GaussianBlur(9)); out.alpha_composite(im, (30, 30))
    return out
