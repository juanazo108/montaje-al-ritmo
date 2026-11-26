"""El montaje: lee una configuración JSON, encadena los planos y saca el vídeo, su sonido y una hoja de fotogramas.

    python -m ritmo.montaje mi-video.json            → vídeo con sonido
    python -m ritmo.montaje mi-video.json --hoja     → solo la hoja de fotogramas (rápido, para revisar antes)
    python -m ritmo.montaje mi-video.json --gif 3 6.5 trozo.gif   → un GIF pequeño de un tramo (para enseñarlo)

Al montar, avisa de cada empalme entre planos: cuánto cambia la imagen del último fotograma de uno al primero
del siguiente. Entre escenas encadenadas tiene que salir casi 0.
"""
import json, math, os, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from . import audio
from .graficos import Tipografia
from .planos import TIPOS, negro
from .escenas import ESCENAS

TIPOS = {**TIPOS, **ESCENAS}


class Contexto:
    def __init__(self, ruta_cfg):
        self.ruta_cfg = Path(ruta_cfg).resolve(); self.base = self.ruta_cfg.parent
        self.cfg = json.load(open(self.ruta_cfg, encoding='utf8'))
        self.W, self.H = self.cfg.get('ancho', 1080), self.cfg.get('alto', 1920); self.fps = self.cfg.get('fps', 30)
        self.tipo = Tipografia(self.ruta(self.cfg['tipografia']))
        self.palabras = {w: float(t) for w, t in self.cfg.get('palabras', [])}
        self.dur = float(self.cfg['duracion'])
        self._musica = None

    def ruta(self, r):
        return str((self.base / r).resolve())

    def imagen(self, r, modo='RGB'):
        im = Image.open(self.ruta(r)); return im.convert(modo) if modo else im

    @property
    def musica(self):
        if self._musica is None:
            c = {**self.cfg, 'musica': {**self.cfg['musica'], 'archivo': self.ruta(self.cfg['musica']['archivo'])}} if self.cfg.get('musica') else self.cfg
            self._musica = audio.montar_musica(c, self.dur) if self.cfg.get('musica') else np.zeros((2, int(self.dur * audio.SR)))
        return self._musica

    def t(self, ref, defecto=0.0):
        """Un instante: un número, «@PALABRA» (cuando se dice), «@PALABRA+0.2», o «golpe@PALABRA» (el golpe
        de la música más cercano, si está a menos de 0,12 s)."""
        if ref is None: return defecto
        if isinstance(ref, (int, float)): return float(ref)
        s = str(ref); golpe = s.startswith('golpe')
        if golpe: s = s[5:]
        off = 0.0
        for signo in ('+', '-'):
            if signo in s[1:]:
                a, b = s[1:].rsplit(signo, 1); s = s[0] + a; off = float(b) * (1 if signo == '+' else -1); break
        w = s[1:] if s.startswith('@') else s
        if w not in self.palabras: return defecto
        t = self.palabras[w] + off
        if golpe:
            g = audio.golpes(self.musica, t - 0.12, t + 0.12)
            if g: t = min(g, key=lambda x: abs(x[0] - t))[0]
        return t

    def golpes_entre(self, a, b):
        return audio.golpes(self.musica, a, b, 0.3)

    def golpes_para(self, n, a, b, separacion=0.07):
        return audio.golpes_para(self.musica, n, a, b, separacion)


class Montaje:
    def __init__(self, ruta_cfg):
        self.ctx = c = Contexto(ruta_cfg); ps = c.cfg['planos']
        for k, p in enumerate(ps):                           # cada plano dura hasta que empieza el siguiente
            p['_desde'] = c.t(p['desde'])
        for k, p in enumerate(ps):
            p['_hasta'] = ps[k + 1]['_desde'] if k + 1 < len(ps) else c.dur
        self.planos = [(p['_desde'], TIPOS[p['tipo']](c, p), p.get('entrada')) for p in ps]
        self.relojes = [self._reloj(p) for p in ps]
        for k, p in enumerate(ps):                           # «color_inicial: anterior»: nace del color en que acabó el otro
            if k and p.get('color_inicial') == 'anterior':
                fin = np.asarray(self._pinta(k - 1, p['_desde'] - 1 / c.fps).convert('RGB')).reshape(-1, 3)
                self.planos[k][1].c0 = tuple(int(v) for v in np.median(fin[::97], axis=0))

    def _reloj(self, p):
        """La compresión: acelerar una escena por trozos en vez de cortarla. `comprimir.dura` es lo que dura la
        escena a su velocidad natural; cada ancla [segundo_natural, momento_del_vídeo] dice dónde tiene que caer
        ese instante. El momento puede ser un número, «@PALABRA» o «golpe» (el golpe de la música más cercano a
        donde caería repartiendo por igual). Entre anclas, todo va a velocidad constante: nada se salta."""
        q = p.get('comprimir')
        if not q: return None
        c = self.ctx; d0, d1 = p['_desde'], p['_hasta']; L = float(q['dura'])
        golpes = [g for g, _ in c.golpes_entre(d0 + 0.03, d1 - 0.03)]
        nat, vid = [0.0], [0.0]
        for n, v in sorted(q.get('anclas', []), key=lambda a: a[0]):
            if v == 'golpe':
                ideal = d0 + vid[-1] + (n - nat[-1]) / (L - nat[-1]) * (d1 - d0 - vid[-1])
                cand = [g for g in golpes if g - d0 > vid[-1] + 0.06 and g < d1 - 0.06]
                v = (min(cand, key=lambda g: abs(g - ideal)) if cand else ideal) - d0
            else:
                v = c.t(v) - d0
            if v <= vid[-1] or n <= nat[-1] or n >= L or v >= d1 - d0: continue
            nat.append(float(n)); vid.append(v)
        nat.append(L); vid.append(d1 - d0)
        self.informe = getattr(self, 'informe', [])
        tramos = ', '.join(f'{nat[i]:.2f}-{nat[i + 1]:.2f}s x{(nat[i + 1] - nat[i]) / (vid[i + 1] - vid[i]):.2f}' for i in range(len(nat) - 1))
        self.informe.append(f"{p['tipo']} en {d0:.2f}: {L:.2f} s naturales en {d1 - d0:.2f} s ({tramos})")
        return lambda t: d0 + float(np.interp(t - d0, vid, nat))

    def _pinta(self, k, t):
        r = self.relojes[k]; return self.planos[k][1].pinta(r(t) if r else t)

    def fotograma(self, i):
        t = i / self.ctx.fps; act = None; t0 = 0
        for j, (a, pl, ent) in enumerate(self.planos):
            if t >= a - 1e-9: act, t0, entrada = j, a, ent
        if act is None: return negro(self.ctx).convert('RGB')
        F = self._pinta(act, t)
        k = round((t - t0) * self.ctx.fps)
        if entrada == 'franjas' and act > 0 and k < 3:              # la imagen nueva llega en tres franjas
            G = self._pinta(act - 1, t0 - 1 / self.ctx.fps)
            for a, b in [[(0.30, 0.43)], [(0.30, 0.43), (0.62, 0.80)], [(0.08, 0.20), (0.30, 0.43), (0.62, 0.80)]][k]:
                G.paste(F.crop((0, int(a * self.ctx.H), self.ctx.W, int(b * self.ctx.H))), (0, int(a * self.ctx.H)))
            F = G
        return F.convert('RGB')

    def hoja(self, ruta, cada=0.5, ancho=180, cols=8):
        """Una imagen con un fotograma cada `cada` segundos, con su tiempo encima: para revisar sin ver el vídeo."""
        ts = [k * cada for k in range(int(self.ctx.dur / cada) + 1)]; h = int(ancho * self.ctx.H / self.ctx.W)
        G = Image.new('RGB', (cols * (ancho + 4) + 4, math.ceil(len(ts) / cols) * (h + 4) + 4), (40, 40, 40)); d = ImageDraw.Draw(G)
        for j, t in enumerate(ts):
            x, y = 4 + (j % cols) * (ancho + 4), 4 + (j // cols) * (h + 4)
            G.paste(self.fotograma(min(int(round(t * self.ctx.fps)), int(self.ctx.dur * self.ctx.fps) - 1)).resize((ancho, h)), (x, y))
            d.text((x + 4, y + 4), f'{t:.1f}', fill=(255, 220, 0))
        G.save(ruta, quality=90); return ruta

    def empalmes(self):
        """Cuánto cambia la imagen en cada corte entre planos (0 = idéntica, 100 = todo distinto)."""
        out = []
        for k in range(1, len(self.planos)):
            t = self.planos[k][0]; i = int(round(t * self.ctx.fps))
            a = np.asarray(self.fotograma(i - 1).resize((108, 192)), np.float32); b = np.asarray(self.fotograma(i).resize((108, 192)), np.float32)
            out.append((t, self.ctx.cfg['planos'][k - 1]['tipo'], self.ctx.cfg['planos'][k]['tipo'], float(np.abs(a - b).mean() / 2.55)))
        return out

    def gif(self, ruta, desde, hasta, ancho=270, fps=12):
        """Un GIF pequeño de un tramo, sin metadatos."""
        c = self.ctx; tmp = str(ruta) + '.tmp.mp4'
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{c.W}x{c.H}', '-r', str(c.fps),
                              '-i', '-', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(int(desde * c.fps), int(hasta * c.fps)): p.stdin.write(self.fotograma(i).tobytes())
        p.stdin.close(); p.wait()
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-vf', f'fps={fps},scale={ancho}:-1:flags=lanczos,split[a][b];'
                        '[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4', '-map_metadata', '-1', str(ruta)], check=True)
        os.remove(tmp); return ruta

    def video(self, ruta, con_sonido=True):
        c = self.ctx; n = int(round(c.dur * c.fps)); mudo = str(ruta) + '.mudo.mp4'
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{c.W}x{c.H}', '-r', str(c.fps),
                              '-i', '-', '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', mudo], stdin=subprocess.PIPE)
        for i in range(n): p.stdin.write(self.fotograma(i).tobytes())
        p.stdin.close(); p.wait()
        if not con_sonido: os.replace(mudo, ruta); return ruta
        cfg = json.loads(json.dumps(c.cfg))
        if cfg.get('musica'): cfg['musica']['archivo'] = c.ruta(cfg['musica']['archivo'])
        for v in cfg.get('voces', []): v['archivo'] = c.ruta(v['archivo']); v['en'] = c.t(v['en'])
        for s in cfg.get('sonidos', []): s['archivo'] = c.ruta(s['archivo']); s['en'] = c.t(s['en'])
        wav = str(ruta) + '.wav'; audio.guardar_wav(audio.mezclar(cfg, c.dur), wav)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mudo, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '256k', '-af', 'loudnorm=I=-14:TP=-1.5', '-ar', '48000', '-movflags', '+faststart', str(ruta)], check=True)
        os.remove(mudo); os.remove(wav); return ruta


def main():
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    m = Montaje(sys.argv[1]); cfg = m.ctx.cfg
    salida = m.ctx.ruta(cfg.get('salida', 'salida/video.mp4')); os.makedirs(os.path.dirname(salida), exist_ok=True)
    for linea in getattr(m, 'informe', []): print('comprimida:', linea)
    if '--gif' in sys.argv:
        a = sys.argv.index('--gif'); print('gif:', m.gif(sys.argv[a + 3], float(sys.argv[a + 1]), float(sys.argv[a + 2]))); return
    print('hoja:', m.hoja(salida.rsplit('.', 1)[0] + '-hoja.jpg'))
    for t, a, b, dif in m.empalmes():
        print(f'empalme {t:6.2f}s  {a} → {b}: cambia {dif:4.1f} %' + ('   (casi idéntico: empalme por continuidad)' if dif < 4 else ''))
    if '--hoja' not in sys.argv:
        print('vídeo:', m.video(salida, con_sonido='--sin-sonido' not in sys.argv))


if __name__ == '__main__':
    main()
