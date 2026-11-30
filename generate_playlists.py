import re, sys, requests
from playwright.sync_api import sync_playwright

print("=== ARRANCA SCRIPT ===", flush=True)

with open("paginas.txt", encoding="utf-8", errors="ignore") as f:
    lineas = [l.strip() for l in f.readlines()]

print(f"Total lineas: {len(lineas)}", flush=True)
lineas = lineas[2:]
print(f"Lineas despues de quitar 2: {len(lineas)}", flush=True)

canales = []
i = 0
while i < len(lineas):
    if not lineas[i] or lineas[i].startswith("#"):
        i += 1
        continue
    if "|" in lineas[i]:
        partes = [p.strip() for p in lineas[i].split("|")]
        nombre = partes[0]
        grupo = partes[1] if len(partes) > 1 else "MULTILISTAS"
        logo = partes[2] if len(partes) > 2 else ""
        cuid = partes[3] if len(partes) > 3 else nombre.lower().replace(" ", ".")
        url = lineas[i+1].strip() if i+1 < len(lineas) else ""
        print(f"LEIDO: {nombre} | {cuid} | {url}", flush=True)
        canales.append((nombre, grupo, logo, cuid, url))
        i += 2
    else:
        i += 1

print(f"TOTAL CANALES: {len(canales)}", flush=True)

def elegir_m3u8(urls):
    urls = [u for u in urls if ".m3u8" in u and "dailymotion" not in u.lower() and "token" not in u.lower()]
    if not urls:
        return None
    # Primero busca el que SI trae audio, para El Financiero
    for u in urls:
        try:
            r = requests.get(u, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            txt = r.text
            if "TYPE=AUDIO" in txt or "#EXT-X-STREAM-INF" in txt:
                print(f"  Elegido con AUDIO: {u}", flush=True)
                return u
        except Exception as e:
            print(f"  No se pudo checar audio de {u}: {e}", flush=True)
            pass
    # Si ninguno trae audio, usa el de 720p como antes
    def score(u):
        m = re.search(r'(\d{3,4})p', u)
        if m:
            h = int(m.group(1))
            return (0 if h <= 720 else 1, -h if
