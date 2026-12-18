"""Captura de audio del micrófono con detección de voz (VAD por energía)."""
import queue as _q
import sys
import threading
import time

from collections import deque

import numpy as np
import sounddevice as sd

from asistente.niveles import niveles as medidor

SR = 16000          # 16 kHz mono: formato que entiende Gemini (audio/L16)
BLOCK = 512         # ~32 ms por lectura


class TextoRecibido(Exception):
    """El usuario escribió una orden mientras el micrófono estaba grabando."""

    def __init__(self, texto: str | None):
        self.texto = texto
        super().__init__(str(texto))


def _rms(bloque: np.ndarray) -> float:
    return float(np.sqrt(np.mean(bloque.astype(np.float64) ** 2))) if bloque.size else 0.0


class Microfono:
    """Graba una orden: espera a que hables, guarda hasta que calles."""

    def __init__(
        self,
        umbral: int | None = None,
        silencio_fin: float | None = None,
        max_duracion: float | None = None,
    ):
        from asistente import config, dispositivos

        self.umbral = umbral if umbral is not None else config.UMBRAL_VOZ
        self.silencio_fin = silencio_fin if silencio_fin is not None else config.SILENCIO_FIN
        self.max_duracion = max_duracion if max_duracion is not None else config.MAX_DURACION
        self.ruido_ambiente = None
        self.evento_parar = None  # threading.Event opcional: aborta la grabación
        self.entrada_texto = None  # queue opcional: órdenes escritas interrumpen la grabación
        self.max_espera_inicial = 3.0  # segundos máximos esperando la primera voz
        aviso = dispositivos.advertencia_si_no_encuentra(config.DISPOSITIVO_ENTRADA, entrada=True)
        if aviso:
            print(aviso)
        self.dispositivo = dispositivos.resolver(config.DISPOSITIVO_ENTRADA, entrada=True)

    # ------------------------------------------------------------------ utils
    def calibrar(self, segundos: float = 0.5) -> float:
        """Mide el ruido de fondo para ajustar el umbral automáticamente.

        Nunca se bloquea: lee en un hilo aparte con cola; si el dispositivo de
        entrada no envía datos (Bluetooth colgado), se agota el timeout y usa
        umbral por defecto.
        """
        cola: _q.Queue = _q.Queue()
        leidos: list[float] = []
        stop = threading.Event()

        def lector():
            try:
                with self._abrir_entrada() as stream:
                    while not stop.is_set():
                        data, _ = stream.read(BLOCK)
                        cola.put(data)
            except Exception:
                pass

        h = threading.Thread(target=lector, daemon=True)
        h.start()

        t0 = time.time()
        while time.time() - t0 < segundos:
            try:
                data = cola.get(timeout=0.1)
                leidos.append(_rms(np.frombuffer(data, dtype=np.int16)))
            except _q.Empty:
                continue

        stop.set()
        h.join(timeout=1)

        if not leidos:
            self.ruido_ambiente = 0.0
            self.umbral = max(self.umbral, 150)
            print(f"[mic] sin datos de entrada -> umbral={self.umbral}")
        else:
            self.ruido_ambiente = float(np.median(leidos))
            self.umbral = max(self.umbral, int(self.ruido_ambiente * 3), 150)
            print(f"[mic] ruido ambiente={self.ruido_ambiente:.0f} -> umbral={self.umbral}")
        return self.umbral

    def hay_mic(self) -> bool:
        try:
            dispositivos = sd.query_devices()
        except Exception:
            return False
        return any(d.get("max_input_channels", 0) > 0 for d in dispositivos)

    def _abrir_entrada(self):
        """Abre el stream probando el dispositivo configurado y luego el predeterminado."""
        intentos: list[int | None] = []
        if self.dispositivo is not None:
            intentos.append(self.dispositivo)
        intentos.append(None)
        error = None
        for dev in intentos:
            try:
                return sd.RawInputStream(
                    samplerate=SR, channels=1, dtype="int16", blocksize=BLOCK, device=dev
                )
            except sd.PortAudioError as e:
                error = e
                if dev is not None:
                    print(f"[mic] no pude abrir el dispositivo {dev} ({e}); uso el predeterminado")
                    self.dispositivo = None
        raise error

    # ------------------------------------------------------------- grabación
    def grabar(self) -> bytes:
        """Devuelve PCM s16le mono 16 kHz listo para mandar a Gemini."""
        if self.ruido_ambiente is None:
            self.calibrar()

        cuadros: list[bytes] = []
        empezado = False
        silencio = 0.0
        duracion = 0.0
        esperando_voz = 0.0  # segundos transcurridos sin detectar voz aún

        with self._abrir_entrada() as stream:
            while True:
                # Una orden escrita en la GUI interrumpe la grabación al instante
                # (el micrófono puede estar esperando voz que nunca llega).
                if self.entrada_texto is not None:
                    try:
                        raise TextoRecibido(self.entrada_texto.get_nowait())
                    except _q.Empty:
                        pass

                data, _ = stream.read(BLOCK)
                bloque = np.frombuffer(data, dtype=np.int16)
                energia = _rms(bloque)
                medidor.empujar(energia)

                if self.evento_parar is not None and self.evento_parar.is_set():
                    break

                if not empezado:
                    if energia > self.umbral:
                        empezado = True
                        silencio = 0.0
                        print("[mic] hablando...", file=sys.stderr)
                        cuadros.append(data)
                    else:
                        esperando_voz += BLOCK / SR
                        if esperando_voz >= self.max_espera_inicial:
                            break  # se acabó el tiempo esperando voz
                else:
                    cuadros.append(data)
                    if energia > self.umbral * 0.6:
                        silencio = 0.0
                    else:
                        silencio += BLOCK / SR
                    duracion += BLOCK / SR

                if empezado and (silencio >= self.silencio_fin or duracion >= self.max_duracion):
                    break

        audio = b"".join(cuadros)
        if not audio:
            raise RuntimeError("No se capturó audio")
        return audio

    def grabar_orden(self) -> bytes | None:
        """Igual que grabar(), pero devuelve None si no se detectó voz a tiempo.

        TextoRecibido se propaga: es una orden escrita, no un error del mic.
        """
        try:
            return self.grabar()
        except TextoRecibido:
            raise
        except Exception as e:  # pragma: no cover
            print(f"[mic] error: {e}")
            return None

    # ------------------------------------------------------------- pruebas
    def prueba(self, segundos: int = 3) -> bytes:
        """Graba `segundos` fijos (para probar el micrófono)."""
        with self._abrir_entrada() as stream:
            cuadros = [stream.read(BLOCK)[0] for _ in range(int(segundos * SR / BLOCK))]
        return b"".join(cuadros)


def segundos_a_pcm_bytes(pcm: bytes) -> float:
    return len(pcm) / 2 / SR