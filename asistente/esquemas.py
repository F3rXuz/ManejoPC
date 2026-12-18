"""Declaraciones de herramientas (function calling) que se le pasan a Gemini.

Cada nombre coincide con una función de asistente/acciones.py.
"""

HERRAMIENTAS = [
    {
        "function_declarations": [
            {
                "name": "abrir_aplicacion",
                "description": (
                    "Abre un programa, app de Windows o un sitio web. "
                    'Ejemplos: "chrome", "spotify", "calculadora", "notepad", "configuracion".'
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "nombre": {
                            "type": "string",
                            "description": "Nombre del programa, app o sitio a abrir.",
                        }
                    },
                    "required": ["nombre"],
                },
            },
            {
                "name": "abrir_url",
                "description": "Abre una dirección web en el navegador predeterminado.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {"type": "string", "description": "URL completa, ej: https://youtube.com"}
                    },
                    "required": ["url"],
                },
            },
            {
                "name": "controlar_volumen",
                "description": "Controla el volumen general del sistema.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "accion": {
                            "type": "string",
                            "enum": ["subir", "bajar", "silenciar", "activar_sonido"],
                            "description": "Qué hacer con el volumen.",
                        }
                    },
                    "required": ["accion"],
                },
            },
            {
                "name": "escribir_texto",
                "description": (
                    "Escribe texto con el teclado en la ventana que está activa. "
                    "Usar solo cuando el usuario pida escribir o dictar algo."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "texto": {"type": "string", "description": "Texto a escribir."}
                    },
                    "required": ["texto"],
                },
            },
            {
                "name": "pulsar_teclas",
                "description": (
                    "Pulsa una combinación de teclas o atajo. "
                    'Ejemplos: "ctrl+c", "alt+f4", "win+d", "ctrl+shift+esc".'
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "combo": {"type": "string", "description": 'Combinación, ej: "alt+tab".'}
                    },
                    "required": ["combo"],
                },
            },
            {
                "name": "click_mouse",
                "description": (
                    "Hace clic o mueve el mouse. Si no se pasan coordenadas, actúa donde está el cursor."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "accion": {
                            "type": "string",
                            "enum": ["click", "doble", "derecho", "mover"],
                            "description": "Tipo de acción del mouse.",
                        },
                        "x": {"type": "integer", "description": "Coordenada X (opcional)."},
                        "y": {"type": "integer", "description": "Coordenada Y (opcional)."},
                    },
                    "required": ["accion"],
                },
            },
            {
                "name": "ajustar_ventana",
                "description": "Maximiza, minimiza o restaura la ventana activa.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "accion": {
                            "type": "string",
                            "enum": ["maximizar", "minimizar", "restaurar", "minimizar_todo"],
                        }
                    },
                    "required": ["accion"],
                },
            },
            {
                "name": "capturar_pantalla",
                "description": "Toma una captura de pantalla y devuelve la ruta del archivo.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "nombre": {
                            "type": "string",
                            "description": "Nombre de archivo opcional (sin extensión).",
                        }
                    },
                },
            },
            {
                "name": "ver_pantalla",
                "description": (
                    "Mira una captura de la pantalla actual y responde una pregunta sobre lo que se ve. "
                    "Usar cuando el usuario pregunte qué hay en pantalla o pida ayuda con algo visible."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "pregunta": {
                            "type": "string",
                            "description": "Qué quiere saber el usuario sobre la pantalla.",
                        }
                    },
                    "required": ["pregunta"],
                },
            },
            {
                "name": "decir_hora",
                "description": "Devuelve la fecha y hora actuales del sistema.",
                "parameters": {"type": "object", "properties": {}},
            },
            {
                "name": "info_sistema",
                "description": "Información de la PC: sistema, memoria RAM, disco y tiempo encendida.",
                "parameters": {"type": "object", "properties": {}},
            },
            {
                "name": "recordatorio",
                "description": "Programa un recordatorio: el asistente avisa por voz cuando pase el tiempo.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "mensaje": {"type": "string", "description": "Qué hay que recordar."},
                        "minutos": {"type": "number", "description": "En cuántos minutos avisar."},
                    },
                    "required": ["mensaje", "minutos"],
                },
            },
            {
                "name": "cerrar_aplicacion",
                "description": "Cierra un programa por su nombre (cierra el proceso).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "nombre": {"type": "string", "description": "Programa a cerrar, ej: chrome."}
                    },
                    "required": ["nombre"],
                },
            },
            {
                "name": "buscar_web",
                "description": "Busca en la web y abre los resultados en el navegador.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "consulta": {"type": "string", "description": "Texto a buscar."}
                    },
                    "required": ["consulta"],
                },
            },
            {
                "name": "bloquear_pc",
                "description": "Bloquea la sesión de Windows (como Win+L).",
                "parameters": {"type": "object", "properties": {}},
            },
            {
                "name": "apagar_pc",
                "description": "Apaga, reinicia o suspende la computadora.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "accion": {
                            "type": "string",
                            "enum": ["apagar", "reiniciar", "suspender"],
                        }
                    },
                    "required": ["accion"],
                },
            },
            {
                "name": "vaciar_papelera",
                "description": "Vacía la papelera de reciclaje de Windows.",
                "parameters": {"type": "object", "properties": {}},
            },
        ]
    }
]

# Acciones que pueden tener consecuencias: el asistente pide confirmación por voz.
PELIGROSAS = {
    "escribir_texto",
    "pulsar_teclas",
    "click_mouse",
    "cerrar_aplicacion",
    "apagar_pc",
    "bloquear_pc",
    "vaciar_papelera",
}