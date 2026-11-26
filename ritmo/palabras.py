"""Saca el momento de cada palabra de una grabación de voz (con Whisper, en tu ordenador) en el formato
que usa la configuración: "palabras": [["HOLA", 0.42], ...]

    python -m ritmo.palabras mi-voz.m4a                 → imprime la lista
    python -m ritmo.palabras mi-voz.m4a --desfase 1.8   → suma 1,8 s (si la voz no empieza en el 0 del vídeo)

Necesita `pip install faster-whisper`. Revisa los tiempos a mano: Whisper suele adelantarse unas décimas.
"""
import sys, json
import numpy as np
from .audio import cargar

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    from faster_whisper import WhisperModel
    import librosa
    desfase = float(sys.argv[sys.argv.index('--desfase') + 1]) if '--desfase' in sys.argv else 0.0
    a = cargar(sys.argv[1]).mean(axis=0).astype(np.float32)
    a16 = librosa.resample(a, orig_sr=44100, target_sr=16000)
    segs, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(a16, language='es', word_timestamps=True)
    lista = [[w.word.strip().strip('.,;:!?¡¿').upper(), round(w.start + desfase, 2)] for s in segs for w in s.words]
    print(json.dumps(lista, ensure_ascii=False))
