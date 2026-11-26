"""Rehace los GIF de docs/ a partir de los ejemplos (hace falta haber ejecutado antes crear_material.py).

    python ejemplos/hacer_gifs.py
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__)); DOCS = os.path.join(AQUI, '..', 'docs')
sys.path.insert(0, os.path.join(AQUI, '..'))
from ritmo.montaje import Montaje


def a_gif(cuadros, ruta, fps=10):
    """Cuadros RGB (PIL) → GIF con paleta propia y sin metadatos."""
    w, h = cuadros[0].size; tmp = ruta + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                          '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for c in cuadros: p.stdin.write(c.convert('RGB').tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-vf', 'split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4',
                    '-map_metadata', '-1', ruta], check=True)
    os.remove(tmp); print('gif:', os.path.normpath(ruta))


def tramo(m, desde, hasta, ancho=240, fps=10, pinta=None):
    c = m.ctx; h = int(ancho * c.H / c.W) // 2 * 2; out = []
    for t in np.arange(desde, hasta, 1 / fps):
        F = pinta(t) if pinta else m.fotograma(int(round(t * c.fps)))
        out.append(F.convert('RGB').resize((ancho, h), Image.LANCZOS))
    return out


def rotula(im, texto):
    d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 26], fill=(0, 0, 0)); d.text((8, 7), texto, fill=(255, 220, 0)); return im


if __name__ == '__main__':
    # cada GIF empieza en un momento con algo reconocible, no en un color plano: hay vistas que enseñan el primer
    # fotograma antes de animar
    a_gif(tramo(Montaje(os.path.join(AQUI, 'ejemplo.json')), 0.6, 15.5), os.path.join(DOCS, 'ejemplo.gif'))
    cfg = os.path.join(AQUI, 'escenas.json'); m = Montaje(cfg)
    for nombre, a, b in [('tiras', 0.3, 3.6), ('anillos', 3.85, 7.0), ('escenario', 7.35, 10.5), ('azulejos', 10.7, 15.5)]:
        a_gif(tramo(m, a, b), os.path.join(DOCS, f'escena-{nombre}.gif'))

    # comprimir frente a cortar: la misma escena de azulejos metida en 5 s de dos maneras
    datos = json.load(open(cfg, encoding='utf8')); pl = datos['planos'][3]; natural = pl['comprimir']['dura']; pl.pop('comprimir')
    datos['duracion'] = 10.5 + natural; tmp = os.path.join(AQUI, '_sin-comprimir.json')
    json.dump(datos, open(tmp, 'w', encoding='utf8')); sin = Montaje(tmp); os.remove(tmp)
    corte = natural - 5.0                                           # cortar: se tira el principio y lo demás aparece ya puesto
    izq = tramo(sin, 10.7, 15.5, 200, pinta=lambda t: sin._pinta(3, t + corte))
    der = tramo(m, 10.7, 15.5, 200)
    lado = [Image.new('RGB', (408, izq[0].height), (30, 30, 30)) for _ in izq]
    for L, a, b in zip(lado, izq, der):
        L.paste(rotula(a.copy(), 'CORTAR'), (0, 0)); L.paste(rotula(b.copy(), 'COMPRIMIR'), (208, 0))
    a_gif(lado, os.path.join(DOCS, 'comprimir.gif'))
