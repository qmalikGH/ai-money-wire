const $ = (id) => document.getElementById(id);
const db = JSON.parse($("data").textContent);
const orders = db.deals.filter((d) => d.g === "ord");
const labs = ["Anthropic", "OpenAI"];
const sum = (rows) => rows.reduce((v, d) => v + d.usd, 0);
const format = (v, digits = 1) =>
  v.toLocaleString("en-US", { maximumFractionDigits: digits });
const usd = (v) =>
  v === 0
    ? "$0"
    : v >= 1000
      ? "$" + format(v / 1000, 3) + "T"
      : v >= 1
        ? "$" + format(v, 2) + "B"
        : v >= 0.001
          ? "$" + format(v * 1000, 2) + "M"
          : "$" + format(v * 1e6) + "K";
const date = (day) =>
  new Date(day + "T12:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const href = (url) => (/^https:\/\//.test(url) ? esc(url) : "#");
const share = (v, total) => Math.round((v / total) * 100) + "%";
function rank(rows, field) {
  const totals = new Map();
  for (const d of rows)
    totals.set(d[field], (totals.get(d[field]) || 0) + d.usd);
  return [...totals].sort((a, b) => b[1] - a[1]);
}
function tabs(id, names, select, initial = 0) {
  $(id).innerHTML = names.map((n) => "<button>" + n + "</button>").join("");
  const buttons = [...$(id).children];
  buttons.forEach(
    (b, i) =>
      (b.onclick = () => {
        buttons.forEach((btn) => btn.setAttribute("aria-pressed", btn === b));
        select(i);
      }),
  );
  buttons[initial].click();
}
$("date").textContent = date(db.asof);
$("metrics").innerHTML = [
  [format(db.proof.read), "SEC filings screened"],
  [db.proof.flagged, "Potential deals flagged"],
  [db.matched, "Filings with matched quotes"],
  [db.deals.filter((d) => d.from === "filing").length, "SEC deals in rankings"],
]
  .map(([n, label]) => "<div><b>" + n + "</b>" + label + "</div>")
  .join("");

// Each band is proportional to the sum of the orders behind it.
const featured = orders.filter((d) => labs.includes(d.by));
const lead = share(sum(featured), sum(orders));
function flow() {
  const mobile = $("flow").clientWidth < 480;
  const w = mobile ? 410 : 590,
    h = mobile ? 350 : 362;
  const x = mobile ? 97 : 122,
    end = w - (mobile ? 106 : 124),
    scale = 201 / sum(featured);
  const links = [];
  for (const name of labs) {
    const rows = featured.filter((d) => d.by === name);
    const top = rank(rows, "to")
      .slice(0, name === "Anthropic" ? 4 : 1)
      .map((r) => r[0]);
    for (const to of top)
      links.push([name, to, rows.filter((d) => d.to === to)]);
    const rest = rows.filter((d) => !top.includes(d.to));
    if (rest.length)
      links.push([
        name,
        new Set(rest.map((d) => d.to)).size === 1 ? rest[0].to : "Others",
        rest,
      ]);
  }
  let y = 20,
    out = 46,
    svg = "",
    last = "";
  const gap = (h - 40 - 201) / (links.length - 1);
  function label(name, value, pos, cy, anchor) {
    return (
      '<text x="' +
      pos +
      '" y="' +
      (cy - 3) +
      '" fill="#121e33" text-anchor="' +
      anchor +
      '" font-size="' +
      (mobile ? 14 : 16) +
      '" font-weight="620">' +
      esc(name) +
      '<tspan x="' +
      pos +
      '" dy="18" font-size="' +
      (mobile ? 13 : 14) +
      '" font-weight="470" fill="#526078">' +
      usd(value) +
      "</tspan></text>"
    );
  }
  links.forEach(([buyer, to, rows], i) => {
    const a = buyer === labs[0],
      color = a ? "#2456e5" : "#0a998e",
      v = sum(rows),
      size = v * scale;
    if (last !== buyer) {
      if (last) out += h - 92 - 201;
      const total = sum(featured.filter((d) => d.by === buyer));
      svg +=
        '<rect x="' +
        (x - 7) +
        '" y="' +
        out +
        '" width="7" height="' +
        total * scale +
        '" fill="' +
        color +
        '"/>' +
        label(buyer, total, x - 15, out + (total * scale) / 2, "end");
      last = buyer;
    }
    const mid = (end + x) / 2;
    const path =
      "M" +
      x +
      " " +
      out +
      " C" +
      mid +
      " " +
      out +
      " " +
      mid +
      " " +
      y +
      " " +
      end +
      " " +
      y +
      " v" +
      size +
      " C" +
      mid +
      " " +
      (y + size) +
      " " +
      mid +
      " " +
      (out + size) +
      " " +
      x +
      " " +
      (out + size) +
      "Z";
    svg +=
      '<g role="button" tabindex="0" aria-label="' +
      esc(buyer + " to " + to + ", " + usd(v)) +
      '"><defs><linearGradient id="g' +
      i +
      '"><stop stop-color="' +
      color +
      '" stop-opacity=".85"/><stop offset="100%" stop-color="' +
      color +
      '" stop-opacity=".3"/></linearGradient></defs><path d="' +
      path +
      '" fill="url(#g' +
      i +
      ')" stroke="white" stroke-width=".8"/><rect x="' +
      end +
      '" y="' +
      y +
      '" width="6" height="' +
      size +
      '" fill="' +
      color +
      '"/>' +
      label(to, v, end + 14, y + size / 2, "start") +
      "</g>";
    out += size;
    y += size + gap;
  });
  $("flow").innerHTML =
    '<svg viewBox="0 0 ' +
    w +
    " " +
    h +
    '" aria-label="Orders by Anthropic and OpenAI">' +
    svg +
    "</svg>";
  $("flow")
    .querySelectorAll("g")
    .forEach((el, i) => {
      const [buyer, to, rows] = links[i];
      el.onclick = () => records(rows, buyer + " → " + to);
      el.onkeydown = (e) => {
        if (["Enter", " "].includes(e.key)) {
          e.preventDefault();
          el.onclick();
        }
      };
    });
}
$("caption").innerHTML =
  "<b>" +
  lead +
  " of tracked order value</b> comes from these two buyers. Select a band to inspect the orders and sources.";
new ResizeObserver(flow).observe($("flow"));
tabs(
  "fields",
  ["Buyer", "Supplier", "Amount"],
  (i) => {
    const term = ["The Company", "REBOOT", "$2,000,000"][i];
    $("quote").innerHTML =
      "“" + esc(db.example).replace(term, "<mark>" + term + "</mark>") + "”";
    $("answer").textContent = [
      "DataMeds AI, the filer",
      "REBOOT Health AI",
      "$2 million · licence fee",
    ][i];
  },
  2,
);

const dialog = $("dialog");
function openPanel(title, content) {
  $("heading").textContent = title;
  $("body").innerHTML = content;
  dialog.showModal();
  dialog.scrollTop = 0;
}
$("close").onclick = () => dialog.close();
dialog.onclose = () => $("body").replaceChildren();
const frame = $("cityframe");
window.addEventListener("message", (event) => {
  if (
    event.source === frame.contentWindow &&
    event.data?.openDeals === true &&
    !dialog.open
  ) {
    records(db.deals, "All ranked deals");
    return;
  }
  if (
    event.source === frame.contentWindow &&
    Number.isFinite(event.data?.cityHeight)
  ) {
    frame.style.height =
      Math.min(2200, Math.max(300, event.data.cityHeight)) + "px";
  }
});
const bytes = Uint8Array.from(atob($("atlas").content.textContent), (c) =>
  c.charCodeAt(0),
);
frame.srcdoc = new TextDecoder().decode(bytes);
function records(rows, title) {
  openPanel(
    title,
    '<input type="search" id="search" placeholder="Search companies" aria-label="Search companies"><div class="dealTools"><select aria-label="Deal type" id="type"><option value="">All types</option><option value="ord">Orders</option><option value="inv">Financing</option></select><select id="origin" aria-label="Data source"><option value="">All sources</option><option value="filing">SEC pipeline</option><option value="lists">Public lists</option></select><span id="matches" aria-live="polite"></span></div><div id="results"></div>',
  );
  const update = () => {
    const q = $("search").value.toLowerCase().trim();
    const type = $("type").value,
      origin = $("origin").value;
    const matches = rows
      .filter(
        (d) =>
          (!type || d.g === type) &&
          (!origin || (origin === "filing") === (d.from === "filing")),
      )
      .filter((d) =>
        (d.who + " " + d.to + " " + d.by).toLowerCase().includes(q),
      );
    $("matches").textContent = matches.length + " of " + rows.length;
    $("results").innerHTML =
      matches
        .map((d) => {
          const source = d.label
            ? "SEC · " + d.label
            : db.sources.find((s) => s.id === d.from).name;
          return (
            '<div class="result"><small>' +
            (d.g === "ord" ? "Order" : "Financing") +
            "</small><b>" +
            esc(d.who) +
            " → " +
            esc(d.to) +
            "</b><p>" +
            esc(d.q) +
            " $" +
            format(Math.round(d.usd * 1e9)) +
            " · " +
            date(d.day) +
            " · " +
            esc(source) +
            "</p>" +
            (d.quote ? "<p>“" + esc(d.quote) + "”</p>" : "") +
            '<a href="' +
            href(d.src) +
            '" target="_blank" rel="noopener">View source</a></div>'
          );
        })
        .join("") || '<p class="result">No matching companies.</p>';
  };
  $("search").oninput = $("origin").onchange = $("type").onchange = update;
  update();
}
function bar(name, val, max, loss = 0) {
  return (
    '<div class="bar"><div class="line"><span>' +
    esc(name) +
    "</span><b>" +
    usd(val) +
    (loss ? " / −" + usd(loss) : "") +
    '</b></div><div class="track"><div style="width:' +
    (val / max) * 100 +
    '%"></div><div class="lost" style="width:' +
    (loss / max) * 100 +
    '%"></div></div></div>'
  );
}
let metric = 0;
function market() {
  const mode = $("source").value;
  const rows = db.deals.filter(
    (d) =>
      d.g === (metric === 2 ? "inv" : "ord") &&
      (mode === "all" || (mode === "filing") === (d.from === "filing")) &&
      (!$("strict").checked || d.label !== "borderline"),
  );
  const groups = rank(rows, metric ? "to" : "by");
  $("strict").disabled = mode === "external";
  $("all").disabled = !rows.length;
  $("all").textContent = "Inspect " + rows.length + " records →";
  $("all").onclick = () => records(rows, metric === 2 ? "Financing" : "Orders");
  if (!rows.length) {
    $("insight").textContent = "No matching records";
    $("context").textContent = "Try including borderline cases.";
    $("ranking").replaceChildren();
    return;
  }
  const total = sum(rows),
    top = groups.slice(0, groups.length > 2 ? 2 : 1);
  $("insight").innerHTML =
    "<b>" +
    share(
      top.reduce((s, a) => s + a[1], 0),
      total,
    ) +
    "</b>" +
    esc(top.map((a) => a[0]).join(" and ")) +
    " " +
    (top.length === 1 ? "accounts" : "account") +
    " for this share of " +
    [
      "order value by buyer",
      "order value by supplier",
      "financing by recipient",
    ][metric] +
    ".";
  const days = rows.map((d) => d.day).sort();
  $("context").textContent =
    usd(total) +
    " across " +
    rows.length +
    " records from " +
    date(days[0]) +
    " to " +
    date(days.at(-1)) +
    ". " +
    rows.filter((d) => d.from === "filing").length +
    " from the SEC pipeline, " +
    rows.filter((d) => d.from !== "filing").length +
    " from public lists. " +
    rows.filter((d) => d.q).length +
    " values are bounds.";
  $("ranking").innerHTML =
    groups
      .slice(0, 5)
      .map(([name, value]) => bar(name, value, groups[0][1]))
      .join("") +
    "<small>Top " +
    Math.min(groups.length, 5) +
    " by value · USD</small>";
}
tabs("metric", ["Buyers", "Suppliers", "Financing"], (i) => {
  if (i !== metric && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.querySelector("#market .compact").animate(
      [
        {
          opacity: 0,
          transform: "translateX(" + (i > metric ? 32 : -32) + "px)",
        },
        { opacity: 1, transform: "translateX(0)" },
      ],
      { duration: 320, easing: "ease-out" },
    );
  }
  metric = i;
  market();
});
$("source").onchange = $("strict").onchange = market;

// When stepping through scenarios the same suppliers stay in the same positions.
const suppliers = rank(orders, "to").slice(0, 5);
const controls = [...$("remove").querySelectorAll("input")];
const stages = [[], ["Anthropic"], labs];
const story = $("scenario");
const panel = $("pinned");
if (matchMedia("(pointer:coarse) and (max-width:959px)").matches) document.querySelector(".scroll-hint").textContent="Swipe to compare";
const motion = matchMedia(
  "(prefers-reduced-motion: no-preference) and (min-height: 700px) and (min-width: 960px)",
);
$("impact").innerHTML = suppliers
  .map(([name, total]) => bar(name, total, suppliers[0][1]))
  .join("");
function simulate() {
  const excluded = controls.filter((c) => c.checked).map((c) => c.value);
  const remaining = orders.filter((d) => !excluded.includes(d.by));
  const losses = new Map(
    rank(
      orders.filter((d) => excluded.includes(d.by)),
      "to",
    ),
  );
  const page = stages.findIndex((s) => s.join() === excluded.join());
  $("stages")
    .querySelectorAll("button")
    .forEach((b, i) => b.setAttribute("aria-pressed", i === page));
  $("takeaway").textContent =
    [
      "Anthropic and OpenAI account for " + lead + " of the value of all tracked orders.",
      "Without Anthropic, Broadcom loses " + usd(losses.get("Broadcom") || 0) + " in tracked orders.",
      "Without both buyers, only " +
        share(sum(remaining), sum(orders)) +
        " of tracked order value remains.",
    ][page] ||
    "Without OpenAI, Oracle loses " +
      usd(losses.get("Oracle") || 0) +
      " in tracked orders.";
  $("left").innerHTML =
    "<b>" +
    usd(sum(remaining)) +
    "</b>" +
    remaining.length +
    " of " +
    orders.length +
    " orders remaining · all sources";
  suppliers.forEach(([name, total], i) => {
    const loss = losses.get(name) || 0,
      current = Math.max(0, total - loss);
    const row = $("impact").children[i];
    row.querySelector("b").textContent =
      usd(current) + (loss ? "  /  −" + usd(loss) : "");
    const [bar, lost] = row.querySelector(".track").children;
    bar.style.width = (current / suppliers[0][1]) * 100 + "%";
    lost.style.width = (loss / suppliers[0][1]) * 100 + "%";
  });
}
let lastStep = -1;
function selectStage(i) {
  controls.forEach((c) => (c.checked = stages[i].includes(c.value)));
  simulate();
}
function progress() {
  const travel = story.offsetHeight - panel.offsetHeight;
  return travel > 0
    ? Math.max(0, Math.min(1, -story.getBoundingClientRect().top / travel))
    : 0;
}
function scrollStory() {
  if (!motion.matches) return;
  const fraction = progress();
  const i = Math.round(fraction * 2);
  if (lastStep !== i) {
    lastStep = i;
    selectStage(i);
  }
}
function gotoStage(i) {
  if (motion.matches) {
    const top = scrollY + story.getBoundingClientRect().top;
    window.scrollTo({
      top: top + (i * (story.offsetHeight - panel.offsetHeight)) / 2,
      behavior: "instant",
    });
    lastStep = i;
  }
  selectStage(i);
}
$("stages")
  .querySelectorAll("button")
  .forEach((b, i) => (b.onclick = () => gotoStage(i)));
$("remove").onchange = simulate;
window.addEventListener("scroll", scrollStory, { passive: true });
window.addEventListener("resize", scrollStory);
simulate();
scrollStory();

// Touch swipes and keyboard arrows change the local perspective only.
function horizontal(element, move) {
  let origin;
  element.addEventListener(
    "touchstart",
    (e) => {
      origin = e.touches.length === 1 ? e.touches[0] : null;
    },
    { passive: true },
  );
  element.addEventListener(
    "touchend",
    (e) => {
      if (!origin) return;
      const dx = e.changedTouches[0].clientX - origin.clientX;
      const dy = e.changedTouches[0].clientY - origin.clientY;
      origin = null;
      if (Math.abs(dx) > 55 && Math.abs(dx) > 2 * Math.abs(dy))
        move(dx < 0 ? 1 : -1);
    },
    { passive: true },
  );
  element.addEventListener("keydown", (e) => {
    if (
      !e.target.matches("button") ||
      !["ArrowRight", "ArrowLeft"].includes(e.key)
    )
      return;
    e.preventDefault();
    move(e.key === "ArrowRight" ? 1 : -1, true);
  });
}
horizontal($("market"), (dir, focus) => {
  const target = $("metric").children[Math.max(0, Math.min(2, metric + dir))];
  target.click();
  if (focus) target.focus({ preventScroll: true });
});
horizontal(panel, (dir, focus) => {
  const at = [...$("stages").children].findIndex(
    (x) => x.getAttribute("aria-pressed") === "true",
  );
  const i = Math.max(0, Math.min(2, (at < 0 ? 1 : at) + dir));
  gotoStage(i);
  if (focus) $("stages").children[i].focus({ preventScroll: true });
});

// The deals from filings, newest first: the newest four with an amount under the headline,
// all in the panel
const LATEST = 4;
const newsRow = (n) =>
  '<a class="record" target="_blank" rel="noopener" href="' +
  href(n.src) +
  '"><time>' +
  date(n.day) +
  "</time><b>" +
  esc(n.title) +
  "</b><span>" +
  esc(n.amount) +
  "</span></a>";
$("news").innerHTML = db.news
  .filter((n) => n.stated)
  .slice(0, LATEST)
  .map(newsRow)
  .join("");
$("more").textContent = "All " + db.news.length + " deals →";
$("more").onclick = () => {
  openPanel(
    "Deals from SEC filings, newest first",
    '<input id="search" type="search" aria-label="Search companies" placeholder="Search companies"><div class="dealTools"><label><input type="checkbox" id="stated"> Only with an amount</label><span id="matches" aria-live="polite"></span></div><div id="results"></div>',
  );
  const update = () => {
    const q = $("search").value.trim().toLowerCase();
    const stated = $("stated").checked;
    const matches = db.news.filter(
      (n) => (n.stated || !stated) && n.title.toLowerCase().includes(q),
    );
    $("matches").textContent = matches.length + " of " + db.news.length;
    $("results").innerHTML =
      matches.map(newsRow).join("") ||
      '<p class="result">No matching companies.</p>';
  };
  $("search").oninput = $("stated").onchange = update;
  update();
};
$("filings").onclick = () => {
  openPanel(
    "Filings with matched quotes",
    '<input id="search" type="search" aria-label="Search filings" placeholder="Search companies or quotes"><div class="dealTools"><select id="classification" aria-label="Classification"><option value="">All candidates</option><option value="yes">Yes</option><option value="borderline">Borderline</option></select><span id="matches" aria-live="polite"></span></div><div id="results"></div>',
  );
  const update = () => {
    const q = $("search").value.trim().toLowerCase();
    const label = $("classification").value;
    const matches = db.filings.filter(
      (f) =>
        (!label || label === f.label) &&
        (f.company + " " + f.quote).toLowerCase().includes(q),
    );
    $("matches").textContent = matches.length + " of " + db.filings.length;
    $("results").innerHTML =
      matches
        .map(
          (f) =>
            '<div class="result"><small>' +
            esc(f.form) +
            " · " +
            date(f.day) +
            " · " +
            esc(f.label) +
            "</small><b>" +
            esc(f.company) +
            "</b><p>“" +
            esc(f.quote) +
            '”</p><a target="_blank" rel="noopener" href="' +
            href(f.src) +
            '">Open SEC filing</a></div>',
        )
        .join("") || '<p class="result">No matching filings.</p>';
  };
  $("search").oninput = $("classification").onchange = update;
  update();
};
$("credits").innerHTML =
  "<p>Snapshot as of " +
  date(db.asof) +
  ". SEC pipeline from " +
  date(db.proof.first) +
  " to " +
  date(db.proof.last) +
  '. Earlier records are adapted from the following datasets under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Their values are grouped here by buyer and recipient.</p>' +
  db.sources
    .map(
      (s) =>
        '<p><a href="' +
        href(s.url) +
        '">' +
        esc(s.name) +
        "</a> by " +
        esc(s.by) +
        "</p>",
    )
    .join("");
document.querySelectorAll('a[href^="https"]').forEach((a) => {
  a.target = "_blank";
  a.rel = "noopener";
});
