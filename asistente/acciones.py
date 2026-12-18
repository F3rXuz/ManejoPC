"""Acciones locales: cada función ejecuta algo real en la PC.

Las nombres coinciden con las declaraciones de asistente/esquemas.py, porque
Gemini las invoca por function-calling.
"""
import ctypes
import datetime as _dt
import os
import platform
import shutil
import subprocess
import threading
import time
from urllib.parse import quote

import pyautogui

from asistente import config
from asistente.voz import hablar

# Mover el mouse a una esquina superior izquierda aborta la acción en curso.
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

VK_VOLUME_UP = 0xAF
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_MUTE = 0xAD

# Nombre hablado -> ejecutable / protocolo
APPS = {
    "chrome": "chrome",
    "google chrome": "chrome",
    "edge": "msedge",
    "firefox": "firefox",
    "explorador": "explorer",
    "archivos": "explorer",
    "notepad": "notepad",
    "bloc de notas": "notepad",
    "calculadora": "calc",
    "cmd": "cmd",
    "consola": "powershell",
    "terminal": "wt.exe",
    "spotify": "spotify",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
    "paint": "mspaint",
    "configuracion": "ms-settings:",
    "panel de control": "control",
    "buscador": "ms-search:",
}
PROCESOS = {
    "chrome": "chrome.exe",
    "edge": "msedge.exe",
    "firefox": "firefox.exe",
    "spotify": "Spotify.exe",
    "notepad": "notepad.exe",
    "word": "WINWORD.EXE",
    "excel": "EXCEL.EXE",
    "powerpoint": "POWERPNT.EXE",
    "calculadora": "Calculator.exe",
}
EXTENSIONES_SITIO = (".com", ".com.ar", ".net", ".org", ".io", ".ar", ".es", ".dev", ".app", ".me", ".tv")


# ------------------------------------------------------------------ volumen
def _tecla_virtual(vk: int, veces: int = 1) -> None:
    for _ in range(veces):
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.02)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)  # KEYEVENTF_KEYUP
        time.sleep(0.02)


def controlar_volumen(accion: str) -> str:
    if accion == "subir":
        _tecla_virtual(VK_VOLUME_UP, 6)
        return "Subí el volumen."
    if accion == "bajar":
        _tecla_virtual(VK_VOLUME_DOWN, 6)
        return "Bajé el volumen."
    if accion in ("silenciar", "activar_sonido"):
        _tecla_virtual(VK_VOLUME_MUTE)
        return "Silencié el sonido." if accion == "silenciar" else "Activé el sonido."
    return "No entendí qué hacer con el volumen."


# ------------------------------------------------------------------- abrir
def abrir_url(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    os.startfile(url)
    return f"Abriendo {url}."


def abrir_aplicacion(nombre: str) -> str:
    n = (nombre or "").strip().lower()
    if not n:
        return "No me dijiste qué abrir."
    if n.startswith(("http://", "https://")) or n.endswith(EXTENSIONES_SITIO):
        return abrir_url(n)
    destino = APPS.get(n)
    if destino:
        if ":" in destino or destino.startswith("shell:"):  # protocolos tipo ms-settings:
            os.startfile(destino)
        else:
            subprocess.Popen(f'start "" "{destino}"', shell=True)
        return f"Abriendo {nombre}."
    # Último recurso: que Windows intente resolverlo (apps del Store, Steam, etc.)
    subprocess.Popen(f'start "" "{n}"', shell=True)
    return f"Intentando abrir {nombre}."


def buscar_web(consulta: str) -> str:
    abrir_url("https://duckduckgo.com/?q=" + quote(consulta))
    return f"Buscando {consulta}."


def cerrar_aplicacion(nombre: str) -> str:
    n = (nombre or "").strip().lower()
    exe = PROCESOS.get(n, n if n.endswith(".exe") else f"{n}.exe")
    r = subprocess.run(["taskkill", "/IM", exe, "/F"], capture_output=True, text=True)
    if r.returncode == 0:
        return f"Cerré {nombre}."
    return f"No pude cerrar {nombre}: {r.stderr.strip() or 'proceso no encontrado'}"


# ------------------------------------------------------------- teclado/mouse
def _al_portapapeles(texto: str) -> None:
    import tkinter

    raiz = tkinter.Tk()
    raiz.withdraw()
    raiz.clipboard_clear()
    raiz.clipboard_append(texto)
    raiz.update()
    raiz.destroy()


def escribir_texto(texto: str) -> str:
    try:
        _al_portapapeles(texto)
        pyautogui.hotkey("ctrl", "v")
        return f"Escribí: {texto[:80]}"
    except Exception:
        pyautogui.write(texto, interval=0.01)
        return f"Escribí: {texto[:80]}"


_ALIAS_TECLAS = {
    "windows": "win",
    "cmd": "win",
    "command": "win",
    "ctrl": "ctrl",
    "control": "ctrl",
    "altgr": "altgr",
    "esc": "esc",
    "escape": "esc",
    "retorno": "enter",
    "enter": "enter",
    "intro": "enter",
    "espacio": "space",
    "tabulador": "tab",
    "flecha_arriba": "up",
    "flecha_abajo": "down",
    "flecha_izquierda": "left",
    "flecha_derecha": "right",
    "avpag": "pageup",
    "repag": "pagedown",
    "supr": "delete",
    "borrar": "backspace",
}


def pulsar_teclas(combo: str) -> str:
    teclas = [_ALIAS_TECLAS.get(t.strip().lower(), t.strip().lower()) for t in combo.split("+")]
    pyautogui.hotkey(*teclas)
    return f"Pulsé {'+'.join(teclas)}."


def click_mouse(accion: str, x: int | None = None, y: int | None = None) -> str:
    if x is not None and y is not None:
        ctypes.windll.user32.SetCursorPos(int(x), int(y))
        time.sleep(0.05)
    if accion == "doble":
        pyautogui.doubleClick()
    elif accion == "derecho":
        pyautogui.rightClick()
    elif accion == "mover":
        pass  # ya se movió el cursor
    else:
        pyautogui.click()
    return f"Mouse: {accion}."


def ajustar_ventana(accion: str) -> str:
    combos = {
        "maximizar": "win+up",
        "minimizar": "win+down",
        "restaurar": "win+down",
        "minimizar_todo": "win+d",
    }
    if accion in combos:
        pyautogui.hotkey(*combos[accion].split("+"))
        return f"Ventana: {accion}."
    return "No entendí qué hacer con la ventana."


# ---------------------------------------------------------------- pantalla
def capturar_pantalla(nombre: str | None = None) -> str:
    carpeta = config.CARPETA_CAPTURAS
    carpeta.mkdir(parents=True, exist_ok=True)
    base = (nombre or f"captura_{int(time.time())}").strip().replace(" ", "_")
    ruta = carpeta / f"{base}.png"
    pyautogui.screenshot(str(ruta))
    return f"Captura guardada en {ruta}"


# ------------------------------------------------------------------ sistema
class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def decir_hora() -> str:
    return _dt.datetime.now().strftime("Son las %H:%M del %A %d de %B de %Y.")


def info_sistema() -> str:
    mem = _MEMORYSTATUSEX()
    mem.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
    ram_total = round(mem.ullTotalPhys / 1024**3)
    ram_usada = round((mem.ullTotalPhys - mem.ullAvailPhys) / 1024**3)
    disco = shutil.disk_usage("C:")
    encendida = int(ctypes.windll.kernel32.GetTickCount64() / 1000 / 60)
    return (
        f"Windows {platform.version()} ({platform.release()}). "
        f"RAM: {ram_usada} de {ram_total} GB en uso. "
        f"Disco C: {round(disco.free / 1024**3)} GB libres de {round(disco.total / 1024**3)} GB. "
        f"Encendida hace {encendida} minutos."
    )


def recordatorio(mensaje: str, minutos: float) -> str:
    def avisar():
        hablar(f"Recordatorio: {mensaje}", forzar=True)

    t = threading.Timer(max(float(minutos), 0) * 60, avisar)
    t.daemon = True
    t.start()
    return f"Listo, te aviso en {minutos} minutos."


# ------------------------------------------------------------------ energía
def bloquear_pc() -> str:
    subprocess.run(["rundll32.exe", "user32.dll", "LockWorkStation"], check=False)
    return "Bloqueé la PC."


def apagar_pc(accion: str) -> str:
    if accion == "reiniciar":
        subprocess.Popen(["shutdown", "/r", "/t", "10"])
        return "Reiniciando la PC en 10 segundos."
    if accion == "suspender":
        subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], shell=False)
        return "Suspendiendo la PC."
    subprocess.Popen(["shutdown", "/s", "/t", "10"])
    return "Apagando la PC en 10 segundos."


def vaciar_papelera() -> str:
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", "Clear-RecycleBin -Force"],
        capture_output=True,
        text=True,
        check=False,
    )
    return "Vacié la papelera."