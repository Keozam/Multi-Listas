import asyncio
import re
from playwright.async_api import async_playwright

async def main():
    with open("paginas.txt", encoding="utf-8") as f:
        lineas = [l.strip() for l in f if l.strip()]

    # Salta las primeras 2 lineas que dicen DO NOT EDIT
    lineas = lineas[2:]

    # Ahora lee de 2 en 2: Info | URL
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
                resultados.append((nombre, grupo, logo, cuid, encontrados[0]))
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
