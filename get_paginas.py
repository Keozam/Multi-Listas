import asyncio
from playwright.async_api import async_playwright

with open("paginas.txt", encoding="utf-8") as f:
    URL = [l.strip() for l in f if l.strip() and not l.startswith("#")][0]

async def main():
    encontrados = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        async def capturar(response):
            u = response.url
            if ".m3u8" in u and u not in encontrados:
                print(f"ENCONTRADO: {u}")
                encontrados.append(u)

        page.on("response", capturar)
        await page.goto(URL, timeout=60000)
        await page.wait_for_timeout(20000)
        await browser.close()

    if encontrados:
        with open("lista.m3u", "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            f.write('#EXTINF:-1 tvg-id="mx.nuestro.cine.22.2" tvg-name="MX Nuestro Cine 22.2" group-title="CINE",MX Nuestro Cine 22.2\n')
            f.write(encontrados[0] + "\n")
        print("GUARDADO lista.m3u")
    else:
        print("NO SE ENCONTRO M3U8")

asyncio.run(main())
