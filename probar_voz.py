"""Prueba en vivo: voz del asistente + transcripción + diálogo con herramientas."""
import base64
import time

from asistente import cerebro, voz

PRUEBAS = [
    "Hola, ¿quién sos?",
    "¿Qué hora es?",
    "¿Cuánta memoria RAM me queda?",
    "Sacame una captura de pantalla.",
    "¿Qué ves en mi pantalla?",
]


def main() -> int:
    cer = cerebro.Cerebro()
    cer.confirmador = None  # todas las pruebas son seguras
    ok = 0
    for orden in PRUEBAS:
        print(f"\n>>> {orden}", flush=True)
        t0 = time.time()
        try:
            respuesta = cer.responder(orden)
        except Exception as e:
            respuesta = f"ERROR: {e.__class__.__name__}: {e}"
        print(f"<<< ({time.time() - t0:.1f}s)", flush=True)
        voz.hablar(respuesta)
        if not respuesta.startswith(("ERROR", "Me enredé")):
            ok += 1
    print(f"\n[resumen] {ok}/{len(PRUEBAS)} OK", flush=True)
    return 0 if ok == len(PRUEBAS) else 1


if __name__ == "__main__":
    raise SystemExit(main())