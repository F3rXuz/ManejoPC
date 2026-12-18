# Nova — Asistente de voz para controlar tu PC con Gemini

Asistente personal en **español**: le hablás, **Gemini** entiende la orden y decide qué hacer
(function-calling), y un programa local en tu PC la **ejecuta** (aplica el volumen, abre programas,
escribe texto, mueve el mouse, mira tu pantalla, etc.).

```
 micrófono ──► transcripción ──► Gemini (cerebro) ──► función a ejecutar ──► PyAutoGUI / Windows
     ▲                                                                          │
     └──────────────── voz del asistente ◄── Gemini TTS ◄── resultado ◄─────────┘
```

## Requisitos

- Windows 10/11, Python 3.11+ (probado con 3.15 vía `py`)
- Una clave de API de Gemini (gratis): https://aistudio.google.com/apikey

## Instalación

```powershell
# 1) Instalar dependencias
py -m pip install -r requirements.txt

# 2) Crear el archivo .env con tu clave
copy .env.example .env
#    y editá .env: GEMINI_API_KEY=tu-clave-acá
```

## Uso

```powershell
py gui.py             # ventanita: botón de encendido + visualizador de voz (recomendado)
py main.py            # modo voz en la consola
py main.py --texto    # modo texto: escribís las órdenes
py main.py --prueba   # prueba micro + transcripción + voz
```

### La ventanita (`py gui.py`)

- **Botón ENCENDER/APAGAR**: prende y apaga el asistente (corre en un hilo aparte, la ventana no se congela).
- **Visualizador central**: barras que se mueven con tu voz cuando hablás y con la voz del
  asistente cuando responde (lee el nivel real del audio en tiempo real).
- **ESC** (en cualquier momento) aborta; el estado aparece arriba (`Escuchando…`, `Pensando…`,
  `Hablando…`).

Decí cosas como:

> "subí el volumen" · "abrí chrome" · "escribí: hola, ¿cómo estás?" · "cuánta RAM me queda" ·
> "qué hora es" · "recordame en 5 minutos revisar el horno" · "maximizá la ventana" ·
> "cerrá spotify" · "qué hay en mi pantalla" · "buscá recetas de ñoquis" ·
> "apagá la pc" (te pide confirmación) · "modo texto" · "salir"

## Qué puede hacer

| Herramienta |Qué hace |
|---|---|
| `abrir_aplicacion` / `abrir_url` | Abre programas, apps de Windows y sitios |
| `controlar_volumen` | Sube/baja volumen, silencia |
| `escribir_texto` | Dicta texto en la ventana activa (portapapeles + Ctrl+V) |
| `pulsar_teclas` | Atajos: `ctrl+c`, `alt+f4`, `win+d`… |
| `click_mouse` | Clic izquierdo/derecho/doble, mover el cursor |
| `ajustar_ventana` | Maximizar / minimizar / minimizar todo |
| `capturar_pantalla` | Screenshot a disco |
| `ver_pantalla` | Gemini **mira** tu pantalla y responde |
| `decir_hora` / `info_sistema` | Hora, RAM, disco, uptime |
| `recordatorio` | Te avisa por voz pasado un tiempo |
| `cerrar_aplicacion` | Cierra procesos |
| `buscar_web` | Busca en DuckDuckGo |
| `bloquear_pc` / `apagar_pc` / `vaciar_papelera` | Acciones sensibles |

## Modelos de Gemini (diciembre 2026)

- **Texto + audio + visión + herramientas**: `gemini-3.5-flash-lite` (la familia `2.5` ya no
  está disponible para usuarios nuevos; alternativas: `gemini-3.5-flash`, `gemini-3.8-flash`).
- **Voz (TTS)**: `gemini-3.8-flash-lite-tts` vía la **Interactions API** (`v1beta`),
  que devuelve un WAV en base64. Si falla o te quedás sin cuota, hay voz de respaldo
  local (SAPI de Windows).
- Los servidores a veces devuelven `503/504` transitorios: el asistente lo informa y se puede
  reintentar en segundos.

## Seguridad

1. **Confirmación por voz** para acciones peligrosas (apagar, cerrar programas, escribir texto,
   pulsar teclas, clics, vaciar papelera). Si no confirmás, no se ejecuta.
2. **ESC = aborto inmediato** del asistente en cualquier momento.
3. **FAILSAFE de PyAutoGUI**: mover el mouse a la esquina superior izquierda cancela la acción.
4. **Registro**: cada acción se imprime en consola (`[accion] nombre(args)` → resultado).
5. La clave de API vive solo en tu `.env` local (no se sube al repo; está en `.gitignore`).

## Configuración (`.env`)

| Variable | Default | Descripción |
|---|---|---|
| `GEMINI_API_KEY` | — | Tu clave (obligatoria) |
| `MODELO_TEXTO` | `gemini-3.5-flash-lite` | Modelo con audio, visión y function-calling |
| `MODELO_TTS` | `gemini-3.8-flash-lite-tts` | Modelo de voz (Interactions API, `v1beta`) |
| `VOZ_TTS` | `es-419-assistant-8` | Voz del asistente (mujer argentina; ver `py listar_voces.py`) |
| `ESTILO_TTS` | `cálida, amable y cercana` | Estilo de locución (vacío = neutro) |
| `HABLAR` | `1` | `0` = solo texto, sin voz |
| `UMBRAL_VOZ` | `350` | Sensibilidad del micrófono (bajalo si no te detecta) |
| `DISPOSITIVO_ENTRADA` | *(vacío)* | Micrófono a usar (nombre o índice de `listar_audio.py`), ej: `moto buds` |
| `DISPOSITIVO_SALIDA` | *(vacío)* | Auriculares/parlantes, ej: `moto buds` |

### Usar auriculares Bluetooth (ej: Moto Buds)

1. Conectalos por Bluetooth a la PC.
2. `py listar_audio.py` → fijate los nombres/índices que aparezcan.
3. En `.env`: `DISPOSITIVO_ENTRADA=moto buds` y `DISPOSITIVO_SALIDA=moto buds`.
4. `py probar_auriculares.py` → probás tu voz en loopback + la voz del asistente.

## Estructura

```
main.py                 bucle principal (voz / texto / prueba)
gui.py                  ventanita: botón de encendido + visualizador de voz
probar_voz.py            prueba end-to-end con órdenes de texto seguras
probar_auriculares.py    prueba de loopback con auriculares + voz del asistente
listar_audio.py          lista los dispositivos de audio del sistema
listar_voces.py          lista voces femeninas argentinas (y de todo el mundo)
asistente/
  dispositivos.py        resuelve micrófono/auriculares por nombre o índice
  niveles.py             niveles de audio en tiempo real (para el visualizador)
  nucleo.py              loop del asistente, compartido por consola y GUI
  config.py             settings desde .env
  audio.py              micrófono + VAD por energía -> PCM 16 kHz
  voz.py                Gemini TTS (+ voz de Windows como respaldo)
  cerebro.py            Gemini: transcripción, diálogo con herramientas, visión
  esquemas.py           declaraciones de function-calling + acciones peligrosas
  acciones.py           ejecución real en la PC
  seguridad.py          confirmación por voz + KillSwitch (ESC)
capturas/               screenshots (se crea solo)
```

## Solución de problemas

- **"No se capturó audio" / no detecta tu voz**: revisá que Windows le dé permiso de micrófono
  a la terminal (Configuración → Privacidad → Micrófono) y bajá `UMBRAL_VOZ` (ej. 200).
- **Detecta ruido de más**: subí `UMBRAL_VOZ` (ej. 600) o usá un micrófono con auricular.
- **La voz suena robotica / no suena**: es el fallback SAPI de Windows; si tenés clave válida
  se usa la voz neural de Gemini.
- **No escribe bien las tildes o la ñ**: ya usa portapapeles (no simula teclado por tecla), pero
  si igual falla, probá con `escribir_texto` mientras la ventana destino está enfocada.

## Ideas para seguir

- **Wake word** ("oye Nova") para no grabar todo el tiempo.
- **Live API** de Gemini (audio en streaming) para bajar la latencia de ~1-2 s a algo casi en vivo.
- **Mouse continuo**: macros locales para mover el puntero con precisión (sin vuelta a la nube).
- **Pantalla siempre atenta**: cada N segundos mira la pantalla y avisa si algo cambia.