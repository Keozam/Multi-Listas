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

def elegir_m3u8(urls, nombre=""):
    urls = [u for u in urls if ".m3u8" in u and "dailymotion" not in u.lower() and "token" not in u.lower()]
    if not urls:
        return None
    # Para El Financiero: agarra el MASTER directo, sin descargarlo
    # El MASTER es el que dice master, playlist, index o live
    # Los que dicen 720, 480, 360, audio, son variantes, esos NO
    if "financiero" in nombre.lower():
        print(f"  Todos los m3u8 de Financiero:", flush=True)
        for u in urls:
            print(f"    - {u}", flush=True)
        for u in urls:
            low = u.lower()
            if "master" in low or "playlist.m3u8" in low or "index.m3u8" in low or "/live" in low:
                print(f"  Elegido MASTER Financiero: {u}", flush=True)
                return u
        # Si no hay MASTER con nombre, agarra el que NO tenga numero de calidad en la URL
        for u in urls:
            low = u.lower()
            if "720" not in low and "480" not in low and "360" not in low and "1080" not in low and "audio" not in low and "aac" not in low:
                print(f"  Elegido MASTER sin numero: {u}", flush=True)
                return u
    # Para los demas, 720p normal
    def score(u):
        m = re.search(r'(\d{3,4})p', u)
        if m:
            h = int(m.group(1))
            if h <= 720:
                return (0, -h)
            else:
                return (1, h)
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
                if ".m3u8" in resp.url:
                    encontrados.append(resp.url)
            pg.on("response", on_resp)
            pg.goto(page_url, timeout=30000)
            if "tubitv" in page_url.lower():
                for texto in ["Reproducir", "Play"]:
                    try:
                        pg.get_by_role("button", name=texto).click(timeout=3000)
                        break
                    except Exception:
                        pass
                pg.wait_for_timeout(15000)
            else:
                pg.wait_for_timeout(8000)
            b.close()
    except Exception as e:
        print(f"  Playwright fallo: {e}", flush=True)
    return encontrados

salida = ["#EXTM3U"]
ok = 0
for nombre, grupo, logo, cuid, page_url in canales:
    print(f"\nProcesando {nombre}...", flush=True)
    m3u8s = sacar_m3u8(page_url)
    print(f"  Encontrados: {len(m3u8s)}", flush=True)
    elegido = elegir_m3u8(m3u8s, nombre)
    if elegido:
        print(f"  ENCONTRADO {nombre} -> {elegido}", flush=True)
        salida.append(f'#EXTINF:-1 tvg-id="{cuid}" tvg-name="{nombre}" tvg-logo="{logo}" group-title="{grupo}" CUID="{cuid}",{nombre}')
        salida.append(elegido)
        ok += 1
    else:
        print(f"  NO SE ENCONTRO M3U8 para {nombre}", flush=True)

with open("lista.m3u", "w", encoding="utf-8") as f:
    f.write("\n".join(salida) + "\n")

print(f"\n=== GUARDADO lista.m3u con {ok} de {len(canales)} ===", flush=True)
