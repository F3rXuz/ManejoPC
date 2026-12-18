"""Ventana del asistente: botón de encendido/apagado + visualizador de voz.

    py gui.py
"""
import tkinter as tk

from asistente import nucleo
from asistente.niveles import niveles as medidor, normalizar, mezclar_color

FONDO = "#0b0e14"
TEXTO = "#dbe4f0"
TENUE = "#5b6b85"
LINEA = "#1d2635"
APAGADO = "#22c55e"
PRENDIDO = "#ef4444"
C_BAJO = (32, 70, 130)
C_MEDIO = (56, 189, 248)
C_ALTO = (226, 120, 240)
N_BARRAS = 28


class Ventana(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Nova")
        self.geometry("360x400")
        self.resizable(False, False)
        self.configure(bg=FONDO)
        self.attributes("-topmost", True)

        self.encendido = False
        self.alturas = [0.0] * N_BARRAS
        self.estado_texto = "Detenido"
        self.ultimo_texto = ""
        self.respuesta_texto = ""
        self.sin_micro = False

        self._ui()
        self.asis = nucleo.Asistente(
            estado=self.al_estado,
            transcripcion=self.al_transcribir,
            respuesta=self.al_responder,
        )
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.after(30, self._tick)

    # ------------------------------------------------------------ interfaz
    def _ui(self):
        tk.Label(self, text="N O V A", font=("Segoe UI", 13, "bold"), bg=FONDO, fg=TEXTO).pack(pady=(14, 0))
        self.etiqueta_estado = tk.Label(
            self, text="Detenido", font=("Segoe UI", 10), bg=FONDO, fg=TENUE
        )
        self.etiqueta_estado.pack()
        self.lienzo = tk.Canvas(self, width=320, height=110, bg=FONDO, highlightthickness=0)
        self.lienzo.pack(pady=8)
        self.etiqueta_ultimo = tk.Label(
            self,
            text="",
            font=("Segoe UI", 8),
            bg=FONDO,
            fg=TENUE,
            wraplength=320,
            justify="center",
            height=2,
        )
        self.etiqueta_ultimo.pack()
        self.etiqueta_respuesta = tk.Label(
            self,
            text="",
            font=("Segoe UI", 9),
            bg=FONDO,
            fg="#7ee787",
            wraplength=320,
            justify="center",
            height=2,
        )
        self.etiqueta_respuesta.pack()
        self.marco_entrada = tk.Frame(self, bg=FONDO)
        self.campo = tk.Entry(
            self.marco_entrada,
            font=("Segoe UI", 9),
            bg="#111827",
            fg=TEXTO,
            insertbackground=TEXTO,
            bd=0,
            width=30,
        )
        self.campo.pack(side="left", padx=(0, 4), ipady=4)
        self.campo.bind("<Return>", self.enviar)
        self.boton_enviar = tk.Button(
            self.marco_entrada,
            text="➤",
            font=("Segoe UI", 10),
            bg="#2563eb",
            fg="white",
            activebackground="#1d4ed8",
            bd=0,
            cursor="hand2",
            command=self.enviar,
        )
        self.boton_enviar.pack(side="left", ipady=3)
        self.marco_entrada.pack(pady=(2, 4))
        self.boton = tk.Button(
            self,
            text="ENCENDER",
            font=("Segoe UI", 11, "bold"),
            width=14,
            bg=APAGADO,
            fg="#04120a",
            activebackground=APAGADO,
            activeforeground="#04120a",
            bd=0,
            relief="flat",
            cursor="hand2",
            command=self.alternar,
        )
        self.boton.pack(pady=(4, 2))
        self.etiqueta_pie = tk.Label(
            self,
            text="ESC = abortar  ·  voz: mujer argentina",
            font=("Segoe UI", 7),
            bg=FONDO,
            fg=TENUE,
        )
        self.etiqueta_pie.pack(pady=(0, 10))

    # -------------------------------------------------------------- estado
    def al_estado(self, texto: str) -> None:
        self.estado_texto = texto

    def al_transcribir(self, texto: str) -> None:
        self.ultimo_texto = f"→ {texto}"

    def al_responder(self, texto: str) -> None:
        self.respuesta_texto = f"← {texto}"

    def enviar(self, _evento=None) -> None:
        """Manda la orden escrita al hilo del asistente."""
        texto = self.campo.get().strip()
        if not texto:
            return
        self.campo.delete(0, "end")
        self.ultimo_texto = f"→ {texto}"
        self.asis.enviar_texto(texto)

    # ----------------------------------------------------------- botón
    def alternar(self) -> None:
        self.encendido = not self.encendido
        if self.encendido:
            self.boton.config(text="APAGAR", bg=PRENDIDO, activebackground=PRENDIDO)
            self.asis.start()
        else:
            self.boton.config(text="ENCENDER", bg=APAGADO, activebackground=APAGADO)
            self.estado_texto = "Detenido"
            self.asis.detener()

    def cerrar(self) -> None:
        self.asis.detener()
        self.destroy()

    # ------------------------------------------------------- visualizador
    def _dibujar(self) -> None:
        c = self.lienzo
        c.delete("all")
        ancho, alto = 320, 110
        centro = alto / 2
        vals = medidor.ultimos(N_BARRAS)
        ranura = ancho / N_BARRAS
        grosor = ranura * 0.42
        c.create_line(0, centro, ancho, centro, fill=LINEA, width=1)
        for i, v in enumerate(vals):
            objetivo = min(1.0, normalizar(v) ** 1.15)
            self.alturas[i] += (objetivo - self.alturas[i]) * 0.35
            h = max(2.0, self.alturas[i] * (centro - 8))
            x = i * ranura + ranura / 2
            t = self.alturas[i]
            if t < 0.5:
                color = mezclar_color(C_BAJO, C_MEDIO, t * 2)
            else:
                color = mezclar_color(C_MEDIO, C_ALTO, (t - 0.5) * 2)
            c.create_rectangle(x - grosor / 2, centro - h, x + grosor / 2, centro + h, fill=color, width=0)

    def _tick(self) -> None:
        self._dibujar()
        if self.etiqueta_estado.cget("text") != self.estado_texto:
            self.etiqueta_estado.config(text=self.estado_texto)
        if self.etiqueta_ultimo.cget("text") != self.ultimo_texto:
            self.etiqueta_ultimo.config(text=self.ultimo_texto)
        if self.etiqueta_respuesta.cget("text") != self.respuesta_texto:
            self.etiqueta_respuesta.config(text=self.respuesta_texto)
        if self.sin_micro != self.asis.sin_micro:
            self.sin_micro = self.asis.sin_micro
            if self.sin_micro:
                self.etiqueta_pie.config(text="Sin mic: escribí abajo  ·  ESC aborta")
                self.campo.focus_set()
        if self.encendido and not self.asis.corriendo:
            self.encendido = False
            self.boton.config(text="ENCENDER", bg=APAGADO, activebackground=APAGADO)
        self.after(30, self._tick)


def main() -> None:
    Ventana().mainloop()


if __name__ == "__main__":
    main()