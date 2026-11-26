"""Mide la forma de uno o varios temas para elegir música con forma (arranque, entrada, parones, final).

    python -m ritmo.medir tema1.mp3 tema2.mp3
"""
import sys
from .audio import medir

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    for f in sys.argv[1:]:
        r = medir(f)
        print(f"\n{f}\n  duración {r['duracion']} s · tempo {r['tempo']} ppm · peso de la batería {r['peso_bateria']}")
        print(f"  parones: {r['parones'] or 'ninguno'} · último golpe fuerte: {r['ultimo_golpe']} s")
        print('  energía por segundo (dB):', ' '.join(f'{v:.0f}' for v in r['energia_por_segundo']))
