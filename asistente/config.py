"""Configuración del asistente de voz (se lee del archivo .env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# --- Obligatorias ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

# --- Modelos de Gemini ---
MODELO_TEXTO = os.getenv("MODELO_TEXTO", "gemini-3.5-flash-lite")        # entiende audio + imágenes + herramientas
MODELO_TTS = os.getenv("MODELO_TTS", "gemini-3.8-flash-lite-tts")  # voz del asistente (Interactions API)
VOZ_TTS = os.getenv("VOZ_TTS", "es-419-assistant-8")  # voz femenina argentina (ver listar_voces.py)
ESTILO_TTS = os.getenv("ESTILO_TTS", "cálida, amable y cercana")  # estilo de locución (vacío = neutro)

# --- Comportamiento ---
HABLAR = os.getenv("HABLAR", "1") not in ("0", "false", "False")     # si el asistente responde con voz
IDIOMA = os.getenv("IDIOMA", "es")

# --- Micrófono / VAD ---
# Sensibilidad: umbral de energía RMS para considerar que hay voz.
# Si el micrófono es muy ruidoso, subilo; si no te detecta, bajalo.
UMBRAL_VOZ = int(os.getenv("UMBRAL_VOZ", "350"))
SILENCIO_FIN = float(os.getenv("SILENCIO_FIN", "0.9"))   # segundos de silencio que cierran la grabación
MAX_DURACION = float(os.getenv("MAX_DURACION", "20"))    # duración máxima de una orden
CARPETA_CAPTURAS = BASE_DIR / "capturas"

# --- Dispositivos de audio (auriculares Bluetooth, etc.) ---
# Vacío = usa el predeterminado de Windows. Para los Moto Buds: "moto buds"
# (busca por nombre). También podés poner el índice que muestra listar_audio.py.
DISPOSITIVO_ENTRADA = os.getenv("DISPOSITIVO_ENTRADA", "").strip()   # micrófono
DISPOSITIVO_SALIDA = os.getenv("DISPOSITIVO_SALIDA", "").strip()     # auriculares/parlantes


def validar() -> list[str]:
    """Devuelve una lista de problemas de configuración (vacía = todo OK)."""
    faltantes = []
    if not GEMINI_API_KEY:
        faltantes.append("Falta GEMINI_API_KEY en el archivo .env")
    try:
        import sounddevice  # noqa: F401
    except Exception:
        faltantes.append("Falta instalar dependencias: pip install -r requirements.txt")
    return faltantes