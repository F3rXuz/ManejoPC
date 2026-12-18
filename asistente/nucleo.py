"""Núcleo del asistente de voz: loop compartido por la consola y la GUI.

Recibe callbacks para informar el estado, lo que se escuchó y lo que se hizo;
la GUI y la CLI los usan para distinto propósito.

Si el micrófono no capta audio (auriculares desconectados, PC sin mic), el
loop no se cuelga: pasa a modo texto para que la orden se pueda escribir.
"""
import queue
import threading
import time

from asistente import audio, cerebro, dispositivos, seguridad, voz, config

SALUDO = "Hola, soy tu asistente. Estoy escuchando."
DESPEDIDA = "Hasta luego."
NO_ENTENDI = "No te escuché bien, ¿me lo repetís?"

SALIDAS = ("salir", "terminar", "chau", "exit", "quit")


class Asistente:
    """Maneja el ciclo: escuchar -> entender -> ejecutar -> responder."""

    def __init__(self, estado=None, transcripcion=None, respuesta=None):
        self.estado_cb = estado or (lambda s: None)
        self.transcripcion_cb = transcripcion or (lambda t: None)
        self.respuesta_cb = respuesta or (lambda t: None)
        self.corriendo = False
        self.parar = threading.Event()
        self.entrada_texto = queue.Queue()  # la GUI mete acá las órdenes escritas
        self.sin_micro = False
        self.micro = audio.Microfono()
        self.micro.evento_parar = self.parar
        self.micro.entrada_texto = self.entrada_texto
        self.cer = cerebro.Cerebro()
        self.cer.confirmador = seguridad.Confirmador(self.micro, self.cer)
        self.kill = seguridad.KillSwitch()
        self.kill.iniciar()
        self.hilo = None

    # ----------------------------------------------------------- control
    def start(self) -> None:
        if self.corriendo:
            return
        # Si el hilo anterior todavía está bajando, esperarlo antes de limpiar
        # los eventos; si no, podría seguir corriendo junto al nuevo.
        if self.hilo is not None and self.hilo.is_alive():
            self.hilo.join(timeout=2)
        self.parar.clear()
        # Descartar órdenes colgadas de una sesión anterior (incluido el None
        # que pone detener() para desbloquear el hilo).
        while not self.entrada_texto.empty():
            try:
                self.entrada_texto.get_nowait()
            except queue.Empty:
                break
        # Al apagar se prendió el evento de ESC: hay que limpiarlo acá,
        # si no el próximo ENCENDER se corta apenas arranca.
        self.kill.evento.clear()
        if self.kill._listener is None:
            self.kill.iniciar()
        self.corriendo = True
        self.hilo = threading.Thread(target=self.run, daemon=True)
        self.hilo.start()

    def detener(self) -> None:
        self.parar.set()
        self.corriendo = False
        self.kill.evento.set()
        # Desbloquea el hilo si estaba esperando una orden escrita.
        try:
            self.entrada_texto.put_nowait(None)
        except Exception:
            pass

    def enviar_texto(self, texto: str) -> None:
        """La GUI llama a esto cuando el usuario escribe una orden."""
        self.entrada_texto.put(texto)

    def _estado(self, texto: str) -> None:
        self.estado_cb(texto)

    # -------------------------------------------------------------- loop
    def run(self) -> None:
        self._estado("Calibrando micrófono…")
        # Re-detectar dispositivos: los auriculares Bluetooth aparecen/desaparecen solos.
        aviso = dispositivos.advertencia_si_no_encuentra(config.DISPOSITIVO_ENTRADA, entrada=True)
        if aviso:
            print(aviso)
        self.micro.dispositivo = dispositivos.resolver(config.DISPOSITIVO_ENTRADA, entrada=True)
        # Calibrar con timeout: si el stream de entrada se bloquea (dispositivo BT
        # sin datos), no nos quedamos colgados para siempre.
        self._calibrar_ok = False
        self._calibrar_error = None

        def _calibrar_en_hilo():
            try:
                self.micro.calibrar()
                self._calibrar_ok = True
            except Exception as e:
                self._calibrar_error = e

        h = threading.Thread(target=_calibrar_en_hilo, daemon=True)
        h.start()
        h.join(timeout=3)
        if h.is_alive():
            # El stream se bloqueó: no hay mic usable. Pasamos a modo texto.
            self.sin_micro = True
            self._estado("Micrófono no responde: escribí la orden abajo")
            voz.hablar("El micrófono no responde. Podés escribirme abajo.")
        elif not self._calibrar_ok:
            self._estado(f"Error de micrófono: {self._calibrar_error}")
            self.corriendo = False
            return

        # ¿Hay micrófono con nivel real? Si el ruido de fondo es 0 y no hay
        # dispositivo configurado, probablemente no haya micrófono usable.
        self.sin_micro = self.micro.dispositivo is None and self.micro.ruido_ambiente == 0
        if self.sin_micro:
            self._estado("Sin micrófono: escribí la orden abajo")
        else:
            self._estado("Escuchando…")
        # El saludo (TTS de red) no debe bloquear el arranque del loop.
        threading.Thread(target=voz.hablar, args=(SALUDO,), daemon=True).start()

        fallos = 0
        while not self.parar.is_set() and not self.kill.evento.is_set():
            # -------------------------------------------------- obtener orden
            texto = None
            if self.sin_micro:
                try:
                    texto = self.entrada_texto.get(timeout=0.2)
                except queue.Empty:
                    continue
                if texto is None:
                    break
            else:
                try:
                    pcm = self.micro.grabar_orden()
                except audio.TextoRecibido as t:
                    # El usuario escribió mientras esperábamos voz: se atiende ya.
                    texto = t.texto
                    if texto is None:
                        break
                else:
                    if self.parar.is_set():
                        break
                    if pcm is None:
                        fallos += 1
                        if fallos >= 3:
                            # El micrófono dejó de captar: no seguimos en un bucle muerto.
                            self.sin_micro = True
                            self._estado("Micrófono sin señal: escribí la orden abajo")
                            voz.hablar("No detecto el micrófono. Podés escribirme abajo.")
                        continue
                    fallos = 0
                    texto = self.cer.transcribir(pcm)
                    if not texto or "INAUDIBLE" in texto.upper():
                        voz.hablar(NO_ENTENDI)
                        self._estado("Escuchando…")
                        continue
                    self.transcripcion_cb(texto)

            baja = texto.strip().lower().strip(".,;:!¡¿?")

            if baja in SALIDAS:
                voz.hablar(DESPEDIDA)
                self.detener()
                break
            if baja == "silencio":
                config.HABLAR = False
                continue
            if baja in ("hablá", "habla", "volvé a hablar"):
                config.HABLAR = True
                voz.hablar("Listo, vuelvo a hablar.")
                continue
            if baja == "olvidar":
                self.cer.olvidar()
                voz.hablar("Olvidé la conversación.")
                continue

            self._estado("Pensando…")
            try:
                respuesta = self.cer.responder(texto)
            except Exception as e:
                respuesta = f"Se produjo un error ({e.__class__.__name__}). Probemos de nuevo."
            self._estado("Hablando…")
            self.respuesta_cb(respuesta)
            voz.hablar(respuesta)
            # Que se vea el estado «Hablando…» aunque la respuesta sea rapidísima.
            time.sleep(0.6)
            self._estado("Escribí la orden abajo" if self.sin_micro else "Escuchando…")

        self.corriendo = False
        self._estado("Detenido")
        self.kill.detener()


# --- modo consola: corre en el hilo principal ---
def bucle_consola(estado=None, transcripcion=None) -> None:
    asistente = Asistente(estado=estado or print, transcripcion=transcripcion or (lambda t: print(f"[vos] {t}")))
    asistente.run()
