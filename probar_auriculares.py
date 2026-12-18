"""Prueba de loopback con los auriculares: graba del mic y lo reproduce por los buds."""
import time

import numpy as np
import sounddevice as sd

from asistente import audio, config, dispositivos, voz

print("[entrada] micrófono:", dispositivos.describir(config.DISPOSITIVO_ENTRADA, entrada=True))
print("[salida ] auriculares:", dispositivos.describir(config.DISPOSITIVO_SALIDA, entrada=False))
micro = audio.Microfono()

print("\n[loopback] en 3 segundos empiezo a grabar 4 segundos: hablá algo...", flush=True)
for i in (3, 2, 1):
    print(f"   {i}...", flush=True)
    time.sleep(1)
pcm = micro.prueba(4)
audio_pcm = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
print(f"[loopback] {len(pcm) / 2 / audio.SR:.1f}s grabados; reproduciendo...", flush=True)
salida = dispositivos.resolver(config.DISPOSITIVO_SALIDA, entrada=False)
sd.play(audio_pcm, samplerate=audio.SR, blocking=True, device=salida)

print("\n[tts] ahora pruebo la voz del asistente por los buds:", flush=True)
voz.hablar("Si me escuchás por los auriculares, la configuración quedó perfecta.", forzar=True)
print("[loopback] listo.", flush=True)