// The drawing of the start page: page/site/story.js on the fixed data of tests/story/data.json.
//
// It checks the sums, and the towers of every ranking at four sizes of window: each drawn as tall as its
// dollars, all on one baseline, the walls and the top of every block in shades of their own, every
// number and name on the page and on no other, every text inside the canvas. Then the newcomers in
// their months, opened towers with their amounts beside them, motion that ends, the towers at the back
// of chapter 4 that give their blocks away, the rounds of chapter 5, the switches of chapter 6 with the
// outline of each full tower, the towers of Explore, the seats and the windows of the city and every
// sentence. Last come the cases of spec 018, on variants of the data that the test makes.
// Each picture is drawn as the page draws it at rest, but without the page's loop;
// tests/story/test_page.js runs the loop.
//
// The cases and their expectations are those of the prototype's test.js, written for the same data.
// Run: node tests/story/test_drawing.js

'use strict';

const { open, data: freshData, Paper } = require('./browser.js');

// How many checks failed. check() prints each failure with its message, which says what is wrong
let failed = 0;
const check = (ok, what) => {
  if (!ok) {
    failed++;
    console.log('FAIL', what);
  }
};

// The dollars of a list of deals or of lines of a ranking, added up
const total = (list) => list.reduce((sum, x) => sum + x.usd, 0);
// The place of a company in data.companies, by its name
const named = (data, name) => data.companies.findIndex((c) => c.name === name);
// Names as the page joins them: "A", "A and B", "A, B and C"
const and = (names) => {
  if (names.length < 2) return names.join('');
  return names.slice(0, -1).join(', ') + ' and ' + names[names.length - 1];
};
// A sentence of chapterWords() as the page writes it: its lists of names joined as "A, B and C"
const line = (sentence) => (sentence ? sentence.map((x) => (Array.isArray(x) ? and(x) : x)).join('') : '');
// What chapterWords() gives for a chapter: its two sentences and its small line, each that there is,
// joined by " | "
const say = ([first, second, small]) => [line(first), line(second), small].filter(Boolean).join(' | ');
// The page with data that differ from data.json in what `change` does to them
const variant = (change) => {
  const d = freshData();
  change(d);
  return open({ data: d });
};
// Where the page is on its path, by the script's own names, and what the visitor has chosen when the
// page opens (its state): the same in every page
const opened = open().api;
const { CITY, RANKING, EXPLORE } = opened;
const START = { ...opened.state };

// ---------- what the canvas holds

// Whether a shape on the canvas was drawn through the points of a face (to a millionth of a pixel), and
// through no others
function drawnThrough(shape, face) {
  const points = face.flat();
  const near = (v, k) => Math.abs(v - points[k]) < 1e-6;
  return shape.points?.length === points.length && shape.points.every(near);
}
// The colour with which a face was filled: the shape drawn through the same points
const fillOf = (paper, face) => paper.shapes.find((s) => s.fill && drawnThrough(s, face))?.fill;
// Whether a face is a wall: a wall stands upright on the canvas, so its first and last point have the
// same x
const isWall = (face) => face[0][0] === face[3][0];
// The blocks of a tower, from the faces that drawChapter() and drawExplore() give for it: the walls of
// each block, then its top. The height of a wall is the height of its block. Gives each block as
// { faces, height } in pixels
function blocksOf(faces) {
  const blocks = [];
  let block = [];
  for (const face of faces) {
    block.push(face);
    if (!isWall(face)) {
      blocks.push({ faces: block, height: block[0][0][1] - block[0][3][1] });
      block = [];
    }
  }
  return blocks;
}
// Whether the point [x, y] of the canvas lies on a wall: between its two upright edges, and between its
// lower edge (from face[0] to face[1]) and its upper edge (from face[3] to face[2])
function onWall(face, [x, y]) {
  const [low0, low1, high1, high0] = face;
  const along = (x - low0[0]) / (low1[0] - low0[0]); // how far along the wall, from 0 to 1
  if (!(along > 0 && along < 1)) return false;
  const lower = low0[1] + (low1[1] - low0[1]) * along;
  const upper = high0[1] + (high1[1] - high0[1]) * along;
  return y < lower && y > upper;
}
// The points of the surface of a block (SKIN in story.js: the windows on its walls and the signs on its
// roof), each as [x, y]. brick() fills them in the tones of TONE right after the top of the block and
// its outline
function surfaceOf(paper, block, tones) {
  const top = block.faces.at(-1);
  const at = paper.shapes.findIndex((s) => s.fill && drawnThrough(s, top));
  const points = [];
  if (at < 0) return points;
  for (const shape of paper.shapes.slice(at + 2)) {
    if (!tones.includes(shape.fill)) break;
    for (let k = 0; k < shape.points.length; k += 2) points.push([shape.points[k], shape.points[k + 1]]);
  }
  return points;
}
// The lowest point of a tower on the canvas: the front corner of its foot
const footOf = (faces) => Math.max(...faces.flat().map((point) => point[1]));
// The left and the right end of a tower on the canvas
function sidesOf(faces) {
  const xs = faces.flat().map((point) => point[0]);
  return [Math.min(...xs), Math.max(...xs)];
}
// The left and the right end of a text on the canvas
function endsOf(text) {
  const left = text.align === 'center' ? text.x - text.w / 2 : text.x;
  return [left, left + text.w];
}
// How light a colour '#rrggbb' is: the sum of its red, green and blue
const lightness = (hex) => [1, 3, 5].reduce((sum, i) => sum + parseInt(hex.slice(i, i + 2), 16), 0);
// Whether a line is stroked over the tower with these faces at the height y of the canvas: a point of a
// stroked shape at y, between the left and the right end of the tower
function strokedAt(paper, faces, y) {
  const [left, right] = sidesOf(faces);
  return paper.shapes.some((shape) => {
    if (!shape.stroke) return false;
    for (let k = 0; k < shape.points.length; k += 2) {
      const [px, py] = [shape.points[k], shape.points[k + 1]];
      if (px >= left - 1e-6 && px <= right + 1e-6 && Math.abs(py - y) < 1e-6) return true;
    }
    return false;
  });
}

// One picture of a chapter at rest, drawn as the page draws it but without its loop: the camera for
// the chapter (cameraFor), the towers put in place by the timetable of planChapter, and with `after`
// that many milliseconds of the motion played (runTimetables, updateFlight). `chosen` is what the
// visitor chose, as in the page's state, and may add `was`, the chapter before (a ranking unless it
// says otherwise), and `cut`, the payers switched off in chapter 6. The shot is the script's own
// (shotOf). Three things the page's loop does are done here: the plan is what planInput() gives for
// this window; at rest, floatTowers() has lifted the opened tower by OPEN_LIFT units (OPEN_LIFT_CITY in
// chapter 1) and opened it (open 1), and opened every tower of chapter 5 once the flight is over;
// paint() has given the opened tower its deals (dealsOf). tests/story/test_page.js checks the lift that
// the page's loop gives. Gives the shot, the canvas of the towers and the faces of each tower
function picture(page, W, H, chosen, after) {
  const { api } = page;
  const { data } = api;
  const { was = RANKING, cut = [], ...choice } = chosen;
  const state = { ...START, ...choice };
  const camera = api.cameraFor(data, state, W, H, W > api.CARD_BESIDE);
  const row = api.rowOf(data, W, H, state.top, state.g, state.sel);
  const back = api.rowOf(data, W, H, state.top, 'ord'); // the row of chapter 4's towers at the back
  const plan = { ...row, back, H, u: camera.u, was, jump: !after };
  for (const c of data.companies) {
    c.lift = 0;
    c.open = 0;
  }
  data.cut = cut;
  api.planChapter(data, state, 0, plan);
  for (let t = 0; after && t <= after; t += 16) {
    api.runTimetables(data, t);
    if (data.fly) api.updateFlight(data, t, plan);
  }
  if (state.ch === RANKING && state.g === 'fund' && !data.fly) {
    for (const q of row.list) data.companies[q.i].open = 1;
  }
  if (state.sel !== null) {
    const c = data.companies[state.sel];
    c.lift = camera.u * (state.ch === RANKING ? api.OPEN_LIFT : api.OPEN_LIFT_CITY);
    c.open = 1;
    c.deals = api.dealsOf(data, state.g, state.sel);
  }
  const shot = api.shotOf(data, state, camera, W, H, after || 4000);
  const groundPaper = new Paper();
  api.ground(groundPaper, data, shot);
  const paper = new Paper();
  const hits = api.drawChapter(paper, data, shot);
  const wrong = [...groundPaper.wrong, ...paper.wrong];
  check(!wrong.length, `${W} ${state.g}: ${wrong[0]}`);
  return { shot, paper, hits };
}
// The faces of the tower of company i in a picture
const facesOf = (hits, i) => hits.find((hit) => hit.i === i)?.faces || [];

// Every text of a picture stands inside the canvas
function inside({ shot, paper }, at) {
  for (const text of paper.texts) {
    const [left, right] = endsOf(text);
    check(left >= 0 && right <= shot.W, `${at}: "${text.s}" leaves the canvas`);
  }
}

// Whether the marks a and b, a number or a name on the canvas, overlap. A mark has its middle at x and its
// baseline at y, w its width and h its height
function overlap(a, b) {
  const across = Math.abs(a.x - b.x) < (a.w + b.w) / 2;
  const upright = a.y - a.h < b.y && b.y - b.h < a.y;
  return across && upright;
}

// The towers of one ranking: each drawn as tall as its dollars and on the baseline, the walls and the
// top of each block in shades of their own, every number and name inside the page and on no other
// text, every text inside the canvas; the newcomers stand in their months, above the line of the months
function ranking(page, W, H, g, at = `${W} ${g}`) {
  const { data } = page.api;
  const drawn = picture(page, W, H, { ch: RANKING, g });
  const { shot, paper, hits } = drawn;
  const { row } = shot;
  const list = row.list;
  const towers = list.map((q) => data.companies[q.i]);
  if (list.length) {
    const baseline = (c) => (c.x + c.y).toFixed(6) + '|' + c.b.toFixed(6); // the line on which c stands
    const baselines = new Set(towers.map(baseline));
    check(baselines.size === 1, at + ': the towers do not stand on one baseline');
  }
  list.forEach((q, k) => {
    const c = towers[k];
    const faces = facesOf(hits, q.i);
    const blocks = blocksOf(faces);
    const height = blocks.reduce((sum, block) => sum + block.height, 0);
    check(Math.abs(c.a - q.usd) < 1e-9, `${at}: ${c.name} has other dollars than its line of the ranking`);
    const tall = Math.abs(height - q.usd * shot.zk) < 1e-6;
    check(tall, `${at}: ${c.name} is drawn ${height.toFixed(1)} px tall, not as tall as its dollars`);
    check(Math.abs(footOf(faces) - row.base) < 1e-6, `${at}: ${c.name} is drawn off the baseline`);
    for (const block of blocks) {
      const shades = new Set(block.faces.map((face) => fillOf(paper, face)));
      const n = block.faces.length;
      check(shades.size === n, `${at}: the walls and the top of ${c.name} are not ${n} shades of its colour`);
    }
  });
  const shown = data.companies.filter((c) => c.show > 0.02).length;
  check(shown === row.n, `${at}: ${shown} towers show instead of ${row.n}`);
  const numbers = shot.marks.filter((m) => m.text[0] === '$');
  check(numbers.length === row.n, at + ': a tower has no number');
  for (const c of towers) {
    const marks = shot.marks.filter((m) => data.companies[m.i] === c); // its number and its name
    check(marks.length >= 2, at + ': no name for ' + c.name);
  }
  shot.marks.forEach((a, k) => {
    check(a.x - a.w / 2 >= 0 && a.x + a.w / 2 <= W, `${at}: "${a.text}" leaves the page`);
    for (const b of shot.marks.slice(k + 1)) {
      check(!overlap(a, b), `${at}: "${a.text}" is written on "${b.text}"`);
    }
  });
  inside(drawn, at);
  if (g === 'new') {
    const names = shot.marks.filter((m) => m.text[0] !== '$');
    const lowest = Math.max(...names.map((m) => m.y));
    const below = (lowest - row.base).toFixed(0);
    const aboveTheMonths = lowest < row.base + row.axis - 1;
    check(aboveTheMonths, `${at}: a name stands ${below} px below the baseline, on the months`);
    list.forEach((q, k) => {
      const month = row.months.find((label) => label.month === q.day.slice(0, 7));
      const inMonth = row.at[k] > month.from && row.at[k] < month.to;
      const inOrder = !k || list[k - 1].day <= q.day; // after the newcomer before it
      check(inMonth && inOrder, at + ': ' + q.name + ' stands in the wrong month');
    });
  }
  return drawn;
}

// The sizes of window: a desktop, a laptop, a tablet and a phone
const SIZES = [
  [1440, 900],
  [1200, 609],
  [1024, 768],
  [390, 844],
];
const GREY = '#8d93a3'; // the colour of a company without one of the six layers
// Every ranking, and the first once more: so each is drawn after another one
const RANKINGS_AND_BACK = ['inv', 'ord', 'new', 'pay', 'fund', 'dep', 'inv'];
// Two companies of today's data that pay and receive less than $1 m, one to the other
const BRIGHTLINE = 'Brightline Interactive, Inc./NV';
const METRON = 'Metron, Inc.';

// ---------- the data of the committed page
{
  const page = open();
  const { api } = page;
  const { data } = api;

  // the numbers
  check(Math.abs(total(data.list) - data.total) < 0.01, 'the deals do not add up to the total');
  const listed = data.list.length;
  check(listed === data.deals, `the list holds ${listed} deals, the data say ${data.deals}`);
  const unranked = data.list.filter((l) => l.g !== 'inv' && l.g !== 'ord');
  const ranked = data.sum.inv + data.sum.ord;
  const addsUp = Math.abs(ranked + total(unranked) - data.total) < 0.01;
  check(addsUp, 'investments, orders and the rest do not add up to the total');

  // every ranking at four sizes, both ways and back
  for (const [W, H] of SIZES) {
    for (const g of RANKINGS_AND_BACK) ranking(page, W, H, g);
  }

  // who is new and who pays, counted again from the list of deals
  for (const q of data.rank.new) {
    const deals = data.list.filter((l) => l.r === q.i && (l.g === 'inv' || l.g === 'ord'));
    const addUp = Math.abs(total(deals) - q.usd) < 1e-4;
    const fromItsDay = deals.every((l) => l.day >= q.day); // no deal before its first day
    const inTime = q.day.slice(0, 7) >= data.new.since;
    const large = q.usd >= 1 && ['cloud', 'data-centres'].includes(q.f);
    const newcomer = addUp && fromItsDay && inTime && large;
    check(newcomer, q.name + ' is no newcomer of $1 bn or more in cloud or data centres');
  }
  check(Math.abs(total(data.rank.pay) - data.sum.ord) < 0.01, 'the payers do not add up to the orders');

  // an opened payer comes apart into its orders and stays below the sentence, which ends 60 px from
  // the top of the canvas, 90 px on a phone
  for (const name of ['OpenAI', 'Anthropic']) {
    for (const [W, H] of [SIZES[0], SIZES[1], SIZES[3]]) {
      const { shot } = picture(page, W, H, { ch: RANKING, g: 'pay', sel: named(data, name) });
      const top = Math.min(...shot.marks.map((m) => m.y - m.h));
      const sentenceEnds = W < 700 ? 90 : 60;
      check(top > sentenceEnds, `${W}: ${name} opened reaches up to ${top.toFixed(0)} px, into the sentence`);
    }
  }

  // a tower opens and closes
  const coreweave = named(data, 'CoreWeave');
  picture(page, 1440, 900, { ch: RANKING, g: 'ord', sel: coreweave });
  check(data.companies[coreweave].deals.length === 6, 'CoreWeave does not open into its 6 deals');
  picture(page, 1440, 900, { ch: RANKING, g: 'ord' });
  const closed = data.companies.every((c) => c.lift === 0 && c.open === 0);
  check(closed, 'a tower stays open after it was closed');

  // An opened tower comes apart into its deals, with their amounts beside it: on its right, or on its
  // left where the canvas would end. Opened at both ends of every row, at every size. Without a line of
  // months below the row it names its layer
  for (const [W, H] of SIZES) {
    for (const g of ['inv', 'ord', 'new', 'pay', 'dep']) {
      const row = api.rowOf(data, W, H, START.top, g);
      const several = row.list.filter((q) => api.dealsOf(data, g, q.i).length > 1); // more than one deal
      for (const q of new Set([several[0], several.at(-1)])) {
        if (!q) continue;
        const at = `${W} ${g}, ${q.name} opened`;
        const drawn = picture(page, W, H, { ch: RANKING, g, sel: q.i });
        const c = data.companies[q.i];
        const [left, right] = sidesOf(facesOf(drawn.hits, q.i));
        const amounts = drawn.paper.texts.filter((text) => text.align === 'left');
        const amountOf = (l) => (g === 'pay' ? `${l.to}  ` : '') + api.exact(l.usd); // a payer's: to whom
        const expected = c.deals.map(amountOf).sort();
        const written = amounts.map((text) => text.s).sort();
        const same = written.join(' | ') === expected.join(' | ');
        check(same, `${at}: the amounts beside it are not those of its deals`);
        for (const text of amounts) {
          const [from, to] = endsOf(text);
          check(to < left || from > right, `${at}: "${text.s}" is written on the tower, not beside it`);
        }
        inside(drawn, at);
        if (g !== 'new') {
          const layer = api.layerName(data, c.floor);
          const namesIt = drawn.paper.texts.some((text) => text.s === layer);
          check(namesIt, `${at}: it does not name its layer, ${layer}`);
        }
      }
    }
  }

  // the timetable of every chapter ends, and so does the flight of chapters 4 and 5
  const chapters = [
    { ch: RANKING, g: 'inv', was: CITY },
    { ch: RANKING, g: 'ord' },
    { ch: RANKING, g: 'new' },
    { ch: RANKING, g: 'pay' },
    { ch: RANKING, g: 'fund' },
    { ch: RANKING, g: 'dep' },
    { ch: CITY },
  ];
  for (const state of chapters) {
    const flies = state.g === 'pay' || state.g === 'fund';
    picture(page, 1440, 900, state, flies ? 5000 : 3000);
    check(!data.fly, `${state.g}: the flight does not end`);
    check(data.companies.every((c) => !c.tw.length), `${state.g}: the timetable does not end`);
  }

  // Chapter 4, 1.5 s into its flight: the towers of the orders stand at the back (they go there in 850
  // ms), and the first blocks have left them. Each holds its orders less the blocks that have left it,
  // so the top of its box stands that high above its place at the back. A tower of less than a pixel
  // is not drawn
  {
    const { shot, paper } = picture(page, 1440, 900, { ch: RANKING, g: 'pay' }, 1500);
    const { toScreen } = api.pen(new Paper(), shot);
    const flight = data.fly || { towers: [], blocks: [] };
    check(flight.towers.length > 0, 'chapter 4 at 1.5 s: no towers stand at the back');
    flight.towers.forEach((tower, k) => {
      const gone = flight.blocks.filter((block) => block.leaves === k && block.t0 <= shot.t);
      const z = (tower.usd - total(gone)) * shot.zk; // the height of its top, in pixels
      if (z < 1) return;
      const { x, y } = tower.to;
      const half = tower.b1; // its half width at the back
      const [x0, y0, x1, y1] = [x - half, y - half, x + half, y + half];
      const top = [toScreen(x0, y0, z), toScreen(x1, y0, z), toScreen(x1, y1, z), toScreen(x0, y1, z)];
      const tall = paper.shapes.some((s) => s.fill && drawnThrough(s, top));
      const whatIsLeft = `its orders less the ${gone.length} blocks that have left it`;
      check(tall, `chapter 4 at 1.5 s: ${tower.name} at the back is not as tall as ${whatIsLeft}`);
    });
  }

  // chapter 5: every round and every order counted again, and every investor of a round named beside it
  for (const q of data.rank.fund) {
    const deals = api.dealsOf(data, 'fund', q.i);
    check(Math.abs(total(deals) - q.usd) < 1e-6, `the rounds of ${q.name} do not add up to its dollars`);
    if (q.lab !== undefined) {
      const invests = data.list.some((l) => l.g === 'inv' && l.r === q.lab && l.who.includes(q.name));
      const ordersOfTheLab = deals.every((l) => l.p === q.lab && l.r === q.i);
      check(invests && ordersOfTheLab, q.name + ' is no investor with orders');
    }
  }
  const labs = data.rank.fund.filter((q) => q.lab === undefined);
  for (const [W, H] of SIZES.slice(0, 3)) {
    const { shot, paper } = picture(page, W, H, { ch: RANKING, g: 'fund' });
    const names = shot.marks.filter((m) => m.round).map((m) => m.text).join(' ');
    for (const q of labs) {
      const rounds = api.dealsOf(data, 'fund', q.i);
      for (const l of rounds) {
        check(names.includes(l.who), `${W}: the names of ${l.who} are not complete`);
        const amount = api.amountText(l);
        const beside = rounds.length < 2 || paper.texts.some((text) => text.s === amount);
        check(beside, `${W}: the round of ${amount} of ${q.name} has no amount beside it`);
      }
    }
  }
  // With less than 90 pixels for the names beside a lab they would stand one word per line and reach
  // the next tower, so only the amounts stand there, as on a phone: at 700 pixels the names would
  // have 88
  for (const [W, names] of [
    [700, false],
    [720, true],
  ]) {
    const { shot, paper } = picture(page, W, 800, { ch: RANKING, g: 'fund' });
    const written = shot.marks.some((m) => m.round);
    const wrong = names ? 'are missing' : 'stand in less than 90 px';
    check(written === names, `${W}: the names of the rounds ${wrong}`);
    for (const q of labs) {
      const rounds = api.dealsOf(data, 'fund', q.i);
      const amounts = rounds.map((l) => (names ? api.amountText(l) : api.exact(l.usd)));
      const all = rounds.length < 2 || amounts.every((s) => paper.texts.some((text) => text.s === s));
      check(all, `${W}: a round of ${q.name} has no amount beside it`);
    }
  }

  // Chapter 6: what is left of each tower when one or both payers are switched off, under the outline
  // of all its orders, and what the page says. story.js draws no outline over less than $50 m lost
  const NO_FORECAST = 'This subtracts agreed orders. It is no forecast.'; // the small line of chapter 6
  const CO_BUYER = 'SoftBank is co-buyer at SB Energy.'; // its end where OpenAI is switched off
  const without = {
    OpenAI: `Without OpenAI, SB Energy has no orders left here. | ${NO_FORECAST} ${CO_BUYER}`,
    Anthropic: `Without Anthropic, Broadcom and 8 more have no orders left here. | ${NO_FORECAST}`,
    'OpenAI,Anthropic':
      `Without both, SB Energy and 9 more have no orders left here. | ${NO_FORECAST} ${CO_BUYER}`,
  };
  for (const cut of [['OpenAI'], ['Anthropic'], ['OpenAI', 'Anthropic']]) {
    const { shot, paper, hits } = picture(page, 1200, 609, { ch: RANKING, g: 'dep', cut });
    const { row, zk } = shot;
    for (const q of row.list) {
      const c = data.companies[q.i];
      const orders = data.list.filter((l) => l.g === 'ord' && l.to === q.name);
      const left = total(orders.filter((l) => !cut.includes(l.by)));
      const keeps = Math.abs(c.a - left) < 1e-6;
      check(keeps, `without ${cut}: ${q.name} does not keep what is left of its orders`);
      const outlineOfAll = Math.abs(row.ghost[q.i] - q.usd) < 1e-9;
      check(outlineOfAll, `without ${cut}: the outline of ${q.name} is not that of all its orders`);
      if (q.usd - c.a > 0.05) {
        const top = row.base - q.usd * zk; // where the outline of all its orders ends on the canvas
        const drawn = strokedAt(paper, facesOf(hits, q.i), top);
        const what = 'lost orders, but no outline above it is as tall as all of them';
        check(drawn, `without ${cut}: ${q.name} ${what}`);
      }
    }
    const words = say(api.chapterWords(data, 'dep'));
    check(words === without[cut], `without ${cut}, wrong words: ${words}`);
  }
  data.cut = [];

  // the sentences of the chapters (the sentence | its small line), and those of Explore
  const words = {
    inv: 'Investors put most of their money into OpenAI and Anthropic.',
    ord: 'SB Energy and Oracle get the most orders.',
    new: [
      '6 of the 9 new names get most of their money from Anthropic.',
      'First seen here since July: cloud and data centre companies with $1 bn or more.',
    ],
    pay: [
      'OpenAI and Anthropic are behind 84% of all orders.',
      'What their own customers pay them is not in this data.',
    ],
    fund: [
      'Amazon and Microsoft put money into Anthropic, and Anthropic orders $157 bn from them.',
      'Their rounds bring up to $44 bn, $15 bn of it together with Nvidia.',
    ],
    dep: ['Switch OpenAI and Anthropic off and see which orders go.', NO_FORECAST],
  };
  for (const [g, parts] of Object.entries(words)) {
    const expected = [parts].flat().join(' | ');
    const got = say(api.chapterWords(data, g));
    check(got === expected, `wrong words of ${g}: ${got}`);
  }
  // [company (by its name), layer or country, on the map], the sentence of Explore
  const sentences = [
    [[null, null, false], 'SB Energy receives the most. OpenAI and SoftBank pay for all of it.'],
    [
      [null, null, true],
      '96% goes to companies in the United States. Almost all of it also comes from there.',
    ],
    [['SoftBank', null, false], 'SoftBank and others pay $122 bn. All of it goes to OpenAI.'],
    [['OpenAI', null, false], 'OpenAI receives $227 bn. SoftBank and others pay most of it.'],
    [['SB Energy', null, false], 'SB Energy receives $440 bn. OpenAI and SoftBank pay for all of it.'],
    [[null, { floor: 'money' }, false], 'Money pays $375 bn. The largest part of it goes to OpenAI.'],
    [
      [null, { country: 'Japan' }, true],
      'Companies in Japan and others pay $131 bn. Almost all of it goes to OpenAI.',
    ],
  ];
  for (const [[company, group, map], expected] of sentences) {
    const sel = company === null ? null : named(data, company);
    const got = api.exploreSentence(data, sel, group, map).join(' ');
    check(got === expected, `wrong sentence of ${JSON.stringify([company, group, map])}: ${got}`);
  }

  // spec 018, amendment 4: a sum that rounds to nothing is "less than $1 m", with its share of all of it
  const less = [
    [BRIGHTLINE, `${BRIGHTLINE} receives less than $1 m. ${METRON} pays for all of it.`],
    [METRON, `${METRON} pays less than $1 m. All of it goes to ${BRIGHTLINE}.`],
  ];
  for (const [name, expected] of less) {
    const got = api.exploreSentence(data, named(data, name), null, true).join(' ');
    check(got === expected, `wrong sentence of ${name}: ${got}`);
  }
}

// ---------- Explore (spec 020): a tower of its city looks as in chapter 1, one block in its colour, as
// tall as the same tower of chapter 1 at the same size of window. The switch "Pays" shows what a company
// pays instead, its largest as tall as the largest of what they receive. At rest no line of money is
// drawn; with a company opened its lines stand still, at most eight, each with an arrow
{
  const page = open();
  const { api } = page;
  const { data } = api;
  // a line of money: a path of 41 points in a colour, not the white lines of the storeys
  const arcsOf = (drawn) =>
    drawn.shapes.filter((shape) => shape.stroke && !shape.stroke.startsWith('rgba') && shape.points.length > 80);
  for (const [W, H] of [SIZES[0], SIZES[3]]) {
    const side = W > api.CARD_BESIDE;
    // where stepExplore() brings the towers of the city, and where chapter 1 has them
    for (const c of data.companies) Object.assign(c, { a: c.rec, p: 0, show: c.city, lift: 0, hop: 0, lab: 1 });
    const state = { ...START, ch: EXPLORE, g: 'dep', view: 'city' };
    const camera = api.cameraFor(data, state, W, H, side);
    const city = { ...START, ch: CITY };
    const cityCamera = api.cameraFor(data, city, W, H, side);
    const same = camera.zk === cityCamera.zk && camera.z === cityCamera.z;
    check(same, `${W} Explore: its city has another scale than chapter 1`);
    const paper = new Paper();
    const hits = api.drawExplore(paper, data, api.shotOf(data, state, camera, W, H, 4000));
    check(!paper.wrong.length, `${W} Explore: ${paper.wrong[0]}`);
    const chapterPaper = new Paper();
    const chapterHits = api.drawChapter(chapterPaper, data, api.shotOf(data, city, cityCamera, W, H, 4000));
    let compared = 0;
    for (const { i, faces } of hits) {
      const c = data.companies[i];
      const blocks = blocksOf(faces);
      const [chapterBlock] = blocksOf(facesOf(chapterHits, i));
      const [width, chapterWidth] = [sidesOf(faces), sidesOf(facesOf(chapterHits, i))].map(([l, r]) => r - l);
      const alike =
        blocks.length === 1 &&
        Math.abs(blocks[0].height - chapterBlock.height) < 1e-6 &&
        Math.abs(width - chapterWidth) < 1e-6 &&
        fillOf(paper, blocks[0].faces[0]) === fillOf(chapterPaper, chapterBlock.faces[0]);
      check(alike, `${W} Explore: the tower of ${c.name} does not look as in chapter 1`);
      compared++;
    }
    check(compared > 20, `${W} Explore: only ${compared} towers of the city compared with chapter 1`);
    // what they pay, in its own scale: the largest payer as tall as the largest receiver
    const paying = { ...state, measure: 'pay' };
    const payCamera = api.cameraFor(data, paying, W, H, side);
    const tallest = (measure, zk) => Math.max(...data.companies.map((c) => c[measure])) * zk;
    const equal = Math.abs(tallest('pay', payCamera.zk) - tallest('rec', camera.zk)) < 1e-6;
    check(equal, `${W} Explore: the largest payer is not as tall as the largest receiver`);
    check(arcsOf(paper).length === 0, `${W} Explore draws ${arcsOf(paper).length} lines of money at rest`);
    // a company opened: its lines, each with an arrow in its colour, the same at another time
    const payer = data.rank.pay[0].i;
    const drawAt = (t) => {
      const opened = new Paper();
      api.drawExplore(opened, data, api.shotOf(data, { ...state, sel: payer }, camera, W, H, t));
      return opened;
    };
    const opened = drawAt(4000);
    const lines = arcsOf(opened);
    check(lines.length > 0 && lines.length <= 8, `${W} Explore draws ${lines.length} lines of an opened company`);
    const arrows = opened.shapes.filter((s) => s.fill && s.points.length === 6 && lines.some((l) => l.stroke === s.fill));
    check(arrows.length === lines.length, `${W} Explore draws ${arrows.length} arrows for ${lines.length} lines`);
    const still = JSON.stringify(drawAt(9000).shapes) === JSON.stringify(opened.shapes);
    check(still, `${W} Explore: the lines of an opened company move`);
    const amounts = opened.texts.filter((text) => /^\$/.test(text.s));
    check(amounts.length > 0, `${W} Explore writes no dollars beside the lines of an opened company`);
  }
}

// ---------- the maps of Explore zoom and move (spec 020): the camera of the world map comes nearer by the
// zoom and looks at a point moved by the pan
{
  const { api } = open();
  const { data } = api;
  const world = { ...START, ch: EXPLORE, view: 'world' };
  const plain = api.cameraFor(data, world, 1440, 900, true);
  const zoomed = api.cameraFor(data, { ...world, zoom: 2.5, pan: { x: 1, y: -0.5 } }, 1440, 900, true);
  const near = Math.abs(zoomed.z - plain.z * 2.5) < 1e-9;
  const moved = Math.abs(zoomed.cx - plain.cx - 1) < 1e-9 && Math.abs(zoomed.cy - plain.cy + 0.5) < 1e-9;
  check(near && moved, 'the world map does not zoom and move with state.zoom and state.pan');
  const cityZoomed = api.cameraFor(data, { ...START, ch: EXPLORE, view: 'city', zoom: 3 }, 1440, 900, true);
  const city = api.cameraFor(data, { ...START, ch: EXPLORE, view: 'city' }, 1440, 900, true);
  check(cityZoomed.z === city.z, 'the city of Explore zooms like a map');
}

// ---------- the intro (spec 020): the filings stand in rows by their filing day, the oldest at the back,
// each as long as the filings read that day, with its marked tiles; all rows fit into the field. The first
// and the last day are written beside their rows
{
  const { api } = open({ intro: true });
  const { data } = api;
  const proof = data.proof;
  const { cell, across, rows } = api.introLayout(proof);
  const days = rows.map((row) => row.day).join(' ');
  check(days === proof.days.map(([day]) => day).join(' '), `the rows of the intro are not the days: ${days}`);
  const read = rows.reduce((sum, row) => sum + row.read, 0);
  check(read === proof.read, `the rows of the intro hold ${read} filings, not ${proof.read}`);
  rows.forEach((row, d) => {
    const before = rows[d - 1];
    const behind = !before || row.y0 >= before.y0 + before.lines * cell;
    check(behind, `the row of ${row.day} does not stand in front of the day before`);
    check(row.lines === Math.ceil(row.read / across), `the row of ${row.day} has ${row.lines} lines`);
    const marks = new Set(row.marks);
    const marked = marks.size === row.marked && row.marks.every((k) => k >= 0 && k < row.read);
    check(marked, `the row of ${row.day} does not mark ${row.marked} of its tiles`);
  });
  const last = rows.at(-1);
  check(last.y0 + last.lines * cell <= api.FIELD + 1e-9, 'the rows of the intro do not fit into the field');
  for (const [W, H] of [SIZES[0], SIZES[3]]) {
    const state = { ...START, ch: api.INTRO };
    const camera = api.cameraFor(data, state, W, H, W > api.CARD_BESIDE);
    data.intro = { t0: -1e9 };
    const paper = new Paper();
    const shot = api.shotOf(data, state, camera, W, H, 10000);
    api.drawChapter(paper, data, shot);
    const texts = paper.texts.map((text) => text.s);
    const lastDay = `16 Dec: ${last.read} filings`;
    check(texts.includes('1 Dec') && texts.includes(lastDay), `${W} intro: the days are not written: ${texts}`);
    inside({ shot, paper }, `${W} intro`);
  }
}

// ---------- the city of chapter 1: the first three towers of chips and of data centres take their seats
// in another order than the rest of their layer, set by hand in the prototype (ORDER in story.js). Each
// seat is the middle of the tower on the ground, in units
{
  const { data } = open().api;
  const SEATS = {
    Broadcom: '2.80, 0.98',
    Qualcomm: '0.98, 0.98',
    'Dell Technologies': '0.98, 2.80',
    'SB Energy': '7.38, 9.20',
    'Aligned Data Centers': '9.20, 7.38',
    'Riot Platforms': '7.38, 7.38',
  };
  for (const [name, expected] of Object.entries(SEATS)) {
    const seat = data.companies[named(data, name)].pos.city;
    const got = `${seat.x.toFixed(2)}, ${seat.y.toFixed(2)}`;
    check(got === expected, `the city: ${name} stands at ${got}, not in its seat at ${expected}`);
  }
}

// ---------- the windows of the city of chapter 1 at 1440 pixels (SKIN in story.js): a tower with windows
// has them on both walls that face the camera, and the tallest tower has them. At rest each tower of the
// city is one block
{
  const page = open();
  const { api } = page;
  const { paper, hits } = picture(page, 1440, 900, { ch: CITY });
  const towers = hits.map(({ i, faces }) => {
    const [block] = blocksOf(faces);
    const surface = surfaceOf(paper, block, api.TONE);
    const walls = block.faces.filter(isWall);
    const withWindows = walls.filter((wall) => surface.some((point) => onWall(wall, point)));
    return { name: api.data.companies[i].name, height: block.height, walls, withWindows };
  });
  for (const { name, walls, withWindows } of towers) {
    const oneWall = withWindows.length > 0 && withWindows.length < walls.length;
    check(!oneWall, `the city at 1440: ${name}: one wall facing the camera has no windows`);
  }
  const tallest = towers.reduce((a, b) => (b.height > a.height ? b : a));
  const noWindows = `the city at 1440: ${tallest.name}, the tallest tower, has no windows`;
  check(tallest.withWindows.length > 0, noWindows);
}

// ---------- spec 018: the cases that today's data do not hold

// A deal whose kind was not confirmed counts in the total, in no ranking and in no tower
{
  const page = variant((d) => (d.list.find((l) => l.g === 'guarantee').g = 'unstated'));
  const { data } = page.api;
  const unranked = data.list.filter((l) => l.g !== 'inv' && l.g !== 'ord');
  check(Math.abs(total(data.list) - data.total) < 0.01, 'unstated: the deals do not add up to the total');
  const addsUp = Math.abs(data.sum.inv + data.sum.ord + total(unranked) - data.total) < 0.01;
  check(addsUp, 'unstated: investments, orders and the rest do not add up to the total');
  const openai = named(data, 'OpenAI');
  picture(page, 1440, 900, { ch: RANKING, g: 'inv', sel: openai });
  const tower = data.companies[openai];
  const onlyInvestments = tower.deals.every((l) => l.g === 'inv');
  const asTall = Math.abs(tower.a - data.rank.inv[0].usd) < 1e-9; // as its line of the ranking
  check(onlyInvestments && asTall, 'unstated: the deal stands in a tower');
}

// A company without one of the six layers stands in a ranking in grey, never in the city, and says so
// when opened
{
  const page = variant((d) => {
    const c = d.companies.find((c) => c.name === 'Qualcomm');
    c.floor = 'unplaced';
    c.city = 0;
    for (const q of Object.values(d.rank).flat()) if (q.name === 'Qualcomm') q.f = 'unplaced';
    for (const l of d.list) if (l.to === 'Qualcomm') l.f = 'unplaced';
  });
  const { data } = page.api;
  const qualcomm = named(data, 'Qualcomm');
  const tower = data.companies[qualcomm];
  picture(page, 1440, 900, { ch: CITY });
  check(tower.show === 0, 'unplaced: Qualcomm stands in the city');
  for (const [W, H] of SIZES) ranking(page, W, H, 'ord', `unplaced ${W} ord`);
  const { paper } = picture(page, 1440, 900, { ch: RANKING, g: 'ord', sel: qualcomm });
  check(tower.show === 1 && tower.color === GREY, 'unplaced: Qualcomm is no grey tower');
  const says = paper.texts.some((t) => t.s === 'not on a layer yet');
  check(says, 'unplaced: the opened tower does not say "not on a layer yet"');
  const outside = page.api.layerName(data, 'outside');
  check(outside === 'outside the AI stack', 'outside: wrong name of its place: ' + outside);
}

// No newcomer at all: the months stand without towers, and the sentence says so
{
  const page = variant((d) => {
    d.new.in = [];
    d.said.new = { payer: '', most: 0, count: 0 };
  });
  const { data } = page.api;
  for (const [W, H] of SIZES) {
    const { paper } = ranking(page, W, H, 'new', `no newcomer ${W}`);
    const months = paper.texts.map((t) => t.s);
    const all = ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'].every((m) => months.includes(m));
    check(all, `no newcomer ${W}: the months are missing`);
  }
  picture(page, 1440, 900, { ch: RANKING, g: 'new' }, 3000);
  const ended = data.companies.every((c) => !c.tw.length && c.show === 0);
  check(ended, 'no newcomer: the timetable does not end');
  const expected = [
    'No new name got its first money here since July.',
    'First seen here since July: cloud and data centre companies with $1 bn or more.',
  ].join(' | ');
  const got = say(page.api.chapterWords(data, 'new'));
  check(got === expected, 'no newcomer, wrong words: ' + got);
}

// Less than $1 m from several payers, or to several receivers: the largest part, never a share of 0 by 0
{
  const page = variant((d) => {
    const deal = d.list.find((l) => l.to === BRIGHTLINE);
    d.list.push({ ...deal, by: 'Another payer', who: 'Another payer', p: -1, usd: 0.0001 });
    d.list.push({ ...deal, to: 'Another receiver', r: -1, usd: 0.0001 });
    d.deals += 2;
  });
  const { data } = page.api;
  // the sentence of Explore about a company, on the map
  const sentenceOf = (name) => page.api.exploreSentence(data, named(data, name), null, true).join(' ');
  const payers = sentenceOf(BRIGHTLINE);
  const expectedPayers = `${BRIGHTLINE} receives less than $1 m. ${METRON} pays the largest part.`;
  check(payers === expectedPayers, 'less, two payers, wrong sentence: ' + payers);
  const receivers = sentenceOf(METRON);
  const expectedReceivers = `${METRON} pays less than $1 m. The largest part of it goes to ${BRIGHTLINE}.`;
  check(receivers === expectedReceivers, 'less, two receivers, wrong sentence: ' + receivers);
}

// A round counted in "together" names more payers than the sentence: "and others"
{
  const more = variant((d) => (d.said.fund.more = true));
  const small = more.api.chapterWords(more.api.data, 'fund')[2];
  const expected = 'Their rounds bring up to $44 bn, $15 bn of it together with Nvidia and others.';
  check(small === expected, 'fund.more, wrong small line: ' + small);
  const others = variant((d) => Object.assign(d.said.fund, { more: true, others: [] }));
  const alone = others.api.chapterWords(others.api.data, 'fund')[2];
  const expectedAlone = 'Their rounds bring up to $44 bn, $15 bn of it together with others.';
  check(alone === expectedAlone, 'fund.more without others, wrong small line: ' + alone);
}

console.log(`${failed ? failed + ' failed' : 'drawing ok'}, ${process.uptime().toFixed(0)} s`);
process.exitCode = failed ? 1 : 0;
