"""Salida de voz del asistente.

Voz principal: Gemini TTS (Interactions API, modelo *-tts) con voz femenina
argentina configurable; el audio alimenta el visualizador de la GUI.
Respaldo: voz sintética de Windows (SAPI) si falla la API.
"""
import base64
import contextlib
import io
import subprocess
import threading
import time
import wave

import numpy as np
import sounddevice as sd
from google import genai

from asistente import config, dispositivos, niveles
from asistente.niveles import niveles as medidor

_instancia = None


def _cliente():
    global _instancia
    if _instancia is None:
        _instancia = genai.Client(
            api_key=config.GEMINI_API_KEY,
            http_options={"api_version": "v1beta", "timeout": 8000},
        )
    return _instancia


def _voz_local(texto: str) -> None:
    """Voz sintética de Windows (SAPI)."""
    b64 = base64.b64encode(texto.encode("utf-8")).decode()
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        f"$t=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{b64}')); "
        "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate=1; $s.Speak($t)"
    )
    with contextlib.redirect_stderr(io.StringIO()):
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], check=False)


def _pcm_desde_wav(wav: bytes) -> tuple[np.ndarray, int]:
    """Convierte bytes WAV a (array int16, sample_rate)."""
    with wave.open(io.BytesIO(wav), "rb") as w:
        canales = w.getnchannels()
        rate = w.getframerate()
        ancho = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if ancho == 2:
        audio = np.frombuffer(raw, dtype=np.int16)
    elif ancho == 1:
        audio = (np.frombuffer(raw, dtype=np.uint8).astype(np.int16) - 128) * 256
    elif ancho == 4:
        audio = (np.frombuffer(raw, dtype=np.int32) >> 16).astype(np.int16)
    else:
        raise ValueError(f"formato WAV no soportado ({ancho} bytes por muestra)")
    if canales > 1:  # mezclar a mono
        audio = audio.reshape(-1, canales).mean(axis=1).astype(np.int16)
    return audio, rate


def _reproducir_con_nivel(pcm: np.ndarray, rate: int, device: int | None) -> None:
    """Reproduce el audio y empuja los niveles en tiempo real al visualizador."""
    paso = max(1, rate // 20)  # frames de ~50 ms
    marcos = [
        float(np.sqrt(np.mean(pcm[i : i + paso].astype(np.float64) ** 2)))
        for i in range(0, len(pcm) - paso + 1, paso)
    ]

    def _empujar() -> None:
        t0 = time.perf_counter()
        for i, rms in enumerate(marcos):
            medidor.empujar(rms)
            objetivo = (i + 1) * paso / rate
            while time.perf_counter() - t0 < objetivo:
                time.sleep(0.002)

    hilo = threading.Thread(target=_empujar, daemon=True)
    hilo.start()
    intentos = [device, None] if device is not None else [None]
    try:
        for dev in intentos:
            try:
                nombre = "predeterminado" if dev is None else str(dev)
                print(f"[voz] reproduciendo por: {nombre}")
                sd.play(pcm, samplerate=rate, blocking=True, device=dev)
                return
            except sd.PortAudioError as e:
                print(f"[voz] no pude reproducir por el dispositivo {dev} ({e}); uso el predeterminado")
    finally:
        hilo.join(timeout=1.0)
        medidor.empujar(0.0)
    raise RuntimeError("no se pudo reproducir el audio por ningún dispositivo")


def _entrada(texto: str):
    """Texto pelado, o con anotación de estilo si configuraste ESTILO_TTS."""
    estilo = (config.ESTILO_TTS or "").strip()
    if not estilo:
        return texto
    return [
        {
            "type": "user_input",
            "content": [
                {
                    "type": "text",
                    "text": texto,
                    "annotations": [{"type": "speech_metadata", "style": estilo}],
                }
            ],
        }
    ]


def _decir_con_gemini(texto: str) -> bool:
    inter = _cliente().interactions.create(
        model=config.MODELO_TTS,
        input=_entrada(texto),
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": config.VOZ_TTS}]},
        store=False,
    )
    salida = getattr(inter, "output_audio", None)
    if not salida or not getattr(salida, "data", None):
        return False
    pcm, rate = _pcm_desde_wav(base64.b64decode(salida.data))
    # Re-resolver en cada reproducción: los auriculares Bluetooth se conectan solos.
    salida_dev = dispositivos.resolver(config.DISPOSITIVO_SALIDA, entrada=False)
    aviso = dispositivos.advertencia_si_no_encuentra(config.DISPOSITIVO_SALIDA, entrada=False)
    if aviso:
        print(aviso)
    _reproducir_con_nivel(pcm, rate, salida_dev)
    return True


def hablar(texto: str, forzar: bool = False) -> None:
    """Dice `texto` en voz alta (si está habilitado) y siempre lo imprime."""
    if not texto:
        return
    print(f"[asistente] {texto}")
    if not (config.HABLAR or forzar):
        return
    try:
        if _decir_con_gemini(texto):
            return
        print("[voz] Gemini no devolvió audio; uso la voz local")
    except Exception as e:
        print(f"[voz] TTS falló, uso la voz local ({e.__class__.__name__}: {str(e)[:100]})")
    _voz_local(texto)


# --- modo sin voz de red (por si queda sin cuota) ---
def hablar_local_siempre(texto: str) -> None:
    print(f"[asistente] {texto}")
    _voz_local(texto)