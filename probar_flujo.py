"""Prueba: con micrófono presente, una orden escrita interrumpe la grabación."""
import threading
import time

from asistente import nucleo, audio

estados = []
respuestas = []

asis = nucleo.Asistente(estado=lambda s: (estados.append(s), print("[estado]", s, flush=True)))
# Simular micrófono que escucha pero no capta voz (espera infinita).
asis.micro.calibrar = lambda segundos=0.5: 0
asis.micro.ruido_ambiente = 10  # > 0 => el núcleo cree que hay mic
asis.micro.dispositivo = 0
asis.sin_micro = False
asis.cer.responder = lambda t: respuestas.append(t) or f"Respuesta a: {t}"
nucleo.voz.hablar = lambda t, forzar=False: print("[voz]", t, flush=True)

#Parchear grabar para simular espera de voz hasta que llegue texto
def grabar_falso():
    while True:
        try:
            raise audio.TextoRecibido(asis.entrada_texto.get_nowait())
        except Exception as e:
            if isinstance(e, audio.TextoRecibido):
                raise
            time.sleep(0.02)

asis.micro.grabar = grabar_falso

asis.start()
time.sleep(0.5)
asis.enviar_texto("¿qué hora es?")
time.sleep(1.0)
print("respondió:", respuestas, "| estados:", estados, flush=True)
asis.detener()
