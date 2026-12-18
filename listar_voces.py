"""Recorre la biblioteca de voces y lista las femeninas de español argentino."""
from google import genai

from asistente import config

client = genai.Client(
    api_key=config.GEMINI_API_KEY,
    http_options={"api_version": "v1beta", "timeout": 30000},
)


def todas():
    voces, token = [], None
    for _ in range(20):
        r = client.voices.list(page_size=1000, page_token=token) if token else client.voices.list(page_size=1000)
        lote = getattr(r, "voices", None) or []
        voces.extend(lote)
        token = getattr(r, "next_page_token", None)
        print(f"   página: {len(lote)} voces (acumulado {len(voces)})", flush=True)
        if not token:
            break
    return voces


if __name__ == "__main__":
    voces = todas()
    print(f"\ntotal biblioteca: {len(voces)}", flush=True)

    ar = [v for v in voces if str(getattr(v, "language_code", "")).lower() in ("es-ar", "es_ar")]
    print(f"\n== español argentino ({len(ar)}):", flush=True)
    for v in ar:
        print(
            f"   {getattr(v, 'id', '?'):34s} | {getattr(v, 'gender', '?')} | pitch={getattr(v, 'pitch', '?')} | "
            f"persona={getattr(v, 'persona', '?')} | {str(getattr(v, 'description', ''))[:55]}",
            flush=True,
        )

    es = [v for v in voces if str(getattr(v, "language_code", "")).lower().startswith("es")]
    fem = [v for v in es if str(getattr(v, "gender", "")).lower() == "female"]
    print(f"\n== español (cualquier región) femeninas: {len(fem)} de {len(es)}", flush=True)
    for v in fem[:30]:
        print(
            f"   {getattr(v, 'id', '?'):30s} | {getattr(v, 'language_code', '?')} | "
            f"{getattr(v, 'accent', '?')} | pitch={getattr(v, 'pitch', '?')}",
            flush=True,
        )