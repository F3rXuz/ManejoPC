"""Lista los dispositivos de audio disponibles (entrada y salida)."""
import sounddevice as sd

for i, api in enumerate(sd.query_hostapis()):
    print(f"hostapi[{i}]: {api['name']}")

print()
for i, d in enumerate(sd.query_devices()):
    entra = "IN " if d["max_input_channels"] > 0 else "   "
    sale = "OUT" if d["max_output_channels"] > 0 else "   "
    print(
        f"{i:2d} | {entra}{sale} | {d['name'][:52]:52s} | "
        f"sr={int(d['default_samplerate']):6d} | api={sd.query_hostapis()[d['hostapi']]['name']}"
    )
print()
print("default IN :", sd.default.device[0], "| default OUT:", sd.default.device[1])