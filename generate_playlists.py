import re, sys, time, requests
from playwright.sync_api import sync_playwright

print("=== ARRANCA SCRIPT ===", flush=True)

# Leer paginas.txt
try:
    with open("paginas.txt", encoding="utf-8", errors="ignore") as f:
        lineas = [l.strip() for l in f.readlines()]
except Exception as e:
    print(f"ERROR LEYENDO paginas.txt: {e}", flush=True)
    sys.exit(1)

print(f"Total lineas en paginas.txt: {len(lineas)}", flush=True)
# Quitar las 2 primeras de NO EDITAR
lineas = lineas[2:]
print(f"Lineas despues de quitar 2 de encabezado: {len(lineas)}", flush=True)

canales = []
i = 0
while i < len(lineas):
    if not lineas[i] or lineas[i].startswith("#"):
        i += 1
        continue
    if "|" in lineas[i]:
        partes = [p.strip() for p in lineas[i].split("|")]
        # Formato: Nombre | Grupo | Logo | CUID
        nombre = partes[0]
        grupo = partes[1] if len(partes) > 1 else "MULTILISTAS"
        logo = partes[2] if len(partes) > 2 else ""
        cuid = partes[3] if len(partes) > 3 else nombre.lower().replace(" ", ".")
        # Siguiente linea es la URL
        url = lineas[i+1].strip() if i+1 < len(lineas) else ""
        print(f"LEIDO: {nombre} | {grupo} | {cuid} | {url}", flush=True)
        canales.append((nombre, grupo, logo, cuid, url))
        i += 2
    else:
        i += 1

print(f"TOTAL CANALES A PROCESAR: {len(canales)}", flush=True)

def elegir_m3u8(urls):
    # Filtrar basura
    urls = [u for u in urls if ".m3u8" in u and "dailymotion" not in u.lower() and "token" not in u.lower()]
    if not urls:
        return None
    # Preferir 720p, si no, el mas cercano por abajo
    def score(u):
        m = re.search(r'(\d{3,4})p', u)
        if m:
            h = int(m.group(1))
            return (0 if h <= 720 else 1, -h if h <= 720 else h)
        return (2, 0)
    urls.sort(key=score)
    return urls[0]

def sacar_m3u8(page_url):
    encontrados = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            pg = b.new_page()
            def on_resp(resp):
                u = resp.url
                if ".m3u8" in u:
                    encontrados.append(u)
            pg.on("response", on_resp)
            pg.goto(page_url, timeout=30000)
            pg.wait_for_timeout(8000)
            b.close()
    except Exception as e:
        print(f"  Playwright fallo: {e}", flush=True)
    return encontrados

salida = ["#EXTM3U"]
ok = 0
for nombre, grupo, logo, cuid, page_url in canales:
    print(f"\nProcesando {nombre}...", flush=True)
    print(f"  Pagina: {page_url}", flush=True)
    m3u8s = sacar_m3u8(page_url)
    print(f"  Encontrados: {len(m3u8s)}", flush=True)
    elegido = elegir_m3u8(m3u8s)
    if elegido:
        print(f"  ENCONTRADO {nombre} -> {elegido}", flush=True)
        if "canal26" in page_url.lower():
            salida.append('#EXTVLCOPT:http-referrer=https://www.canal26.com/')
            salida.append('#EXTVLCOPT:http-origin=https://www.canal26.com')
            salida.append('#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36')
        salida.append(f'#EXTINF:-1 tvg-id="{cuid}" tvg-name="{nombre}" tvg-logo="{logo}" group-title="{grupo}" CUID="{cuid}",{nombre}')
        salida.append(elegido)
        ok += 1
    else:
        print(f"  NO SE ENCONTRO M3U8 para {nombre}", flush=True)

with open("lista.m3u", "w", encoding="utf-8") as f:
    f.write("\n".join(salida) + "\n")

print(f"\n=== GUARDADO lista.m3u con {ok} de {len(canales)} paginas ===", flush=True)
