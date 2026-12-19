// Páginas para buscadores: una por modelo (docs/modelos/<modelo>/), un índice y docs/sitemap.xml.
// Salen de docs/catalogo.json, así que solo usan datos públicos. También se puede correr a mano: node server\paginas-google.js
const fs = require("node:fs");
const path = require("node:path");

const DOCS = path.resolve(__dirname, "..", "docs");
const SITE = "https://malm1796-alt.github.io/lechuga-co/";
const DIR = path.join(DOCS, "modelos");
const ORDEN = ["XS", "S", "M", "L", "XL", "XXL", "2XL", "3XL"];
const SIZE_RE = /-(xs|s|m|l|xl|2xl|xxl|3xl)$/i;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const slug = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const money = n => "$" + Number(n).toLocaleString("es-MX");
const json = o => JSON.stringify(o).replace(/</g, "\\u003c");
const unir = a => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " y " + a[a.length - 1];

const CSS = `:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#0d151d;color:#efe9de;font:400 1rem/1.6 Montserrat,"Segoe UI",system-ui,sans-serif}
a{color:#d5a64b}a:focus-visible{outline:2px solid #d5a64b;outline-offset:3px}img{max-width:100%;display:block}
.w{max-width:1080px;margin:auto;padding:0 16px}header{border-bottom:1px solid #283542}header .w{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:64px}
header a{text-decoration:none;color:#efe9de}header b{font-weight:600}h1{font-weight:300;font-size:clamp(1.75rem,4vw,2.75rem);line-height:1.1;margin:32px 0 8px;text-wrap:balance}
h2{font-weight:400;font-size:1.25rem;margin:40px 0 12px}.p{font-size:1.5rem;color:#d5a64b;margin:0 0 24px}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr));gap:16px;padding:0;margin:0;list-style:none}
.g img{width:100%;height:auto;aspect-ratio:4/5;object-fit:contain;background:#f4f1ea}.g a{color:#efe9de;text-decoration:none;display:block}.g span{display:block;color:#b4bbc1;font-size:.875rem}.g strong{display:block;font-weight:500;margin-top:8px}
.b{display:inline-flex;align-items:center;min-height:48px;padding:0 24px;border-radius:2px;text-decoration:none;font-weight:500;margin:24px 12px 0 0;background:#176b37;color:#efe9de}.b.o{background:none;border:1px solid #d5a64b}
.d li{margin:4px 0}footer{border-top:1px solid #283542;margin-top:64px;padding:24px 0;color:#b4bbc1;font-size:.875rem}`;

const HORARIO = "Lunes a sábado de 10 am a 7 pm, domingo de 10 am a 3 pm. En diciembre abrimos desde las 9 am";
const DIRECCION = "Juárez y 27, Centro Comercial El Pasito, pasillo 2A, local 5, Chihuahua, Chih.";

function negocio(st) {
  return { "@type": "ClothingStore", "@id": SITE + "#tienda", name: "Lechuga & Co.", url: SITE, image: SITE + "marca/sello.png", logo: SITE + "marca/sello.png",
    telephone: "+52" + String(st.phone || "").replace(/\D/g, ""), foundingDate: "1990", currenciesAccepted: "MXN",
    address: { "@type": "PostalAddress", streetAddress: "Juárez y 27, Centro Comercial El Pasito, pasillo 2A, local 5", addressLocality: "Chihuahua", addressRegion: "Chihuahua", addressCountry: "MX" },
    openingHoursSpecification: [
      { "@type": "OpeningHoursSpecification", dayOfWeek: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], opens: "10:00", closes: "19:00" },
      { "@type": "OpeningHoursSpecification", dayOfWeek: "Sunday", opens: "10:00", closes: "15:00" },
      // Diciembre de 2026: abre una hora antes.
      { "@type": "OpeningHoursSpecification", dayOfWeek: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], opens: "09:00", closes: "19:00", validFrom: "2026-12-01", validThrough: "2026-12-31" },
      { "@type": "OpeningHoursSpecification", dayOfWeek: "Sunday", opens: "09:00", closes: "15:00", validFrom: "2026-12-01", validThrough: "2026-12-31" }] };
}

function pagina({ url, raiz, title, desc, image, ld, body }) {
  return `<!doctype html>
<html lang="es-MX"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title><meta name="description" content="${esc(desc)}"><link rel="canonical" href="${url}">
<meta property="og:type" content="website"><meta property="og:locale" content="es_MX"><meta property="og:site_name" content="Lechuga &amp; Co."><meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(desc)}"><meta property="og:url" content="${url}"><meta property="og:image" content="${image}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="${raiz}marca/sello.png" type="image/png"><style>${CSS}</style>
<script type="application/ld+json">${json({ "@context": "https://schema.org", "@graph": ld })}</script></head><body>
<header><div class="w"><a href="${raiz}"><b>Lechuga &amp; Co.</b></a><a href="${raiz}modelos/">Todos los modelos</a></div></header>
<main class="w">${body}</main>
<footer><div class="w">${esc(DIRECCION)}<br>${esc(HORARIO)}</div></footer></body></html>
`;
}

function writePages() {
  const cat = JSON.parse(fs.readFileSync(path.join(DOCS, "catalogo.json"), "utf8")), st = cat.settings || {};
  const tel = "52" + String(st.phone || "").replace(/\D/g, "");
  const modelos = new Map();
  for (const it of cat.items) {
    if (!it.photo) continue;
    if (!modelos.has(it.name)) modelos.set(it.name, { name: it.name, slug: slug(it.name), category: it.category, desc: it.desc, colores: new Map(), tallas: new Set(), precios: [], stock: 0 });
    const m = modelos.get(it.name), id = it.id.replace(SIZE_RE, "");
    if (!m.colores.has(it.color)) m.colores.set(it.color, { color: it.color, foto: fs.existsSync(path.join(DOCS, "catalogo-meta", id + ".jpg")) ? `catalogo-meta/${id}.jpg` : it.photo, precios: [], stock: 0 });
    const c = m.colores.get(it.color);
    c.precios.push(it.price); c.stock += it.stock; m.precios.push(it.price); m.stock += it.stock; if (it.size) m.tallas.add(it.size);
  }
  const lista = [...modelos.values()].sort((a, b) => a.name.localeCompare(b.name, "es"));
  const rango = p => { const a = Math.min(...p), b = Math.max(...p); return a === b ? money(a) : `${money(a)} a ${money(b)}`; };
  const tarjetas = (ms, raiz) => `<ul class="g">${ms.map(m => `<li><a href="${raiz}modelos/${m.slug}/"><img src="${raiz}${esc([...m.colores.values()][0].foto)}" alt="${esc(m.name)}" loading="lazy" width="400" height="500"><strong>${esc(m.name)}</strong><span>${rango(m.precios)}</span></a></li>`).join("")}</ul>`;
  fs.mkdirSync(DIR, { recursive: true });
  // Un modelo que ya no está en el catálogo pierde su página.
  const vivos = new Set(lista.map(m => m.slug));
  for (const d of fs.readdirSync(DIR, { withFileTypes: true })) if (d.isDirectory() && !vivos.has(d.name)) fs.rmSync(path.join(DIR, d.name), { recursive: true });

  for (const m of lista) {
    const url = `${SITE}modelos/${m.slug}/`, raiz = "../../", cs = [...m.colores.values()];
    const tallas = [...m.tallas].sort((a, b) => ORDEN.indexOf(a) - ORDEN.indexOf(b));
    const puntos = m.desc.split("·").map(s => s.trim()).filter(Boolean);
    const desc = `${m.name} en ${unir(cs.map(c => c.color.toLowerCase()))}, ${rango(m.precios)}. Tallas ${tallas.join(", ")}. Visítanos en El Pasito, Chihuahua, o pide por WhatsApp.`;
    const producto = { "@type": "Product", name: m.name, description: m.desc, category: m.category, brand: { "@type": "Brand", name: "Lechuga & Co." }, image: cs.map(c => SITE + c.foto), url,
      offers: { "@type": "AggregateOffer", priceCurrency: "MXN", lowPrice: Math.min(...m.precios), highPrice: Math.max(...m.precios), offerCount: cs.length,
        availability: "https://schema.org/" + (m.stock > 0 ? "InStock" : "OutOfStock"), seller: { "@id": SITE + "#tienda" } } };
    const otros = lista.filter(x => x !== m).sort((a, b) => (b.category === m.category) - (a.category === m.category)).slice(0, 4);
    const wa = `https://wa.me/${tel}?text=${encodeURIComponent(`Hola, me interesa: ${m.name}. ¿Qué tallas tienen?`)}`;
    const body = `<h1>${esc(m.name)}</h1><p class="p">${rango(m.precios)} MXN</p>
<ul class="g">${cs.map((c, i) => `<li><img src="${raiz}${esc(c.foto)}" alt="${esc(`${m.name} ${c.color}`)}" width="400" height="500"${i ? ' loading="lazy"' : ""}><strong>${esc(c.color)}</strong><span>${rango(c.precios)}</span></li>`).join("")}</ul>
<a class="b" href="${wa}">Preguntar por WhatsApp</a><a class="b o" href="${raiz}#coleccion">Ver la tienda</a>
<h2>Características</h2><ul class="d">${puntos.map(p => `<li>${esc(p)}</li>`).join("")}</ul>
<h2>Tallas</h2><p>${tallas.map(esc).join(", ")}. Pregunta la disponibilidad de tu talla.</p>
<h2>Dónde comprarla en Chihuahua</h2><p>${esc(DIRECCION)}<br>${esc(HORARIO)}.</p>
<h2>Otros modelos</h2>${tarjetas(otros, raiz)}`;
    fs.mkdirSync(path.join(DIR, m.slug), { recursive: true });
    fs.writeFileSync(path.join(DIR, m.slug, "index.html"), pagina({ url, raiz, title: `${m.name} en Chihuahua, ${rango(m.precios)} | Lechuga & Co.`, desc, image: SITE + cs[0].foto, ld: [producto, negocio(st)], body }));
  }
  const url = SITE + "modelos/";
  fs.writeFileSync(path.join(DIR, "index.html"), pagina({ url, raiz: "../", title: "Chamarras y sudaderas para hombre en Chihuahua | Lechuga & Co.",
    desc: `Chamarras, sudaderas y camisas de franela desde ${money(Math.min(...lista.flatMap(m => m.precios)))}. Modelos, tallas y precios. Visítanos en El Pasito, Chihuahua.`,
    image: SITE + "marca/portada-invierno.webp", ld: [negocio(st), { "@type": "ItemList", itemListElement: lista.map((m, i) => ({ "@type": "ListItem", position: i + 1, url: `${SITE}modelos/${m.slug}/` })) }],
    body: `<h1>Chamarras y sudaderas para hombre en Chihuahua</h1><p>Elige un modelo para ver colores, tallas y precio.</p>${tarjetas(lista, "../")}` }));
  const fecha = new Date(cat.publishedAt || Date.now()).toISOString().slice(0, 10);
  fs.writeFileSync(path.join(DOCS, "sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${[SITE, url, ...lista.map(m => `${SITE}modelos/${m.slug}/`)].map(u => `<url><loc>${u}</loc><lastmod>${fecha}</lastmod></url>`).join("\n")}\n</urlset>\n`);

  // Portada: datos del negocio y enlaces que Google lee sin ejecutar la tienda.
  const index = path.join(DOCS, "index.html"), html = fs.readFileSync(index, "utf8");
  const bloque = `<!--google:inicio--><script type="application/ld+json">${json({ "@context": "https://schema.org", ...negocio(st) })}</script><!--google:fin-->`;
  const nuevo = html.replace(/<!--google:inicio-->[\s\S]*?<!--google:fin-->/, () => bloque);
  if (nuevo !== html) fs.writeFileSync(index, nuevo);
  return lista.length;
}

module.exports = { writePages };
if (require.main === module) console.log(`modelos: ${writePages()} páginas`);
