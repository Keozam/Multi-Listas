"""
Repo Universal - Metele CUALQUIER pagina web y te baja la lista
Soporta:
- .m3u / .m3u8 directo
- .txt con links (1 por linea, o formato #EXTINF)
- .json con links
- Pagina HTML cualquiera - busca todos los .m3u8 / .mpd / .mp4 que encuentre
- YouTube Live - pon el @canal o link de youtube, usa yt-dlp (solo en tu PC con self-hosted)
- Tu canal fijo de satelite / xTeVe (STATIC_CHANNELS)

COMO METER UNA PAGINA NUEVA:
Solo agregala en SOURCES, no tienes que tocar nada mas.
"""
import re, hashlib, json, requests, pathlib
from urllib.parse import urljoin

HEADERS = {"User-Agent": "Mozilla/5.0"}
TIMEOUT = 25

# ============================================================
# 1. AQUI METES CUALQUIER PAGINA - ESTA ES LA UNICA PARTE QUE EDITAS
# ============================================================
# Formato: {"url": "...", "tipo": "auto", "nombre": "como-quieras"}
# tipo puede ser: auto / m3u / txt / json / html / youtube / static
# Si lo dejas en auto, el script adivina por la extension
SOURCES = [
    # --- Listas .m3u ya hechas ---
    {"url": "https://iptv-org.github.io/iptv/countries/mx.m3u", "tipo": "auto", "nombre": "iptv-org-mx"},
    {"url": "https://iptv-org.github.io/iptv/regions/latam.m3u", "tipo": "auto", "nombre": "iptv-latam"},
    # --- Tu lista de YouTube (la que genera tu otro repo) ---
    {"url": "https://raw.githubusercontent.com/Keozam/YouTube_to_m3u/main/youtube.m3u", "tipo": "m3u", "nombre": "youtube"},

    # --- EJEMPLOS: aqui metes cualquier pagina web ---
    # Una pagina HTML que tenga links .m3u8 adentro:
    # {"url": "https://ejemplo.com/lista.html", "tipo": "html", "nombre": "mi-pagina"},
    # Un .txt con links:
    # {"url": "https://ejemplo.com/lista.txt", "tipo": "txt", "nombre": "lista-txt"},
    # Un .json:
    # {"url": "https://ejemplo.com/api/canales.json", "tipo": "json", "nombre": "api-json"},
    # Un canal de YouTube Live (solo jala bien en tu PC con self-hosted, no en GitHub):
    # {"url": "https://www.youtube.com/@Milenio/live", "tipo": "youtube", "nombre": "milenio-yt"},
    # {"url": "https://www.youtube.com/@adn40mx/live", "tipo": "youtube", "nombre": "adn40-yt"},
]

# --- Canales fijos TUYOS: satelite / xTeVe / capturadora ---
# Estos NUNCA se caen porque son tu antena, no una pagina web
STATIC_CHANNELS = [
    # {"name": "MX Nuestro Cine 22.2", "url": "http://192.168.10.251:8080/22-2", "group": "CINE"},
    # {"name": "Canal 22", "url": "http://192.168.10.251:8080/22-1", "group": "MEXICO"},
]

# ============================================================
# 2. A QUE LISTA VA CADA CANAL
# ============================================================
LISTS = {
    "mexico": ["mexico", "mex", "azteca", "televisa", "canal 5", "foro", "las estrellas", "imagen", "milenio", "adn", "excelsior", "multimedios", "canal 22", "canal 14", "once", "tv unam", "congreso", "nuestro cine"],
    "cine": ["cine", "pelicula", "película", "movie", "nuestro cine", "de pelicula", "golden"],
    "noticias": ["noticias", "foro", "milenio", "adn", "excelsior", "n+", "news", "cnn", "bbc", "dw", "france 24"],
    "deportes": ["deporte", "sport", "espn", "fox sport", "tudn", "azteca deporte", "claro sport"],
    "infantil": ["kids", "infantil", "niños", "cartoon", "disney", "nick", "paka"],
}
BLOCK = ["xxx", "adult", "porn", "casino", "bet"]

def cuid(name):
    clean = re.sub(r'[^a-z0-9]', '', name.lower())
    return hashlib.md5(clean.encode()).hexdigest()[:12]

def clean_name(name):
    n = re.sub(r'\[.*?\]|\(.*?\)|\bHD\b|\bFHD\b|\bSD\b|\b4K\b', '', name, flags=re.I)
    return re.sub(r'\s+', ' ', n).strip().title()

def fetch_text(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        return r.text
    except Exception as e:
        print(f"  FALLO {url}: {e}")
        return ""

# --- Parsers ---
def parse_m3u(text, src):
    out=[]; cur=None
    for line in text.splitlines():
        line=line.strip()
        if line.startswith("#EXTINF"):
            m=re.search(r',([^,]+)$', line)
            name=m.group(1).strip() if m else "Sin nombre"
            logo=re.search(r'tvg-logo="([^"]*)"', line)
            cur={"name":name,"logo":logo.group(1) if logo else "","url":"","source":src}
        elif line.startswith("http") and cur:
            cur["url"]=line; out.append(cur); cur=None
    return out

def parse_txt(text, src):
    # .txt: puede ser 1 link por linea, o "Nombre,URL" o "Nombre | URL"
    out=[]
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith("#"): continue
        if line.startswith("http"):
            name = line.split("/")[-1].replace(".m3u8","").replace("_"," ").replace("-"," ") or src
            out.append({"name":name,"logo":"","url":line,"source":src})
        elif "," in line or "|" in line:
            parts=re.split(r'[,\|]', line)
            if len(parts)>=2 and parts[-1].strip().startswith("http"):
                out.append({"name":parts[0].strip(),"logo":"","url":parts[-1].strip(),"source":src})
    return out

def parse_json(text, src):
    out=[]
    try: data=json.loads(text)
    except: return out
    # Busca recursivamente cualquier dict que tenga name + url
    def walk(obj):
        if isinstance(obj, dict):
            keys={k.lower():v for k,v in obj.items()}
            url = keys.get("url") or keys.get("stream") or keys.get("link") or keys.get("src")
            name = keys.get("name") or keys.get("title") or keys.get("channel") or "Sin nombre"
            if isinstance(url, str) and url.startswith("http"):
                out.append({"name":str(name),"logo":str(keys.get("logo","")),"url":url,"source":src})
            for v in obj.values(): walk(v)
        elif isinstance(obj, list):
            for v in obj: walk(v)
    walk(data)
    return out

def parse_html(text, base_url, src):
    # Busca TODOS los .m3u8 / .m3u / .mpd que haya en la pagina, aunque esten en JS
    out=[]
    # Quita espacios raros de JS: "https://...m3u8?token=..." con \/
    text=text.replace("\\/","/")
    urls=re.findall(r'https?://[^\s"\'<>\\]+\.(?:m3u8|m3u|mpd)(?:\?[^\s"\'<>\\]*)?', text)
    # Tambien busca en <a href> y <source src>
    urls += re.findall(r'(?:href|src)=["\'](https?://[^"\']+)["\']', text)
    seen=set()
    for u in urls:
        u=urljoin(base_url, u)
        if u in seen: continue
        seen.add(u)
        # Nombre desde la URL
        name = u.split("/")[-1].split("?")[0].replace(".m3u8","").replace(".m3u","").replace("_"," ").replace("-"," ")
        if not name: name=src
        out.append({"name":name,"logo":"","url":u,"source":src})
    return out

def parse_youtube(url, src):
    # Solo funciona en tu PC con self-hosted (yt-dlp). En GitHub te va a dar error / bloqueo.
    try:
        import subprocess, json as js
        r=subprocess.run(["yt-dlp","-j","--no-playlist",url], capture_output=True, text=True, timeout=30)
        data=js.loads(r.stdout)
        stream=data.get("url") or ""
        title=data.get("title") or src
        if stream: return [{"name":title,"logo":"","url":stream,"source":src}]
    except Exception as e:
        print(f"  YouTube fallo (normal en GitHub, usa tu PC): {e}")
    return []

def detect_tipo(url, tipo):
    if tipo!="auto": return tipo
    low=url.lower()
    if low.endswith(".m3u") or low.endswith(".m3u8"): return "m3u"
    if low.endswith(".txt"): return "txt"
    if low.endswith(".json"): return "json"
    if "youtube.com" in low or "youtu.be" in low: return "youtube"
    return "html"  # por defecto, trata la pagina como HTML y busca links

def which_lists(name):
    low=name.lower(); out=[]
    for lst,kws in LISTS.items():
        if any(k in low for k in kws): out.append(lst)
    return out or ["todo"]

def main():
    all_ch=[]; seen=set()
    for s in SOURCES:
        url=s["url"]; src=s["nombre"]; tipo=detect_tipo(url, s.get("tipo","auto"))
        print(f"-> {src} [{tipo}] {url}")
        if tipo=="youtube":
            chs=parse_youtube(url, src)
        else:
            txt=fetch_text(url)
            if not txt: continue
            if tipo=="m3u": chs=parse_m3u(txt, src)
            elif tipo=="txt": chs=parse_txt(txt, src)
            elif tipo=="json": chs=parse_json(txt, src)
            else: chs=parse_html(txt, url, src)
        print(f"   {len(chs)} canales encontrados")
        for ch in chs:
            if not ch.get("url") or ch["url"] in seen: continue
            if any(b in ch["name"].lower() for b in BLOCK): continue
            ch["name"]=clean_name(ch["name"])
            ch["cuid"]=cuid(ch["name"])
            ch["has_token"]="token=" in ch["url"] or "expires=" in ch["url"]
            seen.add(ch["url"]); all_ch.append(ch)

    # Tus fijos de satelite / xTeVe
    for sc in STATIC_CHANNELS:
        sc2={"name":clean_name(sc["name"]),"logo":sc.get("logo",""),"url":sc["url"],"source":"static-satelite","cuid":cuid(sc["name"]),"has_token":False}
        all_ch.append(sc2)

    buckets={k:[] for k in list(LISTS.keys())+["todo"]}
    for ch in all_ch:
        for lst in which_lists(ch["name"]): buckets[lst].append(ch)
        buckets["todo"].append(ch)

    for lst, items in buckets.items():
        items=sorted(items, key=lambda x: x["name"].lower())
        out=['#EXTM3U url-tvg="https://iptv-org.github.io/epg.xml"']
        for ch in items:
            out.append(f'#EXTINF:-1 tvg-id="{ch["cuid"]}" tvg-name="{ch["name"]}" tvg-logo="{ch.get("logo","")}" group-title="{lst.upper()}",{ch["name"]}')
            out.append(f'#EXTVLCOPT:http-user-agent={HEADERS["User-Agent"]}')
            out.append(f'#CUID:{ch["cuid"]} SOURCE:{ch["source"]} TOKEN:{"SI-SE-VA-A-CAER" if ch.get("has_token") else "NO"}')
            out.append(ch["url"])
        pathlib.Path(f"{lst}.m3u").write_text("\n".join(out), encoding="utf-8")
        print(f"  {lst}.m3u -> {len(items)}")

if __name__=="__main__":
    main()
