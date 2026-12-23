// Site d'Angers Anime. Les liens de téléchargement marchent sans ce fichier : il ajoute la version, la date et les poids.
(() => {
  const DEPOT = "janintibo-art/angers-anime";
  const $ = (s, d = document) => d.querySelector(s);
  const $$ = (s, d = document) => [...d.querySelectorAll(s)];

  // --- L'appareil du visiteur : son bouton passe devant ---
  const ua = navigator.userAgent;
  const appareil = /OculusBrowser|Quest/i.test(ua) ? "quest" : /Android/i.test(ua) ? "android" : /Windows/i.test(ua) ? "pc" : "";
  const NOMS = { pc: "Windows", android: "Android", quest: "Quest 3" };
  if (appareil) {
    const carte = $(`[data-pour=${appareil}]`);
    carte.classList.add("toi");
    carte.parentNode.prepend(carte);
    const b = $("#principal");
    b.href = $("a.bouton", carte).href;
    $("span", b).textContent = "Télécharger pour " + NOMS[appareil];
    $("small", b).textContent = "Gratuit, " + $("[data-taille]", carte).textContent;
  }

  // --- La dernière version, demandée à GitHub à chaque visite ---
  const etat = (t) => $$("[data-etat]").forEach((e) => (e.textContent = t));
  (async () => {
    const r = await fetch(`https://api.github.com/repos/${DEPOT}/releases/tags/derniere-version`);
    if (r.status === 404) return etat("Une nouvelle version est en cours d'envoi. Réessaie dans quelques minutes.");
    if (!r.ok) return;
    const v = await r.json();
    for (const f of v.assets) {
      const e = $(`[data-taille="${f.name}"]`);
      if (e) e.textContent = `.${f.name.split(".").pop()}, ${Math.round(f.size / 1e6)} Mo`;
    }
    if (appareil) $("#principal small").textContent = "Gratuit, " + $(`[data-pour=${appareil}] [data-taille]`).textContent;
    const quand = new Date(v.published_at).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
    etat(`Dernière version publiée le ${quand}`);
    // Le numéro est écrit dans le jeu, au moment exact où cette version a été compilée.
    const sha = /[0-9a-f]{40}/.exec(v.body || "");
    if (!sha) return;
    const p = await fetch(`https://raw.githubusercontent.com/${DEPOT}/${sha[0]}/project.godot`);
    const n = p.ok && /config\/version="([^"]+)"/.exec(await p.text());
    if (n) etat(`Version ${n[1]}, publiée le ${quand}`);
  })().catch(() => {});

  // --- Le livre du roi ---
  const onglets = $$("[role=tab]");
  const ouvrir = (o, viser) => {
    onglets.forEach((x) => {
      const oui = x === o;
      x.setAttribute("aria-selected", oui);
      x.tabIndex = oui ? 0 : -1;
      document.getElementById(x.getAttribute("aria-controls")).hidden = !oui;
    });
    if (viser) o.focus();
  };
  onglets.forEach((o, i) => {
    o.addEventListener("click", () => ouvrir(o));
    o.addEventListener("keydown", (e) => {
      const pas = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
      if (!pas) return;
      e.preventDefault();
      ouvrir(onglets[(i + pas + onglets.length) % onglets.length], true);
    });
  });

  // --- L'heure et le temps sur le Ralliement ---
  const vues = $$(".heures img");
  $$("[data-va]").forEach((b) => b.addEventListener("click", async () => {
    $$("[data-va]").forEach((x) => x.setAttribute("aria-pressed", x === b));
    const v = vues.find((x) => x.dataset.h === b.dataset.va);
    if (v.dataset.src) { v.src = v.dataset.src; delete v.dataset.src; }
    try { await v.decode(); } catch {}
    if (b.getAttribute("aria-pressed") === "true") vues.forEach((x) => x.classList.toggle("vue", x === v));
  }));

  // --- Les habitants ---
  const gens = JSON.parse($("#gens").textContent);
  const cadrer = (e, i) => (e.style.backgroundPosition = `${((i % 8) / 7) * 100}% ${(Math.floor(i / 8) / 6) * 100}%`);
  const foule = $("#foule");
  const presenter = (i) => {
    cadrer($("#tete"), i);
    $("#nom").textContent = gens[i].n;
    $("#bio").textContent = gens[i].b;
    [...foule.children].forEach((b, k) => b.setAttribute("aria-pressed", k === i));
  };
  gens.forEach((g, i) => {
    const b = document.createElement("button");
    b.className = "tete";
    b.setAttribute("aria-label", g.n);
    cadrer(b, i);
    b.addEventListener("click", () => presenter(i));
    foule.append(b);
  });
  presenter(gens.findIndex((g) => g.n === "Pixel"));

  // --- Les photos en grand ---
  const loupe = $("#loupe"), photos = $$(".galerie a");
  let ici = 0;
  const montrer = (i) => {
    ici = (i + photos.length) % photos.length;
    $("img", loupe).src = photos[ici].href;
    $("img", loupe).alt = $("img", photos[ici]).alt;
    $("p", loupe).textContent = $("span", photos[ici]).textContent;
  };
  photos.forEach((a, i) => a.addEventListener("click", (e) => {
    if (!loupe.showModal || e.ctrlKey || e.metaKey) return;
    e.preventDefault(); montrer(i); loupe.showModal();
  }));
  $(".avant", loupe).addEventListener("click", () => montrer(ici - 1));
  $(".apres", loupe).addEventListener("click", () => montrer(ici + 1));
  $(".fermer", loupe).addEventListener("click", () => loupe.close());
  loupe.addEventListener("click", (e) => e.target === loupe && loupe.close());
  loupe.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") montrer(ici - 1);
    if (e.key === "ArrowRight") montrer(ici + 1);
  });
  let x0 = null;
  loupe.addEventListener("touchstart", (e) => (x0 = e.touches[0].clientX), { passive: true });
  loupe.addEventListener("touchend", (e) => {
    const d = e.changedTouches[0].clientX - x0;
    if (Math.abs(d) > 50) montrer(ici + (d < 0 ? 1 : -1));
  });

  // Une seule vidéo à la fois.
  const videos = $$("video");
  videos.forEach((v) => v.addEventListener("play", () => videos.forEach((x) => x !== v && x.pause())));
})();
