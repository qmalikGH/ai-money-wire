let rankingPage = 0;
function companyRanking() {
  const side = state.measure;
  const paying = side === "pay";
  const companies = data.companies
    .map((c, i) => ({ c, i }))
    .filter(({ c }) => inView(c) && (c[side] || c[paying ? "tr" : "tp"]))
    .sort((a, b) => b.c[side] - a.c[side]);
  const pages = Math.ceil(companies.length / 5);
  rankingPage = Math.min(rankingPage, Math.max(0, pages - 1));
  const start = rankingPage * 5;
  const list = el("div", { class: "firms" });
  const turn = (delta) => {
    rankingPage += delta;
    state.hov = null;
    card();
    wake();
    $("card").querySelector(".firms button")?.focus({ preventScroll: true });
  };
  const prev = el("button", { "aria-label": "Previous companies" }, "‹");
  const next = el("button", { "aria-label": "Next companies" }, "›");
  prev.disabled = !start;
  next.disabled = rankingPage + 1 >= pages;
  prev.onclick = () => turn(-1);
  next.onclick = () => turn(1);
  list.append(
    el(
      "div",
      { class: "firmhead" },
      el("strong", null, paying ? "Largest payers" : "Largest recipients"),
      prev,
      next,
    ),
  );
  for (const [k, { c, i }] of companies.slice(start, start + 5).entries()) {
    const joint = paying && data.links.some((l) => l.p === i && plural(l.who));
    const b = el(
      "button",
      { class: "firm", "data-go": i },
      el("span", null, String(start + k + 1).padStart(2, "0")),
      el("span", null, c.name + (joint ? " *" : "")),
      el("b", null, amount(c, side)),
      el("div", {
        css: {
          background: c.color,
          width: (100 * c[side]) / companies[0].c[side] + "%",
        },
      }),
    );
    b.onpointerenter = () => {
      state.hov = i;
      wake();
    };
    b.onpointerleave = () => {
      state.hov = null;
      wake();
    };
    b.onclick = () => {
      state.hov = null;
      if (state.zoom !== 1) setView(state.view);
    };
    list.append(b);
  }
  list.append(
    note(
      paying
        ? "* Joint rounds are assigned in full to the first listed investor."
        : "Select a company to see its partners and commitments.",
    ),
  );
  return list;
}
function allDeals() {
  const button = el(
    "button",
    { class: "browse" },
    "All " + data.deals + " deals →",
  );
  button.onclick = () => parent.postMessage({ openDeals: true }, "*");
  return button;
}
