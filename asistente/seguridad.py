"""Seguridad: confirmación por voz de acciones peligrosas + botón de aborto."""
import threading

from pynput import keyboard

from asistente.voz import hablar

AFIRMATIVAS = {
    "si", "sí", "sipi", "dale", "confirmo", "confirmá", "confirmado", "hacelo", "hacé",
    "adelante", "ok", "okay", "claro", "por supuesto", "afirmativo", "bueno", "dale_",
    "obvio", "porque", "joya", "listo", "porfa",
}
NEGATIVAS = {
    "no", "nah", "negativo", "cancelar", "cancelá", "cancelado", "detenete", "detener",
    "pará", "para", "abortar", "nunca", "jamas", "jamás", "esperá", "espera",
}

_DESCRIPCIONES = {
    "escribir_texto": "escribir texto en la ventana activa",
    "pulsar_teclas": "pulsar esa combinación de teclas",
    "click_mouse": "hacer clic con el mouse",
    "cerrar_aplicacion": "cerrar un programa",
    "apagar_pc": "apagar, reiniciar o suspender la PC",
    "bloquear_pc": "bloquear la PC",
    "vaciar_papelera": "vaciar la papelera de reciclaje",
}


def describir(nombre: str, args: dict) -> str:
    if nombre == "apagar_pc":
        return f"{args.get('accion', 'apagar')} la PC"
    if nombre == "cerrar_aplicacion":
        return f"cerrar {args.get('nombre', 'el programa')}"
    if nombre in ("escribir_texto",):
        return f"escribir: {str(args.get('texto', ''))[:60]}"
    if nombre == "pulsar_teclas":
        return f"pulsar {args.get('combo', '')}"
    return _DESCRIPCIONES.get(nombre, nombre)


class Confirmador:
    """Pide confirmación hablada antes de ejecutar una acción peligrosa."""

    def __init__(self, micro, cerebro):
        self.micro = micro
        self.cerebro = cerebro

    def _es_afirmativo(self, texto: str) -> bool:
        palabras = {p.strip(".,;:!¡¿?") for p in texto.lower().split()}
        if palabras & NEGATIVAS:
            return False
        return bool(palabras & AFIRMATIVAS)

    def confirmar(self, nombre: str, args: dict) -> bool:
        hablado = f"Vas a {describir(nombre, args)}. ¿Confirmás? Decime sí o no."
        hablar(hablado)
        texto = ""
        try:
            pcm = self.micro.grabar()
            texto = self.cerebro.transcribir(pcm)
        except Exception:
            texto = ""
        print(f"[confirmacion] dijiste: {texto!r}")
        if not texto.strip():
            # Sin voz clara: caemos a la consola para no bloquear al usuario.
            try:
                return input(f"¿Confirmás {describir(nombre, args)}? [s/N] ").strip().lower() in (
                    "s", "si", "sí",
                )
            except EOFError:
                return False
        return self._es_afirmativo(texto)


class KillSwitch:
    """Apretar ESC en cualquier momento aborta el asistente."""

    def __init__(self):
        self.evento = threading.Event()
        self._listener = None

    def _al_pulsar(self, tecla) -> bool:
        if tecla == keyboard.Key.esc:
            self.evento.set()
            return False
        return True

    def iniciar(self) -> None:
        self._listener = keyboard.Listener(on_press=self._al_pulsar)
        self._listener.daemon = True
        self._listener.start()

    def detener(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None