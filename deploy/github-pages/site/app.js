"use strict";
const $ = (id) => document.getElementById(id);
// The owner's private cockpit (a claude.ai page only they can open): its address is kept in this
// browser only, set once with #prive-<id> and removed with #prive-off; the public page never holds it.
(() => {
  const KEY = "stageradar.prive.v1";
  const apply = () => {
    try {
      const m = /^#prive-([A-Za-z0-9]{10,40})$/.exec(location.hash);
      if (m) { localStorage.setItem(KEY, m[1]); history.replaceState(null, "", location.pathname + location.search); }
      if (location.hash === "#prive-off") { localStorage.removeItem(KEY); history.replaceState(null, "", location.pathname + location.search); }
      const id = localStorage.getItem(KEY);
      const ok = !!id && /^[A-Za-z0-9]{10,40}$/.test(id);
      for (const [el, view] of [["nav-cockpit", "jour"], ["nav-contacts", "contacts"]]) {
        const link = $(el);
        if (!link) continue;
        link.hidden = !ok;
        link.href = ok ? "https://claude.ai/artifact/" + id + "#" + view : "#";
      }
    } catch { /* Storage may be disabled: the links stay hidden. */ }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", apply); else apply();
  window.addEventListener("hashchange", apply);
})();
const controls = ["search", "view", "track", "category", "place", "family", "period", "start"];
const selects = controls.slice(1);
// Short, shareable query keys for each control.
const urlKeys = {search: "q", view: "vue", track: "piste", category: "contrat", place: "lieu", family: "metier", period: "nouveautes", start: "debut"};
// Applied / hidden offers and the previous visit stay in this browser only.
const TRACKING_KEY = "stageradar.tracking.v1", VISIT_KEY = "stageradar.visit.v1";
function readStore(key, fallback) {
  try { const value = JSON.parse(localStorage.getItem(key) || "null"); return value && typeof value === "object" ? value : fallback; }
  catch { return fallback; }
}
function writeStore(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* Private mode: keep the change for this page only. */ }
}
let tracking = readStore(TRACKING_KEY, {});
let statusMode = "todo";
const visit = (() => {
  const stored = readStore(VISIT_KEY, {}), now = Date.now();
  const current = Number(stored.current) || 0;
  // A new visit starts after 30 minutes away; its "since" is the end of the previous visit.
  const previous = current && now - current > 30 * 60 * 1000 ? current : Number(stored.previous) || 0;
  writeStore(VISIT_KEY, {previous, current: now});
  return {previous};
})();
const isSummer = () => location.hash === "#summer";
// An employer can put the same vacancy back under another address: a mark follows the vacancy, not the address.
const vacancyKey = (job) => [job.company, job.title, job.location, job.start_month].map(normalize).join("|");
let movedMarks = new Map();
function indexMarks() {
  const live = new Set(offers.map((job) => job.url));
  let named = false;
  for (const job of offers) {
    const mark = tracking[job.url];
    if (mark && mark.k !== vacancyKey(job)) { mark.k = vacancyKey(job); named = true; }
  }
  if (named) writeStore(TRACKING_KEY, tracking);
  // Only marks whose own address left the feed: two offers shown side by side stay independent.
  movedMarks = new Map(Object.entries(tracking).filter(([url, mark]) => mark.k && !live.has(url)).map(([, mark]) => [mark.k, mark.status]));
}
const statusOf = (job) => tracking[job.url]?.status || movedMarks.get(vacancyKey(job)) || "";
const isSignal = (job) => (job.flags || []).includes("signal");
// "New" means new on the market, not only new to the radar: two weeks at most since publication.
const FRESH_DAYS = 14;
const ageInDays = (published, today) => Math.round((Date.parse(today + "T12:00:00Z") - Date.parse(published + "T12:00:00Z")) / 86400000);
const newSinceVisit = (job) => visit.previous > 0 && Date.parse(job.discovered_at || "") > visit.previous
  && ageInDays(job.published, parisToday()) <= FRESH_DAYS;
const FLAG_LABELS = {
  "cible": ["Cible", "Employeur que tu vises en priorité"],
  "francophone": ["Francophone", "L’annonce demande ou valorise le français"],
  "visa-uk": ["Visa UK", "Royaume-Uni : il faut un droit de travail (visa) depuis le Brexit"],
  "lm": ["LM demandée", "L’annonce mentionne une lettre de motivation"],
  "debut-a-confirmer": ["Début à confirmer", "Date de début non précisée : à vérifier sur l’annonce"],
  "debut-avril": ["Début avril", "Avril 2027 : légèrement avant ta fenêtre, à négocier"],
  "signal": ["Signal : écris à l’équipe", "Début janvier–mars 2027 : trop tôt pour toi, mais l’équipe reprendra sans doute un stagiaire vers juillet. Ne postule pas, contacte-la maintenant."],
  "hors-fenetre": ["Hors fenêtre", "Début hors de mai–septembre 2027 : utile surtout pour repérer les équipes qui recrutent"],
  "intake-a-verifier": ["Promotion à vérifier", "Année d’entrée du graduate programme non précisée"],
  "visa-refuse": ["Visa refusé", "L’employeur écrit qu’il ne parraine pas de visa pour ce poste"],
  "reserve-licence": ["Réservé licence", "Réservé aux étudiants en licence : « placement year », ou deuxième année d’études en cours"],
  "ultra-selectif": ["Ultra-sélectif", "Poste d’investissement pris presque toujours par d’anciens stagiaires en banque d’affaires : vise plutôt leurs équipes clients"],
  "peu-connu": ["Maison peu connue", "Hors des grands gérants mondiaux et des références françaises"],
  "gestion-d-actifs": ["Gestion d’actifs", "Suivi d’immeubles déjà achetés, sans acquisition ni dette"],
};
// The reasons that keep an offer out of the main view come first on its card.
const BLOCKING_FLAGS = new Set(["visa-refuse", "reserve-licence", "ultra-selectif", "peu-connu", "gestion-d-actifs", "hors-fenetre"]);
// The team hires again, and nothing else in the offer rules him out.
const isTeamToWrite = (job) => isSignal(job) && !(job.flags || []).some((flag) => BLOCKING_FLAGS.has(flag));
function setStatus(job, status) {
  const key = vacancyKey(job), same = statusOf(job) === status;
  if (movedMarks.has(key)) for (const [url, mark] of Object.entries(tracking)) if (mark.k === key) delete tracking[url];
  if (!status || same) delete tracking[job.url];
  else tracking[job.url] = {status, at: new Date().toISOString().slice(0, 10), k: key};
  indexMarks();
  writeStore(TRACKING_KEY, tracking);
}
// "Paris 8e · France / Londres · Royaume-Uni" -> [{city:"Paris", country:"France"}, …]
function places(location) {
  return String(location || "").split(" / ").map(part => part.split(" · "))
    .filter(bits => bits[0] && bits[0] !== "Non précisé")
    .map(bits => ({city: bits[0].replace(/^Paris \d{1,2}(?:er|e)$/, "Paris"), country: bits[bits.length - 1]}));
}
function placeOptions(list) {
  const countries = new Map();
  for (const job of list) {
    const seen = new Set();
    for (const {city, country} of places(job.location)) {
      if (!countries.has(country)) countries.set(country, {count: 0, cities: new Map()});
      const entry = countries.get(country);
      if (!seen.has("p:" + country)) { entry.count++; seen.add("p:" + country); }
      if (city !== country && !seen.has("c:" + city)) { entry.cities.set(city, (entry.cities.get(city) || 0) + 1); seen.add("c:" + city); }
    }
  }
  const options = [];
  for (const [country, entry] of [...countries].filter(([, e]) => e.count >= 2).sort((a, b) => b[1].count - a[1].count || a[0].localeCompare(b[0], "fr"))) {
    options.push({value: "p:" + country, name: country, count: entry.count, child: false});
    const cities = [...entry.cities].filter(([, count]) => count >= 2).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "fr"));
    if (cities.length > 1 || cities.length === 1 && cities[0][1] < entry.count) {
      for (const [city, count] of cities) options.push({value: "c:" + city, name: city, count, child: true});
    }
  }
  return options;
}
function matchesPlace(job, value) {
  if (!value) return true;
  const [kind, name] = [value.slice(0, 2), value.slice(2)];
  return places(job.location).some(place => kind === "c:" ? place.city === name : place.country === name);
}
const normalize = (s) => String(s || "").normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
let offers = [], shown = 0;
let sortMode = "rank";
let resultsAnimation;
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");
const touchScreen = matchMedia("(pointer: coarse)").matches;
const sheetLayout = matchMedia("(max-width: 760px)");
const size = 50;
const filterViews = new Map();
let openFilter = null;
const initialQuery = new URLSearchParams(location.search);
let pendingQuery = initialQuery;
function enhanceFilter(select) {
  const field = select.parentElement;
  const trigger = document.createElement("button"), value = document.createElement("span");
  const chevron = document.createElement("span"), menu = document.createElement("div");
  trigger.type = "button"; trigger.id = select.id + "-trigger"; trigger.className = "filter-trigger";
  value.id = select.id + "-value"; chevron.className = "filter-chevron"; chevron.setAttribute("aria-hidden", "true");
  trigger.append(value, chevron);
  menu.id = select.id + "-menu"; menu.className = "filter-menu"; menu.hidden = true;
  menu.setAttribute("role", "listbox"); menu.setAttribute("aria-labelledby", select.id + "-label");
  trigger.setAttribute("role", "combobox"); trigger.setAttribute("aria-haspopup", "listbox");
  trigger.setAttribute("aria-expanded", "false"); trigger.setAttribute("aria-controls", menu.id);
  trigger.setAttribute("aria-labelledby", select.id + "-label " + value.id);
  $(select.id + "-label").htmlFor = trigger.id;
  field.append(trigger, menu); select.hidden = true;
  let active = 0, typed = "", typedAt = 0;
  const isOpen = () => !menu.hidden;
  function highlight(index, scroll = true) {
    active = Math.max(0, Math.min(index, menu.children.length - 1));
    for (const [i, option] of [...menu.children].entries()) option.classList.toggle("is-highlighted", i === active);
    if (isOpen() && menu.children[active]) {
      trigger.setAttribute("aria-activedescendant", menu.children[active].id);
      if (scroll) menu.children[active].scrollIntoView({block:"nearest"});
    }
  }
  function close() {
    menu.hidden = true; trigger.setAttribute("aria-expanded", "false");
    trigger.removeAttribute("aria-activedescendant"); field.classList.remove("is-open");
    if (openFilter === api) openFilter = null;
    typed = "";
  }
  function sync() {
    value.textContent = select.selectedOptions[0]?.textContent || "";
    trigger.classList.toggle("is-selected", Boolean(select.value));
    for (const [i, option] of [...menu.children].entries()) option.setAttribute("aria-selected", String(i === select.selectedIndex));
  }
  function choose(index) {
    select.selectedIndex = index; close(); sync();
    select.dispatchEvent(new Event("change", {bubbles:true})); trigger.focus();
  }
  function open() {
    if (openFilter) openFilter.close();
    menu.hidden = false; trigger.setAttribute("aria-expanded", "true"); field.classList.add("is-open");
    menu.style.maxHeight = "";
    const box = field.getBoundingClientRect(), height = menu.getBoundingClientRect().height;
    // Keep the 6px menu gap and an 8px viewport margin.
    const below = window.innerHeight - box.bottom - 14, above = box.top - 14;
    const opensUp = below < height && above > below;
    menu.classList.toggle("opens-up", opensUp);
    menu.style.maxHeight = Math.max(0, Math.min(height, opensUp ? above : below)) + "px";
    openFilter = api; highlight(select.selectedIndex);
  }
  function refresh() {
    close(); menu.replaceChildren();
    for (const [i, option] of [...select.options].entries()) {
      const item = document.createElement("div"); item.id = select.id + "-option-" + i;
      item.className = "filter-option" + (option.dataset.child ? " is-child" : "");
      item.setAttribute("role", "option"); item.textContent = option.textContent;
      item.addEventListener("click", () => choose(i));
      item.addEventListener("pointermove", () => highlight(i, false)); menu.append(item);
    }
    sync();
  }
  const api = {close, sync, refresh};
  trigger.addEventListener("click", () => isOpen() ? close() : open());
  trigger.addEventListener("keydown", (event) => {
    if (event.key === "Tab") {close(); return;}
    if (event.key === "Escape") {if (isOpen()) event.preventDefault(); close(); return;}
    if (["ArrowDown", "ArrowUp", "Home", "End", "Enter", " "].includes(event.key)) {
      event.preventDefault();
      const wasOpen = isOpen(); if (!wasOpen) open();
      if (event.key === "Home") highlight(0);
      else if (event.key === "End") highlight(menu.children.length - 1);
      else if (wasOpen && ["Enter", " "].includes(event.key)) choose(active);
      else if (wasOpen) highlight(active + (event.key === "ArrowDown" ? 1 : -1));
    } else if (event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault(); if (!isOpen()) open();
      typed = Date.now() - typedAt > 700 ? event.key : typed + event.key; typedAt = Date.now();
      const choices = [...select.options];
      const match = choices.findIndex(option => normalize(option.textContent).startsWith(normalize(typed)));
      if (match >= 0) highlight(match);
    }
  });
  filterViews.set(select.id, api); refresh();
}
document.addEventListener("pointerdown", (event) => {
  if (openFilter && !event.target.closest(".filter-field.is-open")) openFilter.close();
});
function safeLink(value) {
  try { const u = new URL(value); return u.protocol === "https:" && !u.username && !u.password ? u.href : null; }
  catch { return null; }
}
function parisToday() {
  return new Intl.DateTimeFormat("en-CA", {timeZone: "Europe/Paris", year: "numeric", month: "2-digit", day: "2-digit"}).format(new Date());
}
function relativeDate(published, today) {
  const days = ageInDays(published, today);
  if (!Number.isFinite(days) || days < 0) return {text: "", fresh: false};
  if (days === 0) return {text: "Nouveau · aujourd’hui", fresh: true};
  if (days === 1) return {text: "Nouveau · hier", fresh: true};
  if (days < 60) return {text: `Il y a ${days} j`, fresh: false};
  if (days < 365) return {text: `Il y a ${Math.floor(days / 30)} mois`, fresh: false};
  const years = Math.floor(days / 365);
  return {text: `Il y a ${years} an${years > 1 ? "s" : ""}`, fresh: false};
}
const verifiedOn = (job) => "le " + new Intl.DateTimeFormat("fr-FR", {day: "numeric", month: "long", hour: "2-digit", minute: "2-digit"}).format(new Date(job.verified_at));
// Variants differ only by a trailing parenthesis (language, class…); everything else must match.
const baseTitle = (title) => {
  const base = title.replace(/\s*\([^()]*\)\s*$/u, "").replace(/[\s,;:–-]+$/u, "").trim();
  return base !== title.trim() && base.length >= 8 ? base : "";
};
function groupVariants(list) {
  const groups = new Map(), result = [];
  for (const job of list) {
    const base = baseTitle(job.title);
    const key = [job.company, normalize(base), job.location, job.start, job.kind].join("|");
    const group = base && groups.get(key);
    if (group) { group.variants.push(job); continue; }
    const entry = {job, base, variants: [job]};
    if (base) groups.set(key, entry);
    result.push(entry);
  }
  return result;
}
function viewOffers() {
  // Every contract shows in the main view; the Summer tab keeps only the summer internships.
  return offers.filter((j) => !isSummer() || j.kind === "Summer");
}
// What the filters select, whatever he has done with it.
function matchingOffers() {
  const terms = normalize($("search").value).split(/\s+/).filter(Boolean);
  const today = parisToday();
  const week = new Date(today + "T12:00:00Z"); week.setUTCDate(week.getUTCDate() - 6);
  const first = week.toISOString().slice(0,10);
  const period = $("period").value;
  return viewOffers().filter((j) => terms.every((t) => normalize(j.title + " " + j.company + " " + j.location + " " + (j.location_source || "")).includes(t))
    && ($("view").value === "tout" || ($("view").value === "signaux" ? isTeamToWrite(j) : j.default_view))
    && (!$("track").value || j.track === $("track").value)
    && (!$("category").value || j.categories.includes($("category").value))
    && matchesPlace(j, $("place").value)
    && (!$("family").value || j.family === $("family").value)
    // An unknown start stays visible: most employers only give it in the offer itself.
    && (!$("start").value || !j.start_month || j.start_month >= $("start").value)
    && (!period || period === "daily" && j.published === today
      || period === "weekly" && j.published >= first && j.published <= today
      || period === "visit" && newSinceVisit(j)));
}
function filteredOffers() {
  const selected = matchingOffers().filter((j) => statusMode === "todo" ? !statusOf(j) : statusOf(j) === statusMode);
  // The employer's date first: an old offer the radar has just met is not a recent one.
  if (sortMode === "recent") selected.sort((a,b) => b.published.localeCompare(a.published) || (b.discovered_at || "").localeCompare(a.discovered_at || ""));
  return groupVariants(selected);
}
function renderStatusCounts() {
  // The number on a button is what it shows once pressed.
  const pool = matchingOffers(), marked = (status) => groupVariants(pool.filter((job) => statusOf(job) === status)).length;
  const applied = marked("applied"), hidden = marked("hidden");
  $("applied-count").textContent = applied ? `(${applied})` : "";
  $("hidden-count").textContent = hidden ? `(${hidden})` : "";
  for (const button of $("status-options").querySelectorAll("button")) button.setAttribute("aria-pressed", String(button.dataset.status === statusMode));
}
function activeFilters() {
  const active = [];
  const search = $("search").value.trim();
  if (search) active.push({id: "search", label: "« " + search + " »"});
  for (const id of selects) if ($(id).value) {
    const option = $(id).selectedOptions[0];
    active.push({id, label: option?.dataset.name || option?.textContent || $(id).value});
  }
  return active;
}
function clearControl(id) {
  if (id === "search") $("search").value = "";
  else $(id).selectedIndex = 0;
}
function writeUrl() {
  const params = new URLSearchParams();
  for (const id of controls) { const value = $(id).value.trim(); if (value) params.set(urlKeys[id], value); }
  if (sortMode !== "rank") params.set("tri", "recent");
  if (statusMode !== "todo") params.set("suivi", statusMode);
  const query = params.toString();
  const target = location.pathname + (query ? "?" + query : "") + location.hash;
  if (target !== location.pathname + location.search + location.hash) {
    try { history.replaceState(history.state, "", target); } catch { /* Sandboxed previews may refuse URL updates. */ }
  }
}
function renderActiveFilters(active, total) {
  const bar = $("active-filters");
  bar.hidden = !active.length;
  const fragment = document.createDocumentFragment();
  for (const filter of active) {
    const chip = document.createElement("button");
    chip.type = "button"; chip.className = "filter-chip";
    chip.setAttribute("aria-label", "Retirer le filtre " + filter.label);
    const text = document.createElement("span"); text.textContent = filter.label;
    const mark = document.createElement("span"); mark.setAttribute("aria-hidden", "true"); mark.textContent = "×";
    chip.append(text, mark);
    chip.addEventListener("click", () => { clearControl(filter.id); changed(true); ($("active-filters").querySelector("button") || $("search")).focus(); });
    fragment.append(chip);
  }
  if (active.length > 1) {
    const reset = document.createElement("button");
    reset.type = "button"; reset.className = "filter-reset"; reset.textContent = "Tout effacer";
    reset.addEventListener("click", () => { resetFilters(); $("search").focus(); });
    fragment.append(reset);
  }
  bar.replaceChildren(fragment);
  const count = active.filter(filter => filter.id !== "search").length;
  $("filters-count").hidden = !count; $("filters-count").textContent = String(count);
  $("filters-toggle").setAttribute("aria-label", count ? `Filtres, ${count} actif${count > 1 ? "s" : ""}` : "Filtres");
  $("sheet-apply").textContent = total ? `Voir ${total} offre${total > 1 ? "s" : ""}` : "Aucune offre";
}
function resetFilters() {
  for (const id of controls) clearControl(id);
  changed(true);
}
function fillCard(entry, today) {
  const j = entry.job, href = safeLink(j.url); if (!href) return null;
  const card = $("offer-template").content.firstElementChild.cloneNode(true);
  const grouped = entry.variants.length > 1;
  const title = grouped ? entry.base : j.title;
  const link = card.querySelector(".card-link"); link.href = href; link.textContent = title;
  card.querySelector("h3").title = title;
  const kindLabel = j.kind === "Graduate" && /\b(?:junior|jr)\b/i.test(j.title) && !/\bgraduates?\b/i.test(j.title) ? "Junior" : j.kind;
  for (const [selector, value] of [[".company",j.company],[".kind",kindLabel],[".location",j.location],[".start",j.start],[".family",j.family]]) {
    const node = card.querySelector(selector); node.textContent = value; node.title = value;
  }
  // Phones hide the country part (CSS) so the city stays readable.
  const location = card.querySelector(".location"), parts = String(j.location).split(" / ");
  if (parts.some(part => part.includes(" · "))) {
    location.replaceChildren();
    parts.forEach((part, index) => {
      const [city, ...country] = part.split(" · ");
      if (index) location.append(" / ");
      location.append(city);
      if (country.length) {
        const suffix = document.createElement("span"); suffix.className = "loc-country";
        suffix.textContent = " · " + country.join(" · "); location.append(suffix);
      }
    });
  }
  if (j.start === "Non précisé") {
    const start = card.querySelector(".start");
    start.textContent = "à confirmer"; start.title = "Date de début non précisée par l’employeur";
    start.classList.add("is-unknown");
  }
  card.querySelector(".kind").dataset.kind = kindLabel;
  if (j.kind === "Graduate") card.querySelector(".kind").textContent = "Graduate";
  const flags = card.querySelector(".flags");
  if (/^20\d{2}-\d{2}-\d{2}$/.test(j.deadline || "")) {
    // The employer's closing date, in red for the last two weeks.
    const left = Math.round((Date.parse(j.deadline + "T12:00:00Z") - Date.parse(today + "T12:00:00Z")) / 86400000);
    if (left >= 0) {
      const item = document.createElement("li"); item.className = "flag flag-cloture" + (left <= 14 ? " is-soon" : "");
      item.textContent = "Clôture " + new Date(j.deadline + "T12:00:00Z").toLocaleDateString("fr-FR", {day: "numeric", month: "short", timeZone: "UTC"})
        + (left === 0 ? " · aujourd’hui" : left <= 14 ? ` · ${left} j` : "");
      item.title = "Date limite annoncée par l’employeur : " + j.deadline.split("-").reverse().join("/"); flags.append(item);
    }
  }
  if (j.availability === "paused" || j.availability === "unverified") {
    const item = document.createElement("li"); item.className = "flag flag-ouverture";
    item.textContent = j.availability === "paused" ? j.availability_note : "Ouverture à vérifier";
    item.title = (j.availability === "paused" ? "Impossible de postuler d’ici là" : j.availability_note)
      + (j.verified_at ? ". Dernière lecture réussie : " + verifiedOn(j) : ""); flags.append(item);
  }
  const ordered = [...(j.flags || [])].sort((a, b) => (BLOCKING_FLAGS.has(b) || b === "signal") - (BLOCKING_FLAGS.has(a) || a === "signal"));
  for (const flag of ordered) {
    if (flag === "visa-uk" && ordered.includes("visa-refuse")) continue;  // One visa badge is enough.
    const [label, help] = flag.startsWith("langue:") ? [flag.slice(7) + " requis", "L’annonce demande une langue que tu ne parles pas"] : FLAG_LABELS[flag] || [];
    if (!label || flag === "debut-a-confirmer") continue;  // The start fact already says "à confirmer".
    const item = document.createElement("li"); item.className = "flag flag-" + flag.replace(/[^a-z-]/g, "");
    item.textContent = label; item.title = help; flags.append(item);
  }
  if (newSinceVisit(j)) card.classList.add("is-new-since-visit");
  for (const [selector, status] of [[".action-applied", "applied"], [".action-hide", "hidden"]]) {
    const button = card.querySelector(selector), active = statusOf(j) === status;
    button.setAttribute("aria-pressed", String(active));
    if (status === "applied") button.textContent = active ? "Postulé ✓" : "Postulé";
    else button.textContent = active ? "Remettre" : "Masquer";
    button.setAttribute("aria-label", (status === "applied" ? (active ? "Retirer « postulé » : " : "Marquer comme postulé : ") : (active ? "Remettre dans la liste : " : "Masquer : ")) + j.title + ", " + j.company);
    button.addEventListener("click", () => { for (const variant of entry.variants) setStatus(variant, status); changed(false); });
  }
  const date = card.querySelector(".date"), relative = relativeDate(j.published, today);
  // An offer can be old and still open: say so, since its age alone suggests the contrary.
  const open = j.availability === "open" && ageInDays(j.published, today) >= 7;
  date.textContent = relative.text || j.date_label;
  if (open) {  // Beside the age on a wide screen; among the badges on a phone, where the employer's name needs the room.
    const beside = document.createElement("span"), badge = document.createElement("li");
    beside.className = "date-open"; beside.textContent = " · toujours ouverte"; date.append(beside);
    badge.className = "flag flag-open"; badge.textContent = "Toujours ouverte"; flags.prepend(badge);
  }
  date.title = j.date_label + (j.availability === "open" ? ". Vérifiée chez l’employeur " + verifiedOn(j) : "");
  date.classList.toggle("is-new", relative.fresh);
  const img = card.querySelector("img"), initials = card.querySelector(".initials");
  initials.textContent = j.company.split(/\s+/).slice(0,2).map(s=>s[0] || "").join("").toUpperCase();
  img.hidden = true;
  if (/^logos\/[a-zA-Z0-9._-]+\.png$/.test(j.logo)) {
    img.loading = "eager";
    img.onload = () => { img.hidden = false; initials.hidden = true; };
    img.src = j.logo;
  }
  if (grouped) {
    const details = card.querySelector(".card-variants"), list = details.querySelector("ul");
    details.hidden = false;
    const summary = details.querySelector("summary");
    summary.textContent = "+" + (entry.variants.length - 1);
    summary.title = entry.variants.length + " variantes de cette offre";
    summary.setAttribute("aria-label", "Voir les " + entry.variants.length + " variantes de " + title);
    for (const variant of entry.variants) {
      const url = safeLink(variant.url); if (!url) continue;
      const item = document.createElement("li"), anchor = document.createElement("a");
      anchor.href = url; anchor.target = "_blank"; anchor.rel = "noopener noreferrer"; anchor.referrerPolicy = "no-referrer";
      anchor.textContent = variant.title.slice(entry.base.length).replace(/^[\s,;:–-]+/u, "").replace(/^\((.*)\)$/s, "$1") || variant.title;
      anchor.title = variant.title;
      item.append(anchor); list.append(item);
    }
    details.addEventListener("toggle", () => {
      if (details.open) for (const other of document.querySelectorAll(".card-variants[open]")) if (other !== details) other.open = false;
    });
  }
  return card;
}
function render(animateResults = false, append = false) {
  for (const view of filterViews.values()) view.sync();
  for (const button of $("sort-options").querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.sort === sortMode));
  }
  const entries = filteredOffers(), today = parisToday();
  const previous = append ? shown : 0;
  shown = Math.min(entries.length, Math.max(size, append ? shown + size : shown || size));
  const fragment = document.createDocumentFragment();
  for (const entry of entries.slice(previous, shown)) {
    const card = fillCard(entry, today); if (card) fragment.append(card);
  }
  const grid = $("offers");
  resultsAnimation?.cancel();
  resultsAnimation = undefined;
  if (append) grid.append(fragment); else grid.replaceChildren(fragment);
  grid.removeAttribute("aria-busy");
  if (animateResults && !append && !reduceMotion.matches && grid.firstElementChild && grid.animate) {
    resultsAnimation = grid.animate(
      [{opacity: .72, transform: "translateY(3px)"}, {opacity: 1, transform: "none"}],
      {duration: 170, easing: "ease-out"},
    );
  }
  const total = entries.length;
  renderStatusCounts();
  const view = $("view").value, many = total > 1 ? "s" : "";
  // An empty list because he has sorted everything is good news, not a failed search.
  const sorted = total || statusMode !== "todo" ? 0 : groupVariants(matchingOffers()).length;
  const empty = statusMode === "applied" ? "Aucune offre marquée « postulé » ici" : statusMode === "hidden" ? "Aucune offre masquée"
    : sorted ? `Rien de nouveau : tu as déjà trié ${sorted > 1 ? `les ${sorted} ` : "la seule "}${view === "signaux" ? "équipe" : "offre"}${sorted > 1 ? "s" : ""}${view ? "" : ` ouverte${sorted > 1 ? "s" : ""}`}`
    : isSummer() ? "Aucun summer internship pour ces critères" : "Aucune offre pour ces critères";
  $("count").textContent = !total ? empty : view === "signaux" ? `${total} équipe${many} à contacter`
    : `${total} offre${many}${view === "tout" ? "" : ` ouverte${many}`}${isSummer() ? " · summer 2027" : ""}`;
  renderSignals();
  $("shown").textContent = total > shown ? `${shown} affichées sur ${total}` : "";
  $("more").hidden = total <= shown;
  $("more").textContent = `Afficher ${Math.min(size, total - shown)} offres de plus`;
  renderActiveFilters(activeFilters(), total);
  writeUrl();
}
// Too early to apply, but the right moment to write: kept out of the offers, one click away.
function renderSignals() {
  const line = $("signals-line"), teams = viewOffers().filter((job) => isTeamToWrite(job) && !statusOf(job)).length;
  const here = $("view").value === "signaux";
  line.hidden = isSummer() || statusMode !== "todo" || !(here || teams && !$("view").value);
  if (line.hidden) return;
  $("signals-text").textContent = here
    ? "Ces stages démarrent entre janvier et mars : n’y postule pas, écris à l’équipe pour juillet ou septembre."
    : `${teams} équipe${teams > 1 ? "s recrutent" : " recrute"} pour janvier-mars : trop tôt pour toi, mais bon moment pour leur écrire.`;
  $("signals-button").textContent = here ? "Revenir aux offres" : teams > 1 ? "Voir ces équipes" : "Voir cette équipe";
}
function changed(animate) {
  shown = 0;
  render(animate);
}
function options(id, pairs) {
  $(id).replaceChildren($(id).options[0]);
  for (const [value,label] of pairs) { const o = document.createElement("option"); o.value = value; o.textContent = label; $(id).append(o); }
  filterViews.get(id)?.refresh();
}
function applyQuery(ids) {
  for (const id of ids) {
    const value = pendingQuery.get(urlKeys[id]);
    if (value === null) continue;
    if (id === "search") $("search").value = value.slice(0, 120);
    else if ([...$(id).options].some(option => option.value === value)) $(id).value = value;
  }
}
let loading = false;
async function load() {
  if (loading) return;
  loading = true;
  try {
    const response = await fetch("offers.json", {cache: "no-cache", credentials: "omit"});
    if (!response.ok) throw new Error("load");
    const data = await response.json();
    if (!Array.isArray(data.offers)) throw new Error("schema");
    offers = data.offers;
    indexMarks();
    const family = $("family").value, start = $("start").value, place = $("place").value;
    options("family", [...new Set(offers.map(j=>j.family).filter(Boolean))].sort().map(v=>[v,v]));
    $("place").replaceChildren($("place").options[0]);
    for (const item of placeOptions(offers)) {
      const option = document.createElement("option");
      option.value = item.value; option.dataset.name = item.name;
      if (item.child) option.dataset.child = "1";
      // Native pickers cannot indent, so child cities get a visual prefix there.
      option.textContent = (item.child && touchScreen ? " " : "") + `${item.name} (${item.count})`;
      $("place").append(option);
    }
    filterViews.get("place")?.refresh();
    $("place").value = place;
    if ($("place").selectedIndex < 0) $("place").selectedIndex = 0;
    const months = new Set(offers.map(j=>j.start_month).filter(Boolean));
    const now = new Date();
    for (let n=0;n<18;n++) months.add(new Date(Date.UTC(now.getFullYear(),now.getMonth()+n,1)).toISOString().slice(0,7));
    options("start", [...months].sort().map(v=>[v,new Intl.DateTimeFormat("fr-FR",{month:"long",year:"numeric",timeZone:"UTC"}).format(new Date(v+"-01T12:00:00Z"))]));
    $("family").value = family; $("start").value = start;
    if ($("family").selectedIndex < 0) $("family").selectedIndex = 0;
    if ($("start").selectedIndex < 0) $("start").selectedIndex = 0;
    if (pendingQuery) { applyQuery(["place", "family", "start"]); pendingQuery = null; }
    const s = data.sources;
    $("updated").textContent = "Actualisé le " + new Intl.DateTimeFormat("fr-FR", {day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}).format(new Date(data.updated)) + (s.unavailable || s.partial || s.retained ? " · Certaines sources à vérifier" : "");
    $("updated").title = `Heure de Paris · ${s.checked} sources · ${s.unavailable} sources indisponibles · ${s.partial || 0} collectes partielles · ${s.retained} sources avec offres conservées`;
    $("message").textContent = ""; render();
  } catch {
    $("message").textContent = "Impossible de charger les nouvelles données. Réessaie dans un instant. Les offres déjà affichées sont conservées.";
    if (!offers.length) { $("offers").replaceChildren(); $("offers").removeAttribute("aria-busy"); }
  }
  finally { loading = false; }
}
// Bottom sheet for filters on phones; the same panel stays inline on wider screens.
const panel = $("filter-panel"), backdrop = $("sheet-backdrop"), toggle = $("filters-toggle");
const sheetOpen = () => panel.classList.contains("is-open");
function openSheet() {
  panel.classList.add("is-open"); backdrop.hidden = false; document.body.classList.add("sheet-open");
  panel.setAttribute("role", "dialog"); panel.setAttribute("aria-modal", "true");
  toggle.setAttribute("aria-expanded", "true"); $("filters-close").focus();
}
function closeSheet(returnFocus = true) {
  if (!sheetOpen()) return;
  if (openFilter) openFilter.close();
  panel.classList.remove("is-open"); backdrop.hidden = true; document.body.classList.remove("sheet-open");
  panel.removeAttribute("role"); panel.removeAttribute("aria-modal");
  toggle.setAttribute("aria-expanded", "false");
  if (returnFocus) toggle.focus({preventScroll:true});
}
toggle.addEventListener("click", () => sheetOpen() ? closeSheet() : openSheet());
$("filters-close").addEventListener("click", () => closeSheet());
$("sheet-apply").addEventListener("click", () => { closeSheet(); $("count").scrollIntoView({block:"nearest"}); });
$("sheet-reset").addEventListener("click", () => resetFilters());
backdrop.addEventListener("click", () => closeSheet());
sheetLayout.addEventListener("change", () => closeSheet(false));
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || event.defaultPrevented) return;
  const variants = document.querySelector(".card-variants[open]");
  if (variants) { variants.open = false; variants.querySelector("summary").focus(); return; }
  if (sheetOpen()) closeSheet();
});
document.addEventListener("click", (event) => {
  for (const details of document.querySelectorAll(".card-variants[open]")) if (!details.contains(event.target)) details.open = false;
});
for (const id of controls) {
  $(id).addEventListener(id === "search" ? "input" : "change", () => changed(id !== "search"));
}
for (const button of $("sort-options").querySelectorAll("button")) {
  button.addEventListener("click", () => {sortMode=button.dataset.sort;changed(true);});
}
for (const button of $("status-options").querySelectorAll("button")) {
  button.addEventListener("click", () => {statusMode = button.dataset.status; changed(true);});
}
function applyTab() {
  $("offers-title").textContent = isSummer() ? "Summer internships 2027" : "Ton radar SFE 2027";
  $("offers-subtitle").textContent = isSummer()
    ? "10 semaines, surtout à Londres : pas un SFE de 6 mois, mais la voie classique vers les graduate programmes 2028"
    : "Financement CIB, private markets, immobilier et infrastructure · Paris, Londres, Genève, Europe et VIE";
  $("category").closest(".filter-field").hidden = isSummer();
  if (offers.length) changed(true);
}
window.addEventListener("hashchange", applyTab);
window.addEventListener("storage", (event) => { if (event.key === TRACKING_KEY) { tracking = readStore(TRACKING_KEY, {}); indexMarks(); changed(false); } });
$("signals-button").addEventListener("click", () => { $("view").value = $("view").value === "signaux" ? "" : "signaux"; changed(true); });
$("more").addEventListener("click", () => {
  const next = $("offers").children.length;
  render(false, true);
  $("offers").children[next]?.querySelector(".card-link")?.focus({preventScroll:true});
});
applyQuery(["search", "view", "track", "category", "period"]);
if (initialQuery.get("tri") === "recent") sortMode = "recent";
if (["applied", "hidden"].includes(initialQuery.get("suivi"))) statusMode = initialQuery.get("suivi");
applyTab();
if (!touchScreen) for (const id of selects) enhanceFilter($(id));
load();
setInterval(() => { if (!document.hidden) load(); }, 5 * 60 * 1000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) load(); });
window.addEventListener("pageshow", event => { if (event.persisted) load(); });
