import re
import requests
from playwright.sync_api import sync_playwright

# Elegir 720p - ni borroso ni pesado, con fallback
def elegir_720p(master_url, contenido_m3u8):
    variantes = re.findall(r'#EXT-X-STREAM-INF:.?RESOLUTION=(\d+)x(\d+).?\n([^\n]+\.m3u8)', contenido_m3u8)
    if not variantes:
        return master_url

    lista = []
    for w, h, link in variantes:
        link = link.strip()
        if link.startswith("http"):
            url_completo = link
        else:
            url_completo = master_url.rsplit("/", 1)[0] + "/" + link
        lista.append((int(h), url_completo))

    # 1. Si hay 720p exacto, ese mero
    for h, url in lista:
        if h == 720:
            return url

    # 2. Si no hay 720p, el mas alto menor a 720 (540p, 480p)
    menores = [x for x in lista if x[0] < 720]
    if menores:
        menores.sort(key=lambda x: x[0], reverse=True)
        return menores[0][1]

    # 3. Si solo hay mayores, el menor de los mayores (1080p)
    mayores = [x for x in lista if x[0] > 720]
    if mayores:
        mayores.sort(key=lambda x: x[0])
        return mayores[0][1]

    return master_url

def es_url_limpia(url):
    url_low = url.lower()
    # Filtra los que dan problema: token, dailymotion, etc.
    if "dailymotion" in url_low:
        return False
    if "token=" in url_low and "streamlock" not in url_low:
        return False
    if ".m3u8" not in url_low:
        return False
    return True

def buscar_m3u8(pagina_url):
    encontrados = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        # Escucha todas las peticiones .m3u8
        def on_request(request):
            if ".m3u8" in request.url:
                encontrados.append(request.url)
        page.on("request", on_request)
        try:
            page.goto(pagina_url, timeout=60000)
            page.wait_for_timeout(8000)
        except Exception as e:
            print(f"Error cargando {pagina_url}: {e}")
        browser.close()
    # Quita duplicados, deja solo limpios
    limpios = []
    for u in encontrados:
        if es_url_limpia(u) and u not in limpios:
            limpios.append(u)
    return limpios

def main():
    # Lee paginas.txt - Formato:
    # Nombre | Grupo | Logo | CUID
    # https://pagina...
    with open("paginas.txt", encoding="utf-8") as f:
        lineas = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]

    canales = []
    for i in range(0, len(lineas), 2):
        if i + 1 >= len(lineas):
            break
        info = lineas[i]
        url_pagina = lineas[i + 1]

        partes = [x.strip() for x in info.split("|")]
        nombre = partes[0] if len(partes) > 0 else "Sin nombre"
        grupo = partes[1] if len(partes) > 1 else "MULTILISTAS"
        logo = partes[2] if len(partes) > 2 else ""
        if len(partes) > 3 and partes[3]:
            cuid = partes[3]
        else:
            cuid = re.sub(r'[^a-z0-9_.-]', '', nombre.lower()).strip('.')

        print(f"Procesando {nombre} - {url_pagina}")
        lista_m3u8 = buscar_m3u8(url_pagina)

        if not lista_m3u8:
            print(f"NO SE ENCONTRO M3U8 {nombre}")
            continue

        url = lista_m3u8[0]

        # Bajar el master para elegir 720p
        try:
            r = requests.get(url, timeout=15)
            url = elegir_720p(url, r.text)
        except Exception as e:
            print(f"No se pudo elegir 720p para {nombre}, se deja el original: {e}")
            pass

        print(f"ENCONTRADO {nombre} -> {url}")
        canales.append((nombre, grupo, logo, cuid, url))

    # Escribe lista.m3u
    with open("lista.m3u", "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for nombre, grupo, logo, cuid, url in canales:
            f.write(f'#EXTINF:-1 tvg-id="{cuid}" tvg-name="{nombre}" tvg-logo="{logo}" group-title="{grupo}",{nombre}\n')
            f.write(f"{url}\n")

    print(f"GUARDADO lista.m3u con {len(canales)} de {len(lineas)//2} paginas")

    # Resumen para el log
    with open("resumen.txt", "w", encoding="utf-8") as f:
        f.write(f"Canales OK: {len(canales)} de {len(lineas)//2}\n")
        for nombre, grupo, logo, cuid, url in canales:
            f.write(f"{nombre} | {grupo} | {cuid} | {url}\n")

if _name_ == "_main_":
    main()
