"""Niveles de audio en tiempo real, compartidos entre el asistente y la GUI.

El micrófono y la voz del asistente "empujan" el nivel actual acá; la ventana
lee el historial para dibujar el visualizador.
"""
import math
import threading
from collections import deque

TECHO_RMS = 4000.0  # RMS (int16) que consideramos "volumen máximo"


def normalizar(rms: float, techo: float = TECHO_RMS) -> float:
    """Convierte un RMS de int16 a 0..1 con curva suave (más sensible a lo bajo)."""
    if rms <= 0:
        return 0.0
    return min(1.0, math.pow(rms / techo, 0.65))


def mezclar_color(c1: tuple, c2: tuple, t: float) -> str:
    """Interpolación lineal entre dos colores RGB -> '#rrggbb'."""
    t = max(0.0, min(1.0, t))
    r, g, b = (int(a + (b_ - a) * t) for a, b_ in zip(c1, c2))
    return f"#{r:02x}{g:02x}{b:02x}"


class _Niveles:
    def __init__(self):
        self._lock = threading.Lock()
        self._valores: deque = deque(maxlen=96)
        self._valores.append(0.0)

    def empujar(self, rms: float) -> None:
        with self._lock:
            self._valores.append(max(0.0, float(rms)))

    def ultimos(self, n: int) -> list[float]:
        with self._lock:
            vals = list(self._valores)
        if len(vals) < n:
            vals = [0.0] * (n - len(vals)) + vals
        return vals[-n:]

    def actual(self) -> float:
        return self.ultimos(1)[-1]

    def limpiar(self) -> None:
        with self._lock:
            self._valores.clear()
            self._valores.append(0.0)


niveles = _Niveles()