# Croquis "Cómo llegar": calles (OpenStreetMap) e interior de El Pasito (dibujo del dueño).
# Uso: python server\croquis.py  -> docs/llegar/*.svg (página) y docs/llegar/*.jpg (Facebook y Google Maps).
# server/catalogo-pdf.py usa calles() y dentro() con el tema CLARO.
import json, math, html, pathlib, io, base64, subprocess, tempfile, time, os

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "llegar"
OSCURO = dict(suelo="#131d27", via="#33444f", viab="#1c2933", parque="#1f3a2e", parquet="#8fb59c", txt="#efe9de", txt2="#b4bbc1", halo="#131d27",
              plaza="#d5a64b", plazat="#0d151d", calle="#22303c", piso="#1a2632", pasillo="#5d4d2c", puesto="#2b3a48", borde="#4a5c6a", num="#c9ced2",
              eje="#0d151d", ejet="#efe9de", oro="#d5a64b", marca="#e3bb69", marcat="#0d151d", ruta="#f3d48d")
CLARO = dict(suelo="#f4f1ea", via="#ffffff", viab="#d8d2c4", parque="#cfe0c4", parquet="#3d6b35", txt="#14202b", txt2="#3a4855", halo="#f4f1ea",
             plaza="#d5a64b", plazat="#0d151d", calle="#d8d2c4", piso="#e9e4d8", pasillo="#f0d49a", puesto="#ffffff", borde="#a9a292", num="#3a4855",
             eje="#1a2632", ejet="#efe9de", oro="#d5a64b", marca="#b3261e", marcat="#ffffff", ruta="#b3261e")

LAT, LON, PX = 28.64335, -106.06915, 1.16
KX, KY = 111320 * math.cos(math.radians(LAT)) * PX, 110900 * PX
P = lambda la, lo: (540 + (lo - LON) * KX, 400 - (la - LAT) * KY)

def calles(t):
    """Contenido SVG del mapa; El Pasito queda cerca de (525, 340)."""
    d = json.load(open(ROOT / "server" / "croquis-calles.json", encoding="utf-8"))
    path = lambda g: "M" + "L".join("%d %d" % tuple(map(round, P(*p))) for p in g)
    s = "".join(f'<path d="{path(g)}Z" fill="{t["parque"]}"/>' for g in d["parques"])
    for c, x in ((t["viab"], 5), (t["via"], 0)):
        for w in sorted({v[0] for v in d["vias"]}):
            s += f'<path d="{"".join(path(g) for k, g in d["vias"] if k == w)}" fill="none" stroke="{c}" stroke-width="{w + x}" stroke-linecap="round" stroke-linejoin="round"/>'
    s += f'<path class="plaza" d="{path(d["plaza"])}Z" fill="{t["plaza"]}" stroke="{t["plaza"]}" stroke-width="5" stroke-linejoin="round"/>'
    def rot(txt, a, b, size=21, w=600):
        (x1, y1), (x2, y2) = P(*a), P(*b); an = (math.degrees(math.atan2(y2 - y1, x2 - x1)) + 90) % 180 - 90
        return f'<text transform="translate({(x1+x2)/2:.0f} {(y1+y2)/2:.0f}) rotate({an:.1f})" y="{size*.35:.1f}" text-anchor="middle" font-size="{size}" font-weight="{w}" fill="{t["txt"]}">{txt}</text>'
    s += rot("Av. Juárez", (28.64588, -106.06821), (28.64532, -106.06877)) + rot("Av. Juárez", (28.64331, -106.07081), (28.64246, -106.07157))
    s += rot("Calle 27", (28.64404, -106.07082), (28.64476, -106.07179)) + rot("Calle 27", (28.64308, -106.06912), (28.6415, -106.0671))
    s += rot("C. Juan Aldama", *d["aldama"], 19)
    def punto(txt, la, lo, der=True):
        x, y = P(la, lo); k = 14 if der else -14
        return (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="6" fill="{t["txt2"]}"/><text x="{x+k:.0f}" y="{y+6:.0f}" text-anchor="{"start" if der else "end"}" font-size="17" '
                f'font-weight="500" fill="{t["txt2"]}" stroke="{t["halo"]}" stroke-width="5" paint-order="stroke">{txt}</text>')
    s += punto("Pasito 2000", 28.6448534, -106.0690165) + punto("El Pasito Centro", 28.6412891, -106.069039, False)
    ux, uy = P(*d["urueta"]); s += f'<text x="{ux:.0f}" y="{uy:.0f}" text-anchor="middle" font-size="19" font-weight="500" fill="{t["parquet"]}">Parque Urueta</text>'
    cx = sum(P(*p)[0] for p in d["plaza"][:4]) / 4; cy = sum(P(*p)[1] for p in d["plaza"][:4]) / 4
    pin, hoyo = ("#b3261e", "#fff") if t is CLARO else ("#efe9de", "#0d151d")
    s += (f'<text x="{cx:.0f}" y="{cy+32:.0f}" text-anchor="middle" font-size="25" font-weight="700" fill="{t["plazat"]}">El Pasito</text>'
          f'<g transform="translate({cx:.0f} {cy:.0f})"><g class="pin"><path d="M0 0C-12 -22 -34 -38 -34 -64A34 34 0 1 1 34 -64C34 -38 12 -22 0 0Z" fill="{pin}" stroke="{t["suelo"]}" stroke-width="3"/><circle cy="-64" r="12" fill="{hoyo}"/></g></g>')
    return s

def dentro(t, W=1080):
    """Plano de la esquina de Juárez y 27, 1290 de alto y W de ancho."""
    H, ST, JU, MG, MB, AI = 1290, 106, 96, 60, 56, 74
    FW, FH = W - ST - MG, H - JU - MB; BW = (FW - 5 * AI) / 4
    rows = lambda b: [46 if b == 3 and r == 2 else 27.6 for r in range(8)]
    ax = lambda i: i * (AI + BW)
    G = (FH - sum(sum(rows(b)) for b in range(4))) / 5
    s = (f'<rect x="{-MG}" width="{W}" height="{H}" fill="{t["calle"]}"/><rect x="{-MG}" width="{FW+MG}" height="{FH+MB}" fill="{t["eje"]}"/><rect width="{FW}" height="{FH}" fill="{t["piso"]}"/>'
         f'<g class="pasillo" fill="{t["pasillo"]}"><rect x="{ax(2):.0f}" width="{AI}" height="{FH}"/><rect y="{FH-G:.0f}" width="{FW}" height="{G:.0f}"/></g>')
    y, tops, nums = G, [], ""
    s += f'<g fill="{t["puesto"]}" stroke="{t["borde"]}" stroke-width="1.5">'
    for b in range(4):
        tops.append(y)
        for c in range(4):
            yy = y
            for r, h in enumerate(rows(b)):
                for k in (0, 1):
                    n, x = r * 2 + k + 1, ax(c) + AI + k * BW / 2
                    if b == 3 and c == 2 and n == 5: mx, my, mh = x, yy + h / 2, h
                    else: nums += f'<text x="{x+BW/4:.0f}" y="{yy+h/2+6.5:.0f}">{n}</text>'
                    s += f'<rect x="{x:.1f}" y="{yy:.1f}" width="{BW/2:.1f}" height="{h}"/>'
                yy += h
        y += sum(rows(b)) + G
    s += f'</g><g font-size="18" font-weight="500" text-anchor="middle" fill="{t["num"]}">{nums}</g>'
    def eje(txt, x, yy, on, w, h):
        return (f'<rect x="{x-w/2:.1f}" y="{yy-h/2:.1f}" width="{w}" height="{h:.1f}" fill="{t["oro"]}"/>' if on else "") + \
               f'<text x="{x:.0f}" y="{yy+12:.0f}" text-anchor="middle" font-size="34" font-weight="700" fill="{"#0d151d" if on else t["ejet"]}">{txt}</text>'
    for i in range(5): s += eje("43210"[i], ax(i) + AI / 2, FH + MB / 2, i == 2, AI, MB)
    for j, l in enumerate("EDCBA"): s += eje(l, -MG / 2, G / 2 if j == 0 else FH - G / 2 if j == 4 else tops[j] - G / 2, l == "A", MG, G)
    cx, py = ax(2) + AI / 2, tops[3] - G / 2
    d = f"M{cx:.0f} {FH:.0f}V{my:.0f}H{mx-16:.0f}"
    s += (f'<mask id="traza" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><path class="traza" pathLength="1" d="{d}" fill="none" stroke="#fff" stroke-width="20"/></mask>'
          f'<g mask="url(#traza)"><path class="ruta" d="{d}" fill="none" stroke="{t["ruta"]}" stroke-width="8" stroke-dasharray="16 10" stroke-linejoin="round"/></g>'
          f'<circle class="onda" cx="{cx:.0f}" cy="{H-JU+28}" r="13" fill="none" stroke="{t["ruta"]}" stroke-width="3"/><circle cx="{cx:.0f}" cy="{H-JU+28}" r="13" fill="{t["ruta"]}" stroke="{t["suelo"]}" stroke-width="4"/>'
          f'<g class="local"><path class="punta" d="M{mx-20:.0f} {my-15:.0f}L{mx-1:.0f} {my:.0f}L{mx-20:.0f} {my+15:.0f}Z" fill="{t["ruta"]}"/>'
          f'<rect class="halo" x="{mx:.1f}" y="{my-mh/2:.1f}" width="{BW/2:.1f}" height="{mh}" fill="none" stroke="{t["marca"]}" stroke-width="3"/>'
          f'<rect x="{mx:.1f}" y="{my-mh/2:.1f}" width="{BW/2:.1f}" height="{mh}" fill="{t["marca"]}"/><text x="{mx+BW/4:.0f}" y="{my+13:.0f}" text-anchor="middle" font-size="36" font-weight="700" fill="{t["marcat"]}">5</text>'
          f'<path d="M{mx+8:.0f} {py:.0f}V{my-mh/2:.0f}" stroke="{t["marca"]}" stroke-width="4"/><rect x="{mx:.0f}" y="{py-20:.0f}" width="196" height="40" rx="4" fill="{t["marca"]}"/>'
          f'<text x="{mx+98:.0f}" y="{py+9:.0f}" text-anchor="middle" font-size="24" font-weight="700" fill="{t["marcat"]}">Lechuga &amp; Co.</text></g>'
          f'<text x="{ax(0)+AI+BW*.9:.0f}" y="{H-JU/2+14:.0f}" text-anchor="middle" font-size="38" font-weight="600" fill="{t["txt"]}">Av. Juárez</text>'
          f'<text x="{cx+30:.0f}" y="{H-JU+37}" font-size="25" font-weight="600" fill="{t["ruta"]}">Entra por aquí</text>'
          f'<text transform="translate({FW+ST/2+13:.0f} {FH/2:.0f}) rotate(-90)" text-anchor="middle" font-size="38" font-weight="600" fill="{t["txt"]}">Calle 27</text>')
    return f'<g transform="translate({MG} 0)">{s}</g>'

def qr():
    import qrcode
    q = qrcode.QRCode(border=3, box_size=8); q.add_data("https://www.google.com/maps/search/?api=1&query=28.6441152%2C-106.0696366")
    b = io.BytesIO(); q.make_image().save(b, "PNG"); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

def lamina(nombre, titulo, svg, pasos, pie, conqr):
    from PIL import Image
    logo = (ROOT / "docs/marca/logo-montanas.png").as_uri()
    h = f'''<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&display=swap"><style>
*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1440px;background:#0d151d;color:#efe9de;font-family:Montserrat,sans-serif;overflow:hidden;display:flex;flex-direction:column}}
header{{flex:none;height:150px;padding:0 48px;display:flex;align-items:center;justify-content:space-between}}header img{{height:106px}}h1{{font-size:50px;font-weight:600;letter-spacing:-.02em}}
svg{{flex:1;min-height:0;display:block;width:1080px;border-block:3px solid #d5a64b;background:#131d27}}
footer{{flex:none;padding:26px 48px 28px;display:flex;justify-content:space-between;align-items:center;gap:36px}}ol{{list-style:none;padding:0;font-size:26px;font-weight:500;display:grid;gap:13px}}
li{{display:flex;gap:18px;align-items:center}}li i{{flex:none;width:40px;height:40px;border-radius:50%;background:#d5a64b;color:#0d151d;display:grid;place-items:center;font:700 21px Montserrat}}b{{color:#e3bb69;font-weight:600}}p{{font-size:20px;color:#b4bbc1;margin-top:16px;line-height:1.4}}
.q{{text-align:center;font-size:17px;color:#b4bbc1}}.q img{{width:170px;display:block;margin-bottom:8px}}</style>
<header><h1>{titulo}</h1><img src="{logo}"></header>{svg}<footer><div><ol>{"".join(f"<li><i>{i+1}</i><span>{p}</span></li>" for i, p in enumerate(pasos))}</ol><p>{pie}</p></div>{f'<div class="q"><img src="{qr()}">Google Maps</div>' if conqr else ""}</footer>'''
    tmp = pathlib.Path(tempfile.mkdtemp()); (tmp / "l.html").write_text(h, encoding="utf-8"); png = tmp / "l.png"
    edge = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
    subprocess.run([edge, "--headless=new", f"--user-data-dir={tmp/'p'}", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--virtual-time-budget=8000", "--window-size=1080,1440", f"--screenshot={png}", (tmp / "l.html").as_uri()], check=True, capture_output=True, timeout=90)
    fin = time.time() + 30
    while True:
        try: im = Image.open(png).convert("RGB"); break
        except Exception:
            if time.time() > fin: raise
            time.sleep(.2)
    im.save(OUT / nombre, quality=93, optimize=True)

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for n, vb, c in (("calles", "225 10 600 750", calles(OSCURO)), ("dentro", "0 -30 1080 1350", dentro(OSCURO))):
        (OUT / f"{n}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" font-family="Montserrat,Segoe UI,sans-serif">{c}</svg>', encoding="utf-8")
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as ex:
        a = ex.submit(lamina, "como-llegar.jpg", "Cómo llegar", f'<svg viewBox="0 -70 1080 1000" preserveAspectRatio="xMidYMid slice">{calles(OSCURO)}</svg>',
            ["Llega a <b>Juárez y 27</b>, en el centro", "Entra a <b>El Pasito</b> por la Juárez", "Busca el <b>pasillo 2A, local 5</b>"], "WhatsApp 614 138 3986<br>Mapa: © colaboradores de OpenStreetMap", True)
        b = ex.submit(lamina, "dentro-de-el-pasito.jpg", "Dentro de El Pasito", f'<svg viewBox="0 0 1350 1290" preserveAspectRatio="xMidYMid meet">{dentro(OSCURO, 1350)}</svg>',
            ["Entra por la <b>avenida Juárez</b>", "Toma el <b>pasillo 2</b>, el tercero desde la 27", "<b>Local 5</b>, a mano derecha, entre <b>A</b> y <b>B</b>"], "Pasillo 2A, local 5. WhatsApp 614 138 3986", False)
        a.result(); b.result()
