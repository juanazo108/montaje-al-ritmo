"""Los planos. Cada uno es una clase con pinta(t) → imagen RGBA del cuadro entero.

Todos reciben `ctx`, que da: ancho, alto, fps, tipografía, tiempo de cada palabra (ctx.t('@PALABRA')),
los golpes de la música (ctx.golpes_para) y abrir imágenes relativas a la configuración (ctx.imagen).
"""
import math
import subprocess
import numpy as np
from PIL import Image
from .graficos import Cartel, cubre, oscurece_arriba, carta


def negro(ctx):
    return Image.new('RGBA', (ctx.W, ctx.H), (0, 0, 0, 255))


def lineas_con_tiempos(ctx, lineas, desde):
    """[["YA","TENEMOS"],["4"]] → [[("YA", t), ("TENEMOS", t)], [("4", t)]] con el tiempo de cada palabra en la voz.
    Si una palabra no está en las palabras de la voz, entra al empezar el plano."""
    return [[(w, ctx.t('@' + w, desde)) for w in L] for L in lineas]


def cartel_de(ctx, p, caja_def):
    if 'lineas' not in p: return None
    return Cartel(ctx.tipo, lineas_con_tiempos(ctx, p['lineas'], p['_desde']), p.get('caja', caja_def),
                  topes=p.get('topes', 300), alinea=p.get('alinea', 'centro'), vert=p.get('vert', 'centro'),
                  interlinea=p.get('interlinea', 0.18))


class Texto:
    """Un cartel sobre negro que se arma palabra a palabra con la voz."""
    def __init__(self, ctx, p):
        self.ctx = ctx; self.c = cartel_de(ctx, p, [70, 140, ctx.W - 70, ctx.H - 140])
    def pinta(self, t):
        F = negro(self.ctx); self.c.pinta(F, t); return F


class Video:
    """Fotogramas de un vídeo (se leen una vez a memoria). Gira solo según los metadatos del móvil."""
    def __init__(self, ctx, ruta, dur=None):
        cmd = ['ffmpeg', '-v', 'error'] + (['-t', str(dur)] if dur else []) + ['-i', str(ruta), '-vf',
               f'scale={ctx.W}:{ctx.H}:force_original_aspect_ratio=increase,crop={ctx.W}:{ctx.H},fps={ctx.fps}',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
        n = len(raw) // (ctx.W * ctx.H * 3); self.f = np.frombuffer(raw, np.uint8)[:n * ctx.W * ctx.H * 3].reshape(n, ctx.H, ctx.W, 3)
    def en(self, i):
        return Image.fromarray(self.f[max(0, min(len(self.f) - 1, i))]).convert('RGBA')


class CajaSobreVideo:
    """«La caja empuja»: el vídeo a pantalla completa y, encima, una caja negra que cae desde arriba con la primera
    línea dentro (en un golpe, frenando) y luego crece hacia abajo y descubre lo demás, que ya estaba en su sitio.
    El vídeo nunca se mueve: la caja lo tapa por arriba."""
    def __init__(self, ctx, p):
        self.ctx = ctx; self.p = p; self.v = Video(ctx, ctx.ruta(p['video']), p.get('dur_video'))
        self.alto = p.get('alto_caja', 600)
        self.c = cartel_de(ctx, p, [70, 90, ctx.W - 70, self.alto - 90])
        # la primera caja acaba justo donde empieza la segunda línea: al crecer la descubre sin que asome antes
        ys = sorted({y for _, _, _, y, _ in self.c.items})
        self.alto1 = p.get('alto_primera', (ys[1] - 6) if len(ys) > 1 else self.alto)
        self.cae = ctx.t(p.get('cae_en', p['_desde']), p['_desde']); self.crece = ctx.t(p.get('crece_en', p['_desde'] + 1), p['_desde'])
        self.mov = p.get('fotogramas_movimiento', 6) / ctx.fps
    def fondo(self, t):
        frena = lambda u: 1 - (1 - min(1, max(0, u))) ** 3
        if t < self.cae: return 0, -self.alto1
        if t < self.crece:
            u = frena((t - self.cae) / self.mov); return int(self.alto1 * u), int(-self.alto1 * (1 - u))
        return int(self.alto1 + (self.alto - self.alto1) * frena((t - self.crece) / self.mov)), 0
    def pinta(self, t):
        F = self.v.en(round((t - self.p['_desde']) * self.ctx.fps)); fondo, dy = self.fondo(t)
        if fondo <= 0: return F
        capa = Image.new('RGBA', (self.ctx.W, self.alto), (0, 0, 0, 255)); self.c.pinta(capa, t)
        caja = Image.new('RGBA', (self.ctx.W, fondo), (0, 0, 0, 255)); caja.paste(capa, (0, dy))
        F.paste(caja, (0, 0)); return F


class Foto:
    """Una foto a pantalla completa con la parte de arriba fundida a negro para las letras y, si se pide,
    dos franjas horizontales de otra foto que saltan de sitio en cada golpe (como en las series que parten la imagen)."""
    def __init__(self, ctx, p):
        self.ctx = ctx; self.p = p
        base = cubre(ctx.imagen(p['foto']), ctx.W, ctx.H, 0.5, p.get('centro_y', 0.5))
        self.base = oscurece_arriba(base, p.get('negro_hasta', 560)).convert('RGBA') if p.get('lineas') else base.convert('RGBA')
        self.c = cartel_de(ctx, p, [90, 90, ctx.W - 90, p.get('negro_hasta', 560) + 40])
        self.otra = cubre(ctx.imagen(p['franjas_de']), ctx.W, ctx.H).convert('RGBA') if p.get('franjas_de') else None
        hasta = ctx.t(p.get('_hasta', p['_desde'] + 2), p['_desde'])
        self.cortes = [g for g, _ in ctx.golpes_entre(p['_desde'] + 0.05, hasta)] if self.otra else []
    def pinta(self, t):
        F = self.base.copy()
        if self.otra is not None:
            n = sum(1 for c in self.cortes if t >= c)
            sitios = [(700, 800, 1660, 1760), (660, 730, 1720, 1850), (760, 890, 1640, 1700), (680, 750, 1700, 1800)][n % 4]
            k = self.ctx.H / 1920
            for y0, y1 in [(sitios[0], sitios[1]), (sitios[2], sitios[3])]:
                y0, y1 = int(y0 * k), int(y1 * k); F.paste(self.otra.crop((0, y0, self.ctx.W, y1)), (0, y0))
        if self.c: self.c.pinta(F, t)
        return F


class Banda:
    """Fotos en una banda horizontal sobre negro (como un encuadre de cine), una por golpe, con letras arriba
    y un contador abajo («1/41», «2/41»…). Al cambiar de foto, la nueva entra por franjas en dos fotogramas."""
    def __init__(self, ctx, p):
        self.ctx = ctx; self.p = p; self.fotos = [ctx.imagen(f) for f in p['fotos']]
        self.y0, self.y1 = p.get('banda', [580, 1380])
        self.cambios = [ctx.t(c, p['_desde']) for c in p.get('cambios', [])] or \
                       [g for g, _ in ctx.golpes_para(len(self.fotos), p['_desde'], ctx.t(p.get('_hasta'), p['_desde'] + 2))]
        self.c = cartel_de(ctx, p, [70, 80, ctx.W - 70, self.y0 - 60])
        self.contador = p.get('contador')
        if self.contador:
            from .graficos import Cartel
            self.cont = [Cartel(ctx.tipo, [[(self.contador.format(n=k + 1), 0)]], [70, self.y1 + 50, ctx.W - 70, ctx.H - 70],
                                topes=330, alinea='izq', vert='arriba') for k in range(len(self.fotos))]
    def foto(self, k):
        return cubre(self.fotos[k], self.ctx.W, self.y1 - self.y0).convert('RGBA')
    def pinta(self, t):
        F = negro(self.ctx); n = max(0, sum(1 for c in self.cambios if t >= c - 1e-6) - 1)
        F.paste(self.foto(n), (0, self.y0))
        if n > 0:                                            # entrada por franjas de la foto nueva
            k = round((t - self.cambios[n]) * self.ctx.fps)
            if k < 2:
                vieja = self.foto(n - 1); alto = self.y1 - self.y0
                for a, b in [[(0.34, 1.0)], [(0.34, 0.58)]][k]:
                    F.paste(vieja.crop((0, int(a * alto), self.ctx.W, int(b * alto))), (0, self.y0 + int(a * alto)))
        if self.c: self.c.pinta(F, t)
        if self.contador: self.cont[n].pinta(F, t)
        return F


class Cascada:
    """Cartas que caen una encima de otra sobre golpes reales de la música, en diagonal, con giro leve y rebote,
    hasta formar un montón. El montón se escala solo para llenar el hueco bajo las letras sin salirse."""
    def __init__(self, ctx, p):
        self.ctx = ctx; self.p = p; W, H = ctx.W, ctx.H
        hasta = ctx.t(p.get('ultima_en', p.get('_hasta')), p['_desde'] + 1)
        self.cuando = [g for g, _ in ctx.golpes_para(len(p['cartas']), p['_desde'], hasta, p.get('separacion', 0.07))]
        self.c = cartel_de(ctx, p, [90, 90, W - 90, 600])
        giros = p.get('giros', [-2.4, 1.7, -1.1, 2.6, -0.7, 2.2, -2.8, 1.2, -1.6, 2.0])
        px, py = p.get('paso', [14, 44])
        techo =self._pie_letras() + 30 if self.c else 60; suelo = H - 24; margen = 24
        imgs = [ctx.imagen(x['archivo'] if isinstance(x, dict) else x) for x in p['cartas']]
        imgs = [im.crop(tuple(x['recorte'])) if isinstance(x, dict) and x.get('recorte') else im for im, x in zip(imgs, p['cartas'])]
        S = p.get('escala_max', 1.2)
        while True:                                          # la escala más grande que cabe (contando el rebote)
            cartas = [carta(im, p.get('ancho_max', 700) * S, p.get('alto_max', 860) * S, giros[k % len(giros)]) for k, im in enumerate(imgs)]
            x0 = y0 = 1e9; x1 = y1 = -1e9
            for j, c in enumerate(cartas):
                bb = c.split()[3].point(lambda v: 255 if v > 200 else 0).getbbox(); e = 1.06
                cx, cy = j * px * S, j * py * S
                x0 = min(x0, cx - c.width * e / 2 + bb[0] * e); x1 = max(x1, cx - c.width * e / 2 + bb[2] * e)
                y0 = min(y0, cy - c.height * e / 2 + bb[1] * e); y1 = max(y1, cy - c.height * e / 2 + bb[3] * e)
            if (x1 - x0 <= W - 2 * margen and y1 - y0 <= suelo - techo) or S <= 0.5: break
            S -= 0.02
        self.cartas = cartas; self.px, self.py = px * S, py * S
        self.ox = (W - (x1 - x0)) / 2 - x0; self.oy = techo + ((suelo - techo) - (y1 - y0)) / 2 - y0
        self.escala = round(S, 2)
    def _pie_letras(self):
        return max(y - self.c.tipo.palabra(w, n)[1] + self.c.tipo.palabra(w, n)[0].height for w, n, x, y, _ in self.c.items)
    def pinta(self, t):
        F = negro(self.ctx); i = round(t * self.ctx.fps)
        for j, (c, tc) in enumerate(zip(self.cartas, self.cuando)):
            if t < tc - 1e-6: continue
            edad = i - math.ceil(tc * self.ctx.fps - 1e-6); e = {0: 1.06, 1: 0.98}.get(edad, 1.0)   # rebote: 2 fotogramas
            im = c if e == 1.0 else c.resize((int(c.width * e), int(c.height * e)), Image.BILINEAR)
            F.alpha_composite(im, (int(self.ox + j * self.px - im.width / 2), int(self.oy + j * self.py - im.height / 2)))
        if self.c: self.c.pinta(F, t)
        return F


class Detras:
    """Texto DETRÁS del sujeto: la foto, encima las letras y, encima de todo, el sujeto recortado.
    `mascara` es una imagen en blanco y negro (blanco = sujeto) del mismo tamaño que la foto,
    o un PNG con transparencia del sujeto ya recortado."""
    def __init__(self, ctx, p):
        self.ctx = ctx; foto = ctx.imagen(p['foto'])
        m = ctx.imagen(p['mascara'], modo=None)
        m = m.split()[3] if m.mode == 'RGBA' else m.convert('L')
        self.foto = cubre(foto, ctx.W, ctx.H, 0.5, p.get('centro_y', 0.5)).convert('RGBA')
        self.mask = cubre(m.convert('RGB'), ctx.W, ctx.H, 0.5, p.get('centro_y', 0.5)).convert('L')
        self.sujeto = self.foto.copy(); self.sujeto.putalpha(self.mask)
        self.c = cartel_de(ctx, p, [40, 120, ctx.W - 40, ctx.H // 2])
    def pinta(self, t):
        F = self.foto.copy()
        if self.c: self.c.pinta(F, t)
        F.alpha_composite(self.sujeto); return F


TIPOS = {'texto': Texto, 'caja_sobre_video': CajaSobreVideo, 'foto': Foto, 'banda': Banda, 'cascada': Cascada, 'detras': Detras}
