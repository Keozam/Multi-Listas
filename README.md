# Repo Universal - Metele cualquier pagina

## Como meter una pagina nueva - SOLO EDITAS SOURCES
En `generate_playlists.py` busca `SOURCES` y agrega 1 linea:

```python
{"url": "https://TU-PAGINA.com/lista.m3u", "tipo": "auto", "nombre": "mi-lista"},
{"url": "https://TU-PAGINA.com/pagina.html", "tipo": "html", "nombre": "mi-pagina"},
{"url": "https://TU-PAGINA.com/lista.txt", "tipo": "txt", "nombre": "mi-txt"},
{"url": "https://TU-PAGINA.com/api.json", "tipo": "json", "nombre": "mi-json"},
{"url": "https://www.youtube.com/@Canal/live", "tipo": "youtube", "nombre": "canal-yt"},
```

`tipo: auto` = el script adivina solo. Si es .m3u, .txt, .json o HTML, lo agarra.

## Que hace con una pagina HTML?
Entra a la pagina, busca TODOS los links que terminen en .m3u8 / .m3u / .mpd, aunque esten escondidos en el JavaScript, y te los convierte en canales.

Ejemplo: si metes una pagina que tiene un reproductor con un .m3u8 adentro, te lo saca.

## Para tu 22.2
No la metas como pagina web, metela como canal fijo:
```python
STATIC_CHANNELS = [
  {"name": "MX Nuestro Cine 22.2", "url": "http://192.168.10.251:8080/22-2", "group": "CINE"},
]
```
Esa es tu antena, no se cae.

## Aviso de YouTube
YouTube en GitHub Actions se bloquea. Los canales de YouTube solo jalan bien si corres el workflow en tu PC con self-hosted runner. En GitHub te va a dar error y es normal.
