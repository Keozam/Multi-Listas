# Multi-Listas - Solo Paginas

Repo que saca video de paginas web y genera una lista.

## Como funciona

1. Metes tus paginas en paginas.txt, una por linea
2. generate_playlists.py abre cada pagina en un navegador y caza el .m3u8
3. Genera lista.m3u con CUID fijo para que xTeVe no te lo mueva

## Archivos

- paginas.txt - Aqui metes tus paginas
- generate_playlists.py - El que genera la lista
- lista.m3u - Tu lista final, nombre general

## Como meter una pagina nueva

1. Abre paginas.txt
2. Agrega una linea, ejemplo:
https://www.canal22.org.mx/mx_nuestro_cine.html
3. Commit y corre el workflow

## URL para xTeVe / XUI

https://raw.githubusercontent.com/Keozam/Multi-Listas/main/lista.m3u

## CUID

Cada canal tiene un tvg-id fijo, ejemplo:
tvg-id="mx.nuestro.cine.22.2"

Aunque el link cambie cada hora por el token, el CUID no cambia y xTeVe lo reconoce como el mismo canal.
