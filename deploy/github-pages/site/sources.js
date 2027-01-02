"use strict";
(() => {
  const byId = id => document.getElementById(id);
  let catalog = [], health = new Map(), category = "", loaded = false, loading = null;
  const STATUS = {ok: "À jour", cached: "À jour", partial: "Collecte partielle", retained: "Offres conservées", error: "Indisponible"};
  const BLOCKED = new Set(["error", "partial", "retained"]);
  // The employer's own site is down or shut: opening it by hand would show nothing either.
  const shutUntil = reason => /fermé par l['’]employeur jusqu['’]au (.{3,30}?) inclus/.exec(reason || "")?.[1] || "";
  const DOWN = /maintenance|page d.attente|\b50[0-4]\b|fermé par l['’]employeur/i;
  const isDown = source => DOWN.test(sourceHealth(source)?.reason || "");
  // What the health report means for the reader, without HTTP jargon.
  function plainReason(state) {
    const reason = state.reason || "", until = shutUntil(reason);
    if (until) return `Site de recrutement fermé par l’employeur jusqu’au ${until} : impossible de postuler d’ici là, le radar le relira à la réouverture.`;
    if (/anti-robot/.test(reason)) return "Le site demande de prouver qu’on est humain : le radar s’arrête là, ouvre-le toi-même.";
    if (DOWN.test(reason)) return "Site de l’employeur en maintenance : rien à faire, le radar réessaie toutes les heures"
      + (state.status === "retained" ? " et garde ses dernières offres." : ".");
    if (/\b403\b/.test(reason)) return "Le site refuse l’accès au radar : certaines offres ne sont pas vues.";
    if (/\b429\b/.test(reason)) return "Le site limite le nombre de requêtes : le radar réessaie seul, en attendant ouvre-le.";
    if (/json/i.test(reason)) return "Le site ne renvoie pas sa liste d’offres au radar.";
    if (state.status === "retained") return "Lecture impossible à la dernière collecte : les dernières offres lues sont conservées.";
    if (state.status === "error") return "Lecture impossible à la dernière collecte.";
    return "Lecture incomplète à la dernière collecte : des offres peuvent manquer.";
  }
  // "passage suivant": the site is fine, its turn simply comes at the next collection.
  const isBlocked = source => source.category !== MANUAL && BLOCKED.has(sourceHealth(source)?.status)
    && !/passage suivant/.test(sourceHealth(source)?.reason || "");
  // Targets every day, the others once a week.
  const cadence = source => source.target === true ? "À ouvrir chaque jour" : "À ouvrir chaque semaine";
  const blockedSources = () => catalog.filter(isBlocked)
    .sort((a, b) => Number(b.target === true) - Number(a.target === true) || a.name.localeCompare(b.name));
  const MANUAL = "À consulter à la main";
  function groupHeading(title, text) {
    const block = document.createElement("div"), heading = document.createElement("h3"), note = document.createElement("p");
    block.className = "source-group"; heading.textContent = title; note.textContent = text;
    block.append(heading, note); return block;
  }
  function sourceHealth(source) {
    // A source card groups several feeds: show the worst status and the total of offers kept.
    const rows = source.feeds.map(feed => health.get(feed.name)).filter(Boolean);
    if (!rows.length) return null;
    const order = ["error", "retained", "partial", "cached", "ok"];
    const worst = rows.map(row => row.status).sort((a, b) => order.indexOf(a) - order.indexOf(b))[0];
    const count = rows.reduce((sum, row) => sum + (Number.isInteger(row.count) ? row.count : 0), 0);
    return {status: worst, count, reason: rows.find(row => row.status === worst)?.reason || ""};
  }
  function renderSources() {
    const terms = normalize(byId("source-search").value).split(/\s+/).filter(Boolean);
    const selected = catalog.filter(source => (!category || source.category === category)
      && terms.every(term => normalize(source.name + " " + source.category + " " + source.feeds.map(feed => feed.name).join(" ")).includes(term)));
    const automatic = selected.filter(source => source.category !== MANUAL && !isBlocked(source));
    const blocked = selected.filter(isBlocked).sort((a, b) => Number(b.target === true) - Number(a.target === true));
    const manual = selected.filter(source => source.category === MANUAL);
    const targets = manual.filter(source => source.target === true), others = manual.filter(source => source.target !== true);
    const fragment = document.createDocumentFragment();
    const ordered = [];
    if (blocked.length) ordered.push(groupHeading(`Banques qui bloquent et autres (${blocked.length})`,
      "Le radar ne lit pas ces sites, ou mal. Ouvre-les toi-même : tous les jours pour tes cibles, une fois par semaine pour les autres."), ...blocked);
    ordered.push(...automatic);
    if (targets.length) ordered.push(groupHeading(`À vérifier toi-même : tes cibles (${targets.length})`,
      "Ces maisons ne publient pas de liste d’offres lisible par le radar. Une visite par semaine suffit : elles recrutent surtout par le réseau."), ...targets);
    if (others.length) ordered.push(groupHeading(`À vérifier toi-même : les autres (${others.length})`,
      "Moins prioritaires : seulement si tu as le temps."), ...others);
    for (const source of ordered) {
      if (source instanceof Element) { fragment.append(source); continue; }
      const url = safeLink(source.url); if (!url) continue;
      const card = byId("source-template").content.firstElementChild.cloneNode(true);
      card.querySelector("h3").textContent = source.name;
      card.querySelector("h3").title = source.name;
      card.querySelector(".source-type").textContent = source.category;
      const link = card.querySelector(".source-link"); link.href = url;
      link.setAttribute("aria-label", "Consulter le site carrière : " + source.name);
      const state = sourceHealth(source), pill = card.querySelector(".source-health");
      if (state) {
        pill.hidden = false; pill.dataset.status = state.status;
        pill.textContent = (/passage suivant/.test(state.reason) ? "Lu au prochain passage" : STATUS[state.status])
          + (state.status !== "error" ? ` · ${state.count} offre${state.count > 1 ? "s" : ""}` : "")
          + (isBlocked(source) ? shutUntil(state.reason) ? ` · site fermé jusqu’au ${shutUntil(state.reason)}`
            : isDown(source) ? " · en maintenance chez l’employeur" : ` · ${cadence(source).toLowerCase()}` : "");
        pill.title = BLOCKED.has(state.status) ? plainReason(state) : (state.reason || pill.textContent);
      } else if (source.category === "À consulter à la main") {
        pill.hidden = false; pill.dataset.status = "manual";
        pill.textContent = source.target === true ? "Cible · à ouvrir toi-même" : "À ouvrir toi-même";
      }
      const initials = card.querySelector(".initials"), image = card.querySelector("img");
      initials.textContent = source.name.split(/\s+/).slice(0, 2).map(word => word[0] || "").join("").toUpperCase();
      image.hidden = true;
      if (/^logos\/[a-zA-Z0-9._-]+\.png$/.test(source.logo)) {
        image.onload = () => {image.hidden = false; initials.hidden = true;}; image.src = source.logo;
      }
      const feeds = [...new Map(source.feeds.filter(feed => safeLink(feed.url)).map(feed => [safeLink(feed.url), feed])).values()];
      const details = card.querySelector("details"); details.hidden = feeds.length < 2;
      card.classList.toggle("has-feeds", !details.hidden);
      const summary = details.querySelector("summary");
      summary.textContent = feeds.length + " sites";
      summary.setAttribute("aria-label", "Afficher les " + feeds.length + " sites carrière de " + source.name);
      details.addEventListener("toggle", () => {
        if (details.open) for (const other of document.querySelectorAll(".source-feeds[open]")) if (other !== details) other.open = false;
      });
      for (const feed of feeds) {
        const href = safeLink(feed.url); if (!href) continue;
        const item = document.createElement("li"), anchor = document.createElement("a");
        anchor.textContent = feed.name; anchor.href = href; anchor.target = "_blank";
        anchor.rel = "noopener noreferrer"; anchor.referrerPolicy = "no-referrer"; item.append(anchor);
        details.querySelector("ul").append(item);
      }
      fragment.append(card);
    }
    byId("source-list").replaceChildren(fragment);
    const counts = [];
    if (automatic.length) counts.push(`${automatic.length} site${automatic.length > 1 ? "s" : ""} lu${automatic.length > 1 ? "s" : ""} automatiquement`);
    if (blocked.length) counts.push(`${blocked.length} bloqué${blocked.length > 1 ? "s" : ""} ou mal lu${blocked.length > 1 ? "s" : ""}`);
    if (manual.length) counts.push(`${manual.length} à vérifier toi-même`);
    byId("source-count").textContent = counts.join(" · ") || "Aucune source";
    byId("sources-message").textContent = selected.length ? "" : "Aucune source ne correspond à cette recherche.";
    for (const button of document.querySelectorAll(".source-categories button")) button.setAttribute("aria-pressed", String(button.dataset.category === category));
  }
  function loadData() {
    if (loaded) return Promise.resolve();
    if (loading) return loading;
    loading = (async () => {
      const [response, healthResponse] = await Promise.all([
        fetch("sources.json", {cache: "no-cache", credentials: "omit"}),
        fetch("health.json", {cache: "no-cache", credentials: "omit"}).catch(() => null),
      ]);
      if (!response.ok) throw new Error("catalog");
      const data = await response.json();
      if (!Array.isArray(data.sources)) throw new Error("catalog");
      catalog = data.sources;
      if (healthResponse && healthResponse.ok) {
        const report = await healthResponse.json();
        if (Array.isArray(report.sources)) health = new Map(report.sources.map(row => [row.name, row]));
        const down = report.sources?.filter(row => row.status === "error").length || 0;
        byId("source-health-summary").textContent = down ? `${down} flux indisponible${down > 1 ? "s" : ""} à la dernière collecte` : "Tous les flux ont répondu à la dernière collecte";
      }
      loaded = true;
    })().finally(() => {loading = null;});
    return loading;
  }
  // The alert above the offers: every site the radar could not read properly today.
  function renderAlert() {
    const alert = byId("blocked-alert"); if (!alert) return;
    const list = blockedSources();
    alert.hidden = !list.length; if (!list.length) return;
    const down = list.filter(isDown), open = list.filter(source => !isDown(source));
    const daily = open.filter(source => source.target === true), weekly = open.filter(source => source.target !== true);
    const sites = count => `${count} site${count > 1 ? "s" : ""}`, some = group => group.slice(0, 4).map(source => source.name).join(", ") + (group.length > 4 ? "…" : "");
    byId("blocked-summary").textContent = open.length
      ? `${sites(open.length)} que le radar ne lit pas bien : des offres peuvent manquer. À ouvrir toi-même (${some(daily.length ? daily : open)})`
        + (down.length ? ` · ${down.length} fermé${down.length > 1 ? "s" : ""} ou en maintenance chez l’employeur` : "")
      : `${sites(down.length)} fermé${down.length > 1 ? "s" : ""} ou en maintenance chez l’employeur (${some(down)}) : rien à faire, le radar réessaie tout seul`;
    const body = document.createDocumentFragment();
    for (const [title, group] of [["Tous les jours : tes cibles", daily], ["Une fois par semaine : les autres", weekly], ["Fermés ou en maintenance chez l’employeur : rien à faire", down]]) {
      if (!group.length) continue;
      const heading = document.createElement("h3"), ul = document.createElement("ul");
      heading.textContent = title;
      for (const source of group) {
        const item = document.createElement("li"), why = document.createElement("span");
        const feeds = [...new Map(source.feeds.filter(feed => safeLink(feed.url)).map(feed => [safeLink(feed.url), feed])).values()];
        const links = feeds.length ? feeds : [{name: source.name, url: source.url}];
        links.forEach((feed, index) => {
          const href = safeLink(feed.url); if (!href) return;
          const anchor = document.createElement("a");
          anchor.textContent = links.length > 1 ? feed.name : source.name; anchor.href = href; anchor.target = "_blank";
          anchor.rel = "noopener noreferrer"; anchor.referrerPolicy = "no-referrer";
          if (index) item.append(" · "); item.append(anchor);
        });
        why.className = "blocked-why"; why.textContent = " " + plainReason(sourceHealth(source));
        item.append(why); ul.append(item);
      }
      body.append(heading, ul);
    }
    byId("blocked-body").replaceChildren(body);
  }
  async function loadSources() {
    try {
      await loadData(); renderSources();
    } catch {
      byId("source-count").textContent = "Sources";
      byId("sources-message").textContent = "Le catalogue ne peut pas être chargé pour le moment. Réessaie en revenant sur cet onglet.";
    }
  }
  function showView() {
    const sources = location.hash === "#sources", summer = location.hash === "#summer";
    byId("offers-view").hidden = sources; byId("sources-view").hidden = !sources;
    for (const [id, active] of [["nav-offers", !sources && !summer], ["nav-summer", summer], ["nav-sources", sources]]) {
      if (active) byId(id).setAttribute("aria-current", "page"); else byId(id).removeAttribute("aria-current");
    }
    document.title = (sources ? "Sources" : summer ? "Summer 2027" : "Offres") + " · StageRadar";
    if (openFilter) openFilter.close();
    if (typeof closeSheet === "function") closeSheet(false);
    if (sources) { loadSources(); markSourcesSeen(); }
  }
  byId("source-search").addEventListener("input", renderSources);
  for (const button of document.querySelectorAll(".source-categories button")) button.addEventListener("click", () => {category = button.dataset.category; renderSources();});
  const badge = byId("sources-badge"), badgeKey = "stageradar.sources-announcement.v1";
  let badgeSeen = false;
  try { badgeSeen = localStorage.getItem(badgeKey) === "dismissed"; } catch { /* Storage may be disabled. */ }
  badge.hidden = true || badgeSeen;
  function markSourcesSeen() {
    badge.hidden = true;
    try { localStorage.setItem(badgeKey, "dismissed"); } catch { /* Keep the change effective for this page. */ }
  }
  window.addEventListener("hashchange", showView); showView();
  loadData().then(renderAlert).catch(() => {});
  setInterval(() => {loaded = false; loadData().then(() => {renderAlert(); if (!byId("sources-view").hidden) renderSources();}).catch(() => {});}, 10 * 60 * 1000);
  document.addEventListener("click", event => {
    for (const details of document.querySelectorAll(".source-feeds[open]")) if (!details.contains(event.target)) details.open = false;
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") for (const details of document.querySelectorAll(".source-feeds[open]")) {
      details.open = false; details.querySelector("summary").focus();
    }
  });
})();
