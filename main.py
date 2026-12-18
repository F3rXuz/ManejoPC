"""Asistente de voz: escuchás una orden, Gemini decide, la PC la ejecuta.

Uso:
    py main.py            # modo voz en la consola
    py main.py --texto    # modo texto: escribís las órdenes
    py main.py --prueba   # prueba el micrófono y la API
    py gui.py             # ventanita con botón de encendido y visualizador
"""
import sys
import time

from asistente import audio, cerebro, nucleo, voz, config


def _prueba() -> int:
    micro = audio.Microfono()
    cer = cerebro.Cerebro()
    print("[prueba] grabando 3 segundos... hablá algo")
    pcm = micro.prueba(3)
    print("[prueba] transcribiendo con Gemini...")
    t0 = time.time()
    texto = cer.transcribir(pcm)
    print(f"[prueba] transcripción ({time.time() - t0:.1f}s): {texto!r}")
    voz.hablar("Prueba de voz completada. Si me escuchás, todo funciona.")
    return 0


def _modo_texto() -> int:
    cer = cerebro.Cerebro()
    print("[modo texto] escribí órdenes; «salir» para terminar")
    while True:
        try:
            linea = input("vos> ").strip()
        except EOFError:
            break
        if not linea:
            continue
        if linea.lower() in ("salir", "terminar", "chau", "exit", "quit"):
            voz.hablar("Hasta luego.")
            break
        try:
            respuesta = cer.responder(linea)
        except Exception as e:
            respuesta = f"Se produjo un error: {e}"
        voz.hablar(respuesta)
    return 0


def main() -> int:
    problemas = config.validar()
    if problemas:
        for p in problemas:
            print(f"[config] {p}")
        print("\nPasos: copiá .env.example a .env, poné tu GEMINI_API_KEY y corré:")
        print("  py -m pip install -r requirements.txt")
        print("  py main.py   (o py gui.py para la ventanita)")
        return 1

    if "--prueba" in sys.argv:
        return _prueba()
    if "--texto" in sys.argv:
        return _modo_texto()

    nucleo.bucle_consola()
    return 0


if __name__ == "__main__":
    sys.exit(main())