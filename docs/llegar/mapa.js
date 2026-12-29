// Mapa "Cómo llegar" de la página: tres pasos con cámara animada sobre calles.svg y dentro.svg (los genera server/croquis.py).
(() => {
  const base = new URL(".", document.currentScript.src), quieto = matchMedia("(prefers-reduced-motion: reduce)");
  const PASOS = [
    { plano: "calles", de: [-75, -420, 1200, 1500], a: [225, 10, 600, 750], t: "Llega a Juárez y 27", d: "El Pasito está en esa esquina, en el centro de Chihuahua." },
    { plano: "dentro", de: [0, -30, 1080, 1350], a: [0, -30, 1080, 1350], t: "Entra por la avenida Juárez", d: "Busca el pasillo 2, el tercero contando desde la calle 27." },
    { plano: "dentro", de: [0, -30, 1080, 1350], a: [296, 696, 480, 600], t: "Camina al local 5", d: "Está a mano derecha, entre los cruces A y B." },
  ];
  let paso = 0, solo = !quieto.matches, carga;             // se conservan cuando la página se vuelve a dibujar
  const planos = () => carga ||= Promise.all(["calles", "dentro"].map(n => fetch(new URL(n + ".svg?v=2", base)).then(r => { if (!r.ok) throw 0; return r.text(); })))
    .catch(e => { carga = null; throw e; });

  customElements.define("como-llegar", class extends HTMLElement {
    connectedCallback() {
      this.innerHTML = `<div class="ll-mapa" role="img"></div><div class="ll-lado"><ol class="ll-pasos">${PASOS.map((p, i) =>
        `<li><button type="button" data-paso="${i}"><span class="ll-n">${i + 1}</span><span><b>${p.t}</b><span class="ll-d">${p.d}</span></span><i></i></button></li>`).join("")}</ol>
        <div class="ll-btns"><a class="btn" href="https://www.google.com/maps/search/?api=1&amp;query=Lechuga%20%26%20Co%2C%20El%20Pasito%2C%20Chihuahua&amp;query_place_id=ChIJmwsBVVdD6oYR9YCzBpX6fWc" target="_blank" rel="noopener">Abrir en Google Maps</a></div>
        <p class="note">Mapa: © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">colaboradores de OpenStreetMap</a></p></div>`;
      this.mapa = this.querySelector(".ll-mapa");
      this.addEventListener("click", e => { const b = e.target.closest("[data-paso]"); if (b) { solo = false; this.ir(+b.dataset.paso); } });
      this.ver = new IntersectionObserver(async ([e]) => {
        if (!e.isIntersecting) { clearTimeout(this.reloj); return; }
        if (!this.listo) {
          try { const s = await planos(); if (!this.isConnected || this.listo) return; this.mapa.innerHTML = s.join(""); }
          catch { this.mapa.innerHTML = `<img src="${new URL("como-llegar.jpg", base)}" alt="">`; return; }
          this.listo = true; [...this.mapa.children].forEach((v, i) => { v.dataset.plano = ["calles", "dentro"][i]; v.setAttribute("aria-hidden", "true"); });
        }
        this.ir(paso);
      }, { threshold: .35 });
      this.ver.observe(this.mapa); this.marcar();
    }
    disconnectedCallback() { this.ver.disconnect(); clearTimeout(this.reloj); cancelAnimationFrame(this.cuadro); }
    marcar() {
      const p = PASOS[paso]; this.dataset.paso = paso; this.toggleAttribute("data-solo", solo);
      this.mapa.setAttribute("aria-label", `Paso ${paso + 1}: ${p.t}. ${p.d}`);
      this.querySelectorAll("[data-paso]").forEach((b, i) => b.setAttribute("aria-current", i === paso ? "step" : "false"));
    }
    ir(n) {
      clearTimeout(this.reloj); cancelAnimationFrame(this.cuadro);
      paso = n; this.marcar(); if (!this.listo) return;
      const p = PASOS[n], svg = this.mapa.querySelector(`[data-plano="${p.plano}"]`), cambia = !svg.classList.contains("on");
      this.mapa.querySelectorAll("svg").forEach(s => s.classList.toggle("on", s === svg));
      const de = cambia || !this.cam ? p.de : this.cam, t0 = performance.now(), dura = quieto.matches ? 0 : 1800;
      const mover = t => {
        const k = dura ? Math.min(1, Math.max(0, (t - t0) / dura)) : 1, e = k < .5 ? 4 * k ** 3 : 1 - (2 - 2 * k) ** 3 / 2;
        this.cam = p.a.map((v, i) => de[i] + (v - de[i]) * e); svg.setAttribute("viewBox", this.cam.map(v => v.toFixed(2)).join(" "));
        if (k < 1) this.cuadro = requestAnimationFrame(mover);
      };
      mover(t0);
      if (solo) this.reloj = setTimeout(() => { if (n < PASOS.length - 1) this.ir(n + 1); else { solo = false; this.marcar(); } }, 5200);
    }
  });
})();
