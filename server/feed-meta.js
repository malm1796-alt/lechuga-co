// Archivo de productos para el catálogo de Meta (WhatsApp, Facebook, Instagram): docs/catalogo-meta.csv.
// Sale de docs/catalogo.json (solo datos públicos): un producto por prenda y color, con sus tallas y su mejor foto.
// Meta lo descarga solo cada hora desde GitHub Pages, así el catálogo de WhatsApp queda igual que la tienda.
// También se puede correr a mano: node server\feed-meta.js
const fs = require("node:fs");
const path = require("node:path");

const DOCS = path.resolve(__dirname, "..", "docs");
const SITE = "https://malm1796-alt.github.io/lechuga-co/";
const SIZE_RE = /-(xs|s|m|l|xl|2xl|xxl|3xl)$/i;
const csv = v => `"${String(v ?? "").replace(/"/g, '""').replace(/\s*\n\s*/g, " ")}"`;

function writeMetaFeed() {
  const cat = JSON.parse(fs.readFileSync(path.join(DOCS, "catalogo.json"), "utf8"));
  const groups = new Map();
  for (const it of cat.items) {
    const id = it.id.replace(SIZE_RE, "");
    if (!groups.has(id)) groups.set(id, { id, first: it.id, name: it.name, color: it.color, price: it.price, desc: it.desc, photo: it.photo, sizes: [], stock: 0 });
    const g = groups.get(id);
    if (it.size && !g.sizes.includes(it.size)) g.sizes.push(it.size);
    if (!g.photo && it.photo) g.photo = it.photo;
    g.stock += Number(it.stock) || 0;
  }
  const head = ["id", "title", "description", "availability", "condition", "price", "link", "image_link", "additional_image_link", "brand", "color", "item_group_id", "google_product_category"];
  const rows = [head.join(",")];
  for (const g of groups.values()) {
    if (!g.photo) continue; // Meta exige foto
    const own = fs.existsSync(path.join(DOCS, "catalogo-meta", g.id + ".jpg"));
    // Si la foto de la caja es la misma que la de catálogo, no se repite como foto adicional.
    const same = own && fs.readFileSync(path.join(DOCS, "catalogo-meta", g.id + ".jpg")).equals(fs.readFileSync(path.join(DOCS, g.photo)));
    const img = own ? SITE + "catalogo-meta/" + g.id + ".jpg" : SITE + g.photo;
    const title = `${g.name}${g.color ? " " + g.color : ""}`.slice(0, 150);
    const desc = `${g.desc || g.name}. Tallas: ${g.sizes.join(", ")}. Pregunta disponibilidad por WhatsApp. Estamos en El Pasito, pasillo 2A, Chihuahua.`;
    // Sin piezas en ninguna talla = agotada (así Meta deja de anunciarla).
    rows.push([g.id, title, desc, g.stock > 0 ? "in stock" : "out of stock", "new", `${Number(g.price).toFixed(2)} MXN`, `${SITE}#p-${g.first}`, img, own && !same ? SITE + g.photo : "",
      cat.settings?.name || "Lechuga & Co.", g.color, g.name, "Apparel & Accessories > Clothing > Outerwear"].map(csv).join(","));
  }
  fs.writeFileSync(path.join(DOCS, "catalogo-meta.csv"), rows.join("\n") + "\n");
  return rows.length - 1;
}

module.exports = { writeMetaFeed };
if (require.main === module) console.log(`catalogo-meta.csv: ${writeMetaFeed()} productos`);
