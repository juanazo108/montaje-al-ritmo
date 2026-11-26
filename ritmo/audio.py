"""Audio: cargar cualquier archivo, medir la música, encontrar golpes, montar la pista y mezclar.

Todo trabaja con arrays de numpy estéreo (2, n) a 44,1 kHz.
"""
import subprocess
import numpy as np

SR = 44100


def cargar(ruta, desde=0.0, dur=None):
    """Lee cualquier audio o vídeo (mp3, m4a, wav, mov…) con ffmpeg y lo devuelve estéreo."""
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(desde)] + (['-t', str(dur)] if dur else []) + \
          ['-i', str(ruta), '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).T.astype(np.float64)


def guardar_wav(a, ruta):
    import soundfile as sf
    sf.write(str(ruta), np.clip(a, -1, 1).T, SR)


def db(x):
    return 10 ** (x / 20)


def rms(a):
    return float(np.sqrt(np.mean(a ** 2)) + 1e-9)


def rms_activo(a):
    """Nivel de una voz solo donde suena (tramos de 20 ms a menos de 30 dB del más fuerte).
    Sirve para igualar voces grabadas por separado aunque tengan silencios distintos."""
    m = a.mean(axis=0) if a.ndim == 2 else a
    h = int(0.02 * SR); k = max(1, len(m) // h)
    e = np.sqrt(np.mean(m[:k * h].reshape(k, h) ** 2, axis=1))
    act = e[e > e.max() * db(-30)]
    return float(np.sqrt(np.mean(act ** 2)) + 1e-9)


# ------------------------------------------------------------------ medir y encontrar golpes
def golpes(a, desde=0.0, hasta=None, fuerza_min=0.0):
    """Instantes (s) de los golpes de una pista ya montada: picos de ataque (onsets) con su fuerza."""
    import librosa
    m = a.mean(axis=0).astype(np.float32); hop = 256
    on = librosa.onset.onset_strength(y=m, sr=SR, hop_length=hop)
    t = librosa.frames_to_time(np.arange(len(on)), sr=SR, hop_length=hop)
    pk = librosa.util.peak_pick(on, pre_max=2, post_max=2, pre_avg=6, post_avg=6,
                                delta=np.percentile(on, 60) * 0.3, wait=3)
    mx = on.max() + 1e-9
    hasta = t[-1] if hasta is None else hasta
    return [(float(t[i]), float(on[i] / mx)) for i in pk if desde <= t[i] <= hasta and on[i] / mx >= fuerza_min]


def pulsos(a):
    """El pulso (beat) de la pista, en segundos."""
    import librosa
    m = a.mean(axis=0).astype(np.float32)
    _, b = librosa.beat.beat_track(y=m, sr=SR, units='time')
    return [float(x) for x in b]


def golpes_para(a, n, desde, hasta, separacion=0.07):
    """n instantes sobre golpes REALES entre `desde` y `hasta`: el primero, el golpe más cercano a `desde`;
    el último, el más cercano a `hasta`; en medio, los más fuertes con al menos `separacion` s entre sí.
    Si no hay bastantes golpes, rellena en los huecos más grandes. Devuelve [(t, 'golpe'|'relleno')]."""
    g = golpes(a, desde - 0.06, hasta + 0.08) or [(desde, 1.0), (hasta, 1.0)]
    pri = min(g, key=lambda x: abs(x[0] - desde))[0]; ult = min(g, key=lambda x: abs(x[0] - hasta))[0]
    el = [pri, ult] if n > 1 else [pri]
    for t, _ in sorted(g, key=lambda x: -x[1]):
        if len(el) >= n: break
        if pri < t < ult and all(abs(t - e) >= separacion for e in el): el.append(t)
    while len(el) < n:
        el.sort(); hueco, i = max((el[i + 1] - el[i], i) for i in range(len(el) - 1)); el.append(el[i] + hueco / 2)
    reales = [x[0] for x in g]
    return [(t, 'golpe' if any(abs(t - r) < 1e-3 for r in reales) else 'relleno') for t in sorted(el)]


def medir(ruta):
    """Resumen de la forma de un tema: tempo, energía por segundo, parones, golpes fuertes y cómo acaba."""
    import librosa
    y, sr = librosa.load(str(ruta), sr=22050, mono=True); dur = len(y) / sr
    tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
    H, P = librosa.effects.hpss(y)
    bateria = float(np.sum(P ** 2) / (np.sum(H ** 2) + np.sum(P ** 2) + 1e-9))
    r = librosa.feature.rms(y=y, hop_length=512)[0]; t = librosa.frames_to_time(np.arange(len(r)), sr=sr, hop_length=512)
    d = librosa.amplitude_to_db(r, ref=np.max(r))
    por_segundo = [round(float(np.mean(d[(t >= k) & (t < k + 1)])), 1) for k in range(int(dur))]
    parones, i, bajo = [], 0, d < -30
    while i < len(bajo):
        if bajo[i]:
            j = i
            while j < len(bajo) and bajo[j]: j += 1
            if t[min(j, len(t) - 1)] - t[i] >= 0.12 and 2 < t[i] < dur - 4: parones.append((round(float(t[i]), 2), round(float(t[min(j, len(t) - 1)] - t[i]), 2)))
            i = j
        else: i += 1
    vivo = t[d > -20]; ultimo = float(vivo[-1]) if len(vivo) else dur
    return dict(duracion=round(dur, 1), tempo=round(float(np.atleast_1d(tempo)[0]), 1), peso_bateria=round(bateria, 2),
                energia_por_segundo=por_segundo, parones=parones, ultimo_golpe=round(ultimo, 2))


# ------------------------------------------------------------------ montar la pista de música
def cola_de_sala(a, seg=2.0, mezcla=0.55):
    """Alarga un golpe con una cola de sala sintética: para un final marcado cuando el tema acaba en fundido."""
    from scipy.signal import fftconvolve
    rng = np.random.default_rng(7); n = int(seg * SR)
    ir = rng.standard_normal((2, n)) * np.exp(-np.linspace(0, 7.0, n))[None, :]
    wet = np.stack([fftconvolve(a[c], ir[c])[: a.shape[1] + n] for c in range(2)])
    wet *= rms(a) / (rms(wet) + 1e-9) * mezcla
    seco = np.zeros_like(wet); seco[:, :a.shape[1]] = a
    return seco + wet


def montar_musica(cfg, dur):
    """La pista de música según la configuración:
       musica.archivo, musica.desde (segundo del tema que suena en el 0 del vídeo),
       musica.parones: [[inicio, fin], ...] en segundos del vídeo (silencio de verdad),
       musica.vuelve_en: [[segundo_del_video, segundo_del_tema], ...] (saltos dentro del tema),
       musica.golpe_final: {en: s del vídeo, golpe: s del tema, cola: s}."""
    m = cfg['musica']; tema = cargar(m['archivo'])
    out = np.zeros((2, int(dur * SR)))
    saltos = sorted([(0.0, m.get('desde', 0.0))] + [tuple(x) for x in m.get('vuelve_en', [])])
    for k, (tv, tt) in enumerate(saltos):
        fin = saltos[k + 1][0] if k + 1 < len(saltos) else dur
        a = tema[:, int(tt * SR):int((tt + fin - tv) * SR)]; i0 = int(tv * SR); n = min(a.shape[1], out.shape[1] - i0)
        f = int(0.01 * SR); a = a.copy(); a[:, :f] *= np.linspace(0, 1, f)
        out[:, i0:i0 + n] = a[:, :n]
    for a0, a1 in m.get('parones', []):                       # silencio seco, con 40 ms para no chasquear
        i0, i1 = int(a0 * SR), int(a1 * SR); f = int(0.04 * SR)
        out[:, max(0, i0 - f):i0] *= np.linspace(1, 0, min(f, i0))
        out[:, i0:i1] = 0
    gf = m.get('golpe_final')
    if gf:
        i0 = int(gf['en'] * SR); out[:, i0:] = 0
        golpe = tema[:, int(gf['golpe'] * SR):int((gf['golpe'] + 0.32) * SR)].copy()
        f = int(0.06 * SR); golpe[:, -f:] *= np.linspace(1, 0, f)
        golpe = cola_de_sala(golpe, gf.get('cola', 2.0)) * gf.get('ganancia', 1.5)
        n = min(golpe.shape[1], out.shape[1] - i0); out[:, i0:i0 + n] += golpe[:, :n]
    return out


# ------------------------------------------------------------------ mezcla
def apartar(n, tramos, profundidad_db, baja=0.10, sube=0.25):
    """Curva de ganancia que baja el fondo mientras suena una voz, con rampas suaves (sin cortes)."""
    g = np.ones(n); p = db(profundidad_db); b, s = int(baja * SR), int(sube * SR)
    for t0, t1 in tramos:
        j0, j1 = int(t0 * SR), int(t1 * SR)
        a = max(0, j0 - b); g[a:j0] = np.minimum(g[a:j0], np.linspace(1, p, j0 - a))
        g[j0:j1] = np.minimum(g[j0:j1], p)
        e = min(n, j1 + s); g[j1:e] = np.minimum(g[j1:e], np.linspace(p, 1, e - j1))
    return g


def tramos_de_voz(a, umbral_db=-35, minimo=0.15):
    """Dónde se habla en una pista de voz (para apartar la música solo ahí)."""
    m = a.mean(axis=0); h = int(0.02 * SR); k = len(m) // h
    e = 20 * np.log10(np.sqrt(np.mean(m[:k * h].reshape(k, h) ** 2, axis=1)) + 1e-9)
    on = e > (e.max() + umbral_db); out = []; i = 0
    while i < k:
        if on[i]:
            j = i
            while j < k and on[j]: j += 1
            if (j - i) * 0.02 >= minimo: out.append((i * 0.02, j * 0.02))
            i = j
        else: i += 1
    return out


def mezclar(cfg, dur):
    """Voz + música (apartándose de la voz) + sonidos, normalizado. Devuelve el array estéreo."""
    n = int(dur * SR); voz = np.zeros((2, n)); habla = []
    nivel_voz = 0.08
    for v in cfg.get('voces', []):                          # [{archivo, desde, dur, en}]
        a = cargar(v['archivo'], v.get('desde', 0.0), v.get('dur'))
        f = int(0.03 * SR); a[:, :f] *= np.linspace(0, 1, f); a[:, -f:] *= np.linspace(1, 0, f)
        a *= nivel_voz / rms_activo(a)                      # todas las voces al mismo nivel
        j = int(v['en'] * SR); m = min(a.shape[1], n - j); voz[:, j:j + m] += a[:, :m]
        habla += [(v['en'] + t0, v['en'] + t1) for t0, t1 in tramos_de_voz(a)]
    mus = montar_musica(cfg, dur) if cfg.get('musica') else np.zeros((2, n))
    if np.any(mus): mus *= 0.11 / rms(mus[:, np.abs(mus[0]) > 1e-6])
    sfx = np.zeros((2, n))
    for s in cfg.get('sonidos', []):                        # [{archivo, en, desde, dur, db}]
        a = cargar(s['archivo'], s.get('desde', 0.0), s.get('dur'))
        a *= 0.1 / rms(a) * db(s.get('db', -6) + 6)
        f = int(0.05 * SR); a[:, -f:] *= np.linspace(1, 0, f)
        j = int(s['en'] * SR); m = min(a.shape[1], n - j); sfx[:, j:j + m] += a[:, :m]
    g = apartar(n, habla, cfg.get('apartar_db', -9))
    mix = voz + (mus + sfx) * g
    f = int(0.25 * SR); mix[:, -f:] *= np.linspace(1, 0, f) ** 2
    return mix * 0.89 / max(1e-9, np.abs(mix).max())
