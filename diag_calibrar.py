"""Diagnóstico directo: abre el stream de entrada con timeout."""
import threading
import time

import sounddevice as sd
import numpy as np

SR = 16000
BLOCK = 512

def _rms(b):
    return float(np.sqrt(np.mean(b.astype(np.float64) ** 2))) if b.size else 0.0

resultado = []

def abrir_y_calibrar():
    print("[diag] listando dispositivos...")
    for i, d in enumerate(sd.query_devices()):
        print(f"  [{i}] {d['name']} in={d['max_input_channels']} out={d['max_output_channels']} api={d['hostapi']}")
    
    print("[diag] intentando abrir stream de entrada...")
    try:
        with sd.RawInputStream(samplerate=SR, channels=1, dtype="int16", blocksize=BLOCK, device=None) as stream:
            print("[diag] stream abierto OK")
            t0 = time.time()
            while time.time() - t0 < 2:
                data, _ = stream.read(BLOCK)
                bloque = np.frombuffer(data, dtype=np.int16)
                print(f"[diag] leído: rms={_rms(bloque):.0f}")
    except Exception as e:
        print(f"[diag] ERROR: {type(e).__name__}: {e}")

h = threading.Thread(target=abrir_y_calibrar, daemon=True)
h.start()
h.join(timeout=6)
if h.is_alive():
    print("[diag] TIEMPO AGOTADO: el stream se bloqueó (no hay mic enviando datos)")
else:
    print("[diag] terminado sin bloqueo")
