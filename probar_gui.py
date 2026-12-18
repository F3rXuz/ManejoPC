"""Diagnóstico: abre la ventana 3 segundos y la cierra, mostrando errores."""
import sys
import traceback

print("[diag] importando...", flush=True)
import tkinter as tk

from asistente import nucleo

print("[diag] tkinter OK, creando ventana...", flush=True)
try:
    app = nucleo.Asistente  # evitar import circular raro
    from gui import Ventana

    v = Ventana()
    print("[diag] ventana creada; cerrando en 3s", flush=True)
    v.after(3000, v.cerrar)
    v.mainloop()
    print("[diag] mainloop terminó limpio", flush=True)
except Exception:
    traceback.print_exc()
    sys.exit(1)