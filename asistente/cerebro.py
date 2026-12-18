"""Cerebro: Gemini con function-calling para controlar la PC.

Flujo: audio -> transcripción -> Gemini decide herramientas -> se ejecutan
localmente -> Gemini redacta la respuesta en lenguaje natural.
"""
import io
import time

import pyautogui
from google import genai
from google.genai import types

from asistente import acciones, config, esquemas

SISTEMA = """Sos "Nova", un asistente de voz en español que controla una PC con Windows.
Reglas:
- Respondé SIEMPRE en español, breve (1 o 2 frases), con tono de asistente de voz.
- Usá las herramientas cuando el usuario pida una acción concreta en la PC. No inventes parámetros.
- Las herramientas peligrosas (apagar, cerrar programas, escribir, pulsar teclas, clicks) las
  confirma el sistema con el usuario: si vuelven con "NO confirmada", informalo y no insistas.
- Si no entendiste la orden, hacé una única pregunta corta para aclararla.
- Para preguntas sobre lo que se ve en la pantalla, usá la herramienta ver_pantalla.
- Nunca prometas acciones que no estén en tus herramientas.
"""

MIME_AUDIO = "audio/L16;rate=16000"
MAX_HISTORIAL = 20
MAX_PASOS = 6


class Cerebro:
    def __init__(self):
        self.client = genai.Client(api_key=config.GEMINI_API_KEY)
        self.historial: list[types.Content] = []
        self.confirmador = None  # se inyecta desde main (ver seguridad.Confirmador)
        self.cfg = types.GenerateContentConfig(
            system_instruction=SISTEMA,
            tools=esquemas.HERRAMIENTAS,
            temperature=0.4,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

    # ------------------------------------------------------------- helpers
    @staticmethod
    def _texto_role(texto: str, role: str = "user") -> types.Content:
        return types.Content(role=role, parts=[types.Part.from_text(text=texto)])

    def _agregar(self, contenido: types.Content) -> None:
        self.historial.append(contenido)
        if len(self.historial) > MAX_HISTORIAL:
            self.historial = self.historial[-MAX_HISTORIAL:]

    @staticmethod
    def _partes(respuesta):
        textos, llamadas = [], []
        for candidato in getattr(respuesta, "candidates", []) or []:
            for parte in candidato.content.parts if candidato.content else []:
                if getattr(parte, "text", None):
                    textos.append(parte.text)
                if getattr(parte, "function_call", None):
                    llamadas.append(parte.function_call)
        return textos, llamadas

    # ------------------------------------------------------- comprensión
    def transcribir(self, pcm: bytes) -> str:
        """Audio del microfono -> texto (Gemini entiende audio nativo)."""
        r = self.client.models.generate_content(
            model=config.MODELO_TEXTO,
            contents=[
                types.Part.from_bytes(data=pcm, mime_type=MIME_AUDIO),
                types.Part.from_text(
                    text=(
                        "Transcribí de forma literal lo que dijo el usuario en español, "
                        "sin comentarios ni comillas. Si no se entiende, respondé solo: INAUDIBLE"
                    )
                ),
            ],
            config=types.GenerateContentConfig(temperature=0),
        )
        return (getattr(r, "text", None) or "").strip()

    # ------------------------------------------------------------ visión
    def _ver_pantalla(self, pregunta: str) -> str:
        buffer = io.BytesIO()
        pyautogui.screenshot().save(buffer, format="PNG")
        r = self.client.models.generate_content(
            model=config.MODELO_TEXTO,
            contents=[
                types.Part.from_bytes(data=buffer.getvalue(), mime_type="image/png"),
                types.Part.from_text(
                    text=(
                        f"El usuario pregunta: {pregunta}. "
                        "Respondé en español, breve y concreto, en 2 o 3 frases como máximo."
                    )
                ),
            ],
            config=types.GenerateContentConfig(
                system_instruction="Sos un asistente que describe lo que ve en la pantalla de la PC."
            ),
        )
        return (getattr(r, "text", None) or "").strip() or "No pude interpretar la pantalla."

    # --------------------------------------------------------- ejecución
    def _ejecutar(self, nombre: str, args: dict) -> str:
        if nombre in esquemas.PELIGROSAS and self.confirmador is not None:
            if not self.confirmador.confirmar(nombre, args):
                return f"ACCIÓN NO CONFIRMADA: no ejecé {nombre} porque el usuario no la confirmó."
        if nombre == "ver_pantalla":
            return self._ver_pantalla(args.get("pregunta", ""))
        fn = getattr(acciones, nombre, None)
        if fn is None or not callable(fn):
            return f"No tengo la herramienta {nombre}."
        return str(fn(**args))

    # ----------------------------------------------------------- diálogo
    def responder(self, texto: str) -> str:
        self._agregar(self._texto_role(texto, "user"))
        for _ in range(MAX_PASOS):
            r = self.client.models.generate_content(
                model=config.MODELO_TEXTO, contents=self.historial, config=self.cfg
            )
            textos, llamadas = self._partes(r)
            if not llamadas:
                respuesta = " ".join(t.strip() for t in textos if t.strip()).strip() or "Listo."
                self._agregar(self._texto_role(respuesta, "model"))
                return respuesta

            # Guardamos la respuesta del modelo (con las llamadas) y respondemos
            # cada llamada con el resultado real de la acción.
            if r.candidates and r.candidates[0].content:
                self._agregar(r.candidates[0].content)
            for llamada in llamadas:
                nombre, args = llamada.name, dict(llamada.args or {})
                print(f"[accion] {nombre}({args})")
                try:
                    resultado = self._ejecutar(nombre, args)
                except TypeError as e:
                    resultado = f"Argumentos inválidos para {nombre}: {e}"
                except Exception as e:
                    resultado = f"Error ejecutando {nombre}: {e.__class__.__name__}: {e}"
                print(f"[accion] -> {resultado}")
                self._agregar(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part.from_function_response(
                                name=nombre, response={"resultado": resultado}
                            )
                        ],
                    )
                )
        return "Me enredé con tantos pasos. ¿Me repetís la orden?"

    def olvidar(self) -> None:
        self.historial.clear()