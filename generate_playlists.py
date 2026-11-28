import asyncio
import re
from playwright.async_api import async_playwright

def elegir_mejor(lista):
    # 1. Quita los malos: Dailymotion, con token, con Expires, con Cookie
    limpios = []
    for u in lista:
        bajo = u.lower()
        if "dailymotion" in bajo:
            continue
        if "token=" in bajo or "expires=" in bajo or "cookie" in bajo:
            continue
        if "manifest.m3u8?" in bajo:
            continue
        limpios.append(u)

    if not limpios:
        # Si todos eran malos, regresa el primero para no dejarlo vacio
        # Pero 【entity-El Financiero¦canonical_name=El Financiero】 va a seguir fallando por el token
        return lista[0] if lista else None

    # 2. Prefiere los que terminan limpio en .m3u8 sin ?
    for u in limpios:
        if u.endswith(".m3u8"):
            return u

    # 3. Prefiere master / playlist / index
    for u in limpios:
        bajo = u.lower()
        if "master.m3u8" in bajo or "playlist.m3u8" in bajo or "index.m3u8" in bajo:
            return u

    return limpios[0]

async def main():
    with open("paginas.txt", encoding="utf-8") as f:
        lineas = [l.strip() for l in f if l.strip()]

    lineas = lineas[2:]
    canales = []
    for i in range(0, len(lineas), 2):
        if i + 1 < len(lineas):
            info = lineas[i]
            url = lineas[i+1]
            partes = [x.strip() for x in info.split("|")]
            nombre = partes[0] if len(partes) > 0 else "Sin nombre"
            grupo = partes[1] if len(partes) > 1 else "PAGINAS"
            logo = partes[2] if len(partes) > 2 else ""
            cuid = partes[3] if len(partes) > 3 else re.sub(r'[^a-z0-9]+', '.', nombre.lower()).strip('.')
            canales.append((nombre, grupo, logo, cuid, url))

    print(f"TOTAL PAGINAS: {len(canales)}")
    resultados = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for i, (nombre, grupo, logo, cuid, url) in enumerate(canales):
            print(f"\n--- {i+1}/{len(canales)} {nombre} - {url} ---")
            encontrados = []
            try:
                page = await browser.new_page()
                async def capturar(response):
                    u = response.url
                    if ".m3u8" in u and u not in encontrados:
                        print(f"ENCONTRADO: {u}")
                        encontrados.append(u)
                page.on("response", capturar)
                await page.goto(url, timeout=60000)
                await page.wait_for_timeout(15000)
                await page.close()
            except Exception as e:
                print(f"ERROR en {url}: {e}")

            if encontrados:
                mejor = elegir_mejor(encontrados)
                print(f"MEJOR ELEGIDO: {mejor}")
                resultados.append((nombre, grupo, logo, cuid, mejor))
            else:
                print(f"NO SE ENCONTRO M3U8 en {url}")

        await browser.close()

    with open("lista.m3u", "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for nombre, grupo, logo, cuid, link in resultados:
            f.write(f'#EXTINF:-1 tvg-id="{cuid}" tvg-name="{nombre}" tvg-logo="{logo}" group-title="{grupo}",{nombre}\n')
            f.write(link + "\n")

    print(f"\nGUARDADO lista.m3u con {len(resultados)} de {len(canales)} paginas")

asyncio.run(main())
