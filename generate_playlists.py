import asyncio
import re
from playwright.async_api import async_playwright

def nombre_y_cuid(url, i):
    # Hace un nombre y un CUID fijo por cada pagina
    # Ejemplo: pagina-1-canal22, pagina-2-cronica
    limpio = re.sub(r'https?://(www\.)?', '', url)
    limpio = re.sub(r'[^a-z0-9]+', '-', limpio.lower()).strip('-')[:40]
    nombre = f"Pagina {i+1} - {limpio}"
    cuid = f"pagina.{i+1}.{limpio}"
    return nombre, cuid

async def main():
    with open("paginas.txt", encoding="utf-8") as f:
        urls = [l.strip() for l in f if l.strip() and not l.startswith("#")]

    print(f"TOTAL PAGINAS: {len(urls)}")

    resultados = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        for i, url in enumerate(urls):
            nombre, cuid = nombre_y_cuid(url, i)
            print(f"\n--- {i+1}/{len(urls)} {url} ---")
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
                resultados.append((nombre, cuid, encontrados[0]))
            else:
                print(f"NO SE ENCONTRO M3U8 en {url}")

        await browser.close()

    # Guarda todas en lista.m3u
    with open("lista.m3u", "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for nombre, cuid, link in resultados:
            f.write(f'#EXTINF:-1 tvg-id="{cuid}" tvg-name="{nombre}" group-title="PAGINAS",{nombre}\n')
            f.write(link + "\n")

    print(f"\nGUARDADO lista.m3u con {len(resultados)} de {len(urls)} paginas")

asyncio.run(main())
