# Catálogo en PDF con todos los modelos publicados en la tienda (docs/catalogo.json).
# Uso: python server\catalogo-pdf.py  -> genera docs/catalogo-lechuga.pdf (necesita Microsoft Edge).
import json, re, os, html, subprocess, tempfile, pathlib, collections, time
import croquis

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = DOCS / "catalogo-lechuga.pdf"
EDGE = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
LOGO = ROOT / "docs" / "marca" / "logo-montanas.png"

cat = json.load(open(DOCS / "catalogo.json", encoding="utf-8"))
st = cat["settings"]
idx = open(DOCS / "index.html", encoding="utf-8").read()
CATF = dict(re.findall(r'"([^"|]+\|[^"]+)":"([a-z0-9-]+)"', idx[idx.index("const CATF="):idx.index("const catPic")]))

# Primero los modelos que el dueño quiere al frente (22 dic 2026).
ORDER = ["Chamarra Casual Original Deluxe", "Chamarra de Pana con Forro Borrega", "Chamarra Acolchada",
         "Chamarra Parka con Capucha", "Chamarra Impermeable", "Chamarra Cascada Retro",
         "Chamarra Tipo Camisa", "Chamarra de Franela Ligera Tipo Camisa", "Chamarra de Neopreno",
         "Chamarra Bomber", "Sudadera Original Deluxe", "Chamarra de Franela con Borrega", "Camisa de Franela Ligera"]
SWATCH = {"negro": "#111", "cafe": "#6b4a33", "verde olivo": "#5d6150", "azul marino": "#1d2a4d", "cuadros gris": "#6f7377",
          "cuadros cafe": "#7a5a3e", "cuadros azul": "#3b5578", "cuadros azul marino": "#1d2a4d", "cuadros negro y blanco": "#555"}
SIZE_ORDER = ["XS", "S", "M", "L", "XL", "2XL", "3XL"]
norm = lambda s: s.lower().replace("é", "e").replace("á", "a").replace("í", "i").replace("ó", "o").replace("ú", "u")
uri = lambda p: pathlib.Path(p).resolve().as_uri()
esc = html.escape

models = collections.OrderedDict()
for it in cat["items"]:
    m = models.setdefault(it["name"], {"name": it["name"], "cat": it["category"], "desc": it["desc"], "colors": collections.OrderedDict()})
    c = m["colors"].setdefault(it["color"], {"sizes": {}, "photo": it["photo"]})
    c["sizes"][it["size"]] = it["price"]
# Un modelo sin piezas en ninguna talla ni color (agotado) no sale en el catálogo.
stocked = {it["name"] for it in cat["items"] if it.get("stock", 0) > 0}
names = [n for n in ORDER if n in models and n in stocked] + [n for n in models if n not in ORDER and n in stocked]

# Fotos de color que no tienen versión de catálogo (recortadas de los círculos del diseño).
THUMB = {"Chamarra Cascada Retro|Cuadros café": "cascada-retro-cafe", "Chamarra Cascada Retro|Cuadros azul": "cascada-retro-azul"}

# Foto completa de la prenda con su modelo, sin textos, por prenda y color.
LIB = ROOT / "data" / "publicidad" / "limpias"  # sin textos, precios ni logos (limpiadas con LaMa)
DESIGN = {"Chamarra Parka con Capucha|Negro": "parka-capucha-negro", "Chamarra Impermeable|Verde olivo": "impermeable-verde-olivo",
          "Chamarra Impermeable|Negro": "impermeable-negro", "Chamarra Cascada Retro|Cuadros gris": "cascada-retro-gris",
          "Chamarra de Pana con Forro Borrega|Café": "pana-borrega-cafe-navidad", "Chamarra de Pana con Forro Borrega|Negro": "pana-borrega-negra",
          "Chamarra Tipo Camisa|Café": "tipo-camisa-cafe", "Chamarra Tipo Camisa|Negro": "tipo-camisa-negro",
          "Chamarra de Franela Ligera Tipo Camisa|Negro": "franela-ligera-tipo-camisa-negro", "Chamarra Acolchada|Negro": "acolchada-negro",
          "Chamarra de Neopreno|Negro": "neopreno-negra", "Chamarra Bomber|Café": "bomber-cafe", "Chamarra Bomber|Negro": "bomber-negro",
          "Sudadera Original Deluxe|Negro": "sudadera-original-deluxe-negro", "Chamarra de Franela con Borrega|Cuadros café": "franela-con-borrega-cuadros",
          "Camisa de Franela Ligera|Cuadros negro y blanco": "camisa-franela-ligera"}

# Copias reducidas de las fotos para que el PDF pese poco (se descarga desde el celular).
SMALL = ROOT / "data" / "catalogo-pdf-fotos"
def small(path, w=760):
    from PIL import Image
    path = pathlib.Path(path); SMALL.mkdir(exist_ok=True)
    out = SMALL / (path.stem + f"-{w}.jpg")
    if not out.exists() or out.stat().st_mtime < path.stat().st_mtime:
        im = Image.open(path).convert("RGB")
        if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        im.save(out, quality=78, optimize=True, progressive=True)
    return out.resolve().as_uri()

def photo_of(name, color, c):
    u = _photo_of(name, color, c)
    if not u: return ""  # color sin foto (p. ej. recién agregado): la tarjeta sale sin imagen en vez de romper el PDF
    return small(pathlib.Path(u.replace("file:///", "")))

def _photo_of(name, color, c):
    d = DESIGN.get(f"{name}|{color}")
    if d and (LIB / f"{d}.jpg").exists(): return uri(LIB / f"{d}.jpg")
    t = THUMB.get(f"{name}|{color}")
    if t: return uri(DOCS / "lookbook" / "colores" / f"{t}.webp")
    f = CATF.get(f"{name}|{color}")
    return uri(DOCS / "lookbook" / "catalogo" / f"{f}.webp") if f else (uri(DOCS / c["photo"]) if c["photo"] else "")

def money(v): return f"${v:,.0f}"

def card(name):
    m = models[name]
    cols = list(m["colors"].items())
    main = next((photo_of(name, k, c) for k, c in cols if f"{name}|{k}" in DESIGN), photo_of(name, *cols[0]))
    prices = {}
    for k, c in cols:
        for s, p in c["sizes"].items(): prices[s] = p
    sizes = sorted(prices, key=lambda s: SIZE_ORDER.index(s) if s in SIZE_ORDER else 99)
    base = min(prices.values())
    extra = sorted({p for p in prices.values() if p != base})
    note = "".join(f'<div class="note">{"–".join([s for s in sizes if prices[s]==p][::max(1,len([s for s in sizes if prices[s]==p])-1)])}: {money(p)}</div>' for p in extra)
    # Si el precio cambia según el color, se muestra el más bajo y se anota el de los demás colores.
    by_color = {k: min(c["sizes"].values()) for k, c in cols}
    if len(set(by_color.values())) > 1:
        base = min(by_color.values())
        note = "".join(f'<div class="note">{esc(k)}: {money(p)}</div>' for k, p in by_color.items() if p != base)
    parts = [x.strip() for x in m["desc"].split("·") if x.strip()]
    tag = parts[0] if len(parts) > 1 and len(parts[0]) < 34 and not any(w in parts[0].lower() for w in ("forro", "tejido", "exterior", "cierre")) else ""
    feats = [p for p in parts if p != tag][:5]
    sw = "".join(
        f'<div class="col">{f"<img src={chr(34)}{photo_of(name,k,c)}{chr(34)} alt=>" if len(cols) > 1 else ""}'
        f'<span><i style="background:{SWATCH.get(norm(k), "#888")}"></i>{esc(k)}</span></div>' for k, c in cols)
    return f'''<article class="card">
  <div class="ph"><img src="{main}" alt="{esc(name)}"></div>
  <div class="info">
    <div class="kick">{esc(m["cat"])}</div>
    <h2>{esc(name)}</h2>
    {f'<div class="tagl">{esc(tag)}</div>' if tag else ""}
    <div class="price"><small>MX$</small>{base:,.0f}</div>{note}
    <div class="lbl">Tallas</div><div class="sizes">{"".join(f"<b>{s}</b>" for s in sizes)}</div>
    <div class="lbl">{"Colores" if len(cols) > 1 else "Color"}</div><div class="cols{' many' if len(cols) > 1 else ''}">{sw}</div>
    <ul>{"".join(f"<li>{esc(f)}</li>" for f in feats)}</ul>
  </div>
</article>'''

pages = []
for i in range(0, len(names), 2):
    pages.append(f'''<section class="page body">
  <header><img src="{uri(LOGO.with_name('logo-montanas-oscuro.png'))}" alt=""><span>Colección Otoño-Invierno 2026</span></header>
  {"".join(card(n) for n in names[i:i+2])}
  <footer><span>WhatsApp 614 138 3986 · El Pasito, pasillo 2A, local 5 · Chihuahua</span><span>{i//2+2}</span></footer>
</section>''')

hero = [small(DOCS / "lookbook" / "catalogo" / f"{f}.webp", 900) for f in ("parka-capucha-negro", "impermeable-verde-olivo-gorro", "cascada-retro-gris")]
cover = f'''<section class="page cover">
  <div class="trio">{"".join(f'<img src="{h}" alt="">' for h in hero)}</div>
  <div class="veil"></div>
  <div class="ctext">
    <img class="logo" src="{uri(LOGO)}" alt="Lechuga &amp; Co.">
    <h1>Catálogo<br>Otoño-Invierno 2026</h1>
    <div class="rule"></div>
    <p>Chamarras, sudaderas y franelas para el frío de Chihuahua.<br>{len(names)} modelos · tallas de XS a 3XL</p>
  </div>
</section>'''
contact = f'''<section class="page cover end">
  <div class="ctext">
    <img class="logo" src="{uri(LOGO)}" alt="Lechuga &amp; Co.">
    <h1>Visítanos o escríbenos</h1>
    <div class="rule"></div>
    <dl>
      <dt>WhatsApp</dt><dd>614 138 3986<br><small>wa.me/526141383986</small></dd>
      <dt>Tienda</dt><dd>Juárez y 27, Centro Comercial El Pasito<br>Pasillo 2A, Local 5 · Chihuahua, Chih.</dd>
      <dt>En línea</dt><dd>malm1796-alt.github.io/lechuga-co</dd>
      <dt>Redes</dt><dd>facebook.com/lechugandco · instagram.com/lechuga.co</dd>
    </dl>
    <p class="fine">Pregunta existencias de tu talla y color por WhatsApp. Precios en pesos mexicanos, sujetos a cambio sin previo aviso.</p>
  </div>
</section>'''

llegar = f'''<section class="page body llegar">
  <header><img src="{uri(LOGO.with_name('logo-montanas-oscuro.png'))}" alt=""><span>Centro Comercial El Pasito</span></header>
  <h2>Cómo llegar</h2>
  <svg viewBox="-230 45 1540 662" preserveAspectRatio="xMidYMid slice" style="height:80mm">{croquis.calles(croquis.CLARO)}</svg>
  <svg viewBox="0 0 1830 1290" style="height:131mm">{croquis.dentro(croquis.CLARO, 1830)}</svg>
  <div class="pasos"><div><i>1</i><span>Llega a <b>Juárez y 27</b> y entra por la avenida Juárez</span></div><div><i>2</i><span>Toma el <b>pasillo 2</b>, el tercero contando desde la 27</span></div><div><i>3</i><span><b>Local 5</b>, a mano derecha, entre los cruces A y B</span></div><a href="https://www.google.com/maps/search/?api=1&amp;query=28.6441152%2C-106.0696366"><img src="{croquis.qr()}" alt="">Google Maps</a></div>
  <footer><span>WhatsApp 614 138 3986 · Mapa © colaboradores de OpenStreetMap</span><span>{len(pages)+2}</span></footer>
</section>'''

CSS = '''
.llegar h2{margin:4mm 0 3mm}.llegar svg{display:block;width:186mm;border-radius:1.5mm;margin-bottom:4mm;background:#f4f1ea;border:.3mm solid var(--rule);font-family:Montserrat,sans-serif}
.pasos{display:grid;grid-template-columns:1fr 1fr 1fr 20mm;gap:5mm;font-size:9pt;line-height:1.4}.pasos div{display:flex;gap:2.5mm}.pasos i{flex:none;width:7mm;height:7mm;border-radius:50%;background:var(--gold);color:var(--navy);display:grid;place-items:center;font-style:normal;font-weight:600}.pasos b{font-weight:600}.pasos a{font-size:6.5pt;text-align:center;color:var(--ink2);text-decoration:none}.pasos a img{width:20mm;display:block}
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
:root{--navy:#0d151d;--navy2:#16222e;--paper:#f4f1ea;--paper2:#e9e4d9;--ink:#14202b;--ink2:#4a5560;--gold:#d5a64b;--gold-dk:#8a6420;--rule:#d8d1c3}
body{font-family:Montserrat,Arial,sans-serif;color:var(--ink);-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:210mm;height:297mm;overflow:hidden;position:relative;page-break-after:always;break-after:page}
.page:last-child{page-break-after:auto;break-after:auto}
.cover{background:var(--navy);color:#efe9de}
.trio{position:absolute;inset:0 0 auto 0;height:190mm;display:grid;grid-template-columns:1fr 1fr 1fr;gap:1.5mm}
.trio img{width:100%;height:100%;object-fit:cover}
.veil{position:absolute;inset:0;background:linear-gradient(180deg,rgb(13 21 29/0) 95mm,rgb(13 21 29/.85) 160mm,var(--navy) 192mm)}
.ctext{position:absolute;left:0;right:0;bottom:22mm;text-align:center;padding:0 18mm}
.cover .logo{width:62mm;margin-bottom:8mm}
h1{font-family:"Cormorant Garamond",Georgia,serif;font-style:italic;font-weight:600;font-size:40pt;line-height:1.02}
.rule{width:28mm;height:1.2mm;background:var(--gold);margin:7mm auto}
.cover p{font-size:11pt;line-height:1.6;color:#b4bbc1}
.end .ctext{top:50%;bottom:auto;transform:translateY(-50%)}
.end h1{font-size:34pt}
dl{display:grid;grid-template-columns:30mm 1fr;gap:5mm 6mm;text-align:left;max-width:150mm;margin:4mm auto 10mm;font-size:12pt;line-height:1.45}
dt{color:var(--gold);font-weight:600;text-transform:uppercase;letter-spacing:.12em;font-size:9pt;padding-top:1.2mm}
dd small{color:#b4bbc1}
.fine{font-size:9pt!important}
.body{background:var(--paper);padding:11mm 12mm 0;display:flex;flex-direction:column}
header{display:flex;align-items:center;justify-content:space-between;border-bottom:.3mm solid var(--rule);padding-bottom:3mm}
header img{height:12mm}
header span,footer span{font-size:8pt;letter-spacing:.14em;text-transform:uppercase;color:var(--ink2)}
.card{flex:1;display:grid;grid-template-columns:88mm 1fr;gap:8mm;padding:6mm 0;border-bottom:.3mm solid var(--rule);min-height:0}
.card:last-of-type{border-bottom:0}
.ph{align-self:start;border-radius:2mm;overflow:hidden;background:#fff;box-shadow:0 1.5mm 4mm rgb(20 32 43/.18)}
.ph img{display:block;width:100%;height:auto;max-height:122mm;object-fit:cover;object-position:50% 50%}
.info{display:flex;flex-direction:column;min-width:0}
.kick{font-size:7.5pt;letter-spacing:.18em;text-transform:uppercase;color:var(--gold-dk);font-weight:600}
h2{font-family:"Cormorant Garamond",Georgia,serif;font-style:italic;font-weight:600;font-size:23pt;line-height:1.02;margin:1.5mm 0 1mm}
.tagl{font-size:9pt;color:var(--ink2)}
.price{align-self:flex-start;margin:3.5mm 0 1mm;background:var(--gold);color:var(--navy);font-family:"Cormorant Garamond",Georgia,serif;font-style:italic;font-weight:700;font-size:24pt;line-height:1;padding:1.8mm 5mm 1.4mm 4mm;clip-path:polygon(2% 6%,98% 0,100% 92%,1% 100%)}
.price small{font-size:12pt;margin-right:.6mm}
.note{font-size:8.5pt;font-weight:600;color:var(--ink)}
.lbl{font-size:7.5pt;letter-spacing:.16em;text-transform:uppercase;color:var(--ink2);margin:3.5mm 0 1.5mm;font-weight:600}
.sizes{display:flex;flex-wrap:wrap;gap:1.4mm}
.sizes b{font-size:8.5pt;font-weight:600;border:.3mm solid var(--ink);border-radius:1mm;padding:.8mm 2.2mm;min-width:9mm;text-align:center}
.cols{display:flex;gap:2.5mm;flex-wrap:wrap}
.col{display:flex;flex-direction:column;gap:1mm;font-size:8pt}
.cols.many .col{width:21mm}
.col img{width:21mm;height:21mm;object-fit:cover;object-position:50% 45%;border-radius:1.2mm;background:#fff;border:.3mm solid var(--rule)}
.col span{display:flex;align-items:center;gap:1.4mm;line-height:1.15}
.col i{width:3mm;height:3mm;border-radius:50%;flex:none;border:.3mm solid rgb(0 0 0/.25)}
ul{list-style:none;margin-top:3.5mm;font-size:8.6pt;line-height:1.38;color:var(--ink)}
li{padding-left:3.5mm;position:relative;margin-bottom:.6mm}
li:before{content:"";position:absolute;left:0;top:1.6mm;width:1.4mm;height:1.4mm;background:var(--gold);transform:rotate(45deg)}
footer{display:flex;justify-content:space-between;border-top:.3mm solid var(--rule);padding:3mm 0 6mm;margin-top:auto}
'''
doc = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Catálogo Lechuga &amp; Co. Otoño-Invierno 2026</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@1,600;1,700&family=Montserrat:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>{cover}{"".join(pages)}{llegar}{contact}</body></html>'''

tmp = ROOT / "data" / "catalogo-pdf.html"
tmp.write_text(doc, encoding="utf-8")
prof = tempfile.mkdtemp(prefix="edge-pdf-")
NEW = pathlib.Path(prof) / "catalogo.pdf"
subprocess.run([EDGE, "--headless=new", "--disable-gpu", f"--user-data-dir={prof}", "--no-pdf-header-footer", "--virtual-time-budget=15000",
                "--allow-file-access-from-files", f"--print-to-pdf={NEW}", tmp.as_uri()], check=True, timeout=180)
# Edge puede regresar antes de terminar de escribir: se espera el archivo completo y hasta entonces se reemplaza el publicado.
limit = time.time() + 90
while not (NEW.exists() and NEW.read_bytes()[-32:].rstrip().endswith(b"%%EOF")):
    if time.time() > limit: raise SystemExit("Edge no terminó de generar el PDF")
    time.sleep(0.3)
OUT.write_bytes(NEW.read_bytes())
print(f"{OUT} ({len(names)} modelos, {len(pages)+3} páginas)")
