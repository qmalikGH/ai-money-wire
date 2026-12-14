// The explorer of AI Money Wire (spec 015).
//
// The page holds every panel already, written by the build. This script only
// shows the panel that the part of the address after "#" names, and lights the
// parts of the picture that belong to it: a part whose classes hold "is-<id>"
// is the selection itself, a part with "of-<id>" belongs to it. While the
// pointer rests on a company or a stream of the picture, or on a link of a
// panel, it shows that one's wires the same way, as "peek". It sends nothing, keeps nothing in the browser and loads
// nothing. Without it, every link still opens its panel through the style
// sheet.

(function () {
  "use strict";

  var root = document.documentElement;
  var explorer = document.querySelector(".explorer");
  var stack = document.querySelector(".stack");
  var panels = document.querySelectorAll(".panel");
  var narrow = window.matchMedia("(max-width: 1100px)");
  var still = window.matchMedia("(prefers-reduced-motion: reduce)");
  var marks = ["has-sel", "sel-floor", "sel-company", "sel-deal", "sel-flow"];
  var peeked = "";

  root.classList.add("js");

  // What kind of thing an id names: a floor, a stream, a deal or a company
  function kindOf(id) {
    if (id.indexOf("floor-") === 0) {
      return "floor";
    }
    if (id.indexOf("flow-") === 0) {
      return "flow";
    }
    if (id.indexOf("deal-") === 0 || id.indexOf("earlier-") === 0) {
      return "deal";
    }
    return "company";
  }

  function each(selector, action) {
    var found = document.querySelectorAll(selector);
    for (var i = 0; i < found.length; i += 1) {
      action(found[i]);
    }
  }

  // Shows the parts of a company or a stream while the pointer rests on it
  function peek(id) {
    if (id === peeked) {
      return;
    }
    each(".peek", function (part) { part.classList.remove("peek"); });
    if (id) {
      var name = CSS.escape(id);
      each(".is-" + name + ", .of-" + name, function (part) {
        part.classList.add("peek");
      });
    }
    peeked = id;
  }

  // Shows the panel of an id and lights its parts. "from" is the link that was
  // clicked, if any: then the panel comes into view, on a narrow screen below
  // the picture, on a wide one beside it.
  function show(id, from) {
    var panel = id ? document.getElementById(id) : null;
    if (!panel || !panel.classList.contains("panel") || id === "overview") {
      panel = document.getElementById("overview");
      id = "";
    }
    peek("");
    for (var i = 0; i < panels.length; i += 1) {
      panels[i].classList.toggle("is-shown", panels[i] === panel);
    }
    each(".sel", function (part) { part.classList.remove("sel"); });
    each(".on", function (part) { part.classList.remove("on"); });
    stack.classList.remove.apply(stack.classList, marks);
    if (id) {
      each(".is-" + CSS.escape(id), function (part) { part.classList.add("sel"); });
      each(".of-" + CSS.escape(id), function (part) { part.classList.add("on"); });
      stack.classList.add("has-sel", "sel-" + kindOf(id));
    }
    if (from) {
      var behavior = still.matches ? "auto" : "smooth";
      panel.focus({ preventScroll: true });
      panel.parentNode.scrollTop = 0;
      if (narrow.matches) {
        panel.scrollIntoView({ behavior: behavior, block: "start" });
      } else if (!explorer.contains(from)) {
        explorer.scrollIntoView({ behavior: behavior, block: "start" });
      }
    }
  }

  document.addEventListener("click", function (event) {
    var link = event.target.closest("a[href^='#']");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey) {
      return;
    }
    event.preventDefault();
    var id = link.getAttribute("href").slice(1);
    history.pushState(null, "", "#" + id);
    show(id, link);
  });

  // A company or a stream of the picture, or a link of a panel or a tile
  document.addEventListener("pointerover", function (event) {
    var part = event.target.closest(
      ".stack .dot, .stack .flow, .panels a[href^='#'], .tile a"
    );
    peek(part ? part.getAttribute("href").slice(1) : "");
  });

  window.addEventListener("popstate", function () {
    show(location.hash.slice(1), null);
  });

  show(location.hash.slice(1), null);

  // On a wide screen the panel stands beside the picture, so the page stays
  // at its top instead of jumping to the panel that the address names
  window.addEventListener("load", function () {
    if (location.hash && !narrow.matches) {
      window.scrollTo(0, 0);
    }
  });
})();
