// A stand-in for the browser, so that the tests of the start page run page/site/story.js in plain Node.
//
// open() builds the elements of page/site/index.html, puts the data of a test into its data block and
// runs the script in a global scope of its own, as a browser runs it in a window. The script gets what
// it asks of a browser: elements, a canvas that keeps what is drawn on it, matchMedia, a clock, frames
// that the test runs one by one, ResizeObserver and fonts.ready. It is no browser: there is no layout,
// so no element but the canvas has a size, and the width of a text is estimated as the prototype's
// test.js did.
//
// The test reaches the names inside the script through a return that is appended to the script text
// (NAMES), and calls them by the script's own names: page.api.cameraFor, page.api.data, page.api.state.
// STORY_SCRIPT=<file> runs another copy of the script, to see that a test fails when the script breaks.

'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

// The files: the root of the repository, the script that the tests run (another copy with STORY_SCRIPT),
// the page whose markup the stand-in builds, and the fixed data of the tests
const ROOT = path.join(__dirname, '..', '..');
const SCRIPT = process.env.STORY_SCRIPT || path.join(ROOT, 'page', 'site', 'story.js');
const MARKUP = path.join(ROOT, 'page', 'site', 'index.html');
const DATA = path.join(__dirname, 'data.json');

// The names inside story.js that the tests use. A test that needs another one adds it here
const NAMES = [
  // where the page is on its path, and the width at which the card of Explore stands beside the map
  'CITY',
  'RANKING',
  'EXPLORE',
  'INTRO',
  'PROOF',
  'CARD_BESIDE',
  // the width below which the page is laid out for a phone (PHONE), and the top of the card of an
  // opened tower from that width up (CARD_TOP) and below it (CARD_TOP_PHONE)
  'PHONE',
  'CARD_TOP',
  'CARD_TOP_PHONE',
  // the drawing
  'cameraFor',
  'rowOf',
  'planChapter',
  'runTimetables',
  'updateFlight',
  'dealsOf',
  'OPEN_LIFT',
  'OPEN_LIFT_CITY',
  'shotOf',
  'ground',
  'drawChapter',
  'drawExplore',
  'pen',
  'TILT',
  'TONE',
  // spec 020: the rows of the intro, and its field; the point of the ground under a point of the canvas
  'introLayout',
  'FIELD',
  'groundPoint',
  // the words
  'chapterWords',
  'exploreSentence',
  'layerName',
  'exact',
  'amountText',
  // the page: its data, its state, what a visitor does, the shot of the last frame, and the canvas of
  // the ground
  'data',
  'state',
  'goTo',
  'start',
  'showIntro',
  'pickTower',
  'switchPayer',
  'showView',
  'selectCompany',
  'selectGroup',
  'cameraNow',
  'groundPaper',
];

const FRAME = 16; // milliseconds from one frame to the next, as at 60 frames a second
// The frames that frames() runs at most: 48 seconds of motion. Only a loop that never stops needs more
const MOST = 3000;
// Two guards, so that a loop of the script that never ends makes a test fail instead of hanging. Only
// such a loop reaches them: the most that a picture of the tests draws is about 14,000 points and
// texts, and the longest call of step() or frames() takes about a quarter of a second (both measured
// on 2026-12-17).
// LIMIT: the points and texts that one picture may draw. The canvas stops a picture that draws more,
// and the test goes on.
const LIMIT = 1000000;
// LONGEST: the milliseconds that one call of step() or frames() may run, also where the loop draws
// nothing and only fills the memory. The test then ends with an error
const LONGEST = 5000;

const data = () => JSON.parse(fs.readFileSync(DATA, 'utf8')); // a fresh copy, which a test may change
const markup = fs.readFileSync(MARKUP, 'utf8'); // the page as page/story.py wrote it
const script = fs.readFileSync(SCRIPT, 'utf8'); // the script under test, as text

// ---------- the canvas

// What the canvas throws when one picture draws more than LIMIT points and texts
class EndlessLoop extends Error {}

// The parts of a 2D context's state that save() keeps and restore() brings back
const STATE = 'fillStyle strokeStyle lineWidth lineJoin font textAlign textBaseline globalAlpha'.split(' ');
// A 2D context that keeps what is drawn on it from one clearRect to the next: every filled or stroked
// shape with its colour and its points (x and y one after the other), and every text (s: its words) with
// its place, font and colour. What went wrong goes into `wrong`, which no clearRect empties: a
// coordinate that is not a finite number, and a picture that never ends
class Paper {
  constructor() {
    this.fillStyle = '#000000';
    this.strokeStyle = '#000000';
    this.lineWidth = 1;
    this.lineJoin = 'miter';
    this.font = '10px sans-serif';
    this.textAlign = 'start';
    this.textBaseline = 'alphabetic';
    this.globalAlpha = 1;
    this.saved = [];
    this.path = [];
    this.wrong = [];
    this.pictures = 0; // how many pictures were begun on it: one with every clearRect
    this.clearRect();
  }
  clearRect() {
    this.shapes = [];
    this.texts = [];
    this.drawn = 0; // the points and texts of this picture
    this.pictures++;
  }
  save() {
    this.saved.push(STATE.map((k) => this[k]));
  }
  restore() {
    const values = this.saved.pop();
    STATE.forEach((k, i) => (this[k] = values[i]));
  }
  setTransform() {}
  transform() {}
  drawImage() {}
  beginPath() {
    this.path = [];
  }
  moveTo(x, y) {
    this.point('a line', x, y);
    this.path.push(x, y);
  }
  lineTo(x, y) {
    this.moveTo(x, y);
  }
  closePath() {}
  fill(shape) {
    this.shapes.push({ fill: this.fillStyle, alpha: this.globalAlpha, points: shape ? null : this.path });
  }
  stroke() {
    this.shapes.push({ stroke: this.strokeStyle, alpha: this.globalAlpha, points: this.path });
  }
  fillText(s, x, y) {
    this.point(`"${s}"`, x, y);
    const { font, fillStyle: color, globalAlpha: alpha, textAlign: align } = this;
    this.texts.push({ s, x, y, w: this.measureText(s).width, font, color, alpha, align });
  }
  strokeText() {} // the white edge around a text; the text itself comes with fillText
  measureText(s) {
    return { width: s.length * parseFloat(this.font.match(/([\d.]+)px/)[1]) * 0.56 };
  }
  point(what, x, y) {
    if (!Number.isFinite(x) || !Number.isFinite(y)) {
      this.wrong.push(`${what} is drawn at ${x}, ${y}, which is no place`);
    }
    if (++this.drawn > LIMIT) {
      const message = `one picture draws more than ${LIMIT} points and texts: a loop that never ends`;
      this.wrong.push(message);
      throw new EndlessLoop(message);
    }
  }
}

// A shape that the script fills as a whole
class Path2D {
  rect() {} // the land of the world map: drawn as a whole, nothing to count in it
}

// ---------- the elements

// A text inside an element
class Text {
  constructor(data) {
    this.data = String(data);
    this.parentNode = null;
  }
  get textContent() {
    return this.data;
  }
}

// Takes a node out of the element it is in
const detach = (node) => {
  const parent = node.parentNode;
  if (parent) parent.childNodes = parent.childNodes.filter((n) => n !== node);
  node.parentNode = null;
};

// A selector as the script and the tests write it: "#id", ".class", "tag", "[name]", '[name="value"]',
// several of them for one element ("li.off"), one element inside another ("#card p.all") and a list
// ("select,input"). PART is one of the parts of a selector for one element
const PART = /([a-z][a-z0-9]*)|#([\w-]+)|\.([\w-]+)|\[([\w-]+)(?:="([^"]*)")?\]/gy;
// Whether the element fits the selector for one element, such as "li.off"
function single(element, selector) {
  PART.lastIndex = 0;
  let found;
  while (PART.lastIndex < selector.length && (found = PART.exec(selector))) {
    const [, tag, id, cls, name, value] = found;
    if (tag && element.localName !== tag) return false;
    if (id && element.id !== id) return false;
    if (cls && !element.classList.contains(cls)) return false;
    if (name) {
      const fits = value === undefined ? element.hasAttribute(name) : element.getAttribute(name) === value;
      if (!fits) return false;
    }
  }
  if (PART.lastIndex !== selector.length || !found) {
    throw new Error(`the stand-in does not know the selector "${selector}"`);
  }
  return true;
}
// Whether the element fits one of the selectors of a list; a selector "#card p.all" also needs the
// elements around it
function matches(element, selectors) {
  return selectors.split(',').some((selector) => {
    const parts = selector.trim().split(/\s+/);
    if (!single(element, parts.pop())) return false;
    let at = element.parentNode;
    for (const part of parts.reverse()) {
      while (at instanceof Element && !single(at, part)) at = at.parentNode;
      if (!(at instanceof Element)) return false;
      at = at.parentNode;
    }
    return true;
  });
}
// The elements inside root that fit the selectors, in the order of the page
const all = (root, selectors) => root.elements().filter((e) => e !== root && matches(e, selectors));

// An element of the page, with what the script and the tests use of it
class Element {
  constructor(page, tag) {
    this.page = page;
    this.localName = tag;
    this.attributes = new Map();
    this.childNodes = [];
    this.parentNode = null;
    this.listeners = {};
    this.style = style();
    this.width = 300; // a canvas: its pixels, which the script sets
    this.height = 150;
  }
  get tagName() {
    return this.localName.toUpperCase();
  }
  get children() {
    return this.childNodes.filter((n) => n instanceof Element);
  }
  elements() {
    return [this, ...this.children.flatMap((e) => e.elements())];
  }
  getAttribute(name) {
    return this.attributes.has(name) ? this.attributes.get(name) : null;
  }
  setAttribute(name, value) {
    this.attributes.set(name, String(value));
  }
  removeAttribute(name) {
    this.attributes.delete(name);
  }
  hasAttribute(name) {
    return this.attributes.has(name);
  }
  get id() {
    return this.getAttribute('id') || '';
  }
  get className() {
    return this.getAttribute('class') || '';
  }
  set className(value) {
    this.setAttribute('class', value);
  }
  get classList() {
    const now = () => this.className.split(/\s+/).filter(Boolean);
    const add = (c) => (this.className = [...new Set([...now(), c])].join(' '));
    const remove = (c) => (this.className = now().filter((x) => x !== c).join(' '));
    return {
      contains: (c) => now().includes(c),
      add,
      remove,
      toggle: (c, on = !now().includes(c)) => (on ? add(c) : remove(c), on),
    };
  }
  get dataset() {
    const name = (key) => 'data-' + key.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase());
    return new Proxy({}, { get: (_, key) => this.getAttribute(name(key)) ?? undefined });
  }
  get hidden() {
    return this.hasAttribute('hidden');
  }
  set hidden(on) {
    if (on) this.setAttribute('hidden', '');
    else this.removeAttribute('hidden');
  }
  get open() {
    return this.hasAttribute('open'); // a dialog
  }
  showModal() {
    this.setAttribute('open', '');
  }
  close() {
    this.removeAttribute('open');
  }
  get value() {
    if (this.localName !== 'select') return this.getAttribute('value') ?? '';
    const options = all(this, 'option');
    return (options.find((o) => o.hasAttribute('selected')) || options[0])?.value ?? '';
  }
  set value(value) {
    if (this.localName !== 'select') return this.setAttribute('value', value);
    for (const o of all(this, 'option')) {
      if (o.value === String(value)) o.setAttribute('selected', '');
      else o.removeAttribute('selected');
    }
  }
  get textContent() {
    return this.childNodes.map((n) => n.textContent).join('');
  }
  set textContent(text) {
    this.replaceChildren(...(text === '' ? [] : [text]));
  }
  append(...nodes) {
    for (const n of nodes) {
      const node = n instanceof Element || n instanceof Text ? n : new Text(n);
      detach(node);
      node.parentNode = this;
      this.childNodes.push(node);
    }
  }
  replaceChildren(...nodes) {
    for (const n of this.childNodes) n.parentNode = null;
    this.childNodes = [];
    this.append(...nodes);
  }
  matches(selectors) {
    return matches(this, selectors);
  }
  closest(selectors) {
    for (let e = this; e instanceof Element; e = e.parentNode) if (matches(e, selectors)) return e;
    return null;
  }
  querySelectorAll(selectors) {
    return all(this, selectors);
  }
  querySelector(selectors) {
    return all(this, selectors)[0] || null;
  }
  addEventListener(type, listener) {
    (this.listeners[type] ??= []).push(listener);
  }
  focus() {
    this.page.focus(this);
  }
  setPointerCapture() {}
  getContext() {
    return (this.paper ??= new Paper());
  }
  // only the canvas has a size: it fills the window, as the style of the page makes it
  get clientWidth() {
    return this.localName === 'canvas' ? this.page.width : 0;
  }
  get clientHeight() {
    return this.localName === 'canvas' ? this.page.height : 0;
  }
  getBoundingClientRect() {
    const [w, h] = [this.clientWidth, this.clientHeight];
    return { left: 0, top: 0, right: w, bottom: h, width: w, height: h, x: 0, y: 0 };
  }
}

// What the script sets on the style of an element. Setting cssText to '' takes it all away again
function style() {
  return Object.defineProperty({}, 'cssText', {
    get() {
      return Object.entries(this)
        .map(([k, v]) => `${k}: ${v}`)
        .join('; ');
    },
    set(text) {
      if (text !== '') throw new Error('the stand-in only empties cssText');
      for (const k of Object.keys(this)) delete this[k];
    },
  });
}

// The elements of HTML that have no end tag
const EMPTY = new Set('area base br col embed hr img input link meta source track wbr'.split(' '));
// The named characters that the markup uses, as "&amp;"
const ENTITY = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
// A text of the markup with its characters written out: "&amp;" is "&", "&#8212;" and "&#x2014;" are "—"
const decode = (s) =>
  s.replace(/&(#x[\da-f]+|#\d+|\w+);/gi, (written, e) => {
    if (e[0] !== '#') return ENTITY[e] ?? written;
    return String.fromCodePoint(e[1] === 'x' ? parseInt(e.slice(2), 16) : Number(e.slice(1)));
  });
// The body of index.html as elements: enough of HTML for the markup that page/story.py writes. The text
// of a script element stays as it is: the data block is JSON
function build(page, html) {
  const start = html.indexOf('<body');
  const body = html.slice(start, html.lastIndexOf('</body>'));
  // a comment, a start or end tag with its attributes, or a text
  const token = /<!--[\s\S]*?-->|<(\/?)([a-z][a-z0-9]*)((?:\s+[^\s=>]+(?:="[^"]*")?)*)\s*\/?>|[^<]+/gi;
  const open = [];
  let root = null;
  let found;
  while ((found = token.exec(body))) {
    const [text, close, tag, attributes] = found;
    const parent = open[open.length - 1];
    if (!tag) {
      if (parent && !text.startsWith('<!--')) parent.append(decode(text));
    } else if (close) {
      open.pop();
    } else {
      const e = new Element(page, tag.toLowerCase());
      for (const [, name, value] of attributes.matchAll(/([^\s=]+)(?:="([^"]*)")?/g)) {
        e.setAttribute(name, decode(value ?? ''));
      }
      if (parent) parent.append(e);
      else root = e;
      if (e.localName === 'script') {
        const end = body.indexOf('</script>', token.lastIndex);
        e.append(body.slice(token.lastIndex, end));
        token.lastIndex = end + '</script>'.length;
      } else if (!EMPTY.has(e.localName)) open.push(e);
    }
  }
  return root;
}

// ---------- the page

// Opens the page at a width and height, with or without reduced motion ("calm"), with the data of the
// test. The first frames tell the script the size of its canvas, as a browser does after its first
// layout. The font is there after the first frame; with lateFont it comes when the test calls
// fontArrives()
// with intro, the page stays on its intro; else it leaves it at once, as a click on "Start" before
// the first frame, so that the first frame starts the rain of chapter 1
function open(options = {}) {
  const { width = 1440, height = 900, calm = false, data: given = data(), lateFont = false } = options;
  const { intro = false } = options;
  const page = { width, height, now: 1000, asked: [], observers: [], resized: true, fonts: [], active: null };
  const body = build(page, markup);
  // whether the element is in the page, inside its body
  const inside = (e) => {
    while (e && e !== body) e = e.parentNode;
    return e === body;
  };
  const document = {
    body,
    listeners: {},
    get activeElement() {
      return inside(page.active) ? page.active : body; // an element that left the page has no focus any more
    },
    getElementById: (id) => body.elements().find((e) => e.id === id) || null,
    querySelectorAll: (selectors) => body.querySelectorAll(selectors),
    querySelector: (selectors) => body.querySelector(selectors),
    createElement: (tag) => new Element(page, tag),
    addEventListener: (type, listener) => (document.listeners[type] ??= []).push(listener),
    fonts: { ready: { then: (f) => page.fonts.push(f) } },
  };
  body.parentNode = document; // so that an event goes up from an element to the document
  document.getElementById('story-data').textContent = JSON.stringify(given);
  const canvas = document.getElementById('city');

  // an event goes from its element up to the document, as clicks, keys and focus do in a browser
  page.fire = (target, type, more = {}) => {
    const prevent = () => (event.defaultPrevented = true);
    const event = { type, target, defaultPrevented: false, preventDefault: prevent, ...more };
    for (let at = target; at; at = at.parentNode) for (const f of at.listeners?.[type] || []) f(event);
    return event;
  };
  page.focus = (element) => {
    if (document.activeElement === element) return;
    page.fire(document.activeElement, 'focusout');
    page.active = element;
    page.fire(element, 'focusin');
  };
  // the font has come: what the script asked to do then (fonts.ready.then) runs once
  const fontArrives = () => page.fonts.splice(0).forEach((f) => f());

  const window = vm.createContext({
    document,
    matchMedia: (query) => ({ matches: calm && query.includes('prefers-reduced-motion') }),
    performance: { now: () => page.now },
    requestAnimationFrame: (f) => page.asked.push(f), // the new length is the id: never 0
    ResizeObserver: class {
      constructor(f) {
        page.observers.push(f);
      }
      observe() {}
    },
    Path2D,
    devicePixelRatio: 2,
    get innerWidth() {
      return page.width;
    },
  });
  // The script runs as the body of a function made in the page's window, so that its names stay its
  // own; the return appended to it gives a getter for each name of NAMES
  const run = vm.runInContext('(code) => new Function(code)', window);
  const getters = NAMES.map((name) => `get ${name}() { return ${name}; }`).join(', ');
  const api = run(`${script}\nreturn { ${getters} };`)();
  for (const name of NAMES) {
    try {
      api[name];
    } catch (error) {
      const change = 'change NAMES in tests/story/browser.js and the tests that use it';
      throw new Error(`story.js has no "${name}" any more: ${change} (${error.message})`);
    }
  }
  if (!intro) api.start();

  // Runs `work`, one or more frames of the page, inside the page's window (as testWork), where Node can
  // stop a run that takes longer than LONGEST. The test then ends with an error
  const timed = new vm.Script('testWork()');
  const watched = (work) => {
    window.testWork = work;
    try {
      return timed.runInContext(window, { timeout: LONGEST });
    } catch (error) {
      if (error.code !== 'ERR_SCRIPT_EXECUTION_TIMEOUT') throw error;
      throw new Error(`the frames of the page ran for more than ${LONGEST / 1000} s: a loop that never ends`);
    }
  };
  // One frame: the frames the script asked for, then what a layout reports, then the font if it is
  // due. `at` is the time stamp of the frame. A browser can give a frame a stamp from before a click
  // that came in the same frame; the clock itself never goes back. A picture that never ends is
  // stopped where the canvas found it (EndlessLoop), and the test reads that in the canvas's `wrong`
  const oneFrame = (at = page.now + FRAME) => {
    page.now = Math.max(page.now, at);
    const asked = page.asked;
    page.asked = [];
    try {
      asked.forEach((f) => f(at));
    } catch (error) {
      if (!(error instanceof EndlessLoop)) throw error;
    }
    if (page.resized) {
      page.resized = false;
      page.observers.forEach((f) => f([]));
    }
    if (!lateFont) fontArrives();
  };
  // one frame, stamped `at`
  const step = (at) => watched(() => oneFrame(at));
  // frames, one every 16 ms, until the script asks for none or `ms` have passed. Gives how many ran
  const frames = (ms = Infinity) =>
    watched(() => {
      const end = page.now + ms;
      let n = 0;
      while ((page.asked.length || page.resized) && page.now < end && n < MOST) {
        oneFrame();
        n++;
      }
      return n;
    });

  return {
    api, // the names of NAMES inside the script
    document,
    $: (id) => document.getElementById(id), // the element with this id
    $$: (selectors) => body.querySelectorAll(selectors), // the elements that fit the selectors
    paper: canvas.getContext('2d'), // what the last frame drew on the canvas of the towers
    now: () => page.now, // the clock of the page, in milliseconds
    size: () => [page.width, page.height], // the window, in pixels
    step,
    frames,
    fontArrives,
    waiting: () => page.asked.length > 0, // whether the script has asked for another frame
    // what a visitor does: a click, a key on the element with the focus, a change of a list, a
    // pointer on the canvas ('pointerdown', 'pointermove' or 'pointerup') at x, y of the window (a
    // second finger has another id), and the wheel turned by deltaY pixels at x, y
    click: (element) => page.fire(element, 'click'),
    key: (key) => page.fire(document.activeElement, 'keydown', { key }),
    change: (element) => page.fire(element, 'change'),
    pointer: (type, x, y, id = 1) => page.fire(canvas, type, { clientX: x, clientY: y, pointerId: id }),
    wheel: (x, y, deltaY) => page.fire(canvas, 'wheel', { clientX: x, clientY: y, deltaY, deltaMode: 0 }),
    // the window gets another size, which the next frame reports to the script
    resize: (w, h) => {
      page.width = w;
      page.height = h;
      page.resized = true;
    },
  };
}

module.exports = { open, data, Paper };
