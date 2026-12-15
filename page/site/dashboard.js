// The report of AI Money Wire, the start page page/site/index.html.
//
// The page holds every deal and company as data, in one block of JSON, and
// the detail of each deal, company and floor as HTML, hidden until it is
// opened. This script counts the deals of what is selected and draws the
// page that is open from them: the map, the money, the stack, the deals. A
// click on a mark filters the whole report. It sends nothing and keeps
// nothing in the browser. It hands MapLibre, which the page runs before it,
// the style of the map from the data; MapLibre reads the parts of the map
// from the site's own address, the only one the page's policy allows.
//
// Written by hand; page/dashboard.py writes the page around it.

"use strict";

const data = JSON.parse(document.getElementById("dashboard-data").textContent);
const $ = (id) => document.getElementById(id);
// The namespace of the pictures, taken from a picture of the page
const SVG = $("map-land").namespaceURI;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
function shape(tag, attributes) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes || {})) node.setAttribute(name, value);
  return node;
}
function button(className, key, text, action) {
  const node = el("button", className, text);
  node.type = "button";
  // A key, so the focus can return to the same mark after a redraw
  if (key) node.dataset.k = key;
  node.addEventListener("click", action);
  return node;
}

const companyOf = new Map(data.companies.map((c) => [c.key, c]));
const floorOf = new Map(data.floors.map((f) => [f.id, f]));
const kindOf = new Map(data.kinds.map((k) => [k.id, k]));
const SHORT = {
  money: "Money", models: "Models", cloud: "Cloud", "data-centres": "Data centres",
  chips: "Chips", power: "Power", outside: "Outside", unplaced: "Not placed",
};
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

for (const deal of data.deals) {
  deal.floors = new Set(deal.companies.map((key) => companyOf.get(key)?.floor).filter(Boolean));
  deal.pf = deal.payer ? companyOf.get(deal.payer).floor : null;
  deal.rf = deal.receiver ? companyOf.get(deal.receiver).floor : null;
  deal.month = deal.day.slice(0, 7);
}

const monthName = (month) => MONTHS[Number(month.slice(5)) - 1] + " " + month.slice(0, 4);
const plural = (count, word, words) => count + " " + (count === 1 ? word : words || word + "s");
const nameOf = (key) => companyOf.get(key).name;
function dollars(amount) {
  const short = (n) => n.toFixed(n >= 100 ? 0 : 1).replace(/\.0$/, "");
  if (amount >= 1e12) return "$" + short(amount / 1e12) + " tn";
  if (amount >= 1e9) return "$" + short(amount / 1e9) + " bn";
  if (amount >= 1e6) return "$" + short(amount / 1e6) + " m";
  return "$" + Math.round(amount).toLocaleString("en-US");
}
const sumOf = (deals) => deals.reduce((total, deal) => total + deal.usd, 0);
// On a large screen a page fills the window, and a list shows as many rows as fit
const large = window.matchMedia("(min-width: 1100px) and (min-height: 700px)");

// ---- The filters: one value for each, or none ----

const F = { source: null, floor: null, pair: null, link: null, group: null, status: null, month: null, company: null, city: null };
const TESTS = {
  source: (d) => d.filing === (F.source === "filing"),
  floor: (d) => d.floors.has(F.floor),
  pair: (d) => d.pf === F.pair.p && d.rf === F.pair.r,
  link: (d) => d.payer === F.link.p && d.receiver === F.link.r,
  group: (d) => d.group === F.group,
  status: (d) => d.status === F.status,
  month: (d) => d.month === F.month,
  company: (d) => d.companies.includes(F.company),
  city: (d) => d.companies.some((key) => F.city.keys.has(key)),
};
// The deals that pass every filter, or every filter but the one of a chart:
// a chart keeps all of its own marks and lights the selected one
function subset(except) {
  return data.deals.filter((deal) => Object.keys(TESTS).every((key) => key === except || F[key] === null || TESTS[key](deal)));
}
const same = (a, b) => JSON.stringify(a, (k, v) => (v instanceof Set ? [...v].sort() : v)) === JSON.stringify(b, (k, v) => (v instanceof Set ? [...v].sort() : v));
function pick(dimension, value) {
  F[dimension] = F[dimension] !== null && same(F[dimension], value) ? null : value;
  render();
}
const split = (deals) => ({ f: deals.filter((d) => d.filing).length, l: deals.filter((d) => !d.filing).length });
// The companies of the deals of the selection
const companiesIn = (deals) => new Set(deals.flatMap((d) => d.companies));

// ---- Tooltips: the value first, then what it is ----

const tip = $("tip");
function describe(node, value, label) {
  node.dataset.tipV = value;
  node.dataset.tipL = label;
  node.setAttribute("aria-label", value + ": " + label);
}
function tipAt(value, label, left, top) {
  tip.replaceChildren(el("b", "", value), el("span", "", label));
  tip.style.translate = Math.max(8, Math.min(window.innerWidth - tip.offsetWidth - 8, left + 14)) + "px " + Math.max(8, top - tip.offsetHeight - 10) + "px";
  tip.classList.add("on");
}
function showTip(node, x, y) {
  const box = node.getBoundingClientRect();
  tipAt(node.dataset.tipV, node.dataset.tipL, x ?? box.left + box.width / 2, y ?? box.top);
}
document.addEventListener("pointermove", (event) => {
  // Over the map of MapLibre, the map shows the tip of what is under the pointer
  if (gl && event.target === gl.getCanvas()) return;
  const node = event.target.closest?.("[data-tip-v]");
  if (node && !dragging) showTip(node, event.clientX, event.clientY);
  else tip.classList.remove("on");
});
document.addEventListener("focusin", (event) => {
  const node = event.target.closest?.("[data-tip-v]");
  if (node) showTip(node);
  else tip.classList.remove("on");
});

// ---- The pages ----

const PAGES = [...document.querySelectorAll("main > .page")].map((section) => section.id);
let page = PAGES[0];
function showPage(id) {
  page = id;
  for (const section of document.querySelectorAll("main > .page")) section.classList.toggle("on", section.id === id);
  for (const tab of $("tabs").querySelectorAll("a")) {
    if (tab.getAttribute("href") === "#" + id) tab.setAttribute("aria-current", "page");
    else tab.removeAttribute("aria-current");
  }
  window.scrollTo(0, 0);
  render();
  // A map started while its page was hidden learns its size now
  if (id === "map" && gl) gl.resize();
}
$("tabs").addEventListener("click", (event) => {
  const tab = event.target.closest("a");
  if (!tab) return;
  event.preventDefault();
  const id = tab.getAttribute("href").slice(1);
  history.replaceState(null, "", "#" + id);
  showPage(id);
});
window.addEventListener("hashchange", () => {
  const id = decodeURIComponent(location.hash.slice(1));
  if (PAGES.includes(id)) showPage(id);
  else if (detailOf(id)) openDetail(id);
});

// ---- The row of filters ----

function renderFilters() {
  const bySource = split(subset("source"));
  const source = $("source");
  source.replaceChildren();
  for (const [value, long, short, count] of [
    [null, "All deals", "All", bySource.f + bySource.l],
    ["filing", "Read from SEC filings", "Filings", bySource.f],
    ["list", "Copied from public lists", "Lists", bySource.l],
  ]) {
    const choice = button("", "source:" + value, undefined, () => { F.source = value; render(); });
    choice.append(el("span", "long", long), el("span", "short", short), el("span", "n", String(count)));
    choice.setAttribute("aria-pressed", String(F.source === value));
    source.append(choice);
  }
  const onFloor = subset("floor");
  const chips = $("floor-chips");
  chips.replaceChildren(el("span", "lab", "Floor"));
  for (const floor of data.floors) {
    const count = onFloor.filter((d) => d.floors.has(floor.id)).length;
    const chip = button("chip" + (count ? "" : " off"), "floor:" + floor.id, SHORT[floor.id] || floor.name, () => pick("floor", floor.id));
    chip.append(el("span", "n", String(count)));
    chip.setAttribute("aria-pressed", String(F.floor === floor.id));
    chip.title = floor.name + ": " + plural(count, "deal") + " with a company of this floor";
    chips.append(chip);
  }
  const names = {
    pair: () => floorOf.get(F.pair.p).name + " pays " + floorOf.get(F.pair.r).name,
    link: () => nameOf(F.link.p) + " pays " + nameOf(F.link.r),
    group: () => kindOf.get(F.group).name,
    status: () => "Status: " + F.status,
    month: () => monthName(F.month),
    company: () => nameOf(F.company),
    city: () => F.city.name,
  };
  const picked = $("picked");
  picked.replaceChildren();
  for (const key of Object.keys(names)) {
    if (F[key] === null) continue;
    const tag = el("span", "tag", names[key]());
    const drop = button("", "drop:" + key, "×", () => { F[key] = null; render(); });
    drop.setAttribute("aria-label", "Remove the filter " + names[key]());
    tag.append(drop);
    picked.append(tag);
  }
  if (Object.values(F).some((value) => value !== null)) {
    picked.append(button("clear", "clear", "Clear all filters", () => {
      for (const key of Object.keys(F)) F[key] = null;
      render();
    }));
  }
}

// ---- Ranked bars ----

function renderBars(box, rows, selected, heading) {
  box.classList.toggle("has-sel", selected);
  box.replaceChildren();
  if (heading) box.append(el("h3", "", heading));
  if (!rows.length) {
    box.append(el("p", "empty", "Nothing in this selection."));
    return;
  }
  const most = Math.max(...rows.map((row) => row.size));
  for (const row of rows) {
    const bar = button("bar" + (row.sel ? " sel" : ""), row.key, undefined, row.action);
    const name = el("span", "name", row.name);
    name.title = row.name;
    const track = el("span", "track");
    for (const [className, share] of row.parts) {
      if (!share) continue;
      const part = el("span", "s " + className);
      // The longest bar leaves room for its value beside it
      part.style.width = "calc(" + (share / most) * 100 + "% * " + (large.matches ? 0.78 : 0.62) + ")";
      track.append(part);
    }
    track.append(el("span", "v", row.value));
    bar.append(name, track);
    describe(bar, row.value, row.tip);
    box.append(bar);
  }
}

// Bars that count deals by one value, each split into filings and lists
function counted(box, dimension, values, valueOf, nameOfValue, heading) {
  const per = new Map();
  for (const deal of subset(dimension)) {
    const at = per.get(valueOf(deal)) || { f: 0, l: 0 };
    at[deal.filing ? "f" : "l"] += 1;
    per.set(valueOf(deal), at);
  }
  const order = values || [...per.keys()].sort((a, b) => per.get(b).f + per.get(b).l - per.get(a).f - per.get(a).l || a.localeCompare(b));
  const rows = order.filter((value) => per.has(value) || F[dimension] === value).map((value) => {
    const { f, l } = per.get(value) || { f: 0, l: 0 };
    return {
      key: dimension + ":" + value, name: nameOfValue(value), size: f + l, parts: [["s-filing", f], ["s-listed", l]], value: String(f + l),
      tip: nameOfValue(value) + ": " + f + " read from SEC filings, " + l + " copied from public lists", sel: F[dimension] === value, action: () => pick(dimension, value),
    };
  });
  renderBars(box, rows, F[dimension] !== null, heading);
}

// ---- Money: the figures ----

function kpi(label, value, of, bar, note) {
  const box = el("div", "kpi");
  const val = el("div", "val", value);
  if (of) val.append(el("span", "of", of));
  box.append(el("div", "lab", label), val);
  if (bar) {
    const line = el("div", "split");
    for (const [className, share] of bar) {
      if (share <= 0) continue;
      const part = el("span", className);
      part.style.flex = share + " 0 0";
      line.append(part);
    }
    box.append(line);
  }
  box.append(el("div", "note", note));
  return box;
}

function renderKpis(deals) {
  const filtered = deals.length !== data.deals.length;
  const bySource = split(deals);
  const finals = deals.filter((d) => d.sum);
  const keys = companiesIn(deals);
  const seated = [...keys].map((key) => companyOf.get(key)).filter((c) => c.x !== null);
  const cities = new Set(seated.map((c) => c.city + "|" + c.country));
  const countries = new Set(seated.map((c) => c.country));
  $("kpis").replaceChildren(
    kpi("Deals", String(deals.length), filtered ? "of " + data.deals.length : "", [["s-filing", bySource.f], ["s-listed", bySource.l]],
      "Agreements between companies about money for AI: " + bySource.f + " read from SEC filings, " + bySource.l + " copied from public lists."),
    kpi("Dollars in final deals", finals.length ? dollars(sumOf(finals)) : "none", "", null,
      "Added up over the " + plural(finals.length, "deal") + " that are final, name who pays whom and state dollars. Agreed, often over years, not paid yet."),
    kpi("Companies", String(keys.size), filtered ? "of " + data.companies.length : "", null,
      "In these deals, with head offices in " + plural(cities.size, "city", "cities") + " in " + plural(countries.size, "country", "countries") + "."),
  );
}

// ---- Money: who receives or pays the most ----

let side = "receives";

function moneyBy(deals, sideOf) {
  const per = new Map();
  for (const deal of deals) {
    if (!deal.payer || !deal.receiver || deal.usd === null) continue;
    const key = sideOf(deal);
    const at = per.get(key) || { parts: Object.fromEntries(data.kinds.map((k) => [k.id, 0])), final: 0, open: 0, n: 0, o: 0, upto: 0 };
    if (deal.sum) {
      at.parts[deal.group] += deal.usd;
      at.final += deal.usd;
      at.n += 1;
      if (deal.upto) at.upto += 1;
    } else {
      at.open += deal.usd;
      at.o += 1;
    }
    per.set(key, at);
  }
  return per;
}

function renderRanking() {
  const receives = side === "receives";
  $("ranking-title").textContent = receives ? "Who receives the most money" : "Who pays the most money";
  const switcher = el("span", "seg");
  for (const [value, name] of [["receives", "Receives"], ["pays", "Pays"]]) {
    const choice = button("", "side:" + value, name, () => { side = value; render(); });
    choice.setAttribute("aria-pressed", String(side === value));
    switcher.append(choice);
  }
  $("ranking-switch").replaceChildren(switcher);
  const per = moneyBy(subset("company"), (d) => (receives ? d.receiver : d.payer));
  const keys = [...per.keys()].sort((a, b) => per.get(b).final - per.get(a).final || per.get(b).open - per.get(a).open || nameOf(a).localeCompare(nameOf(b)));
  const box = $("ranking");
  box.replaceChildren();
  const fit = large.matches ? Math.max(6, Math.floor(box.clientHeight / 30)) : 12;
  const shown = keys.slice(0, fit);
  if (F.company && per.has(F.company) && !shown.includes(F.company)) shown.push(F.company);
  renderBars(box, shown.map((key) => {
    const at = per.get(key);
    const parts = data.kinds.map((kind) => ["k-" + kind.id, at.parts[kind.id]]);
    parts.push(["k-open", at.open]);
    const finals = plural(at.n, "final deal") + (at.upto ? ", " + at.upto + " of them “up to”" : "");
    const open = at.o ? ". Not final, not counted: " + dollars(at.open) + " in " + plural(at.o, "deal") : "";
    const kinds = data.kinds.filter((kind) => at.parts[kind.id]).map((kind) => kind.name.toLowerCase() + " " + dollars(at.parts[kind.id])).join(", ");
    return {
      key: "company:" + key, name: nameOf(key), size: at.final + at.open, parts,
      value: at.final ? (at.upto ? "up to " : "") + dollars(at.final) : "none final",
      tip: nameOf(key) + (receives ? " receives" : " pays") + " in " + finals + (kinds ? ": " + kinds : "") + open + ".",
      sel: F.company === key, action: () => pick("company", key),
    };
  }), F.company !== null);
  // A row that does not fit whole is left out
  while (large.matches && box.scrollHeight > box.clientHeight + 1 && box.children.length > 6) box.lastChild.remove();
  $("ranking-sub").textContent = (receives ? "Dollars that each company receives" : "Dollars that each company pays") +
    " in final deals that name who pays whom. A pale end is not final and is not added. A name filters the report.";
}

// ---- Money: the flows from payers to receivers ----

const LEFT_NODES = 7;
const RIGHT_NODES = 9;
const OTHERS = "others";

function renderSankey() {
  const box = $("sankey");
  const width = box.clientWidth;
  const height = box.clientHeight;
  if (!width || !height) return;
  const deals = subset("link").filter((d) => d.sum);
  box.classList.toggle("has-sel", F.link !== null);
  const picture = shape("svg", { viewBox: "0 0 " + width + " " + height, role: "img", "aria-label": "From whom to whom the dollars of final deals go" });
  box.replaceChildren(picture);
  if (!deals.length) {
    box.append(el("p", "empty", "No final deal of the selection names who pays whom with dollars."));
    return;
  }
  const total = (side, key) => sumOf(deals.filter((d) => d[side] === key));
  const top = (side, count) => [...new Set(deals.map((d) => d[side]))].sort((a, b) => total(side, b) - total(side, a)).slice(0, count);
  const lefts = top("payer", LEFT_NODES);
  const rights = top("receiver", RIGHT_NODES);
  const leftOf = (d) => (lefts.includes(d.payer) ? d.payer : OTHERS);
  const rightOf = (d) => (rights.includes(d.receiver) ? d.receiver : OTHERS);
  const links = new Map();
  for (const deal of deals) {
    const key = leftOf(deal) + ">" + rightOf(deal);
    const link = links.get(key) || { l: leftOf(deal), r: rightOf(deal), usd: 0, n: 0, groups: {} };
    link.usd += deal.usd;
    link.n += 1;
    link.groups[deal.group] = (link.groups[deal.group] || 0) + deal.usd;
    links.set(key, link);
  }
  const nodes = (keys, sideOf) => {
    const list = keys.map((key) => ({ key, usd: 0 }));
    const rest = { key: OTHERS, usd: 0 };
    for (const link of links.values()) {
      const node = list.find((n) => n.key === sideOf(link)) || rest;
      node.usd += link.usd;
    }
    return rest.usd ? [...list, rest] : list;
  };
  const left = nodes(lefts, (link) => link.l);
  const right = nodes(rights, (link) => link.r);
  const small = width < 560;
  const label = small ? 96 : Math.min(170, width * 0.24);
  const head = 22;
  const gap = 10;
  const sum = sumOf(deals);
  const scale = Math.min((height - head - gap * (left.length - 1)) / sum, (height - head - gap * (right.length - 1)) / sum);
  const place = (list) => {
    let y = head;
    for (const node of list) {
      node.y = y;
      node.h = Math.max(1.5, node.usd * scale);
      node.next = y;
      y += node.h + gap;
    }
  };
  place(left);
  place(right);
  const x0 = label;
  const x1 = width - label;
  const bar = 9;
  const order = (list) => new Map(list.map((node, index) => [node.key, index]));
  const leftIndex = order(left);
  const rightIndex = order(right);
  const sorted = [...links.values()].sort((a, b) => leftIndex.get(a.l) - leftIndex.get(b.l) || rightIndex.get(a.r) - rightIndex.get(b.r));
  // The bands leave each payer in the order of the receivers, and reach each
  // receiver in the order of the payers, so they cross as little as they can
  const leftNode = new Map(left.map((n) => [n.key, n]));
  const rightNode = new Map(right.map((n) => [n.key, n]));
  const starts = new Map();
  for (const link of sorted) {
    const node = leftNode.get(link.l);
    starts.set(link, node.next);
    node.next += link.usd * scale;
  }
  const byRight = [...sorted].sort((a, b) => rightIndex.get(a.r) - rightIndex.get(b.r) || leftIndex.get(a.l) - leftIndex.get(b.l));
  const bands = shape("g");
  for (const link of byRight) {
    const node = rightNode.get(link.r);
    const h = link.usd * scale;
    const ya = starts.get(link);
    const yb = node.next;
    node.next += h;
    const xa = x0 + bar;
    const xb = x1;
    const mid = (xa + xb) / 2;
    const d = "M" + xa + " " + ya + "C" + mid + " " + ya + " " + mid + " " + yb + " " + xb + " " + yb +
      "L" + xb + " " + (yb + h) + "C" + mid + " " + (yb + h) + " " + mid + " " + (ya + h) + " " + xa + " " + (ya + h) + "Z";
    const band = shape("path", { d, class: "band" });
    const main = Object.entries(link.groups).sort((a, b) => b[1] - a[1])[0][0];
    band.style.fill = "var(--" + main + ")";
    const from = link.l === OTHERS ? "Other payers" : nameOf(link.l);
    const to = link.r === OTHERS ? "other receivers" : nameOf(link.r);
    const kinds = data.kinds.filter((k) => link.groups[k.id]).map((k) => k.name.toLowerCase() + " " + dollars(link.groups[k.id])).join(", ");
    describe(band, dollars(link.usd), from + " to " + to + ", " + plural(link.n, "final deal") + ": " + kinds);
    if (link.l !== OTHERS && link.r !== OTHERS) {
      if (F.link && F.link.p === link.l && F.link.r === link.r) band.classList.add("sel");
      band.addEventListener("click", () => pick("link", { p: link.l, r: link.r }));
    }
    bands.append(band);
  }
  picture.append(bands);
  // A name that is wider than the room beside its bar is cut, with "…"
  const fitText = (text, words) => {
    text.textContent = words;
    let shorter = words;
    while (text.getComputedTextLength() > label - 14 && shorter.length > 4) {
      shorter = shorter.slice(0, -1);
      text.textContent = shorter.trimEnd() + "…";
    }
  };
  const drawNodes = (list, x, anchor, textX) => {
    for (const node of list) {
      const others = node.key === OTHERS;
      const rect = shape("rect", { x, y: node.y, width: bar, height: node.h, rx: 2, class: "node" + (others ? " others" : "") + (F.company === node.key ? " sel" : "") });
      const name = others ? "Others" : nameOf(node.key);
      describe(rect, dollars(node.usd), name + (x < width / 2 ? " pays" : " receives") + " in final deals of the selection");
      if (!others) rect.addEventListener("click", () => pick("company", node.key));
      picture.append(rect);
      const middle = node.y + node.h / 2;
      const two = node.h >= 26;
      const text = shape("text", { x: textX, y: two ? middle - 2 : middle + 4, "text-anchor": anchor });
      picture.append(text);
      if (two) {
        fitText(text, name);
        const value = shape("text", { x: textX, y: middle + 12, "text-anchor": anchor, class: "v" });
        value.textContent = dollars(node.usd);
        picture.append(value);
      } else {
        // Too thin for two lines: the amount stays whole, the name is cut. On
        // a phone there is no room for the amount, which the tooltip gives
        const amount = small ? "" : "  " + dollars(node.usd);
        fitText(text, name + amount);
        if (text.textContent.endsWith("…")) {
          let shorter = name;
          do {
            shorter = shorter.slice(0, -1);
            text.textContent = shorter.trimEnd() + "…" + amount;
          } while (text.getComputedTextLength() > label - 14 && shorter.length > 3);
        }
      }
    }
  };
  drawNodes(left, x0, "end", x0 - 8);
  drawNodes(right, x1, "start", x1 + bar + 8);
  for (const [x, anchor, words] of [[x0 + bar, "end", "Pays"], [x1, "start", "Receives"]]) {
    const text = shape("text", { x, y: 11, "text-anchor": anchor, class: "side" });
    text.textContent = words;
    picture.append(text);
  }
  $("flows-sub").textContent = "The " + Math.min(LEFT_NODES, left.length) + " largest payers and the " + Math.min(RIGHT_NODES, right.length) +
    " largest receivers of " + plural(deals.length, "final deal") + ". A band is as wide as its dollars and has the colour of their largest kind. A band filters the report.";
}

// ---- Map: the companies at their head offices ----

// MapLibre GL JS draws the map from the basemap of OpenStreetMap that the
// site serves itself (spec 016): the style in the data names its parts, and
// the browser reads them from the site's own address. Where the browser
// cannot draw with WebGL, the flat map of dots of package 015 stands in its
// place.

const mapBox = $("map-box");
const views = new Map(data.map.views.map((v) => [v.id, v]));
const colour = (name) => getComputedStyle(document.documentElement).getPropertyValue("--" + name).trim();
let gl = null;
let glReady = false;
let mapStarted = false;
let dragging = false;

function canDrawGl() {
  if (typeof maplibregl === "undefined" || typeof pmtiles === "undefined") return false;
  const canvas = document.createElement("canvas");
  return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl"));
}

// The map starts the first time its page opens
function startMap() {
  if (mapStarted) return;
  mapStarted = true;
  if (canDrawGl()) {
    try {
      startGl();
    } catch (problem) {
      gl = null;
    }
  }
  if (!gl) startSvg();
}

function drawMap() {
  if (gl) drawGl();
  else drawSvg();
}

// The lines show who pays whom, only for a selection: without one they would
// cover the map
const linesWanted = () => ["company", "city", "link", "pair", "month", "status", "group"].some((key) => F[key] !== null);

// The pairs of payer and receiver of the selection whose seats are on the
// map, one for deals read from filings and one for deals of lists, the
// largest first
function wirePairs() {
  const pairs = new Map();
  for (const deal of subset()) {
    if (!deal.payer || !deal.receiver) continue;
    const from = companyOf.get(deal.payer);
    const to = companyOf.get(deal.receiver);
    if (from.lon === null || to.lon === null || (from.lon === to.lon && from.lat === to.lat)) continue;
    const key = deal.payer + ">" + deal.receiver + (deal.filing ? "f" : "l");
    const pair = pairs.get(key) || { from, to, filing: deal.filing, usd: 0, n: 0, priced: 0 };
    pair.n += 1;
    if (deal.usd !== null) {
      pair.usd += deal.usd;
      pair.priced += 1;
    }
    pairs.set(key, pair);
  }
  return [...pairs.values()].sort((a, b) => b.usd - a.usd);
}
const wireWidth = (pair, most) => (pair.usd ? 1.4 + 6 * Math.sqrt(pair.usd / most) : 1.4);
const wireAmount = (pair) => (pair.usd ? dollars(pair.usd) + (pair.priced < pair.n ? " and more" : "") : "No amount stated");
const wireLabel = (pair) => pair.from.name + " pays " + pair.to.name + ", " + plural(pair.n, "deal") + (pair.filing ? " read from SEC filings" : " copied from public lists");

// ---- Map: drawn by MapLibre ----

// The smallest and the largest circle, in pixels across from the middle
const CIRCLE = { least: 3.5, most: 24 };
// How far from the pointer a circle or a line can be found, in pixels
const NEAR_POINTER = 5;
// Which names show far out: of the largest receivers, and all of a small
// selection
const NAMED = { always: 10, closer: 40, few: 25 };

function startGl() {
  maplibregl.setWorkerUrl(data.map.worker);
  maplibregl.addProtocol("pmtiles", new pmtiles.Protocol().tile);
  const map = new maplibregl.Map({
    container: "map-gl",
    style: data.map.style,
    bounds: views.get("world").bounds,
    fitBoundsOptions: { padding: 12 },
    minZoom: -2,
    maxZoom: 10,
    attributionControl: false,
    dragRotate: false,
    pitchWithRotate: false,
    touchPitch: false,
  });
  // One cannot zoom out further than the world, or than zoom 1 on a wide
  // screen. On a phone the world needs less than zoom 1 to fit.
  map.setMinZoom(Math.min(1, map.getZoom()));
  map.touchZoomRotate.disableRotation();
  map.keyboard.disableRotation();
  map.on("load", () => {
    addLayers(map);
    glReady = true;
    if (page === "map") drawGl();
  });
  map.on("mousemove", (event) => {
    const found = featureAt(event.point);
    map.getCanvas().style.cursor = found ? "pointer" : "";
    if (found && !dragging) tipAt(found.properties.tv, found.properties.tl, event.originalEvent.clientX, event.originalEvent.clientY);
    else tip.classList.remove("on");
  });
  map.on("mouseout", () => tip.classList.remove("on"));
  map.on("dragstart", () => {
    dragging = true;
    tip.classList.remove("on");
  });
  map.on("dragend", () => {
    dragging = false;
  });
  map.on("click", (event) => {
    const found = featureAt(event.point);
    if (!found) return;
    if (found.layer.id === "companies") pick("company", found.properties.key);
    else pick("link", { p: found.properties.p, r: found.properties.r });
  });
  gl = map;
  mapBox.classList.add("gl");
}

// An arrow that points along a line, drawn once for each colour of a line
function arrow(fill) {
  const size = 32;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  const pen = canvas.getContext("2d");
  pen.fillStyle = fill;
  pen.beginPath();
  pen.moveTo(6, 7);
  pen.lineTo(27, 16);
  pen.lineTo(6, 25);
  pen.closePath();
  pen.fill();
  return pen.getImageData(0, 0, size, size);
}

// The circles of the companies, their names and the lines, above the basemap
function addLayers(map) {
  map.addImage("arrow-filing", arrow(colour("accent")), { pixelRatio: 2 });
  map.addImage("arrow-listed", arrow(colour("wire")), { pixelRatio: 2 });
  const empty = { type: "FeatureCollection", features: [] };
  map.addSource("wires", { type: "geojson", data: empty });
  map.addSource("companies", { type: "geojson", data: empty });
  const wireColour = ["case", ["get", "filing"], colour("accent"), colour("wire")];
  map.addLayer({
    id: "wires",
    type: "line",
    source: "wires",
    filter: ["get", "priced"],
    layout: { "line-cap": "round", "line-sort-key": ["get", "order"] },
    paint: { "line-color": wireColour, "line-width": ["get", "w"], "line-opacity": 0.85 },
  });
  map.addLayer({
    id: "thin-wires",
    type: "line",
    source: "wires",
    filter: ["!", ["get", "priced"]],
    paint: { "line-color": wireColour, "line-width": 1.4, "line-dasharray": [2, 2.5] },
  });
  map.addLayer({
    id: "arrows",
    type: "symbol",
    source: "wires",
    layout: {
      "symbol-placement": "line-center",
      "icon-image": ["case", ["get", "filing"], "arrow-filing", "arrow-listed"],
      "icon-rotation-alignment": "map",
      "icon-allow-overlap": true,
      "icon-ignore-placement": true,
      "icon-size": ["interpolate", ["linear"], ["get", "w"], 1.4, 0.8, 7.4, 1.5],
    },
  });
  map.addLayer({
    id: "companies",
    type: "circle",
    source: "companies",
    layout: { "circle-sort-key": ["get", "order"] },
    paint: {
      "circle-radius": byCircle((r) => r),
      "circle-color": ["case", ["get", "sel"], colour("accent"), ["get", "dim"], colour("faded"), colour("text")],
      "circle-opacity": 0.85,
      "circle-stroke-color": colour("ground"),
      "circle-stroke-width": 1.2,
    },
  });
  map.addLayer({
    id: "company-names",
    type: "symbol",
    source: "companies",
    layout: {
      // Far out, only the names of the largest receivers and of what is
      // selected; closer in, more
      "text-field": [
        "step", ["zoom"],
        ["case", ["<=", ["get", "from"], 0], ["get", "name"], ""],
        3, ["case", ["<=", ["get", "from"], 3], ["get", "name"], ""],
        5, ["get", "name"],
      ],
      "text-font": [data.map.font],
      "text-size": 12,
      "text-variable-anchor": ["left", "right", "top", "bottom"],
      "text-radial-offset": byCircle((r) => ["+", ["/", r, 12], 0.3]),
      "text-justify": "auto",
      "text-max-width": 12,
      "symbol-sort-key": ["get", "rank"],
    },
    paint: { "text-color": colour("text"), "text-halo-color": colour("ground"), "text-halo-width": 1.4 },
  });
}

// A value that follows a circle's size as the map shows it: full from zoom
// 1 in, half at zoom -1, which only a narrow screen needs to show the whole
// world. MapLibre wants the zoom at the top of the expression.
function byCircle(valueOf) {
  const full = ["get", "r"];
  const half = ["max", CIRCLE.least, ["*", full, 0.5]];
  return ["interpolate", ["linear"], ["zoom"], -1, valueOf(half), 1, valueOf(full)];
}

// The circle or the line under the pointer: a circle before a line
function featureAt(point) {
  const box = [[point.x - NEAR_POINTER, point.y - NEAR_POINTER], [point.x + NEAR_POINTER, point.y + NEAR_POINTER]];
  const circles = gl.queryRenderedFeatures(box, { layers: ["companies"] });
  if (circles.length) return circles[0];
  return gl.queryRenderedFeatures(box, { layers: ["wires", "thin-wires"] })[0] || null;
}

// A line from payer to receiver that bends to its left, as on the flat map,
// so a line back stands apart. Like the flat map, it stays on one copy of the
// world and does not cross the line of 180 degrees, so it stays in view.
function curve(from, to) {
  const a = maplibregl.MercatorCoordinate.fromLngLat([from.lon, from.lat]);
  const b = maplibregl.MercatorCoordinate.fromLngLat([to.lon, to.lat]);
  const length = Math.hypot(b.x - a.x, b.y - a.y);
  const bend = 0.22 * length;
  const cx = (a.x + b.x) / 2 + ((b.y - a.y) / length) * bend;
  const cy = (a.y + b.y) / 2 - ((b.x - a.x) / length) * bend;
  const points = [];
  for (let step = 0; step <= 32; step++) {
    const t = step / 32;
    const x = (1 - t) * (1 - t) * a.x + 2 * (1 - t) * t * cx + t * t * b.x;
    const y = (1 - t) * (1 - t) * a.y + 2 * (1 - t) * t * cy + t * t * b.y;
    points.push(new maplibregl.MercatorCoordinate(x, y).toLngLat().toArray());
  }
  return points;
}

// One circle for each company of the selection with a seat on the map. Its
// area grows with the dollars the company receives in final deals of the
// selection, down to the smallest circle
function drawGl() {
  if (!glReady) return;
  const deals = subset("city");
  const active = companiesIn(deals);
  const received = moneyBy(deals, (d) => d.receiver);
  const dollarsOf = (key) => received.get(key)?.final || 0;
  const seated = data.companies.filter((c) => c.lon !== null && active.has(c.key));
  const most = Math.max(1, ...seated.map((c) => dollarsOf(c.key)));
  const ranked = [...seated].sort((a, b) => dollarsOf(b.key) - dollarsOf(a.key) || a.name.localeCompare(b.name));
  const circles = ranked.map((company, rank) => {
    const usd = dollarsOf(company.key);
    const r = Math.max(CIRCLE.least, CIRCLE.most * Math.sqrt(usd / most));
    const where = company.city || company.country;
    return {
      type: "Feature",
      geometry: { type: "Point", coordinates: [company.lon, company.lat] },
      properties: {
        key: company.key,
        name: company.name,
        r,
        rank,
        // A smaller circle lies on a larger one
        order: -r,
        sel: F.company === company.key || (F.city !== null && F.city.keys.has(company.key)),
        // The zoom from which its name shows
        from: rank < NAMED.always || seated.length <= NAMED.few || F.company === company.key ? 0 : rank < NAMED.closer ? 3 : 5,
        dim: F.city !== null && !F.city.keys.has(company.key),
        tv: company.name,
        tl: (where ? where + ". " : "") + (usd ? "Receives " + dollars(usd) + " in final deals of the selection" : "Receives no stated dollars in final deals of the selection"),
      },
    };
  });
  const pairs = linesWanted() ? wirePairs() : [];
  const widest = Math.max(1, ...pairs.map((p) => p.usd));
  const wires = pairs.map((pair) => ({
    type: "Feature",
    geometry: { type: "LineString", coordinates: curve(pair.from, pair.to) },
    properties: {
      p: pair.from.key,
      r: pair.to.key,
      filing: pair.filing,
      priced: pair.usd > 0,
      w: wireWidth(pair, widest),
      // A thin line lies on a wide one, so it can be pointed at
      order: -wireWidth(pair, widest),
      tv: wireAmount(pair),
      tl: wireLabel(pair),
    },
  }));
  gl.getSource("companies").setData({ type: "FeatureCollection", features: circles });
  gl.getSource("wires").setData({ type: "FeatureCollection", features: wires });
}

// ---- Map: the flat map of dots, where MapLibre cannot draw ----

const land = $("map-land");
const dots = land.querySelector(".land");
const lineLayer = $("lines");
const markLayer = $("map-marks");
const view = { x: 0, y: 0, s: 0 };
let size = { w: 0, h: 0 };
let worldScale = 1;

function fitTo(box) {
  view.s = Math.min(size.w / box[2], size.h / box[3]) * 0.94;
  view.x = box[0] + box[2] / 2;
  view.y = box[1] + box[3] / 2;
}
function keepInside() {
  view.s = Math.max(worldScale * 0.9, Math.min(worldScale * 16, view.s));
  view.x = Math.max(0, Math.min(data.map.width, view.x));
  view.y = Math.max(0, Math.min(data.map.height, view.y));
}
const onScreen = (x, y) => [(x - view.x) * view.s + size.w / 2, (y - view.y) * view.s + size.h / 2];
function zoomAt(by, px, py) {
  const ux = view.x + (px - size.w / 2) / view.s;
  const uy = view.y + (py - size.h / 2) / view.s;
  view.s *= by;
  keepInside();
  view.x = ux - (px - size.w / 2) / view.s;
  view.y = uy - (py - size.h / 2) / view.s;
  keepInside();
  drawSvg();
}

function drawSvg() {
  const w = mapBox.clientWidth;
  const h = mapBox.clientHeight;
  if (!w || !h) return;
  const world = views.get("world").box;
  const fresh = !size.w;
  size = { w, h };
  worldScale = Math.min(w / world[2], h / world[3]) * 0.94;
  if (fresh) fitTo(world);
  keepInside();
  const vw = w / view.s;
  const vh = h / view.s;
  land.setAttribute("viewBox", [view.x - vw / 2, view.y - vh / 2, vw, vh].map((n) => n.toFixed(2)).join(" "));
  // A dot of land grows with the map, but more slowly
  dots.style.strokeWidth = Math.max(1.3, Math.min(6, 2.2 * Math.sqrt(view.s))).toFixed(2) + "px";
  lineLayer.parentNode.setAttribute("viewBox", "0 0 " + w + " " + h);
  drawMarks();
  drawLines();
}

// The companies of the selection that have a seat on the map, by their point
function seatedPoints(active) {
  const points = new Map();
  for (const company of data.companies) {
    if (company.x === null || !active.has(company.key)) continue;
    const key = company.x + "," + company.y;
    if (!points.has(key)) points.set(key, { x: company.x, y: company.y, members: [] });
    points.get(key).members.push(company);
  }
  return [...points.values()];
}

// Points that stand closer than a marker on the screen become one marker
const NEAR = 24;
function clusters(active) {
  const found = [];
  const points = seatedPoints(active).sort((a, b) => b.members.length - a.members.length);
  for (const point of points) {
    const [sx, sy] = onScreen(point.x, point.y);
    const near = found.find((c) => Math.hypot(c.ax - sx, c.ay - sy) < NEAR);
    if (near) {
      near.points.push(point);
      near.members.push(...point.members);
    } else {
      found.push({ ax: sx, ay: sy, points: [point], members: [...point.members] });
    }
  }
  for (const cluster of found) {
    const count = cluster.members.length;
    cluster.sx = cluster.members.reduce((sum, m) => sum + onScreen(m.x, m.y)[0], 0) / count;
    cluster.sy = cluster.members.reduce((sum, m) => sum + onScreen(m.x, m.y)[1], 0) / count;
    const cities = new Map();
    for (const m of cluster.members) cities.set(m.city || m.country, (cities.get(m.city || m.country) || 0) + 1);
    const largest = [...cities].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0][0];
    cluster.name = cities.size > 1 ? largest + " area" : largest;
    cluster.keys = new Set(cluster.members.map((m) => m.key));
    cluster.members.sort((a, b) => a.name.localeCompare(b.name));
  }
  return found;
}

const chosenCity = (cluster) => F.city !== null && [...cluster.keys].every((key) => F.city.keys.has(key));

function drawMarks() {
  const active = companiesIn(subset("city"));
  const near = clusters(active);
  // Where a name stands, so no two names cover each other
  const taken = near.map((c) => {
    const r = discSize(c.members.length) / 2 + 2;
    return [c.sx - r, c.sy - r, c.sx + r, c.sy + r];
  });
  const free = (box) => taken.every((t) => box[2] < t[0] || box[0] > t[2] || box[3] < t[1] || box[1] > t[3]);
  const close = view.s >= worldScale * 3;
  const order = [...near].sort((a, b) => chosenCity(b) - chosenCity(a) || b.members.length - a.members.length);
  markLayer.replaceChildren();
  for (const cluster of order) {
    const count = cluster.members.length;
    const d = discSize(count);
    if (cluster.sx < -d || cluster.sy < -d || cluster.sx > size.w + d || cluster.sy > size.h + d) continue;
    const mark = el("div", "mk" + (chosenCity(cluster) ? " sel" : "") + (F.city && !chosenCity(cluster) ? " dim" : ""));
    mark.style.translate = cluster.sx.toFixed(1) + "px " + cluster.sy.toFixed(1) + "px";
    const disc = button("disc", "city:" + [...cluster.keys].sort().join(","), count > 1 ? String(count) : "", () => {
      pick("city", { name: cluster.name, keys: cluster.keys });
    });
    disc.style.width = disc.style.height = d.toFixed(1) + "px";
    const names = cluster.members.map((m) => m.name);
    describe(disc, cluster.name + ", " + plural(count, "company", "companies"), names.slice(0, 12).join(", ") + (names.length > 12 ? " and " + (names.length - 12) + " more" : ""));
    mark.append(disc);
    // Close up, a place of one point names its companies, one per line
    const lines = close && cluster.points.length === 1 ? names.slice(0, 4) : [];
    const shown = lines.length ? lines.length + (names.length > 4 ? 1 : 0) : 1;
    const long = Math.max(...(lines.length ? lines : [cluster.name]).map((t) => t.length));
    const w = long * 6.6 + 4;
    const h = shown * 15 + (lines.length ? 15 : 0);
    const wanted = chosenCity(cluster) || close || count >= 3;
    for (const right of [true, false]) {
      if (!wanted) break;
      const x0 = right ? cluster.sx + d / 2 + 6 : cluster.sx - d / 2 - 6 - w;
      const box = [x0, cluster.sy - h / 2, x0 + w, cluster.sy + h / 2];
      if (box[0] < 0 || box[2] > size.w || box[1] < 0 || box[3] > size.h || !free(box)) continue;
      taken.push(box);
      const name = el("span", "name");
      name.style[right ? "left" : "right"] = d / 2 + 6 + "px";
      if (lines.length) {
        name.append(el("small", "", cluster.name));
        for (const line of lines) name.append(el("span", "", line), el("br"));
        if (names.length > 4) name.append(el("small", "", "and " + (names.length - 4) + " more"));
      } else {
        name.textContent = cluster.name;
      }
      mark.append(name);
      break;
    }
    markLayer.append(mark);
  }
}
const discSize = (count) => 9 + 5 * Math.sqrt(count);

function drawLines() {
  lineLayer.replaceChildren();
  if (!linesWanted()) return;
  const pairs = wirePairs();
  const most = Math.max(1, ...pairs.map((p) => p.usd));
  // The widest lines first, so a thin one stays on top and can be pointed at
  for (const pair of pairs) {
    const [x1, y1] = onScreen(pair.from.x, pair.from.y);
    const [x2, y2] = onScreen(pair.to.x, pair.to.y);
    const length = Math.hypot(x2 - x1, y2 - y1);
    // The line bends to its left, so a line back stands apart from a line there
    const bend = Math.min(0.22 * length, 120);
    const cx = (x1 + x2) / 2 + ((y2 - y1) / length) * bend;
    const cy = (y1 + y2) / 2 - ((x2 - x1) / length) * bend;
    // It ends at the edge of the marker, not under it
    const back = Math.min(10, length / 3) / Math.hypot(x2 - cx, y2 - cy);
    const ex = x2 - (x2 - cx) * back;
    const ey = y2 - (y2 - cy) * back;
    const source = pair.filing ? "filing" : "listed";
    const line = shape("path", {
      d: "M" + x1.toFixed(1) + " " + y1.toFixed(1) + "Q" + cx.toFixed(1) + " " + cy.toFixed(1) + " " + ex.toFixed(1) + " " + ey.toFixed(1),
      class: source + (pair.usd ? "" : " thin"),
      "stroke-width": wireWidth(pair, most).toFixed(2),
      "marker-end": "url(#arrow-" + source + ")",
    });
    describe(line, wireAmount(pair), wireLabel(pair));
    line.addEventListener("click", () => pick("link", { p: pair.from.key, r: pair.to.key }));
    lineLayer.append(line);
  }
}

// Dragging moves the flat map, two fingers or the wheel zoom it
function startSvg() {
  const pointers = new Map();
  let pinch = null;
  mapBox.addEventListener("pointerdown", (event) => {
    if (event.target.closest("button") || event.target.closest("a") || event.target.closest("#lines") || event.button > 0) return;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    mapBox.setPointerCapture(event.pointerId);
    mapBox.classList.add("dragging");
    dragging = true;
    pinch = null;
  });
  mapBox.addEventListener("pointermove", (event) => {
    const last = pointers.get(event.pointerId);
    if (!last) return;
    const now = { x: event.clientX, y: event.clientY };
    if (pointers.size === 2) {
      const other = [...pointers.entries()].find(([id]) => id !== event.pointerId)[1];
      const distance = Math.hypot(now.x - other.x, now.y - other.y);
      const rect = mapBox.getBoundingClientRect();
      if (pinch) zoomAt(distance / pinch, (now.x + other.x) / 2 - rect.left, (now.y + other.y) / 2 - rect.top);
      pinch = distance;
    } else {
      view.x -= (now.x - last.x) / view.s;
      view.y -= (now.y - last.y) / view.s;
      keepInside();
      drawSvg();
    }
    pointers.set(event.pointerId, now);
  });
  const release = (event) => {
    pointers.delete(event.pointerId);
    pinch = null;
    if (!pointers.size) {
      mapBox.classList.remove("dragging");
      dragging = false;
    }
  };
  mapBox.addEventListener("pointerup", release);
  mapBox.addEventListener("pointercancel", release);
  mapBox.addEventListener("wheel", (event) => {
    event.preventDefault();
    const rect = mapBox.getBoundingClientRect();
    zoomAt(Math.exp(-event.deltaY * 0.0015), event.clientX - rect.left, event.clientY - rect.top);
  }, { passive: false });
}

// ---- Map: the buttons, for either map ----

const tools = el("div", "map-tools");
tools.append(
  button("", "zoom:in", "+", () => (gl ? gl.zoomIn() : zoomAt(1.6, size.w / 2, size.h / 2))),
  button("", "zoom:out", "−", () => (gl ? gl.zoomOut() : zoomAt(1 / 1.6, size.w / 2, size.h / 2))),
);
tools.firstChild.setAttribute("aria-label", "Zoom in");
tools.lastChild.setAttribute("aria-label", "Zoom out");
mapBox.append(tools, el("span", "map-hint", "Drag to move, scroll to zoom"));

function showView(v) {
  if (gl) {
    gl.fitBounds(v.bounds, { padding: 12 });
    return;
  }
  fitTo(v.box);
  keepInside();
  drawSvg();
}

function renderMapText() {
  const active = companiesIn(subset("city"));
  const seated = [...active].filter((key) => companyOf.get(key).lon !== null).length;
  const missing = active.size - seated;
  const circles = gl ? " A circle grows with the dollars the company receives in final deals." : "";
  const lines = linesWanted()
    ? " A line runs from who pays to who receives, wider for more dollars."
    : " Select a city, a company or a deal, and lines show who pays whom.";
  $("map-sub").textContent = plural(seated, "company", "companies") + " of the selection at their head offices" +
    (missing ? "; " + missing + " more have no seat on the map yet." : ".") + circles + lines;
  const switcher = el("span", "seg");
  for (const v of data.map.views) switcher.append(button("", "view:" + v.id, v.name, () => showView(v)));
  $("map-views").replaceChildren(switcher);
}

// ---- Map: the cities, or the companies of the selected city ----

const shortCountry = (country) => (country === "United States of America" ? "United States" : country);

function citiesOf(active) {
  const cities = new Map();
  for (const key of active) {
    const company = companyOf.get(key);
    if (company.x === null) continue;
    const name = company.city || company.country;
    const id = name + "|" + company.country;
    if (!cities.has(id)) cities.set(id, { name, country: company.country, members: [] });
    cities.get(id).members.push(company);
  }
  return [...cities.values()].sort((a, b) => b.members.length - a.members.length || a.name.localeCompare(b.name));
}

function renderPlaces() {
  const box = $("places");
  box.replaceChildren();
  const deals = subset();
  if (F.city) {
    const keys = [...F.city.keys].filter((key) => companiesIn(subset("company")).has(key));
    $("places-title").textContent = F.city.name;
    $("places-sub").textContent = plural(keys.length, "company", "companies") + " in the selection. A name shows only its deals, “Details” opens it.";
    box.append(button("back", "places:back", "← All cities", () => pick("city", F.city)));
    const received = moneyBy(deals, (d) => d.receiver);
    const paid = moneyBy(deals, (d) => d.payer);
    const list = el("ol");
    for (const key of keys.sort((a, b) => nameOf(a).localeCompare(nameOf(b)))) {
      const company = companyOf.get(key);
      const count = deals.filter((d) => d.companies.includes(key)).length;
      const money = [];
      if (received.get(key)?.final) money.push("receives " + dollars(received.get(key).final));
      if (paid.get(key)?.final) money.push("pays " + dollars(paid.get(key).final));
      const item = el("li");
      const row = button("place" + (F.company === key ? " sel" : ""), "place:" + key, undefined, () => pick("company", key));
      row.append(
        el("span", "who", company.name),
        el("span", "count", plural(count, "deal")),
        el("span", "what", (floorOf.get(company.floor)?.name || "No floor") + (money.length ? " · " + money.join(", ") + " in final deals" : "")),
      );
      item.append(row, button("open", "open:" + key, "Details", () => openDetail(key)));
      list.append(item);
    }
    box.append(list);
    return;
  }
  const cities = citiesOf(companiesIn(subset("city")));
  $("places-title").textContent = "Cities";
  $("places-sub").textContent = plural(cities.length, "city", "cities") + " with a head office of the selection. A city shows its companies.";
  const list = el("ol");
  for (const city of cities) {
    const names = city.members.map((m) => m.name).sort((a, b) => a.localeCompare(b));
    const row = button("place", "place-city:" + city.name + "|" + city.country, undefined, () => {
      const keys = new Set(city.members.map((m) => m.key));
      const point = city.members[0];
      if (gl) {
        gl.flyTo({ center: [point.lon, point.lat], zoom: Math.max(gl.getZoom(), 5) });
      } else {
        view.x = point.x;
        view.y = point.y;
        view.s = Math.max(view.s, worldScale * 3);
      }
      pick("city", { name: city.name, keys });
    });
    row.append(
      el("span", "who", city.name + (city.country && city.country !== city.name ? ", " + shortCountry(city.country) : "")),
      el("span", "count", String(city.members.length)),
      el("span", "what", names.slice(0, 3).join(", ") + (names.length > 3 ? " and " + (names.length - 3) + " more" : "")),
    );
    const item = el("li");
    item.append(row);
    list.append(item);
  }
  box.append(list);
}

// ---- Stack: who pays whom, floor by floor ----

let measure = "count";

function renderMatrix() {
  const switcher = el("span", "seg");
  for (const [value, name] of [["count", "Deals"], ["usd", "Dollars"]]) {
    const choice = button("", "measure:" + value, name, () => { measure = value; render(); });
    choice.setAttribute("aria-pressed", String(measure === value));
    switcher.append(choice);
  }
  $("matrix-switch").replaceChildren(switcher);
  const dollarsOnly = measure === "usd";
  const deals = subset("pair").filter((d) => d.pf && d.rf && (!dollarsOnly || d.sum));
  const value = new Map();
  for (const deal of deals) {
    const key = deal.pf + ">" + deal.rf;
    value.set(key, (value.get(key) || 0) + (dollarsOnly ? deal.usd : 1));
  }
  const most = Math.max(1, ...value.values());
  const box = $("matrix");
  box.classList.toggle("has-sel", F.pair !== null);
  const corner = el("div", "corner");
  corner.append("pays ↓", el("br"), "receives →");
  box.replaceChildren(corner);
  const floors = data.floors.filter((f) => f.id !== "unplaced" || deals.some((d) => d.pf === f.id || d.rf === f.id));
  box.style.gridTemplateColumns = "minmax(" + (window.innerWidth < 640 ? 70 : 110) + "px, 1.5fr) repeat(" + floors.length + ", minmax(0, 1fr))";
  for (const floor of floors) box.append(el("div", "col" + (F.pair?.r === floor.id ? " hl" : ""), SHORT[floor.id] || floor.name));
  for (const payer of floors) {
    box.append(el("div", "rowname" + (F.pair?.p === payer.id ? " hl" : ""), payer.name));
    for (const receiver of floors) {
      const n = value.get(payer.id + ">" + receiver.id) || 0;
      const chosen = F.pair !== null && F.pair.p === payer.id && F.pair.r === receiver.id;
      const action = () => pick("pair", { p: payer.id, r: receiver.id });
      const cell = n || chosen ? button("cell", "pair:" + payer.id + ">" + receiver.id, undefined, action) : el("div", "cell");
      if (n) {
        // The shade grows with the square root, so a small number still shows
        const share = Math.round(18 + 82 * Math.sqrt(n / most));
        cell.style.background = "color-mix(in oklab, var(--fill) " + share + "%, #2A2622)";
        if (share > 60) cell.classList.add("dark");
        cell.textContent = dollarsOnly ? dollars(n).replace(" ", " ") : String(n);
        describe(cell, dollarsOnly ? dollars(n) : plural(n, "deal"), payer.name + " pays " + receiver.name + (dollarsOnly ? ", in final deals" : ""));
      }
      if (chosen) cell.classList.add("sel");
      box.append(cell);
    }
  }
  $("matrix-sub").textContent = dollarsOnly
    ? "Dollars of the " + plural(deals.length, "final deal") + " of the selection that name who pays whom. A cell filters the report."
    : plural(deals.length, "deal") + " of the selection say who pays whom. A number filters the report to them.";
}

function renderFloors() {
  const box = $("floor-list");
  box.replaceChildren();
  const deals = subset("floor");
  const active = companiesIn(deals);
  const received = moneyBy(deals, (d) => d.rf);
  for (const floor of data.floors) {
    const companies = [...active].filter((key) => companyOf.get(key).floor === floor.id).length;
    const count = deals.filter((d) => d.floors.has(floor.id)).length;
    if (!companies && !count && floor.id === "unplaced") continue;
    const money = received.get(floor.id)?.final;
    const row = button("floor" + (F.floor === floor.id ? " sel" : ""), "floor-row:" + floor.id, undefined, () => pick("floor", floor.id));
    row.append(
      el("span", "who", floor.name),
      el("span", "count", plural(companies, "company", "companies") + " · " + plural(count, "deal")),
      el("span", "what", floor.text + (money ? " Receives " + dollars(money) + " in final deals." : "")),
    );
    box.append(row);
  }
}

// ---- Deals: by month ----

const allMonths = (() => {
  const days = data.deals.map((d) => d.month).sort();
  const list = [];
  let [year, month] = days[0].split("-").map(Number);
  for (;;) {
    const name = year + "-" + String(month).padStart(2, "0");
    list.push(name);
    if (name === days[days.length - 1]) break;
    month += 1;
    if (month === 13) {
      month = 1;
      year += 1;
    }
  }
  return list;
})();

function renderMonths() {
  const deals = subset("month");
  const per = new Map(allMonths.map((m) => [m, { f: 0, l: 0 }]));
  for (const deal of deals) per.get(deal.month)[deal.filing ? "f" : "l"] += 1;
  const most = Math.max(1, ...[...per.values()].map((v) => v.f + v.l));
  const step = [1, 2, 5, 10, 20, 25, 50, 100].find((s) => most / s <= 3.5) || 200;
  const top = Math.max(most * 1.12, step);
  const box = $("months");
  box.classList.toggle("has-sel", F.month !== null);
  const axis = el("div", "axis");
  const plot = el("div", "plot");
  for (let tick = 0; tick <= top; tick += step) {
    const label = el("span", "", String(tick));
    label.style.bottom = (tick / top) * 100 + "%";
    axis.append(label);
    if (tick) {
      const line = el("div", "gl");
      line.style.bottom = (tick / top) * 100 + "%";
      plot.append(line);
    }
  }
  const ticks = el("div", "ticks");
  for (const month of allMonths) {
    const { f, l } = per.get(month);
    const chosen = F.month === month;
    const column = f + l || chosen ? button("col" + (chosen ? " sel" : ""), "month:" + month, undefined, () => pick("month", month)) : el("div", "col");
    if (f + l) {
      if (f + l === most || chosen) column.append(el("span", "top", String(f + l)));
      for (const [className, n] of [["s s-filing", f], ["s s-listed", l]]) {
        if (!n) continue;
        const part = el("span", className);
        part.style.height = "calc(" + (n / top) * 100 + "% - 1px)";
        column.append(part);
      }
      column.querySelector(".s").classList.add("cap");
      describe(column, plural(f + l, "deal"), monthName(month) + ": " + f + " read from SEC filings, " + l + " copied from public lists");
    }
    plot.append(column);
    ticks.append(el("span", "", month === allMonths[0] || month.endsWith("-01") ? month.slice(0, 4) : ""));
  }
  box.replaceChildren(axis, plot, ticks);
}

// ---- Deals: the table ----

const sort = { key: "day", down: true };
for (const head of document.querySelectorAll("th[data-sort]")) {
  head.replaceChildren(button("", "sort:" + head.dataset.sort, head.textContent, () => {
    const key = head.dataset.sort;
    sort.down = sort.key === key ? !sort.down : key !== "title";
    sort.key = key;
    render();
  }));
}

function renderTable(deals) {
  const sign = sort.down ? -1 : 1;
  const rows = deals.slice().sort((a, b) => {
    if (sort.key === "usd") return ((a.usd ?? -1) - (b.usd ?? -1)) * sign || a.id.localeCompare(b.id);
    return String(a[sort.key]).localeCompare(String(b[sort.key])) * sign || a.id.localeCompare(b.id);
  });
  for (const head of document.querySelectorAll("th[data-sort]")) {
    if (head.dataset.sort === sort.key) head.setAttribute("aria-sort", sort.down ? "descending" : "ascending");
    else head.removeAttribute("aria-sort");
  }
  const body = $("rows");
  body.replaceChildren();
  for (const deal of rows) {
    const row = el("tr");
    const title = el("td", "deal");
    title.append(button("", "row:" + deal.id, deal.title, () => openDetail(deal.id)));
    const none = deal.amount === "No amount stated";
    const source = el("td");
    const from = el("span", "src");
    from.append(el("i", deal.filing ? "s-filing" : "s-listed"), deal.filing ? "SEC filing" : "Public list");
    source.append(from);
    row.append(el("td", "day", deal.day), title, el("td", "meta", deal.kind), el("td", "meta st", deal.status), el("td", "num" + (none ? " none" : ""), none ? "not stated" : deal.amount), source);
    body.append(row);
  }
  $("table-sub").textContent = plural(deals.length, "deal") + " in the selection. A name opens the deal, with its quotes and its link to the SEC filing or to the list.";
}

// ---- The detail of a deal, a company or a floor ----

const drawer = $("drawer");
const shade = $("shade");
let opener = null;
const detailOf = (id) => [...$("details").children].find((section) => section.id === id);

function openDetail(id) {
  const source = detailOf(id);
  if (!source) return;
  const copy = source.cloneNode(true);
  for (const node of [copy, ...copy.querySelectorAll("[id]")]) node.removeAttribute("id");
  copy.removeAttribute("aria-labelledby");
  copy.prepend(button("close", "", "×", closeDetail));
  copy.firstChild.setAttribute("aria-label", "Close");
  // A company or a floor can filter the report to its deals
  let only = null;
  if (companyOf.has(id)) only = () => { F.company = id; };
  else if (id.startsWith("floor-") && floorOf.has(id.slice(6))) only = () => { F.floor = id.slice(6); };
  if (only) {
    copy.querySelector("h2").after(button("only", "", "Show only its deals", () => {
      only();
      opener = null;
      closeDetail();
      render();
    }));
  }
  $("detail").replaceChildren(copy);
  if (!drawer.classList.contains("open")) opener = document.activeElement?.dataset?.k || null;
  drawer.classList.add("open");
  shade.classList.add("open");
  drawer.scrollTop = 0;
  drawer.focus({ preventScroll: true });
}
function closeDetail() {
  if (!drawer.classList.contains("open")) return;
  drawer.classList.remove("open");
  shade.classList.remove("open");
  if (opener) document.querySelector("[data-k='" + CSS.escape(opener) + "']")?.focus({ preventScroll: true });
}
shade.addEventListener("click", closeDetail);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeDetail();
});
// Inside a detail, a deal, a company or a floor opens in its place
drawer.addEventListener("click", (event) => {
  const link = event.target.closest("a[href^='#']");
  if (!link) return;
  event.preventDefault();
  openDetail(decodeURIComponent(link.getAttribute("href").slice(1)));
});

// ---- Everything, after each change ----

function render() {
  const focused = document.activeElement?.dataset?.k;
  const deals = subset();
  renderFilters();
  if (page === "money") {
    renderKpis(deals);
    renderRanking();
    renderSankey();
  } else if (page === "map") {
    startMap();
    renderMapText();
    renderPlaces();
    drawMap();
  } else if (page === "stack") {
    renderMatrix();
    renderFloors();
  } else if (page === "deals") {
    renderMonths();
    counted($("kinds"), "group", data.kinds.map((k) => k.id), (d) => d.group, (g) => kindOf.get(g).name, "What kind");
    counted($("statuses"), "status", null, (d) => d.status, (s) => s, "How firm");
    renderTable(deals);
  }
  if (focused) document.querySelector("[data-k='" + CSS.escape(focused) + "']")?.focus({ preventScroll: true });
}

new ResizeObserver(() => {
  if (page === "money") renderSankey();
  // MapLibre follows the size of its box by itself
  if (page === "map" && !gl) drawMap();
}).observe(document.body);

document.body.classList.add("ready");
const start = decodeURIComponent(location.hash.slice(1));
showPage(PAGES.includes(start) ? start : PAGES[0]);
if (!PAGES.includes(start) && detailOf(start)) openDetail(start);
