"""Adapt the original explorer only in the standalone portfolio build."""

from pathlib import Path

HERE = Path(__file__).parent


def adapt(source, script):
    css = (HERE / "explorer.css").read_text()
    source = source.replace("</head>", f"<style>{css}</style></head>")
    start = script.index("  const brick = ")
    stop = script.index("  return {", start)
    script = script[:start] + (HERE / "glass.js").read_text() + script[stop:]
    source = source.replace('<button data-view="usa">USA</button>', "")
    start = script.index("function companyPicker()")
    stop = script.index("// What x (a company", start)
    script = script[:start] + (HERE / "companies.js").read_text() + script[stop:]
    script = (
        script[: script.index("// A company chosen in the list")]
        + script[script.index("// Whether the point x, y") :]
    )
    # Keep US selections on the world map, with the same details as any country.
    start = script.index("  if (group && group.country === 'United States'")
    stop = script.index("  state.sel = null;", start)
    script = script[:start] + script[stop:]
    start = script.index(
        "    if (name === 'United States')",
        script.index("const name = country.dataset.land;"),
    )
    stop = script.index("  } else if (e.target.id === 'back')", start)
    script = script[:start] + "    selectGroup({country:name});\n" + script[stop:]
    script += """
new ResizeObserver(() => {
  const height = innerWidth <= 980 ? document.getElementById('stage').offsetHeight + 3 : 640;
  parent.postMessage({cityHeight:height}, '*');
}).observe(document.getElementById('stage'));
"""
    changes = [
        ("    companyPicker(),", ""),
        (
            "    twoSums(c),",
            "    el('strong',{class:'selected-name'},c.name), twoSums(c),",
        ),
        (
            "el('p', { class: 'all' }, el('a', { href: 'report.html' }, 'All deals'))",
            "allDeals()",
        ),
        ("    countryTable(),", "    companyRanking(),"),
        (
            "    el('div', { class: 'key' }, storey, `One storey: $${STOREY} bn`),",
            "    companyRanking(),",
        ),
        ("  state.measure = measure;", "  rankingPage=0; state.measure = measure;"),
        ("function showView(view) {", "function showView(view) { rankingPage=0;"),
        (
            "in ${data.deals} final deals. ${WHERE} ${data.said.world.seats} companies are on the map.",
            "in commitments · ${data.said.world.seats} headquarters mapped. Locations show headquarters, not spending.",
        ),
        ("Drag to move, zoom with + and −", "Drag to move. Scroll to zoom."),
        (
            "if (!onMap()) return;\n    e.preventDefault();",
            """if (!onMap() || e.ctrlKey || e.metaKey || !e.deltaY) return;
    // At either zoom limit, let the next wheel gesture scroll the page.
    if ((state.zoom <= ZOOM.min && e.deltaY > 0) ||
        (state.zoom >= ZOOM.max && e.deltaY < 0)) return;
    e.preventDefault();""",
        ),
        (
            "in ${data.deals} final deals. Agreed, not necessarily paid. ",
            "across ${data.deals} commitments. ${data.said.from.filing.toFixed(2)} billion USD from the SEC pipeline, the remainder from public lists. ",
        ),
        (
            "The city shows ${city.companies} companies and ${city.share}% of the dollars between them.",
            "The city covers ${city.share}% of this value across ${city.companies} companies.",
        ),
        (
            "phone ? W / 20 : Math.min(W / 27, H / 16.2)",
            "phone ? Math.min(W / 20,H / 17.8) : Math.min(W / 30,H / 18)",
        ),
        ("setView(calm ? 'world' : 'city');", "setView('world');"),
        ("if (!calm) worldAt = performance.now() + WORLD_AFTER;", ""),
        (
            "const place = placeNow() +",
            "if (!inStory()) return;\n  const place = placeNow() +",
        ),
        ("Math.min(2, devicePixelRatio || 1)", "2"),
        ("Point at a tower to see who pays it.", "Select a tower to see its deals."),
        ("W * (side ? 0.6 : 0.5)", "W * (side ? 0.62 : 0.5)"),
        ("H * (phone ? 0.63 : 0.61)", "H * (phone ? 0.59 : 0.55)"),
        ("mix(color, '#ffffff', 0.86)", "mix(color, '#ffffff', 0.91)"),
        ("mix(color, '#ffffff', 0.45)", "mix(color, '#ffffff', 0.64)"),
        ("const darkness = 0.1 * tower.show", "const darkness = 0.17 * tower.show"),
        (
            "polygon(outline, `rgba(23,19,31,",
            "paper.save(); paper.shadowBlur=10; paper.shadowColor='#17285660'; polygon(outline, `rgba(23,19,31,",
        ),
        ("darkness.toFixed(3)})`);", "darkness.toFixed(3)})`); paper.restore();"),
    ]
    for before, after in changes:
        if before not in script:
            raise ValueError(f"Explorer source changed near {before}")
        script = script.replace(before, after)
    for old, new in zip(
        ["ff5a36", "2b66ff", "00b489", "ffbf1f", "7b3ff2", "e0489b"],
        ["d4714b", "3164dd", "0b948c", "c39841", "7965c9", "ae547c"],
    ):
        script = script.replace("#" + old, "#" + new)
    return source, script
