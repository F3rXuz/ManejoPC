"""Resolución de dispositivos de audio por nombre o índice (para auriculares BT)."""
import sounddevice as sd


def _api_de(i: int) -> str:
    try:
        return sd.query_hostapis()[sd.query_devices(i)["hostapi"]]["name"]
    except Exception:
        return ""


def _sirve_para_bloqueo(i: int) -> bool:
    """WDM-KS no soporta la API bloqueante de PortAudio (read/play en blocking)."""
    return "wdm-ks" not in _api_de(i).lower()


def resolver(nombre_o_indice: str, entrada: bool) -> int | None:
    """Devuelve el índice del dispositivo, o None si está vacío o no se encuentra."""
    if not nombre_o_indice:
        return None
    if nombre_o_indice.isdigit():
        return int(nombre_o_indice)
    buscar = nombre_o_indice.lower()
    for i, d in enumerate(sd.query_devices()):
        canales = d["max_input_channels"] if entrada else d["max_output_channels"]
        if canales > 0 and buscar in d["name"].lower() and _sirve_para_bloqueo(i):
            return i
    return None


def describir(nombre_o_indice: str, entrada: bool) -> str:
    idx = resolver(nombre_o_indice, entrada)
    if idx is None:
        return "predeterminado"
    try:
        return f"{sd.query_devices(idx)['name']} (índice {idx})"
    except Exception:
        return f"índice {idx}"


def advertencia_si_no_encuentra(nombre_o_indice: str, entrada: bool) -> str | None:
    if nombre_o_indice and resolver(nombre_o_indice, entrada) is None:
        rol = "entrada (micrófono)" if entrada else "salida (auriculares)"
        return (
            f"[audio] no encontré un dispositivo de {rol} que coincida con "
            f"{nombre_o_indice!r}; uso el predeterminado de Windows."
        )
    return None