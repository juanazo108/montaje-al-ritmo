"""Escenas de papel: cuatro técnicas de escena completa, con aspecto de recortes de papel.

    tiras       una foto partida en tiras verticales que saltan sobre un fondo de rayas vivo; al final caen al agua
    anillos     anillos que giran con texto pintado encima y una foto en el agujero; al final un color lo tapa todo
    escenario   la cámara se aleja de un plano de color y aparece un fondo de objetos que ondean; la foto cae en medio
    azulejos    una imagen se alicata pieza a pieza y las piezas se dan la vuelta en ola y se vuelven otras imágenes

Reglas que cumplen todas (ver docs/LECCIONES.md):
- una acción grande por escena;
- el fondo siempre vive (las rayas tiemblan, los anillos giran, los objetos ondean, los rayos rotan);
- lo que se coloca se queda quieto: una foto puesta ya no se mueve;
- el movimiento va por poses (15 por segundo, cada pose dura dos fotogramas), no suave, como el stop-motion;
- cada escena nace de lo que deja la anterior: con "color_inicial": "anterior" arranca del color en que acabó la otra.

Los tiempos de dentro de cada escena («cae_en», «foto_en»…) son segundos desde que empieza la escena.
"""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .graficos import cubre

# La paleta por defecto de las escenas: crema, verde oliva, naranja, azul petróleo y mostaza (y un marrón casi negro
# para la tinta). Cámbiala por la tuya en cada plano: todos los colores se pueden pasar en la configuración.
CREMA, OLIVA, NARANJA, PETROLEO, MOSTAZA, TINTA = '#f1e9d6', '#6b7a3a', '#e0762b', '#1f5c63', '#d6a52a', '#2b2620'


# ---------- piezas comunes ----------

def color(c):
    """'#e0762b' o [224, 118, 43] → (224, 118, 43)."""
    if isinstance(c, str):
        c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


def frena(u):
    u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3


def acelera(u):
    u = min(1.0, max(0.0, u)); return u * u


def pose(t, por_segundo=15):
    """El tiempo redondeado a la pose: el movimiento va a saltitos, como un recorte movido a mano."""
    return math.floor(t * por_segundo + 1e-6) / por_segundo


@lru_cache(maxsize=4)
def _grano(W, H):
    r = np.random.default_rng(11)
    gordo = Image.fromarray((r.random((H // 6, W // 6)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    a = (np.asarray(gordo, np.float32) / 255 - 0.5) * 0.10 + (r.random((H, W), np.float32) - 0.5) * 0.06 + 1
    return a[..., None].astype(np.float32)


def con_papel(F):
    """Grano de papel sobre todo el cuadro: los colores planos dejan de parecer de ordenador."""
    a = np.asarray(F.convert('RGB'), np.float32) * _grano(F.width, F.height)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')


def borde_rasgado(w, h, semilla, amp=8, paso=22, lados='arid'):
    """Máscara de un trozo de papel rasgado: los lados pedidos (a=arriba, r=derecha, i=izquierda, d=abajo) en zigzag."""
    r = np.random.default_rng(semilla); j = lambda lado: r.uniform(0, amp) if lado in lados else 0
    pts = [(x, j('a')) for x in range(0, w, paso)] + [(w - 1 - j('r'), y) for y in range(0, h, paso)]
    pts += [(x, h - 1 - j('d')) for x in range(w - 1, 0, -paso)] + [(j('i'), y) for y in range(h - 1, 0, -paso)]
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).polygon(pts, fill=255); return m


def recorte(im, semilla, amp=8, lados='arid', marco=0, color_marco=(241, 233, 214)):
    """Una imagen como trozo de papel: con marco blanco opcional y bordes rasgados."""
    im = im.convert('RGB')
    if marco:
        m = Image.new('RGB', (im.width + 2 * marco, im.height + 2 * marco), color_marco); m.paste(im, (marco, marco)); im = m
    out = im.convert('RGBA'); out.putalpha(borde_rasgado(im.width, im.height, semilla, amp, lados=lados)); return out


class Pieza:
    """Un recorte con su sombra corta (calculada una vez). pon(F, x, y) lo pega con la esquina en (x, y)."""
    def __init__(self, im, k=1.0, opacidad=0.38):
        self.im = im; self.d = int(7 * k); pad = int(14 * k)
        s = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
        s.paste((0, 0, 0, 255), (pad, pad), im.split()[3].point(lambda v: int(v * opacidad)))
        self.sombra = s.filter(ImageFilter.GaussianBlur(5 * k)); self.pad = pad

    def pon(self, F, x, y, escala=1.0):
        im, sm = self.im, self.sombra
        if escala != 1.0:
            im = im.resize((max(1, int(im.width * escala)), max(1, int(im.height * escala))), Image.BILINEAR)
            x -= (im.width - self.im.width) // 2; y -= (im.height - self.im.height) // 2
        else:
            F.alpha_composite(sm, (int(x - self.pad + self.d), int(y - self.pad + self.d)))
        pega(F, im, x, y)


def pega(F, im, x, y):
    """alpha_composite que admite que la imagen se salga del cuadro."""
    x, y = int(x), int(y)
    if x >= F.width or y >= F.height or x + im.width <= 0 or y + im.height <= 0: return
    a, b = max(0, -x), max(0, -y)
    F.alpha_composite(im.crop((a, b, min(im.width, F.width - x), min(im.height, F.height - y))), (x + a, y + b))


class Rotulo:
    """Un título en un trozo de papel rasgado que se escribe letra a letra (como a máquina)."""
    def __init__(self, ctx, texto, centro, alto, t0, papel=CREMA, tinta=TINTA, giro=-2.0, por_letra=0.05, semilla=1):
        self.ctx = ctx; self.texto = texto; self.t0 = t0; self.por_letra = por_letra; self.giro = giro
        self.f = ctx.tipo.fuente(int(alto)); self.cap = ctx.tipo.cap(int(alto)); self.tinta = color(tinta)
        pad = int(alto * 0.38); w = ctx.tipo.ancho(texto, int(alto)) + 2 * pad; h = self.cap + 2 * pad
        self.pad = pad; self.base = Image.new('RGBA', (w, h), color(papel) + (255,))
        self.base.putalpha(borde_rasgado(w, h, semilla, amp=max(4, alto * 0.07), paso=max(10, int(alto * 0.25))))
        g = self.base.rotate(giro, expand=True); self.pos = (int(centro[0] - g.width / 2), int(centro[1] - g.height / 2))
        self._cache = {}

    def imagen(self, n):
        if n not in self._cache:
            im = self.base.copy(); ImageDraw.Draw(im).text((self.pad, self.pad + self.cap), self.texto[:n], font=self.f, fill=self.tinta, anchor='ls')
            self._cache[n] = Pieza(im.rotate(self.giro, resample=Image.BICUBIC, expand=True), self.ctx.W / 1080)
        return self._cache[n]

    def pinta(self, F, t):
        if t < self.t0: return
        n = min(len(self.texto), 1 + int((t - self.t0) / self.por_letra)); self.imagen(n).pon(F, *self.pos)


# ---------- la base de todas las escenas ----------

class Escena:
    def __init__(self, ctx, p):
        self.ctx = ctx; self.p = p; self.W, self.H = ctx.W, ctx.H; self.k = ctx.W / 1080
        self.d0 = p['_desde']
        self.dur = float((p.get('comprimir') or {}).get('dura') or (p['_hasta'] - p['_desde']))
        self.pps = p.get('poses_por_segundo', 15)
        c = p.get('color_inicial')
        self.c0 = None if c in (None, 'anterior') else color(c)      # «anterior» lo rellena el montaje
        self.rotulo = None
        if p.get('titulo'):
            self.rotulo = Rotulo(ctx, p['titulo'], (self.W / 2, self.H * p.get('titulo_y', 0.085)), p.get('titulo_alto', 92) * self.k,
                                 self.lt('titulo_en', 0.25), papel=p.get('titulo_papel', CREMA), tinta=p.get('titulo_tinta', TINTA),
                                 giro=p.get('titulo_giro', -2.0), semilla=len(p['titulo']))

    def lt(self, clave, defecto):
        v = self.p.get(clave); return float(defecto if v is None else v)

    def momentos(self, clave, defecto='golpes'):
        """Una lista de instantes (segundos desde que empieza la escena) o «golpes»: los golpes de la música."""
        v = self.p.get(clave, defecto)
        if v == 'golpes':
            return [g - self.d0 for g, _ in self.ctx.golpes_entre(self.d0 + 0.05, self.d0 + self.dur)]
        return [float(x) for x in v]

    def pinta(self, t):
        u = pose(t - self.d0, self.pps)
        F = self.escena(u)
        if self.rotulo: self.rotulo.pinta(F, u)
        self.tapa(F, u)
        return con_papel(F) if self.p.get('papel', True) else F

    def tapa(self, F, u):
        pass


# ---------- 1 · tiras que corren ----------

class Tiras(Escena):
    """Una foto partida en tiras verticales que saltan (en cada golpe) sobre rayas que tiemblan.
    Al final las rayas y las tiras caen y sube el agua por capas: la escena acaba en el color de la última capa."""
    def __init__(self, ctx, p):
        super().__init__(ctx, p); W, H, k = self.W, self.H, self.k
        self.rayas = [color(c) for c in p.get('rayas', [OLIVA, MOSTAZA])]
        self.detras = color(p.get('detras', CREMA)); self.ar = int(p.get('ancho_raya', 64) * k)
        y0, y1 = [int(v * H) for v in p.get('foto_entre', [0.17, 0.84])]; m = int(36 * k)
        foto = cubre(ctx.imagen(p['foto']), W - 2 * m, y1 - y0)
        n = p.get('n_tiras', 9); hueco = int(p.get('hueco', 18) * k); aw = (foto.width - hueco * (n - 1)) / n
        self.tiras = []
        for j in range(n):
            x = int(j * (aw + hueco)); t = foto.crop((x, 0, int(x + aw), foto.height))
            self.tiras.append((m + x, Pieza(recorte(t, 100 + j, amp=14 * k, lados='ad'), k)))
        self.y0 = y0; self.salto = p.get('salto', 70) * k
        self.saltos = self.momentos('saltos')
        self.cae = self.lt('cae_en', self.dur - 1.15)
        r = np.random.default_rng(5); self.orden = r.permutation(n); self.orden_rayas = r.random(W // max(1, self.ar) + 6)
        self.agua = [color(c) for c in p.get('agua', ['#9cc7c1', '#5c9e9b', '#357a7f', PETROLEO])]

    def escena(self, u):
        W, H, k, ar = self.W, self.H, self.k, self.ar
        F = Image.new('RGBA', (W, H), self.detras + (255,)); d = ImageDraw.Draw(F)
        n = sum(1 for s in self.saltos if u >= s); temblor = int(3 * k) * (int(u * self.pps) % 2)
        fase = (n * ar // 2 + temblor) % (2 * ar)
        for c, x in enumerate(range(-2 * ar, W + 2 * ar, ar)):         # el fondo de rayas, vivo
            dy = 0; s = u - (self.cae + 0.06 * self.orden_rayas[c % len(self.orden_rayas)] * 5)
            if s > 0: dy = 0.5 * 9000 * k * s * s
            if dy < H: d.rectangle([x + fase, dy, x + fase + ar - 1, H + dy], fill=self.rayas[c % 2])
        for j, (x, pz) in enumerate(self.tiras):                      # las tiras, a saltos
            r = np.random.default_rng(1000 * n + j); dy = r.uniform(-1, 1) * self.salto if n else 0
            s = u - (self.cae + 0.045 * int(np.where(self.orden == j)[0][0]))
            if s <= 0:
                pz.pon(F, x, self.y0 + dy)
            else:
                im = pz.im.rotate((-1) ** j * min(9, s * 40), resample=Image.BICUBIC, expand=True)
                pega(F, im, x, self.y0 + dy + 0.5 * 9000 * k * s * s)
        return F

    def tapa(self, F, u):                                              # el agua sube por capas
        W, H, k = self.W, self.H, self.k; d = ImageDraw.Draw(F); fase = int(u * self.pps)
        for i, c in enumerate(self.agua):
            prog = frena((u - self.cae - 0.25 - 0.13 * i) / 0.45)
            if prog <= 0: continue
            top = H + 60 * k - (H + 200 * k) * prog; r = np.random.default_rng(50 * i + fase)
            pts = [(x, top + 22 * k * math.sin(x * 0.012 + i * 1.7 + fase * 0.9) + r.uniform(-7, 7) * k) for x in range(-40, W + 80, int(36 * k))]
            d.polygon(pts + [(W + 80, H + 10), (-40, H + 10)], fill=c)


# ---------- 2 · anillos que giran ----------

class Anillos(Escena):
    """Anillos concéntricos partidos en arcos que giran (cada uno a su velocidad y sentido), con un texto pintado
    sobre uno de ellos y una foto en el agujero del centro. Nace de un punto sobre el color anterior y acaba tapada
    por una mancha de color que crece desde el centro."""
    def __init__(self, ctx, p):
        super().__init__(ctx, p); W, H, k = self.W, self.H, self.k
        self.C = (W / 2, H * p.get('centro_y', 0.47)); self.R = math.hypot(W / 2, H * 0.55) + 30 * k
        self.colores = [color(c) for c in p.get('colores', [NARANJA, MOSTAZA, CREMA])]
        self.fondo = color(p.get('fondo', PETROLEO)); self.color_tapa = color(p.get('tapa', OLIVA))
        self.r0 = int(p.get('agujero', 0.33) * W); a = int(p.get('ancho_anillo', 66) * k)
        r = np.random.default_rng(9); self.anillos = []; rr = self.r0 + a * 0.15
        for i in range(40):
            if rr > self.R: break
            arcos = []; ang = r.uniform(0, 360); fin = ang + 360
            while True:
                largo = r.uniform(40, 150)
                if ang + largo > fin - 10: arcos.append((ang, fin - 10)); break
                arcos.append((ang, ang + largo)); ang += largo + r.uniform(8, 30)
            self.anillos.append((rr + a / 2, a, self.colores[i % len(self.colores)], (-1) ** i * r.uniform(18, 42), arcos)); rr += a * 1.3
        foto = cubre(ctx.imagen(p['foto']), 2 * self.r0, 2 * self.r0).convert('RGBA')
        m = Image.new('L', foto.size, 0); ImageDraw.Draw(m).ellipse([0, 0, foto.width - 1, foto.height - 1], fill=255); foto.putalpha(m)
        self.foto = foto; self.nace = self.lt('nace', 0.5); self.tapa_en = self.lt('tapa_en', self.dur - 0.55)
        self.letras = []
        if p.get('texto_anillo'):
            f = ctx.tipo.fuente(int(a * 0.62)); txt = (p['texto_anillo'] + '  ·  ') * 8
            for ch in txt:
                w = max(1, ctx.tipo.ancho(ch, int(a * 0.62)) if ch.strip() else int(a * 0.3))
                im = Image.new('RGBA', (w + 8, int(a * 0.9)), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((4, im.height / 2), ch, font=f, fill=color(p.get('color_texto', TINTA)), anchor='lm')
                self.letras.append(im)
            self.anillo_texto = min(1, len(self.anillos) - 1)

    def escena(self, u):
        W, H = self.W, self.H; cx, cy = self.C
        s = 0.04 + 0.96 * frena(u / self.nace) if self.nace > 0 else 1.0
        F = Image.new('RGBA', (W, H), (self.c0 or self.fondo) + (255,))
        capa = Image.new('RGBA', (W, H), self.fondo + (255,)); d = ImageDraw.Draw(capa)
        for k_, (r, a, c, vel, arcos) in enumerate(self.anillos):
            r *= s; a = max(1, int(a * s)); giro = vel * u
            for a0, a1 in arcos:
                d.arc([cx - r - a / 2, cy - r - a / 2, cx + r + a / 2, cy + r + a / 2], a0 + giro, a1 + giro, fill=c, width=a)
        if self.letras and s > 0.5:                                      # el texto pintado sobre un anillo
            r0, a, _, vel, _ = self.anillos[self.anillo_texto]; r = r0 * s; ang = vel * u
            for im in self.letras:
                paso = (im.width - 6) / r0 * 180 / math.pi
                if ang + paso > vel * u + 360: break
                th = math.radians(ang); g = im.rotate(-ang - 90, resample=Image.BICUBIC, expand=True)
                if s != 1: g = g.resize((max(1, int(g.width * s)), max(1, int(g.height * s))))
                pega(capa, g, cx + r * math.cos(th) - g.width / 2, cy + r * math.sin(th) - g.height / 2); ang += paso
        bord = int(16 * self.k * s); rr = self.r0 * s
        d.ellipse([cx - rr - bord, cy - rr - bord, cx + rr + bord, cy + rr + bord], fill=self.colores[-1])
        fo = self.foto if s == 1 else self.foto.resize((max(1, int(self.foto.width * s)),) * 2, Image.BILINEAR)
        pega(capa, fo, cx - fo.width / 2, cy - fo.height / 2)
        m = Image.new('L', (W, H), 0); R = self.R * s; ImageDraw.Draw(m).ellipse([cx - R, cy - R, cx + R, cy + R], fill=255)
        F.paste(capa, (0, 0), m); return F

    def tapa(self, F, u):
        if u < self.tapa_en: return
        cx, cy = self.C; R = 1.25 * self.R * acelera((u - self.tapa_en) / 0.45); r = np.random.default_rng(int(u * self.pps))
        pts = [(cx + R * (1 + 0.12 * r.uniform(-1, 1)) * math.cos(a), cy + R * (1 + 0.12 * r.uniform(-1, 1)) * math.sin(a))
               for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
        ImageDraw.Draw(F).polygon(pts, fill=self.color_tapa)


# ---------- 3 · alejarse a un escenario ----------

class Escenario(Escena):
    """La cámara empieza pegada a un plano de color y se aleja: aparece un fondo lleno de objetos que ondean
    (banderines dibujados o tus recortes en PNG). La foto cae entera en el centro y se queda quieta.
    Al final, un estallido de estrellas de colores crece desde la foto y lo tapa todo."""
    def __init__(self, ctx, p):
        super().__init__(ctx, p); W, H, k = self.W, self.H, self.k
        self.fondo = color(p['fondo']) if p.get('fondo') else None
        self.cols = [color(c) for c in p.get('colores', [NARANJA, MOSTAZA, CREMA])]
        self.imgs = [ctx.imagen(x, modo='RGBA') for x in p.get('objetos', [])]
        r = np.random.default_rng(21); self.obj = []; paso = p.get('separacion', 150) * k
        for y in np.arange(-paso, H + paso, paso * 0.8):
            for x in np.arange(-paso, W + paso, paso):
                px, py = x + r.uniform(-0.4, 0.4) * paso + (paso / 2 if int(y / paso) % 2 else 0), y + r.uniform(-0.3, 0.3) * paso
                if abs(px - W / 2) < 120 * k and abs(py - H / 2) < 200 * k: continue   # el centro, libre: de ahí sale la cámara
                self.obj.append((px, py, r.uniform(0.85, 1.35) * p.get('tamano', 190) * k, r.uniform(-25, 25), r.uniform(0, 6.3),
                                 r.uniform(0.7, 1.3), len(self.obj)))
        self.zoom = p.get('zoom', 6.0); self.alejar = self.lt('alejar', 0.7)
        fw, fh = [int(v * k) for v in p.get('foto_tamano', [760, 980])]
        self.foto = Pieza(recorte(cubre(ctx.imagen(p['foto']), fw, fh), 77, amp=5 * k, marco=int(22 * k)).rotate(p.get('foto_giro', -1.5), resample=Image.BICUBIC, expand=True), k)
        self.foto_en = self.lt('foto_en', 0.9)
        t = p.get('estallido', {}); self.est_cols = [color(c) for c in t.get('colores', [CREMA, NARANJA, PETROLEO, MOSTAZA])]
        self.est_en = float(t.get('en', self.dur - 0.6)); self.est_dur = float(t.get('dura', 0.5)); self.R = math.hypot(W / 2, H / 2)
        self._cache = {}

    def _objeto(self, idx, ang, tam):
        im = self.imgs[idx % len(self.imgs)]; clave = (idx % len(self.imgs), int(ang), int(tam / 4))
        if clave not in self._cache:
            s = tam / max(im.width, im.height); g = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
            self._cache[clave] = g.rotate(int(ang), resample=Image.BICUBIC, expand=True)
            if len(self._cache) > 4000: self._cache.clear()
        return self._cache[clave]

    def escena(self, u):
        W, H = self.W, self.H; fondo = self.fondo or self.c0 or self.cols[0]
        z = 1 + (self.zoom - 1) * (1 - frena(u / self.alejar)) if self.alejar > 0 else 1.0
        F = Image.new('RGBA', (W, H), fondo + (255,)); d = ImageDraw.Draw(F); cx, cy = W / 2, H / 2
        for px, py, tam, a0, fase, fr, i in self.obj:
            x, y, s = cx + (px - cx) * z, cy + (py - cy) * z, tam * z
            if x < -s or x > W + s or y < -s or y > H + s: continue
            ang = a0 + 8 * math.sin(2 * math.pi * fr * u + fase)                     # ondean
            if self.imgs:
                g = self._objeto(i, ang, s); pega(F, g, x - g.width / 2, y - g.height / 2)
            else:
                t = math.radians(ang); pts = [(-s / 2, -s * 0.38), (s / 2, -s * 0.38), (0, s * 0.62)]
                d.polygon([(x + a * math.cos(t) - b * math.sin(t), y + a * math.sin(t) + b * math.cos(t)) for a, b in pts], fill=self.cols[i % len(self.cols)])
        if u >= self.foto_en:                                                        # la foto cae entera y se queda
            f = self.foto.im; y1 = H * self.p.get('foto_y', 0.53) - f.height / 2; c = frena((u - self.foto_en) / 0.2)
            y = -f.height + (y1 + f.height) * c; e = 1.05 if 0.2 <= u - self.foto_en < 0.2 + 2 / self.pps else 1.0
            self.foto.pon(F, (W - f.width) / 2, y, e)
        return F

    def tapa(self, F, u):
        if u < self.est_en: return
        d = ImageDraw.Draw(F); cx, cy = self.W / 2, self.H * self.p.get('foto_y', 0.53)
        R0 = 4.4 * self.R * acelera((u - self.est_en) / self.est_dur); K = len(self.est_cols)
        for j, c in enumerate(self.est_cols):
            ro = R0 * (1 - 0.8 * j / max(1, K)); ri = ro * 0.62; n = 18; g = (-1) ** j * u * 40
            pts = [(cx + (ro if q % 2 == 0 else ri) * math.cos(math.radians(g + q * 180 / n)),
                    cy + (ro if q % 2 == 0 else ri) * math.sin(math.radians(g + q * 180 / n))) for q in range(2 * n)]
            if ro > 1: d.polygon(pts, fill=c)


# ---------- 4 · alicatar y dar la vuelta ----------

class Azulejos(Escena):
    """Sobre un fondo de rayos que gira despacio, la foto en el centro y, alrededor, azulejos que se colocan pieza
    a pieza. Después todas las piezas (también las de la foto) se dan la vuelta en ola, en diagonal, y por detrás
    son otras imágenes: un mosaico de cartas. Al final, un título grande encima."""
    def __init__(self, ctx, p):
        super().__init__(ctx, p); W, H, k = self.W, self.H, self.k
        self.rayos = [color(c) for c in p.get('rayos', [MOSTAZA, CREMA])]; self.n_rayos = p.get('n_rayos', 28)
        self.cols, self.filas = p.get('rejilla', [5, 7]); T = self.T = int((W - 100 * k) / self.cols)
        self.gx = (W - self.cols * T) // 2; self.gy = (H - self.filas * T) // 2 + int(30 * k)
        fc, ff, fn, fm = p.get('foto_celdas', [1, 2, 3, 3]); self.fcel = (fc, ff, fn, fm)
        self.foto = cubre(ctx.imagen(p['foto']), fn * T, fm * T).convert('RGBA')
        g = int(4 * k); r = np.random.default_rng(4)
        azs = [ctx.imagen(x) for x in p['azulejos']]; cartas = [ctx.imagen(x) for x in p['cartas']]
        self.celdas = []
        for f in range(self.filas):
            for c in range(self.cols):
                en_foto = fc <= c < fc + fn and ff <= f < ff + fm
                frente = (self.foto.crop(((c - fc) * T, (f - ff) * T, (c - fc + 1) * T, (f - ff + 1) * T)) if en_foto else
                          azs[len(self.celdas) % len(azs)].convert('RGB').resize((T - 2 * g, T - 2 * g), Image.LANCZOS))
                dorso = recorte(cubre(cartas[(f * self.cols + c) % len(cartas)], T - 4 * g, T - 4 * g), 300 + f * 9 + c, amp=3 * k, marco=g)
                if not en_foto: frente = recorte(frente, 200 + f * 9 + c, amp=3 * k)
                self.celdas.append(dict(c=c, f=f, foto=en_foto, frente=frente.convert('RGBA'), dorso=dorso,
                                        giro=0 if en_foto else r.uniform(-1.6, 1.6),          # la foto, sin costuras al empezar la vuelta
                                        dx=0 if en_foto else r.uniform(-3, 3) * k, dy=0 if en_foto else r.uniform(-3, 3) * k))
        fx, fy = fc + fn / 2, ff + fm / 2                                            # se alicata desde la foto hacia fuera
        fuera = [z for z in self.celdas if not z['foto']]
        fuera.sort(key=lambda z: math.hypot(z['c'] + 0.5 - fx, z['f'] + 0.5 - fy) + r.uniform(0, 0.8))
        self.foto_en = self.lt('foto_en', 0.15); self.alicatar = self.lt('alicatar_en', 0.5); por = self.lt('por_pieza', 0.07)
        for j, z in enumerate(fuera): z['en'] = self.alicatar + j * por
        self.vuelta = self.lt('vuelta_en', self.alicatar + len(fuera) * por + 0.5); self.ola = self.lt('ola', 0.05)
        self.rayos_en = self.lt('rayos_en', 0.0); self.R = math.hypot(W, H)
        self.piezas = {}

    def _pieza(self, z, cara, ancho):
        clave = (id(z), cara, ancho)
        if clave not in self.piezas:
            im = z[cara]
            if ancho != im.width: im = im.resize((max(1, ancho), im.height), Image.BILINEAR)
            self.piezas[clave] = im.rotate(z['giro'], resample=Image.BICUBIC, expand=True)
        return self.piezas[clave]

    def escena(self, u):
        W, H, T = self.W, self.H, self.T
        F = Image.new('RGBA', (W, H), (self.c0 or self.rayos[0]) + (255,)); d = ImageDraw.Draw(F)
        cx, cy = W / 2, H / 2; R = self.R * frena((u - self.rayos_en) / 0.35); giro = u * 5
        if R > 0:                                                                   # los rayos crecen desde el centro y giran
            d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=self.rayos[1])
            for q in range(self.n_rayos):
                a0, a1 = math.radians(giro + q * 360 / self.n_rayos), math.radians(giro + (q + 0.5) * 360 / self.n_rayos)
                d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)), (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=self.rayos[0])
        fc, ff, fn, fm = self.fcel; dando = u >= self.vuelta
        if u >= self.foto_en and not dando:                                         # la foto, entera, de un golpe
            e = {0: 0.7, 1: 0.9}.get(int((u - self.foto_en) * self.pps), 1.0)
            im = self.foto if e == 1 else self.foto.resize((int(self.foto.width * e), int(self.foto.height * e)))
            x, y = self.gx + fc * T + (self.foto.width - im.width) / 2, self.gy + ff * T + (self.foto.height - im.height) / 2
            pega(F, im, x, y)
        for z in self.celdas:
            if z['foto'] and not dando: continue
            if not z['foto'] and u < z['en']: continue
            v = (u - self.vuelta - (z['c'] + z['f']) * self.ola) / 0.22               # la vuelta, en ola diagonal
            cara = 'frente' if v < 0.5 else 'dorso'; ancho = abs(math.cos(math.pi * min(1, max(0, v))))
            base = z[cara]; w = max(2, int(base.width * ancho))
            e = 1.08 if (not z['foto'] and v < 0 and int((u - z['en']) * self.pps) == 0) else 1.0
            im = self._pieza(z, cara, w)
            if e != 1: im = im.resize((int(im.width * e), int(im.height * e)))
            x = self.gx + z['c'] * T + T / 2 + z['dx'] - im.width / 2; y = self.gy + z['f'] * T + T / 2 + z['dy'] - im.height / 2
            pega(F, im, x, y)
        return F


ESCENAS = {'tiras': Tiras, 'anillos': Anillos, 'escenario': Escenario, 'azulejos': Azulejos}
