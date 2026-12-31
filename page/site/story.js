// The story page of AI Money Wire, page/site/index.html: who pays for the AI boom, in six chapters
// and Explore.
//
// The page holds its data in one block of JSON (page/story_data.py says what each key means). This
// script draws them on one canvas and writes the words around it. The rankings, the sums and the
// numbers inside the sentences come with the data; here they only get their place, their colour and
// their words. It sends nothing and keeps nothing in the browser.
//
// The code is that of the prototype which Q approved on 2026-12-16 (spec 018): first what draws
// (its city.js), then what the visitor does (its ui.js). page/story.py writes the page around it.
// The timings (milliseconds) and the placements (pixels, shares of the window) are the
// prototype's, tuned by eye until the pictures looked as DESIGN.md describes them. A number without
// a name or a comment has no other reason; a number that must match another place has a name.
//
// Short names that stand on almost every line, said here once:
// - The keys of the data are those of page/story_data.py, and most are short.
//   A deal of data.list has g, its group ('inv', 'ord', or one that is not ranked: 'guarantee',
//   'takeover', 'lease', 'unstated'), usd, its dollars in billions, p and r, the places of its payer
//   and receiver in data.companies (-1: not there), by and to, their names, pf and f, their layers,
//   who, all its payers in one text, n, how many they are, ks, in a round of investors the places
//   of every company of data.companies that it names except its receiver, its payer among them
//   (empty in other deals), q, the word before its dollars ('up to', or none), day, its date, and
//   src and via, the address and the name of its source.
//   A link of data.links, the deals of one payer to one receiver summed, has p, r, usd and who.
//   prepare() adds from and to, its payer and its receiver as companies (a deal's to is a name).
//   A line of a ranking (data.rank) has name, i, the place of its company, f, its layer, and usd.
//   In chapter 5 the line of an investor also has lab, the place of the lab that orders from it;
//   in chapter 6 a line has lost, the dollars of its orders from each of the two labs, by the
//   lab's name (a lab that orders nothing from it is not there). A newcomer has day, the day of its
//   first money; one of data.new.out also has seen, the day since which it is in this data where
//   that is before the months of chapter 3, else empty.
//   A company, a layer and a country have rec and pay, the dollars received and paid, and tp and tr,
//   the largest payer and the largest receiver as [name, dollars]. A layer and a country have n,
//   the number of their companies. A company has id, its place in data.companies, floor, its layer,
//   city (1: it stands in the city), lon and lat (null: its head office is not known), country and
//   place, where its head office is, and open, the dollars agreed but not final (see open below).
// - A company is also its tower. prepare() gives it color, vol (rec + pay), pos, its places in the
//   city, on the world map and on the map of the United States (pos.city, pos.world, pos.near),
//   seat, its place among the towers of its layer in the city, and less, onePayer and oneReceiver
//   (see countPartners; a layer and a country get these three too). While it is drawn it
//   carries x and y, where it stands on the ground, b, half its width, a and p, the dollars it shows
//   as received and paid, show (0 to 1), how much of it is there, lift and hop, how high it floats
//   and jumps in pixels, vl, the speed of its lift, open (0 to 1), how far it stands apart into its
//   deals, deals, the blocks it then comes apart into, lab (0 to 1), how much of its name and number
//   shows, tw, its timetable, and at, when its first block falls in the rain of chapter 1. As a
//   tower, open overwrites the dollars agreed but not final of the data (startTowers, in prepare),
//   so the line of the card that would name them never shows; that goes to Q (contract of package
//   018, Step 5b).
// - The camera (cameraFor) has u, the pixels of one unit of the ground before the zoom, z, its zoom,
//   cx and cy, the point of the ground it looks at, ox and oy, where that point stands on the
//   canvas, ang, its turn, tilt, how flat the ground looks, m (0 to 1), how far the city has become
//   the world map, f (0 to 1), how much of the ground of the city shows, and zk, pixels per billion
//   dollars.
// - A shot is the camera of one frame with what that frame draws (shotOf() makes it): see there.
//   It also has cam, which holds cx, cy and z of the camera once more as x, y and z, the names
//   under which pen() and groundAt() read them.
// - state is what the visitor chose: see there.
// - In short functions c is a company, l a deal or a link, and q a line of a ranking. x alone is
//   what a sentence or a card is about: a company, a layer or a country. Beside y it is a place
//   across: x and y are a point on the ground, in its units, or on the canvas, in pixels.
// - W and H are the width and height of the canvas in pixels, $ the element of the page with an id.
// - Above the line "the page: what the visitor sees and does" every function gets what it needs of
//   data, state, W and H as parameters, W and H also inside a shot, so that the tests can call it
//   with data and a state of their own. Below that line they are the page's own, and its functions
//   read them directly.
//
// The tests in tests/story/ reach some of the functions by name: NAMES in tests/story/browser.js
// lists them, and changes with a new name here.

"use strict";

// The data of the page
const data = JSON.parse(document.getElementById('story-data').textContent);

// Where on its path the page is (state.ch): the city of chapter 1, a ranking of chapters 2 to 6
// (state.g says which one), or Explore. The stage gets its class c1, c2 or x from these values, and
// the tests read them
const CITY = 1;
const RANKING = 2;
const EXPLORE = 'x';
// Spec 019: the intro before chapter 1, and chapter 7, where the dollars come from and how they
// were checked
const INTRO = 0;
const PROOF = 7;

// ---------- the drawing: colours, surfaces and the plan of the city

// The colour of a layer as text: at least 4.5:1 on white
const TEXT = {
  '#ff5a36': '#ca4a31',
  '#2b66ff': '#2755d2',
  '#00b489': '#078469',
  '#ffbf1f': '#926e1f',
  '#7b3ff2': '#6736c8',
  '#e0489b': '#b83d82',
  '#8d93a3': '#717483',
};
// The colour of a company without one of the six layers
const GREY = '#8d93a3';

// The facade of every tower (DESIGN.md, "Shapes"): a band of glass along each row of a wall, which
// brick() draws only where it is large enough to be read. side(put) puts the shapes on one row of a
// wall: put(tone, from, to, low, high), with from and to along the wall and low and high within the
// row, each from 0 to 1, and the tone a place in TONE. The layer is told by the colour alone (spec
// 019)
const FACADE = {
  side: (put) => put(1, 0.1, 0.9, 0.3, 0.72),
};
// The three tones of a surface: light, faintly light, and dark
const TONE = ['rgba(255,255,255,.62)', 'rgba(255,255,255,.2)', 'rgba(20,16,31,.2)'];

// The city stands on a grid of 3 by 2 districts, one for each layer: its column, its row and its
// colour
const DISTRICT = {
  models: { column: 2, row: 0, color: '#ff5a36' },
  cloud: { column: 1, row: 0, color: '#2b66ff' },
  'data-centres': { column: 1, row: 1, color: '#00b489' },
  money: { column: 2, row: 1, color: '#ffbf1f' },
  chips: { column: 0, row: 0, color: '#7b3ff2' },
  power: { column: 0, row: 1, color: '#e0489b' },
};
const CELL = 6.4; // the side of a district, in units of the ground
const SLAB = 5.6; // the side of the slab of a district, so that a gap of 0.8 lies between two of them
const SLAB_HEIGHT = 0.16; // the height of a slab: 0.16 u pixels (u: see the camera, above)
const SIDE = 0.62; // half the width of a tower in the city
// The seats of a district, in the order of data.companies: a grid of 3 by 3, or of 2 by 2 for fewer
// than five towers. Some are set by hand so that tall towers do not hide each other
// (prototype/NOTES.md)
const NINE = [[0, 0], [1, 0], [0, 1], [2, 0], [0, 2], [1, 1], [2, 1], [1, 2], [2, 2]];
const FOUR = [[0, 0], [1, 0], [0, 1], [1, 1]];
const STOREY = 20; // one storey of a tower is 20 billion dollars
// Above this height, in pixels, a box gets no storey lines and no surface, so that the loops that
// draw them stay short. A height that is no number (NaN) gets none either
const TALL = 1e5;
const INK = '#17131f'; // the colour of the text

// The world map lies on the same ground. CX, CY is the middle of the city, and the map puts there
// the point at 8 degrees east and 24 degrees north. A degree is DEG units of the ground, a degree
// of latitude FLAT times that
const CX = CELL * 1.5 - 0.4;
const CY = CELL - 0.4;
const DEG = 1 / 15;
const FLAT = 1.25;
const LON0 = 8;
const LAT0 = 24;
// where a longitude and a latitude lie on the ground
const mapX = (lon) => CX + (lon - LON0) * DEG;
const mapY = (lat) => CY - (lat - LAT0) * DEG * FLAT;

// The red, green and blue of a colour '#rrggbb', each from 0 to 255
const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
// The colours mixed so far. A frame mixes thousands, most of them again. The key holds the share
// rounded to three digits, so two shares that differ only after that get the colour of the first
const mixed = {};
// The colour at share t of the way from colour a to colour b
function mix(a, b, t) {
  const key = a + b + t.toFixed(3);
  if (mixed[key]) return mixed[key];
  const from = rgb(a);
  const to = rgb(b);
  const channels = from.map((v, i) => Math.round(v + (to[i] - v) * t).toString(16).padStart(2, '0'));
  mixed[key] = '#' + channels.join('');
  return mixed[key];
}
// A deeper tone of colour c, darker by share t: each channel goes towards black, and those below
// the strongest one go a quarter further, so that the hue stays and a wall does not turn brown or
// grey (spec 019)
function deep(c, t) {
  const channels = rgb(c);
  const most = Math.max(...channels);
  const darker = (v) => Math.max(0, Math.min(255, Math.round(v * (1 - t) - (most - v) * t * 0.25)));
  return '#' + channels.map((v) => darker(v).toString(16).padStart(2, '0')).join('');
}
// A number from 0 to 1 that looks random but is always the same for the same a and b: so the
// companies of a spread stay where they are from one frame to the next
function fixedRandom(a, b) {
  const sine = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return sine - Math.floor(sine);
}
// Dollars in billions, short: "$2.29 tn", "$440 bn", "$4.7 bn", "$350 m"
function money(v) {
  if (v >= 1000) return '$' + (v / 1000).toFixed(2) + ' tn';
  if (v >= 100) return '$' + v.toFixed(0) + ' bn';
  if (v >= 1) return '$' + v.toFixed(1).replace(/\.0$/, '') + ' bn';
  if (v >= 0.001) return '$' + (v * 1000).toFixed(0) + ' m';
  return '$0';
}
// The data round the sum of a company or of a pair to $1 m, that of a layer or a country to $10 m,
// and what comes from abroad to $100 m. So a sum can be 0 although a partner paid it. The page then
// says that it is less than that step, never "$0" or "none"
const LESS = {
  company: 'less than $1 m',
  group: 'less than $10 m',
  abroad: 'less than $100 m',
};
// What a company, a layer or a country receives (side 'rec') or pays (side 'pay'). A sum of 0 with
// a partner (tp, the largest payer, or tr, the largest receiver) was rounded to nothing
function amount(x, side) {
  if (x[side]) return money(x[side]);
  const partner = side === 'rec' ? 'tp' : 'tr';
  if (x[partner]) return x.less;
  return 'none';
}
// The places of the towers on the world map: each near its head office, but at least `gap` from
// every other. Each of 260 rounds pushes apart every two towers that stand too close, then pulls
// each a little back home
function spread(companies, b, gap) {
  const points = companies.map((c) => ({ company: c, x: mapX(c.lon), y: mapY(c.lat) }));
  // a tiny shift, always the same, so that two towers in the same city can part at all
  points.forEach((point, i) => {
    point.homeX = point.x;
    point.homeY = point.y;
    point.x += (fixedRandom(i, 1) - 0.5) * 0.02;
    point.y += (fixedRandom(i, 2) - 0.5) * 0.02;
  });
  for (let round = 0; round < 260; round++) {
    for (let i = 0; i < points.length; i++) {
      for (let j = i + 1; j < points.length; j++) {
        const one = points[i];
        const other = points[j];
        const dx = other.x - one.x;
        const dy = other.y - one.y;
        const distance = Math.hypot(dx, dy) || 0.001;
        if (distance < gap) {
          const push = ((gap - distance) / distance) * 0.5;
          one.x -= dx * push;
          one.y -= dy * push;
          other.x += dx * push;
          other.y += dy * push;
        }
      }
    }
    for (const point of points) {
      point.x += (point.homeX - point.x) * 0.04;
      point.y += (point.homeY - point.y) * 0.04;
    }
  }
  return points.map((point) => ({ company: point.company, x: point.x, y: point.y, b }));
}

// Chapter 6: the orders of a company of data.rank.dep that go when the payers in `cut` are switched
// off
function lostOrders(q, cut) {
  let lost = 0;
  for (const payer of cut) lost += q.lost?.[payer] || 0;
  return lost;
}
// What is left of them. A rest below $1000 is the trace of a subtraction, and counts as nothing
function ordersLeft(q, cut) {
  const left = q.usd - lostOrders(q, cut);
  return left < 1e-6 ? 0 : left;
}

// Adds to the data what the drawing needs: a colour and places for each company, the partners of
// the deals and links, the cells and shapes of the world map
function prepare(data) {
  seatCompanies(data);
  placeOnMaps(data);
  startTowers(data);
  for (const l of data.links) {
    l.from = data.companies[l.p];
    l.to = data.companies[l.r];
  }
  countPartners(data);
  // The rankings come with the data, the newcomers under another name
  data.rank.new = data.new.in;
  // the payers that are switched off in chapter 6
  data.cut = [];
  // the scales of the towers, never 0: what a company receives, and in Explore also what it pays
  // (spec 020)
  data.most = {
    rec: Math.max(0, ...data.companies.map((c) => c.rec)) || 1,
    pay: Math.max(0, ...data.companies.map((c) => c.pay)) || 1,
  };
  mapLand(data);
}
// The colour and the volume of each company, and its seat in the city: the towers of a layer take
// the seats of its district in the order of data.companies
function seatCompanies(data) {
  const count = {}; // the towers of each layer in the city
  for (const c of data.companies) {
    if (c.city) count[c.floor] = (count[c.floor] || 0) + 1;
  }
  const seated = {}; // the towers of each layer seated so far
  // The first three seats of these two layers are taken in another order, also set by hand
  const ORDER = { chips: [1, 0, 2], 'data-centres': [2, 1, 0] };
  for (const c of data.companies) {
    const district = DISTRICT[c.floor];
    c.color = district ? district.color : GREY;
    c.vol = c.rec + c.pay;
    c.pos = {};
    c.tw = [];
    if (c.city) {
      // the tower is the k-th of its layer in the city, counted from 0
      const k = (seated[c.floor] ?? -1) + 1;
      seated[c.floor] = k;
      const few = count[c.floor] < 5;
      // which of the nine seats it takes: the k-th, or the one that ORDER sets for it
      const nine = (ORDER[c.floor] || [])[k] ?? k;
      const seat = few ? FOUR[k] : NINE[nine];
      // from the corner of the district to the middle of a seat
      const at = (n) => (few ? 1.6 + n * 2.4 : 0.98 + n * 1.82);
      c.seat = k;
      c.pos.city = {
        x: district.column * CELL + at(seat[0]),
        y: district.row * CELL + at(seat[1]),
        b: SIDE,
      };
    }
  }
}
// The places of the companies with a known head office on two maps of the world: all of it, and
// the United States from near
function placeOnMaps(data) {
  const onMap = data.companies.filter((c) => c.lon !== null);
  for (const point of spread(onMap, 0.12, 0.29)) point.company.pos.world = point;
  for (const point of spread(onMap, 0.07, 0.165)) point.company.pos.near = point;
}
// A tower starts where it stands in the city, else on the map, else in the middle, unseen
function startTowers(data) {
  for (const c of data.companies) {
    const place = c.pos.city || c.pos.world || { x: CX, y: CY };
    Object.assign(c, {
      x: place.x,
      y: place.y,
      b: c.city ? place.b : 0.001,
      show: c.city ? 1 : 0,
      lift: 0,
      vl: 0,
      hop: 0,
      open: 0,
      lab: 0,
      a: c.rec,
      p: 0,
    });
  }
}
// Whether a company, a layer or a country has one payer and one receiver, counted in the deals,
// not in the links: the links leave out a partner that data.companies does not hold (p or r -1).
// With them come the words for a sum that was rounded to 0 (less)
function countPartners(data) {
  // got and paid: whether a deal is one that x receives, and one that x pays
  const partners = (x, less, got, paid) => {
    const one = (of, who) => new Set(data.list.filter(of).map((l) => l[who])).size === 1;
    Object.assign(x, { less, onePayer: one(got, 'by'), oneReceiver: one(paid, 'to') });
  };
  data.companies.forEach((c, i) => {
    partners(c, LESS.company, (l) => l.r === i, (l) => l.p === i);
  });
  for (const layer of data.floors) {
    partners(layer, LESS.group, (l) => l.f === layer.id, (l) => l.pf === layer.id);
  }
  for (const country of data.countries) {
    // a company on the map with its head office in this country
    const here = (i) => i >= 0 && data.companies[i].lon !== null && data.companies[i].country === country.id;
    partners(country, LESS.group, (l) => here(l.r), (l) => here(l.p));
  }
}
// The land of the world map comes as runs of cells of 2 by 2 degrees: [row, column, how many]. Row
// 0 begins at 75 degrees north, column 0 at 180 degrees west. data.cell: the country of each cell,
// by row * 180 + column. data.paths: the shape of each country, drawn with a thin gap between the
// cells
function mapLand(data) {
  data.cell = {};
  for (const [name, runs] of Object.entries(data.land)) {
    for (const [row, column, length] of runs) {
      for (let i = 0; i < length; i++) data.cell[row * 180 + column + i] = name;
    }
  }
  data.paths = Object.entries(data.land).map(([name, runs]) => {
    const shape = new Path2D();
    for (const [row, column, length] of runs) {
      for (let i = 0; i < length; i++) {
        shape.rect(
          mapX(-180 + (column + i) * 2) + 0.006,
          mapY(75 - row * 2) + 0.008,
          2 * DEG - 0.012,
          2 * DEG * FLAT - 0.016,
        );
      }
    }
    return { name, shape };
  });
}
// The name of a country inside a sentence: "the United States", "the Netherlands", "the Cayman
// Islands"
const the = (name) => (/^United|^Nether|Islands$/.test(name) ? 'the ' + name : name);

// The layer or the country under the point px, py of the canvas, or null, as the shot of a frame
// sees the ground. It turns the drawing of the ground (pen, below) back, from the canvas to the
// ground (groundPoint)
function groundAt(data, shot, px, py) {
  // in the city, the top of the slabs stands above the ground
  const { x, y } = groundPoint(shot, px, py + (shot.m < 0.5 ? shot.u * SLAB_HEIGHT : 0));
  if (shot.m < 0.5) {
    for (const id in DISTRICT) {
      const left = DISTRICT[id].column * CELL;
      const top = DISTRICT[id].row * CELL;
      if (x >= left && x <= left + SLAB && y >= top && y <= top + SLAB) return { floor: id };
    }
    return null;
  }
  // the cell of the world map (data.cell, in prepare) and its country. '_' is the land of all other
  // countries
  const row = Math.floor((75 - LAT0 + (y - CY) / (DEG * FLAT)) / 2);
  const column = Math.floor((LON0 + (x - CX) / DEG + 180) / 2);
  const name = data.cell[row * 180 + column];
  return name && name !== '_' ? { country: name } : null;
}
// Whether a company belongs to an opened group: a layer ({floor}) or a country ({country})
const inGroup = (company, group) =>
  group.floor ? company.floor === group.floor : company.country === group.country;

// The tools to draw on `paper`, the 2D context of a canvas, as the camera of `shot` sees the
// ground. A point of the ground is x, y in units of the ground, with z in pixels above it
function pen(paper, shot) {
  const { ang, cam, tilt, u, ox, oy } = shot;
  const cos = Math.cos(ang);
  const sin = Math.sin(ang);
  const scale = u * cam.z; // pixels per unit of the ground
  // Where a point of the ground stands on the canvas: turned by the camera's angle, flattened by
  // its tilt
  const toScreen = (x, y, z = 0) => {
    const X = x - cam.x;
    const Y = y - cam.y;
    return [ox + (X * cos - Y * sin) * scale, oy + (X * sin + Y * cos) * scale * tilt - z];
  };
  // How far back a point stands: the far ones are drawn first
  const depth = (x, y) => x * sin + y * cos;
  // A path through the points of the canvas
  const trace = (points) => {
    points.forEach(([x, y], i) => {
      if (i) paper.lineTo(x, y);
      else paper.moveTo(x, y);
    });
  };
  // A closed shape through the points, filled and outlined where a colour is given
  const polygon = (points, fill, stroke, width) => {
    paper.beginPath();
    trace(points);
    paper.closePath();
    if (fill) {
      paper.fillStyle = fill;
      paper.fill();
    }
    if (stroke) {
      paper.strokeStyle = stroke;
      paper.lineWidth = width || 1;
      paper.stroke();
    }
  };
  // A box from x0, y0 to x1, y1 on the ground and from z0 to z1 above it: the walls that face the
  // camera and the top. A wall is darker the more it faces right, in steps of 1/20: a deeper tone of
  // `side`, or, where `side` is two colours [light, dark], a colour between them. `grid` is the
  // height of a storey, whose lines are drawn on the walls (0: none); where it is lower than 9
  // pixels, so that the lines would make stripes, only every fifth line is drawn: one for $100 bn.
  // Gives the faces, so that a click can find the box
  const box = (x0, y0, x1, y1, z0, z1, top, side, grid) => {
    const faces = [];
    // each wall: where it faces (nx, ny), and its lower edge
    const walls = [
      [1, 0, [[x1, y0], [x1, y1]]],
      [-1, 0, [[x0, y1], [x0, y0]]],
      [0, 1, [[x1, y1], [x0, y1]]],
      [0, -1, [[x0, y0], [x1, y0]]],
    ];
    for (const [nx, ny, edge] of walls) {
      if (nx * sin + ny * cos <= 0.001) continue; // it faces away
      const right = Math.round((nx * cos - ny * sin) * 20) / 20;
      const color = Array.isArray(side)
        ? mix(side[0], side[1], (1 + right) / 2)
        : deep(side, 0.1 + 0.2 * right);
      const face = [
        toScreen(...edge[0], z0),
        toScreen(...edge[1], z0),
        toScreen(...edge[1], z1),
        toScreen(...edge[0], z1),
      ];
      polygon(face, color, color, 0.6);
      faces.push(face);
      if (grid > 0 && z1 - z0 < TALL) {
        const step = grid < 9 ? grid * 5 : grid;
        paper.strokeStyle = grid < 9 ? 'rgba(255,255,255,.55)' : 'rgba(255,255,255,.22)';
        paper.lineWidth = grid < 9 ? 1.5 : 1;
        paper.beginPath();
        for (let z = z0 + step; z < z1 - 2; z += step) {
          paper.moveTo(...toScreen(...edge[0], z));
          paper.lineTo(...toScreen(...edge[1], z));
        }
        paper.stroke();
      }
    }
    const lid = [toScreen(x0, y0, z1), toScreen(x1, y0, z1), toScreen(x1, y1, z1), toScreen(x0, y1, z1)];
    polygon(lid, top, top, 0.6);
    faces.push(lid);
    return faces;
  };
  // The surface of the walls of a box from x0, y0 to x1, y1 on the ground and from z0 to z1 above
  // it, on those that face the camera, in rows of windows: for each row, rowHeight pixels high,
  // skin.side puts its shapes into `shapes`, by their tone. A wall seen too much from the side, or
  // narrower than 11 pixels on the canvas, gets none
  const wallSkin = (shapes, skin, x0, y0, x1, y1, z0, z1, rowHeight) => {
    // each wall: where it faces, and the two ends of its lower edge
    const walls = [
      [1, 0, [x1, y0], [x1, y1]],
      [-1, 0, [x0, y0], [x0, y1]],
      [0, 1, [x0, y1], [x1, y1]],
      [0, -1, [x0, y0], [x1, y0]],
    ];
    for (let k = 0; k < walls.length; k++) {
      const [nx, ny, from, to] = walls[k];
      if (nx * sin + ny * cos <= 0.12) continue; // it faces away, or is seen too much from the side
      // the two ends of its lower edge on the canvas, the left one first
      let start = toScreen(...from);
      let end = toScreen(...to);
      if (start[0] > end[0]) [start, end] = [end, start];
      const dx = end[0] - start[0];
      const dy = end[1] - start[1];
      if (dx < 11) continue;
      // each row that fits on the wall. A row may reach up to a pixel above the top of the wall, for
      // the rounding
      for (let i = 0; (i + 1) * rowHeight <= z1 - z0 + 1; i++) {
        const z = z0 + i * rowHeight;
        // a shape on this row of the wall, from t0 to t1 along it and from v0 to v1 up
        const put = (tone, t0, t1, v0, v1) =>
          shapes[tone].push([
            [start[0] + dx * t0, start[1] + dy * t0 - z - v0 * rowHeight],
            [start[0] + dx * t1, start[1] + dy * t1 - z - v0 * rowHeight],
            [start[0] + dx * t1, start[1] + dy * t1 - z - v1 * rowHeight],
            [start[0] + dx * t0, start[1] + dy * t0 - z - v1 * rowHeight],
          ]);
        skin.side(put, i, k);
      }
    }
  };
  // A box with the facade (FACADE) and a plain roof: a field behind a narrow edge. `storey` is the
  // height of a storey in pixels. The facade and the roof are left out where they would be too small
  // to be read
  const brick = (x0, y0, x1, y1, z0, z1, top, side, grid, storey) => {
    const faces = box(x0, y0, x1, y1, z0, z1, top, side, grid);
    const width = (x1 - x0) * scale * 0.7;
    if (width < 13 || !(z1 - z0 < TALL)) return faces;
    const shapes = [[], [], []]; // by their tone
    // a storey taller than 26 pixels gets rows of windows of about 14 pixels
    const rows = storey > 26 ? Math.round(storey / 14) : 1;
    const rowHeight = storey / rows;
    const half = (x1 - x0) / 2;
    const middleX = x0 + half;
    const middleY = y0 + half;
    // the walls get their surface where a row of windows is at least 9 pixels high
    if (rowHeight >= 9) wallSkin(shapes, FACADE, x0, y0, x1, y1, z0, z1, rowHeight);
    const corner = ([i, j]) => toScreen(middleX + i * half * 0.8, middleY + j * half * 0.8, z1);
    shapes[1].push([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(corner));
    // the dark tone first, then the light ones on it
    for (const tone of [2, 0, 1]) {
      if (!shapes[tone].length) continue;
      paper.beginPath();
      for (const points of shapes[tone]) {
        trace(points);
        paper.closePath();
      }
      paper.fillStyle = TONE[tone];
      paper.fill();
    }
    return faces;
  };
  return { toScreen, depth, polygon, box, brick, cos, sin, scale };
}

// The ground: in the city the slabs of the six layers with their names, plain (spec 019), on
// the world map the land. It has a canvas of its own, which drawFrame() draws again only when the
// camera or the opened group has changed, or the font has come
function ground(paper, data, shot) {
  const { m, u, tilt, grp } = shot;
  const { toScreen, depth, polygon, box, cos, sin, scale } = pen(paper, shot);
  const slab = u * SLAB_HEIGHT;
  if (m < 0.99 && shot.f > 0.01) {
    paper.globalAlpha = (1 - m) * shot.f;
    // the slabs, from the back to the front. Another layer than the opened one is grey
    const districts = Object.entries(DISTRICT)
      .map(([id, district]) => ({ id, district, z: depth(district.column * CELL, district.row * CELL) }))
      .sort((a, b) => a.z - b.z);
    for (const { id, district } of districts) {
      const x = district.column * CELL;
      const y = district.row * CELL;
      const color = grp && grp.floor && grp.floor !== id ? '#c3c7d1' : district.color;
      box(x, y, x + SLAB, y + SLAB, 0, slab, mix(color, '#ffffff', 0.86), mix(color, '#ffffff', 0.45));
    }
    // The names after all slabs, so that no slab covers one. A name lies flat on the ground, along
    // the edge of its slab that is in front, so that it reads from left to right
    for (const { id, district } of districts) {
      const x = district.column * CELL;
      const y = district.row * CELL;
      const name = data.floors.find((layer) => layer.id === id).name;
      const k = cos >= 0 ? 1 : -1;
      const at = toScreen(k > 0 ? x + 0.05 : x + SLAB - 0.05, k > 0 ? y + SLAB + 0.46 : y - 0.46);
      paper.save();
      // the text is written 46 pixels high and scaled to the ground: 0.46 of its units
      paper.transform(
        k * cos * scale / 100,
        k * sin * scale * tilt / 100,
        -k * sin * scale / 100,
        k * cos * scale * tilt / 100,
        at[0],
        at[1],
      );
      paper.fillStyle = INK;
      paper.font = '600 46px Inter,system-ui,sans-serif';
      paper.textAlign = 'left';
      paper.textBaseline = 'middle';
      paper.fillText(name, 0, 0);
      paper.restore();
    }
    paper.globalAlpha = 1;
  }
  if (m > 0.01) {
    paper.globalAlpha = m;
    const origin = toScreen(0, 0);
    // all countries, `dy` pixels lower, each in the colour that colorOf gives for its name
    const land = (dy, colorOf) => {
      for (const { name, shape } of data.paths) {
        paper.save();
        const [x, y] = origin;
        paper.transform(cos * scale, sin * scale * tilt, -sin * scale, cos * scale * tilt, x, y + dy);
        paper.fillStyle = colorOf(name);
        paper.fill(shape);
        paper.restore();
      }
    };
    const opened = (name) => grp && grp.country === name;
    // a country of its own; '_' is the land of every other country (OTHER_LAND in
    // page/story_data.py)
    const named = (name) => name !== '_';
    // the land stands on two layers below it, which give it its thickness. Each has a colour for the
    // opened country, one for a country of its own and one for the land of all other countries
    const below = (name) => (opened(name) ? '#8fa5d6' : named(name) ? '#b3bbd0' : '#d3d7e0');
    const surface = (name) => (opened(name) ? '#bccffb' : named(name) ? '#dde3f1' : '#eceef3');
    for (const dy of [6, 3]) land(dy, below);
    land(0, surface);
    paper.globalAlpha = 1;
  }
}
// The shadow of a tower of height h (pixels) on the ground at z0: longer for a taller tower, wider
// and paler the higher the tower floats
function shade(paper, shot, tower, h, z0) {
  const { toScreen, polygon } = pen(paper, shot);
  const scale = shot.u * shot.cam.z;
  // at most 2.1 half widths long, written as the prototype wrote it: 2.1 * b can differ in the last
  // digit. On the way to a ranking it shrinks with the slabs of the city, and is gone with them
  const length = Math.min(1.5 * tower.b * 1.4, (h / scale) * 0.45) * (shot.ch === RANKING ? shot.f : 1);
  const up = (tower.lift + tower.hop) / scale;
  const darkness = 0.1 * tower.show * (up > 0.1 ? 1.7 : 1);
  const half = tower.b * (1 + Math.min(0.35, up * 0.12));
  const { x, y } = tower;
  paper.globalAlpha = Math.max(0.25, 1 - up * 0.18);
  const outline = [
    toScreen(x - half, y - half, z0),
    toScreen(x + half + length * 0.5 + up * 0.4, y - half, z0),
    toScreen(x + half + length + up * 0.4, y + half, z0),
    toScreen(x + half + length + up * 0.4, y + half + length * 0.35, z0),
    toScreen(x - half, y + half + length * 0.2, z0),
  ];
  polygon(outline, `rgba(23,19,31,${darkness.toFixed(3)})`);
  paper.globalAlpha = 1;
}

// The font of every text on the canvas
const fontOf = (weight, size) => `${weight} ${size}px Inter,system-ui,sans-serif`;
// Sets that font on paper
function setFont(paper, weight, size) {
  paper.font = fontOf(weight, size);
}
// A text with a white edge, so that it can be read on a tower or a line
function write(paper, text, x, y, color, halo) {
  paper.strokeStyle = '#ffffff';
  paper.lineWidth = halo || 4;
  paper.strokeText(text, x, y);
  paper.fillStyle = color;
  paper.fillText(text, x, y);
}
// Whether two rectangles [left, top, width, height] overlap
const overlaps = (a, b) =>
  a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];

// Explore: the city or the world map with all towers, the lines of money between them, and the
// names. Gives the faces of each tower as { i, faces }, so that a click can find it
function drawExplore(paper, data, shot) {
  const { sel, grp, m, u, zk } = shot;
  const chosen = sel !== null || grp;
  const tools = pen(paper, shot);
  const lit = litTowers(data, shot);
  // What the steps below share. towers: those in sight, from the back to the front; roof: the
  // height of the top of each tower, in pixels; tags: the dollars beside the opened tower, [text,
  // x, y]; amounts: the dollars of the lines, [text, x, y, colour]
  const scene = {
    paper,
    data,
    shot,
    tools,
    chosen,
    inColour: (i) => !chosen || lit.has(i),
    z0: u * SLAB_HEIGHT * (1 - m),
    towers: data.companies
      .map((c, i) => ({ c, i, z: tools.depth(c.x, c.y) }))
      .filter((tower) => tower.c.show > 0.02)
      .sort((a, b) => a.z - b.z),
    roof: {},
    tags: [],
    amounts: [],
  };
  // as tall as the dollars it shows, never less than a sliver while it shows, as in chapter 1
  const height = (c) => Math.max(2.5, c.a * zk) * c.show;
  for (const { c } of scene.towers) shade(paper, shot, c, height(c), scene.z0);
  const hits = [];
  for (const { c, i } of scene.towers) hits.push({ i, faces: drawExploreTower(scene, c, i, height(c)) });
  drawLinks(scene);
  writeExploreNames(scene);
  return hits;
}
// The dollars that the towers of Explore show of company c: what it receives, or with the switch
// what it pays (spec 020)
const shownDollars = (c, measure) => (measure === 'pay' ? c.pay : c.rec);
// Whether link l belongs to the opened company or to the opened group of Explore; with nothing
// opened, every link does
function touches(l, shot) {
  if (shot.sel !== null) return l.p === shot.sel || l.r === shot.sel;
  if (shot.grp) return inGroup(l.from, shot.grp) || inGroup(l.to, shot.grp);
  return true;
}
// With something opened in Explore, only it and its partners keep their colour: the places of
// their towers. With nothing opened, none
function litTowers(data, shot) {
  const { sel, grp } = shot;
  const lit = new Set();
  if (sel !== null || grp) {
    if (sel !== null) lit.add(sel);
    else data.companies.forEach((c, i) => inGroup(c, grp) && lit.add(i));
    for (const l of data.links) {
      if (touches(l, shot)) {
        lit.add(l.p);
        lit.add(l.r);
      }
    }
  }
  return lit;
}
// One tower of Explore, h pixels tall, drawn as drawTower() draws one in chapter 1 (spec 020), and
// the outline of its top where it is opened or pointed at. Gives its faces
function drawExploreTower(scene, c, i, h) {
  const { shot, roof, tags } = scene;
  const { toScreen, polygon, brick } = scene.tools;
  const { sel, hov, u, zk, measure } = shot;
  const color = scene.inColour(i) ? c.color : '#c9ccd4';
  const corners = [c.x - c.b, c.y - c.b, c.x + c.b, c.y + c.b];
  const z = scene.z0 + c.lift + c.hop;
  const top = mix(color, '#ffffff', 0.18);
  const faces = brick(...corners, z, z + h, top, color, h > 7 ? STOREY * zk : 0, STOREY * zk);
  roof[i] = z + h;
  // the dollars beside the opened tower, once it is lifted high enough: right of its foot, of the
  // four corners of its foot on the canvas the one most to the right
  const dollars = shownDollars(c, measure);
  if (dollars && i === sel && c.lift > u * 0.45) {
    const [x0, y0, x1, y1] = corners;
    const feet = [toScreen(x0, y0)[0], toScreen(x1, y0)[0], toScreen(x1, y1)[0], toScreen(x0, y1)[0]];
    const word = measure === 'pay' ? 'pays' : 'receives';
    const y = toScreen(c.x, c.y, z + h / 2)[1];
    const text = word + ' ' + money(dollars);
    tags.push({ text, right: Math.max(...feet) + 9, left: Math.min(...feet) - 9, y });
  }
  if (i === sel || i === hov) {
    const [x0, y0, x1, y1] = corners;
    const r = z + h;
    const lid = [toScreen(x0, y0, r), toScreen(x1, y0, r), toScreen(x1, y1, r), toScreen(x0, y1, r)];
    polygon(lid, null, INK, 2.5);
  }
  return faces;
}
// The links of Explore as arcs from roof to roof that stand still (spec 020), the first link being
// the largest: thicker for more dollars, with an arrow where the money arrives, and its dollars
// near there, which writeExploreNames() writes where they cover nothing. At rest none: only those of
// the tower that is pointed at or opened, or of the opened group, the eight largest (spec 019). An
// arc stays below the sentence: its top is at most at shot.ceiling, in pixels from the top of the
// canvas
function drawLinks(scene) {
  const { paper, data, shot, roof } = scene;
  const { toScreen, polygon } = scene.tools;
  const { sel, hov, m, cam, grp, u } = shot;
  const largest = data.links[0]?.usd || 1;
  const ready = (l) => l.from.show > 0.9 && l.to.show > 0.9 && l.from.hop + l.to.hop < u * 0.5;
  const one = sel ?? hov ?? null; // the tower whose lines are drawn: the opened one, else the pointed one
  if (one === null && !grp) return;
  const mine = (l) => (one !== null ? l.p === one || l.r === one : touches(l, shot));
  const flows = data.links.filter((l) => ready(l) && mine(l)).slice(0, 8);
  for (const l of flows) {
    const A = l.from;
    const B = l.to;
    const distance = Math.hypot(A.x - B.x, A.y - B.y) * cam.z;
    const za = roof[l.p];
    const zb = roof[l.r];
    // the height of the arc above the line from roof to roof, at most up to the ceiling
    const middle = toScreen((A.x + B.x) / 2, (A.y + B.y) / 2, (za + zb) / 2)[1];
    const lift = Math.max(0, Math.min(u * (0.25 + distance * 0.1), middle - (shot.ceiling || 0)));
    // the point at share k of the arc: on the ground, and z pixels above it
    const along = (k) => [
      A.x + (B.x - A.x) * k,
      A.y + (B.y - A.y) * k,
      za + (zb - za) * k + 4 * lift * k * (1 - k),
    ];
    const width = 1.5 + 5 * Math.sqrt(l.usd / largest) * (1 - 0.35 * m);
    paper.beginPath();
    for (let k = 0; k <= 40; k++) {
      const point = toScreen(...along(k / 40));
      if (k) paper.lineTo(...point);
      else paper.moveTo(...point);
    }
    paper.strokeStyle = A.color;
    paper.globalAlpha = scene.chosen ? 0.8 : 0.5;
    paper.lineWidth = width;
    paper.stroke();
    // the arrow on the receiver's roof, pointing along the end of the arc: a triangle `size` pixels
    // long, its tip at the end
    const [tipX, tipY] = toScreen(...along(1));
    const [fromX, fromY] = toScreen(...along(0.95));
    const length = Math.hypot(tipX - fromX, tipY - fromY) || 1;
    const ax = (tipX - fromX) / length; // the direction of the arrow
    const ay = (tipY - fromY) / length;
    const size = 7 + width * 1.5;
    const baseX = tipX - ax * size;
    const baseY = tipY - ay * size;
    const wing = size * 0.55;
    const left = [baseX - ay * wing, baseY + ax * wing];
    const right = [baseX + ay * wing, baseY - ax * wing];
    polygon([[tipX, tipY], left, right], A.color);
    paper.globalAlpha = 1;
    // its dollars, three quarters of the way to the receiver
    const [x, y] = toScreen(...along(0.75));
    scene.amounts.push([l.usd ? money(l.usd) : LESS.company, x, y, A.color]);
  }
}
// The names above the towers of Explore: the opened and the pointed one first, then the largest. A
// name that would cover another is left out. With nothing opened only names of towers above a size
// (minName), and on the world map also those of $10 bn outside the United States. Then the dollars
// beside the opened tower, right of it, or left where the canvas ends (spec 020), and those of the
// lines, each where it covers nothing
function writeExploreNames(scene) {
  const { paper, shot, towers, roof, tags } = scene;
  const { toScreen } = scene.tools;
  const { W, sel, hov, m, cam, tilt, u, near, fs, measure } = shot;
  const scale = u * cam.z;
  const used = []; // the rectangles taken so far, [left, top, width, height]
  paper.font = fontOf(700, fs + 1);
  for (const tag of tags) {
    tag.w = paper.measureText(tag.text).width;
    tag.x = tag.right + tag.w > W - 4 ? tag.left - tag.w : tag.right;
    used.push([tag.x - 2, tag.y - fs, tag.w + 4, fs * 2]);
  }
  paper.textAlign = 'center';
  paper.textBaseline = 'alphabetic';
  paper.lineJoin = 'round';
  const order = towers
    .slice()
    .sort((a, b) => (b.i === sel) - (a.i === sel) || (b.i === hov) - (a.i === hov) || b.c.vol - a.c.vol);
  for (const { c, i } of order) {
    const strong = i === sel || i === hov;
    const dollars = shownDollars(c, measure);
    const named = scene.chosen
      ? scene.inColour(i) && (sel !== null || c.vol > 0.5)
      : dollars >= shot.minName || (m > 0.5 && !near && c.country !== 'United States' && dollars >= 10);
    if (c.show < 0.6 || !(strong || named)) continue;
    const point = toScreen(c.x, c.y, roof[i]); // the middle of its roof
    if (point[0] < 0 || point[0] > W) continue;
    paper.font = fontOf(strong ? 700 : 600, fs);
    const w = paper.measureText(c.name).width;
    // above the near corner of the roof: 1.4 half widths here, ROOT in chapter 1, as the
    // prototype has them; the two differ by less than a pixel
    const y = point[1] - scale * c.b * tilt * 1.4 - 7;
    const place = [point[0] - w / 2 - 4, y - fs, w + 8, fs + 6];
    if (!strong && used.some((taken) => overlaps(place, taken))) continue;
    used.push(place);
    write(paper, c.name, point[0], y, INK);
  }
  paper.textBaseline = 'middle';
  paper.font = fontOf(700, fs - 1);
  for (const [text, x, y, color] of scene.amounts) {
    const w = paper.measureText(text).width;
    const place = [x - w / 2 - 4, y - fs / 2 - 3, w + 8, fs + 6];
    const outside = place[0] < 0 || place[0] + place[2] > W;
    if (outside || used.some((taken) => overlaps(place, taken))) continue;
    used.push(place);
    write(paper, text, x, y, TEXT[color] || INK);
  }
  paper.textAlign = 'left';
  paper.font = fontOf(700, fs + 1);
  for (const { text, x, y } of tags) write(paper, text, x, y, INK, 5);
}
// ---------- the sentences of Explore

// The word for a share: all of it (above 99.9 %), almost all (above 90 %), most (above half), else
// the largest part
function shareWord(share, words) {
  if (share > 0.999) return words[0];
  if (share > 0.9) return words[1];
  if (share > 0.5) return words[2];
  return words[3];
}
// Whether a name stands for several payers ("A and others"), and the verb that goes with it
const plural = (name) => / and /.test(name);
const pays = (name) => (plural(name) ? 'pay' : 'pays');
// The share of the largest partner. A sum that was rounded to 0 has no share: there it is all of it
// if nobody else is in it
function shareOf(part, all, only) {
  if (all) return part / all;
  return only ? 1 : 0;
}
// "Y pays for all of it.": who pays the most of what x receives
function whoPays(x) {
  if (!x.tp) return '';
  const [payer, dollars] = x.tp;
  const words = ['for all of it', 'almost all of it', 'most of it', 'the largest part'];
  return `${payer} ${pays(payer)} ${shareWord(shareOf(dollars, x.rec, x.onePayer), words)}.`;
}
// "Most of it goes to Y.": who receives the most of what x pays
function whereItGoes(x) {
  if (!x.tr) return '';
  const [receiver, dollars] = x.tr;
  const words = ['All', 'Almost all', 'Most', 'The largest part'];
  // A receiver whose name ends in a full stop, such as one with "Inc.", gets a second one here.
  // endSentence() would avoid it, but that changes what the page writes, so it goes to Q (contract
  // of package 018, Step 5b)
  return `${shareWord(shareOf(dollars, x.pay, x.oneReceiver), words)} of it goes to ${receiver}.`;
}
// The two sentences of a layer: what it receives, or what it pays where it receives less
function aboutLayer(x) {
  // no payer and no receiver: no company of the layer has a deal
  if (!x.tp && !x.tr) return [`${x.name}: no final deal in dollars yet.`, ''];
  // About what it receives: when it has a payer and receives at least as much as it pays, also
  // when both round to 0 ("less than $10 m"). Or when it receives something while none of its
  // companies has dollars (n 0): page/story_data.py cannot give that today, because its n counts
  // the companies with dollars. It is the prototype's code, and it stays (contract of package 018,
  // Step 5c)
  if ((x.tp && x.rec >= x.pay) || (!x.n && x.rec)) {
    return [`${x.name} receives ${amount(x, 'rec')}.`, whoPays(x)];
  }
  // about what it pays: when it pays more than it receives, or has no payer
  return [`${x.name} pays ${amount(x, 'pay')}.`, whereItGoes(x)];
}
// The payer that the sentence of company i names. A round stands at its first name, so the sentence
// names the others too
function payerName(data, i) {
  const round = data.links.find((l) => l.p === i && plural(l.who));
  return round ? round.who : data.companies[i].name;
}
// A country of the data, or an empty one
const countryOf = (data, name) =>
  data.countries.find((x) => x.id === name) || { id: name, name, rec: 0, pay: 0, tp: null, tr: null, n: 0 };
// The name of a layer. A ranking can hold a company without one of the six layers
function layerName(data, f) {
  const layer = data.floors.find((floor) => floor.id === f);
  return layer?.name || (f === 'outside' ? 'outside the AI stack' : 'not on a layer yet');
}

// The two sentences of Explore: of the opened company sel, of the opened layer or country, of the
// world map, or of the whole city, which names who receives the most, or who pays the most where
// the towers show what is paid (measure 'pay', spec 020)
function exploreSentence(data, sel, grp, world, measure) {
  if (sel !== null) {
    const c = data.companies[sel];
    // About what it receives: when it receives anything; when it has a payer and both what it
    // receives and what it pays round to 0 ("less than $1 m"); and when it pays nobody (no tr),
    // which after the two cases before means that it has no partner at all ("none")
    if (c.rec || (c.tp && !c.pay) || !c.tr) return [`${c.name} receives ${amount(c, 'rec')}.`, whoPays(c)];
    // About what it pays: it receives nothing that rounds above 0, and it pays someone. A round of
    // several payers stands at its first name, so the sentence names them all (payerName)
    const payer = payerName(data, sel);
    return [`${payer} ${pays(payer)} ${amount(c, 'pay')}.`, whereItGoes(c)];
  }
  if (grp && grp.floor) return aboutLayer(data.floors.find((layer) => layer.id === grp.floor));
  if (grp) {
    const x = countryOf(data, grp.country);
    // a round of several payers from there stands at its first name, so others pay with them
    const others = x.pay > x.rec && data.links.some((l) => l.from.country === x.id && plural(l.who));
    const who = 'Companies in ' + the(x.name) + (others ? ' and others' : '');
    // no payer and no receiver: no company on the map has its head office there (countryOf), or
    // none of them has a deal
    if (!x.tp && !x.tr) return [`No company in ${the(x.name)} is on the map.`, ''];
    // about what they receive: when they have a payer and receive at least as much as they pay,
    // also when both round to 0 ("less than $10 m")
    if (x.tp && x.rec >= x.pay) return [`${who} receive ${amount(x, 'rec')}.`, whoPays(x)];
    // about what they pay: when they pay more than they receive, or have no payer
    return [`${who} pay ${amount(x, 'pay')}.`, whereItGoes(x)];
  }
  if (world) {
    const x = countryOf(data, data.said.world.country);
    if (!x.rec) return ['No head office is known yet.', ''];
    const word = shareWord(x.pay / data.total, ['All', 'Almost all', 'Most', 'The largest part']);
    const share = `${data.said.world.share}% goes to companies in ${the(x.name)}.`;
    return [share, `${word} of it also comes from there.`];
  }
  if (!data.companies.length) return ['No final deal in dollars yet.', ''];
  // the company that receives or pays the most; of two that are equal, the first
  if (measure === 'pay') {
    const payer = data.companies.reduce((a, b) => (b.pay > a.pay ? b : a));
    return [`${payer.name} ${pays(payer.name)} the most.`, whereItGoes(payer)];
  }
  const top = data.companies.reduce((a, b) => (b.rec > a.rec ? b : a));
  return [top.name + ' receives the most.', whoPays(top)];
}

// ---------- Explore: every tower moves towards where it wants to be

// Where a tower wants to be: in the city, on the world map, or on the map of the United States
// (near). A tower without a place there sinks where it stands. On a map that is zoomed in a tower
// grows less than the land, so that it stays slender: with the root of the zoom (spec 020)
function targetOf(c, goal) {
  const place = goal.world ? (goal.near ? c.pos.near : c.pos.world) : c.pos.city;
  if (!place) return { x: c.x, y: c.y, b: c.b, show: 0 };
  return { ...place, b: goal.world ? place.b / Math.sqrt(goal.zoom || 1) : place.b, show: 1 };
}
// One step of dt seconds of the spring that lifts a tower to the height `want`, in pixels. It rests
// once it is close enough and slow enough. True while it moves
function spring(c, want, dt) {
  c.vl += ((want - c.lift) * 170 - c.vl * 15) * dt;
  c.lift = Math.max(0, c.lift + c.vl * dt);
  if (Math.abs(c.lift - want) < 0.3 && Math.abs(c.vl) < 3) {
    c.lift = want;
    c.vl = 0;
  }
  return c.lift !== want;
}
// One step of dt seconds of all towers of Explore. goal: the view (world, near), the zoom of the
// map, what the towers show (measure), what is opened or pointed at (sel, hov, grp), calm (reduced
// motion: at once) and pace, how fast the towers go. True while a tower is still on its way
function stepExplore(data, goal, dt, u) {
  const share = 1 - Math.exp(-dt * goal.pace); // the share of the rest of the way that this step goes
  let moving = false;
  data.companies.forEach((c, i) => {
    const place = targetOf(c, goal);
    // a tower that comes into sight starts at its place
    if (place.show && c.show < 0.02) {
      c.x = place.x;
      c.y = place.y;
      c.b = place.b;
    }
    const dollars = shownDollars(c, goal.measure);
    const far = Math.hypot(place.x - c.x, place.y - c.y);
    const rest = far + Math.abs(place.b - c.b) + Math.abs(place.show - c.show) + Math.abs(dollars - c.a);
    if (rest > 1e-3 || c.hop > 0.01) moving = true;
    c.x += (place.x - c.x) * share;
    c.y += (place.y - c.y) * share;
    c.b += (place.b - c.b) * share;
    c.show += (place.show - c.show) * share;
    c.a += (dollars - c.a) * share;
    // a tower that has far to go jumps on its way
    const hop = goal.near || goal.calm ? 0 : Math.min(u * 2.2, far * u * 0.42);
    c.hop += (hop - c.hop) * Math.min(1, dt * 9);
    // how high it floats, in units u: the opened tower highest, the one under the pointer and an
    // opened group less
    let want = 0;
    if (i === goal.sel) want = 0.95;
    else if (goal.sel !== null && i === goal.hov) want = 0.22;
    else if (i === goal.hov) want = 0.3;
    else if (goal.grp && inGroup(c, goal.grp)) want = 0.3;
    want *= u;
    if (goal.calm) {
      c.lift = want;
      c.vl = 0;
    } else if (spring(c, want, dt)) {
      moving = true;
    }
  });
  return moving;
}

// ---------- the camera: where it wants to be for a chapter or a view

// Below this width the page is laid out for a phone, as its style is below 700 pixels
const PHONE = 700;
// Above this width of the window the card of Explore stands beside the map, as the style has it
// above its breakpoint of 980 pixels (page/story.py)
const CARD_BESIDE = 980;
// The room of the card of Explore beside the map, in pixels from the left edge of the window: the
// card is 300 pixels wide and stands at most 44 pixels from the left (aside in page/story.py, with
// width: 300px and left: clamp(16px, 3vw, 44px))
const CARD_ROOM = 344;
// A ranking is seen from 45 degrees with a tilt of 0.3, and its towers stand on a diagonal of the
// ground, where x + y is the same for all, so that they share one baseline (DESIGN.md). One step of
// 1 along x and -1 along y is ROOT units of the ground across the canvas
const ROOT = Math.SQRT2;
const TILT = 0.3;

// The lines of ranking g that stand in its row, at most n
function rowCompanies(data, g, n) {
  if (g === 'new') {
    // the n newcomers with the most dollars, from the earliest to the latest
    const largest = data.rank.new.slice().sort((a, b) => b.usd - a.usd).slice(0, n);
    return largest.sort((a, b) => (a.day < b.day ? -1 : a.day > b.day ? 1 : b.usd - a.usd));
  }
  // the data order rank.dep by the orders of the two labs (lab_orders in page/story_data.py); its
  // first n stand in the row by all their orders
  if (g === 'dep') return data.rank.dep.slice(0, n).sort((a, b) => b.usd - a.usd);
  if (g === 'fund') return data.rank.fund;
  return data.rank[g].slice(0, n);
}

// What the opened tower of company i in ranking g comes apart into, the top block first: its deals,
// and for a payer its orders summed by receiver
function dealsOf(data, g, i) {
  if (g === 'fund') {
    const line = data.rank.fund.find((q) => q.i === i);
    // an investor that also gets orders from a lab: those orders
    if (line && line.lab !== undefined) {
      return data.list.filter((l) => l.g === 'ord' && l.p === line.lab && l.r === i);
    }
    // a lab: its rounds, the newest on top. A round in which an investor puts money that also gets
    // orders from this lab has the colour and the surface of that investor
    const backsThisLab = (k) => data.rank.fund.some((q) => q.lab === i && q.i === k);
    // The order of the days never gives 0, so rounds of the same day keep no order of their own:
    // they stand as the sort meets them, as in the prototype. Another rule could change the picture,
    // so this goes to Q (contract of package 018, Step 5b)
    const rounds = data.list
      .filter((l) => l.g === 'inv' && l.r === i)
      .sort((a, b) => (a.day < b.day ? 1 : -1));
    return rounds.map((l) => {
      const backer = data.companies[l.ks.find(backsThisLab)];
      return backer ? { ...l, tone: backer.color } : { ...l };
    });
  }
  // its deals; in chapter 6 without the orders of the payers that are switched off
  let belongs;
  if (g === 'pay') belongs = (l) => l.g === 'ord' && l.p === i;
  else if (g === 'dep') belongs = (l) => l.g === 'ord' && l.r === i && !data.cut.includes(l.by);
  else if (g === 'new') belongs = (l) => (l.g === 'inv' || l.g === 'ord') && l.r === i;
  else belongs = (l) => l.g === g && l.r === i;
  const deals = data.list.filter(belongs);
  if (g !== 'pay') return deals;
  const byReceiver = {};
  for (const l of deals) {
    byReceiver[l.to] ??= { to: l.to, usd: 0 };
    byReceiver[l.to].usd += l.usd;
  }
  return Object.values(byReceiver).sort((a, b) => b.usd - a.usd);
}
// The dollars that a tower of ranking g stands for: in chapter 6 what is left without the payers
// switched off
const worth = (data, g, q) => (g === 'dep' ? ordersLeft(q, data.cut) : q.usd);
// The words of a text in lines of at most n characters; a longer word stands on a line of its own
function wrap(text, n) {
  const lines = [''];
  for (const word of text.split(' ')) {
    const last = lines[lines.length - 1];
    if (last && (last + ' ' + word).length > n) lines.push(word);
    else lines[lines.length - 1] = last ? last + ' ' + word : word;
  }
  return lines;
}
// The gap between two deals of an opened tower, of a and b pixels, so that their amounts stay
// readable
const gapOf = (a, b, fs) => Math.max(8, fs + 6 - (a + b) / 2);
// The same for two rounds of chapter 5 with linesA and linesB lines of names
const roundGap = (a, b, linesA, linesB, fs) =>
  Math.max(8, ((linesA + linesB) / 2) * (fs + 3) + 5 - (a + b) / 2);

// On a desktop the room kept free above the tallest tower of a ranking with its number, in pixels.
// On a phone the sentence stands there, and the room is state.top
const ROOM_ABOVE = 96;

// The row of ranking g in a canvas of W by H pixels: its towers (list) and their places (at, in
// pixels from the middle), the scale (zk, pixels per billion dollars), the baseline (base) and the
// labels on the line below it (months). `top` is the room that the sentence takes above the towers
// on a phone; `sel` an opened tower, which may make the scale smaller. A place of the row is first
// counted in slots, then turned into pixels. A tower takes one slot; in chapter 3 a month without a
// newcomer takes less, and in chapter 5 a lab more
function rowOf(data, W, H, top, g = 'inv', sel = null) {
  const phone = W < PHONE;
  const most = phone ? 5 : W < 1000 ? 7 : 9; // the towers of a row
  const list = rowCompanies(data, g, most);
  const n = g === 'new' || g === 'fund' ? list.length : most;
  const edge = phone ? 8 : Math.max(28, W * 0.03);
  const room = W - 2 * edge;
  const numberFont = phone ? 15 : 26; // the size of the number on a tower
  // The slots of the row, the middle of each tower in slots (at), and the labels on the line below
  // the row: the months of chapter 3, the groups of chapter 5
  let layout = { slots: n, at: Array.from({ length: n }, (_, i) => i + 0.5), months: [], besideSlots: 0 };
  if (g === 'new') layout = monthSlots(data, list, phone);
  if (g === 'fund' && list.length) layout = fundSlots(data, list, phone, room);
  const { slots, at, months, besideSlots } = layout;
  const pitch = Math.min(room / slots, 172); // pixels per slot
  const axis = phone ? 58 : pitch * 0.15 + 48; // from the baseline to the line below
  // from the baseline to the bottom of the canvas
  let below = phone ? 196 : 158;
  if (g === 'new' || g === 'fund') below = phone ? 212 : 100 + axis;
  const base = H - below; // the baseline, in pixels from the top
  const wide = Math.min(pitch * 0.64, 108); // the width of a tower
  const cap = wide * TILT; // the height of its top on the canvas
  // the most pixels that a tower may rise
  const high = base - cap - numberFont - 16 - (phone ? top : ROOM_ABOVE);
  const px = (v) => (v - slots / 2) * pitch;
  const fs = Math.max(12, Math.min(16, pitch / 9));
  const largest = (ranking) => Math.max(0, ...data.rank[ranking].map((q) => q.usd)) || 1;
  const roundFont = Math.max(11, fs - 2); // chapter 5: the size of the words beside the rounds
  // roundRoom: the room beside a lab for its rounds, amount and names, in pixels. With less than 90
  // pixels for the names they would stand one word per line and reach the next tower, so only the
  // amounts stand there (0), as on a phone
  let beside = 0;
  if (besideSlots) {
    // from the first tower to the next, in slots
    const apart = at.length > 1 ? at[1] - at[0] : besideSlots;
    beside = apart * pitch - wide / 2 - pitch / 2 - 18;
  }
  const roundRoom = beside - roundFont * 7 < 90 ? 0 : beside;
  // Investments and orders share one scale, so that a switch between them keeps the heights
  // comparable. The newcomers are small, so their scale may be up to four times as large, as far as
  // they fit under the sentence, which takes the upper 43 % of the canvas on a desktop
  let zk = high / Math.max(largest('inv'), largest('ord'));
  if (g === 'pay') zk = high / largest('pay');
  if (g === 'new') {
    const free = phone ? high : base - cap - numberFont - 16 - H * 0.43;
    zk = Math.min(zk * 4, free / largest('new'));
  }
  let rounds = {}; // chapter 5: the lines of names of each round of a tower
  if (g === 'fund') {
    const free = phone ? high : base - cap - numberFont - 16 - H * 0.4;
    const fund = fundScale(data, list, free, largest('fund'), roundRoom, roundFont);
    zk = fund.zk;
    rounds = fund.rounds;
  }
  if (sel !== null && g !== 'fund') zk = openScale(data, g, sel, zk, high, fs);
  zk = Math.max(zk, 0.001); // in a window that is too low for the towers they get flat, never negative
  return {
    // chapter 6: the full height of each tower, drawn as a ghost above what is left
    ghost: g === 'dep' ? Object.fromEntries(list.map((q) => [q.i, q.usd])) : null,
    n,
    pitch,
    wide,
    base,
    axis,
    roundRoom,
    roundFont,
    rounds,
    numberFont,
    zk,
    fs,
    at: at.map(px),
    months: months.map((label) => ({ ...label, from: px(label.from), to: px(label.to) })),
    list,
  };
}
// Chapter 3: the slots of the months from data.new.since to data.new.now, at most 24. A month is
// as wide as its towers, an empty one narrower. A month is bold where a newcomer of the data got
// its first money in it. A label of a month: { month ('2026-12'), from, to (in slots), bold }
function monthSlots(data, list, phone) {
  // the month after this one, such as "2027-01" after "2026-12"
  const next = (month) => {
    if (month.slice(5) === '12') return String(Number(month.slice(0, 4)) + 1) + '-01';
    return month.slice(0, 5) + String(Number(month.slice(5)) + 1).padStart(2, '0');
  };
  const at = [];
  const months = [];
  let slots = 0;
  for (let month = data.new.since; month <= data.new.now && months.length < 24; month = next(month)) {
    const inMonth = (q) => q.day.slice(0, 7) === month;
    const k = list.filter(inMonth).length; // the towers of this month
    const w = k || (phone ? 0.52 : 0.75);
    for (let j = 0; j < k; j++) at.push(slots + j + 0.5);
    months.push({ month, from: slots, to: slots + w, bold: data.rank.new.some(inMonth) });
    slots += w;
  }
  return { slots, at, months, besideSlots: 0 };
}
// Chapter 5: the labs come first and get more room, for the names of their rounds; then the
// investors that also get orders from them, under the name of their lab. A label of a group: { text,
// lab (for the orders of a lab), from, to (in slots), bold }. besideSlots: on a desktop the slots of
// a lab, beside whose tower its rounds are named; 0 on a phone, which names none
function fundSlots(data, list, phone, room) {
  const labCount = list.filter((q) => q.lab === undefined).length;
  const backerCount = list.length - labCount;
  // On a desktop the row has 9 slots, as in the other rankings, and rowOf makes a slot room / 9
  // pixels wide, at most 172. An investor takes `one` slot, as the prototype counts it: the slot of
  // a row of 9 (room / 9 pixels, at most 172) over room / 9. That is 1 up to a room of 1548 pixels;
  // in a wider window, where the slots stop at 172 pixels, it is less, and the investors stand
  // closer together. From one investor to the next is 1.12 times that. The labs share the slots
  // that the investors leave, so that their rounds have room for their names beside them. On a
  // phone an investor takes 1 slot and a lab 1.45, and the row is as long as they are together
  const one = phone ? 1 : (Math.min(room / 9, 172) / room) * 9; // the slots of one investor
  const labSlots = phone ? 1.45 : (9 - backerCount * one * 1.12) / labCount; // the slots of one lab
  const slots = phone ? Math.max(1, labCount * labSlots + backerCount) : 9;
  const middle = phone ? 0.5 : one / 2; // from the left end of a tower's slots to its middle
  const step = phone ? 1 : one * 1.12; // from one investor to the next
  // the labs first, each tower at the left of its slots, so that on a desktop the names of its
  // rounds stand on its right; then the investors
  const at = list.map((q, i) => {
    if (i < labCount) return i * labSlots + middle;
    return labCount * labSlots + (i - labCount) * step + middle;
  });
  const labsEnd = labCount * labSlots - (phone ? 0.1 : 0.3);
  const months = [{ text: 'Money from investors', from: 0, to: labsEnd, bold: true }];
  list.slice(labCount).forEach((q, i) => {
    const last = months[months.length - 1];
    const from = at[labCount + i] - middle;
    if (last.lab === q.lab) {
      last.to = from + (phone ? 1 : one);
    } else {
      const name = data.companies[q.lab].name;
      const to = from + (phone ? 1 : one);
      months.push({ text: 'Orders from ' + name, lab: q.lab, from, to, bold: true });
    }
  });
  return { slots, at, months, besideSlots: phone ? 0 : labSlots };
}
// Chapter 5: the rounds stand apart, with their names beside them in roundRoom pixels. The scale
// starts where the largest tower is `free` pixels tall and gets smaller until the tallest tower
// fits there with its gaps. Gives the scale and the lines of names of each round of each tower
function fundScale(data, list, free, largest, roundRoom, roundFont) {
  const heights = {};
  const rounds = {};
  for (const q of list) {
    const deals = dealsOf(data, 'fund', q.i);
    heights[q.i] = deals.map((l) => l.usd);
    // a character is about 0.53 times the font size wide, and the amount takes 7 times the font
    // size before the names
    const perLine = Math.floor((roundRoom - roundFont * 7) / (roundFont * 0.53));
    rounds[q.i] = deals.map((l) => (q.lab !== undefined || !roundRoom ? 1 : wrap(l.who, perLine).length));
  }
  // the height of tower q in pixels at `scale` pixels per billion dollars, with the gaps between
  // its rounds
  const tall = (q, scale) => {
    const dollars = heights[q.i];
    const lines = rounds[q.i];
    let total = 0;
    dollars.forEach((usd, i) => {
      const gap = i ? roundGap(dollars[i - 1] * scale, usd * scale, lines[i - 1], lines[i], roundFont) : 0;
      total = total + usd * scale + gap;
    });
    return total;
  };
  let zk = free / largest;
  for (let k = 0; k < 90 && list.some((q) => tall(q, zk) > free); k++) zk *= 0.96;
  return { zk, rounds };
}
// An opened tower that gets too tall with its gaps: the camera moves back, for all towers alike.
// Gives the scale zk, made smaller until the tower is no taller than `high` and 24 pixels, or 99
// for a tower of one block
function openScale(data, g, sel, zk, high, fs) {
  const dollars = dealsOf(data, g, sel).map((l) => l.usd);
  // the height of the opened tower in pixels at `scale` pixels per billion dollars, with its gaps
  const tall = (scale) => {
    let total = 0;
    dollars.forEach((usd, i) => {
      total = total + usd * scale + (i ? gapOf(dollars[i - 1] * scale, usd * scale, fs) : 0);
    });
    return total;
  };
  let smaller = zk;
  for (let k = 0; k < 60 && tall(smaller) > high + (dollars.length > 1 ? 24 : 99); k++) smaller *= 0.96;
  return smaller;
}

// Where the camera wants to be: in chapter 1 above the city, in chapters 2 to 6 before the row of a
// ranking, in Explore above the city, the world, or the United States. `side`: the window is wider
// than CARD_BESIDE, so that the card of Explore stands beside the map; the city then stands a
// little right of the middle, in chapter 1 too
function cameraFor(data, state, W, H, side) {
  const phone = W < PHONE;
  const u = phone ? W / 20 : Math.min(W / 27, H / 16.2);
  const card = side ? CARD_ROOM : 0; // the room of the card of Explore, left of the map
  const free = W - card - (side ? 24 : 0); // the width beside it
  // The towers of chapter 1, and in Explore those of the city: the one that receives the most is
  // 5.4 u pixels tall, 6.4 on a phone. In Explore the switch shows what a company pays instead, in
  // the same way (state.measure, spec 020)
  const most = state.ch === EXPLORE && state.measure === 'pay' ? data.most.pay : data.most.rec;
  const zk = (u * (phone ? 6.4 : 5.4)) / most;
  // Explore's maps can be zoomed and moved (spec 020): their zoom, and how far their middle has moved
  const zoom = state.zoom || 1;
  const pan = state.pan || NO_PAN;
  // The intro and chapter 7 draw on the ground of the city, without its slabs. Chapter 7 stands
  // lower and on the right of a wide window, so that its words on the left have room. So does the
  // intro since its words are longer (spec 020): on a phone below them, else right of them and a
  // little smaller
  if (state.ch === INTRO || state.ch === PROOF) {
    const proof = state.ch === PROOF;
    let place = { ox: W * 0.5, oy: H * 0.8, z: 0.62 }; // the intro on a phone
    if (proof) place = { ox: W * (phone ? 0.5 : 0.74), oy: H * 0.84, z: 1 };
    else if (!phone) place = { ox: W * 0.62, oy: H * 0.7, z: 0.6 };
    return {
      u,
      m: 0,
      f: 0,
      ang: Math.PI / 4,
      tilt: 0.5,
      ...place,
      zk: (u * 5.4) / data.most.rec,
      cx: CX,
      cy: CY,
    };
  }
  if (state.ch === CITY) {
    return {
      u,
      m: 0,
      f: 1,
      ang: Math.PI / 4 + state.turn,
      tilt: 0.5,
      ox: W * (side ? 0.6 : 0.5),
      oy: H * (phone ? 0.65 : 0.665),
      zk,
      cx: CX,
      cy: CY,
      z: phone ? 0.84 : 1,
    };
  }
  if (state.ch === RANKING) {
    const row = rowOf(data, W, H, state.top, state.g, state.sel);
    return {
      u,
      m: 0,
      f: 0,
      ang: Math.PI / 4,
      tilt: TILT,
      ox: W / 2,
      oy: row.base - (row.wide / 2) * TILT,
      zk: row.zk,
      cx: CX,
      cy: CY,
      z: 1,
    };
  }
  // Explore's city: the towers as large as in chapter 1 (spec 020)
  if (state.view === 'city') {
    return {
      u,
      m: 0,
      f: 1,
      ang: Math.PI / 4 + state.turn,
      tilt: 0.5,
      ox: W * (side ? 0.6 : 0.5),
      oy: H * (phone ? 0.63 : 0.61),
      zk,
      cx: CX,
      cy: CY,
      z: phone ? 0.84 : 1,
    };
  }
  const middle = mapMiddle(state.view);
  if (state.view === 'world') {
    const scale = Math.min(free / 23.8, (H - (side ? 220 : 90)) / 10); // pixels per unit of the map
    // beside the card: the south of the map 5.8 units below its middle and 76 pixels above the
    // bottom of the canvas, but the middle no lower than at 68 % of the height
    const oy = side ? Math.min(H - 76 - 5.8 * scale, H * 0.68) : H * 0.5;
    return {
      u,
      m: 1,
      f: 1,
      ang: 0.14 + state.turn,
      tilt: 0.72,
      ox: card + free * 0.5,
      oy,
      zk: zk * 0.55,
      cx: middle.x + pan.x,
      cy: middle.y + pan.y,
      z: (scale / u) * zoom,
    };
  }
  // the United States, from near
  return {
    u,
    m: 1,
    f: 1,
    ang: 0.14 + state.turn,
    tilt: 0.66,
    ox: card + free * 0.54,
    oy: H * (side ? 0.64 : 0.6),
    zk: zk * 0.72,
    cx: middle.x + pan.x,
    cy: middle.y + pan.y,
    z: ((free * 0.88) / 4.1 / u) * zoom,
  };
}
// The point of the ground that the camera of a map looks at before it is moved: the world at its
// middle (CX, CY), the United States at 97 degrees west and 37 degrees north
const mapMiddle = (view) => (view === 'usa' ? { x: mapX(-97), y: mapY(37) } : { x: CX, y: CY });
// A map that has not moved
const NO_PAN = { x: 0, y: 0 };
// How far a map can be zoomed in (spec 020): from 1, as it opens, to 6; and the step of the
// buttons "+" and "−"
const ZOOM = { min: 1, max: 6 };
const ZOOM_STEP = 1.6;
// The point of the ground under the point px, py of the canvas, as `camera` sees it: the drawing of
// the ground (toScreen in pen) turned back. A camera of cameraFor, or a shot, which holds the same
// parts
function groundPoint(camera, px, py) {
  const scale = camera.u * camera.z;
  const X = (px - camera.ox) / scale;
  const Y = (py - camera.oy) / (scale * camera.tilt);
  const cos = Math.cos(camera.ang);
  const sin = Math.sin(camera.ang);
  return { x: X * cos + Y * sin + camera.cx, y: -X * sin + Y * cos + camera.cy };
}
// The shot of a frame: the camera with what the frame draws, in a canvas of W by H pixels at the
// time t. It adds cam to the camera. minName: the dollars from which a tower shows its name, less on
// a larger window and on the map of the United States; fs: the size of the names. frame() makes
// every shot with it; the tests of tests/story/ can call it too, so that their pictures are set up
// as the page sets up its own
function shotOf(data, state, camera, W, H, t) {
  const phone = W < PHONE;
  const near = state.view === 'usa' && state.ch === EXPLORE;
  const row = state.ch === RANKING ? rowOf(data, W, H, state.top, state.g, state.sel) : null;
  let minName;
  if (state.ch === CITY) minName = phone ? 100 : 36;
  else if (state.view === 'city') minName = phone ? 150 : 55;
  else if (phone) minName = near ? 100 : 400;
  else minName = near ? 40 : 110;
  // a map zoomed in has room for more names (spec 020)
  if (state.ch === EXPLORE && state.view !== 'city') minName /= state.zoom || 1;
  return {
    ...camera,
    cam: { x: camera.cx, y: camera.cy, z: camera.z },
    W,
    H,
    measure: state.measure,
    sel: state.sel,
    hov: state.hov,
    grp: state.grp,
    near,
    t,
    ch: state.ch,
    row,
    list: state.ch === RANKING && state.list,
    cover: state.cover,
    minName,
    fs: state.ch === RANKING ? row.fs : phone ? 12 : 14,
  };
}
// ---------- chapters 1 to 6: every tower gets a timetable, so the picture comes to a real stop
//
// A timetable (tw of a tower) is a list of moves: { w: the values the move goes to, t0: when it
// starts, d: how many milliseconds it takes, ease: how it speeds up and slows down, hop: how high
// the tower jumps on the way }. runTimetables plays them; a move that has ended leaves the
// timetable.

// The easing of a move: p, the share of its time that has passed, gives the share of its way
const EASE = {
  // slow at the start and at the end
  io: (p) => (p < 0.5 ? 4 * p * p * p : 1 - (-2 * p + 2) ** 3 / 2),
  // fast at the start, slow at the end
  out: (p) => 1 - (1 - p) ** 3,
  // a little beyond the end, and back: a tower that grows
  back: (p) => 1 + 2 * (p - 1) ** 3 + (p - 1) ** 2,
};
// Chapter 1: the layers get their blocks one after the other, in this order. A block falls for FALL
// milliseconds, and the blocks of one tower follow each other every BEAT milliseconds
const LAYER_ORDER = ['power', 'money', 'chips', 'models', 'cloud', 'data-centres'];
const FALL = 420;
const BEAT = 46;

// Chapter 1 starts at time t: every company of the city gets its dollars as blocks of one storey
// that fall onto its place. c.at: when its first block starts to fall. data.rain: when the rain
// started and when it ends
function rain(data, t) {
  data.rain = { t, end: t };
  for (const c of data.companies) {
    if (!c.city) {
      c.show = 0;
      continue;
    }
    c.x = c.pos.city.x;
    c.y = c.pos.city.y;
    c.b = c.pos.city.b;
    c.p = 0;
    c.lab = 0;
    c.show = 1;
    // after 250 milliseconds, the layers 430 milliseconds apart, and in a layer the seats 70 apart
    c.at = t + 250 + LAYER_ORDER.indexOf(c.floor) * 430 + c.seat * 70;
    data.rain.end = Math.max(data.rain.end, c.at + Math.ceil(c.rec / STOREY) * BEAT + FALL);
  }
}
// The dollars of the blocks of a tower that have landed at time t
const landed = (c, t) => Math.min(c.rec, Math.max(0, Math.floor((t - c.at - FALL) / BEAT) + 1) * STOREY);

// The place on the ground of the r-th tower of a row, and half its width. `plan`: see planChapter
function rowSpot(r, plan) {
  const k = plan.at[r] / plan.u / ROOT;
  return { x: CX + k, y: CY - k, b: plan.wide / plan.u / ROOT / 2 };
}
// Beside the right end of a row, 1.2 slots further, on the diagonal of the row
const besideRow = (plan) => ((plan.n / 2 + 1.2) * plan.pitch) / plan.u / ROOT;

// How high an opened tower floats, in units u: in a ranking, and in the city of chapter 1.
// floatTowers() lifts it; fit() ends the card of an opened tower on a phone above the lifted tower
const OPEN_LIFT = 0.3;
const OPEN_LIFT_CITY = 0.8;

// The timetable of every tower when chapter state.ch (with its ranking state.g) begins at time t.
// `plan` (planInput) holds the row (rowOf), the camera's unit u, the height H of the canvas, the
// row of the orders (back), the chapter before (was) and whether to jump to the end at once (jump,
// with reduced motion and after a resize). Chapters 4 and 5 begin with a flight instead
// (planPayers, planRounds)
function planChapter(data, state, t, plan) {
  const companies = data.companies;
  const inRow = state.ch === RANKING ? plan.list.map((q) => q.i) : []; // the companies of the row
  // from outside the rankings, or to chapter 1: the long move
  const slow = plan.was !== RANKING || state.ch === CITY;
  // chapter 3: a newcomer rises with its month, so the months fill from the left
  const riseDelay = (r) => {
    if (state.g !== 'new') return 0;
    const month = plan.months.findIndex((label) => label.month === plan.list[r].day.slice(0, 7));
    return 500 + month * 380 + r * 70;
  };
  data.fly = null;
  for (const c of companies) c.open = 0;
  // Chapter 5: the deals of each tower, set before the flight of planRounds begins, because the
  // towers stand apart into them once it has landed, and also without it, after a jump
  if (state.ch === RANKING && state.g === 'fund') {
    for (const q of plan.list) companies[q.i].deals = dealsOf(data, 'fund', q.i);
  }
  if (state.ch === RANKING && state.g === 'pay' && !plan.jump) return planPayers(data, t, plan);
  if (state.ch === RANKING && state.g === 'fund' && !plan.jump) return planRounds(data, t, plan);
  companies.forEach((c, i) => {
    const r = inRow.indexOf(i);
    // where the tower goes and how many dollars it shows there; null: it leaves
    let to = null;
    if (state.ch === CITY) to = c.city ? { ...c.pos.city, a: c.rec } : null;
    else if (r >= 0) to = { ...rowSpot(r, plan), a: worth(data, state.g, plan.list[r]) };
    c.tw = [];
    c.hop = 0;
    const add = (w, wait, d, ease, hop) => c.tw.push({ w, t0: t + wait, d, ease, hop });
    // the name goes first
    add({ lab: 0 }, 0, 120, EASE.out);
    if (!to) {
      add({ show: 0 }, 0, slow ? 520 : 420, EASE.io);
      return;
    }
    // its turn: in the city by its layer and seat, in a row by its place
    const k = r < 0 ? c.seat + LAYER_ORDER.indexOf(c.floor) : r;
    const at = { x: to.x, y: to.y, b: to.b };
    let up; // when it grows to its height
    if (c.show < 0.02) {
      // a tower that was not there appears at its place and grows
      Object.assign(c, at, { a: 0, p: 0 });
      up = riseDelay(r) || (slow ? 900 : 1000 + k * 55);
      add({ show: 1 }, up - 60, 60, EASE.out);
      add({ a: to.a }, up, 850, EASE.back);
    } else {
      // a tower that was there loses what it pays, jumps to its place and grows or shrinks. One
      // that was still fading out when the visitor clicked on comes back first: its height is
      // drawn times show, so without this it would stay as low as it was at the click (spec 019)
      if (c.show < 1) add({ show: 1 }, 0, 200, EASE.out);
      let pace = 30; // the milliseconds from one tower to the next
      if (state.ch !== CITY && slow) pace = 75;
      const start = 300 + k * pace;
      const d = slow ? 950 : 620;
      add({ p: 0 }, 0, 400, EASE.io);
      add(at, start, d, EASE.io, plan.u * (slow ? 2 : 0.55));
      up = slow ? start + d : 1000 + k * 55;
      add({ a: to.a }, up, slow ? 520 : 850, EASE.back);
    }
    // the name comes back when the tower has its height
    add({ lab: 1 }, up + (slow && c.show > 0.02 ? 520 : 850), 260, EASE.out);
  });
  if (plan.jump) {
    for (const c of companies) {
      for (const move of c.tw) Object.assign(c, move.w);
      c.tw = [];
    }
  }
}

// ---------- chapters 4 and 5: blocks fly from tower to tower

const SOAR = 640; // the milliseconds of the flight of one block

// Chapter 4 begins at time t: the towers of the orders stand at the back, come apart into blocks of
// one storey, and every block flies to the company that pays it. data.fly: when the flight began
// (t) and ends (end), the towers at the back (towers) and the blocks. A tower at the back has its
// name, layer (f), colour, where it comes from and where it goes (from, to), its half width there
// (b, b1), and its dollars at the start (a0) and at the back (usd). A block has its dollars (usd),
// the place in the row of the tower that it lands on (onto; -1: beside the row), the tower at the
// back that it leaves (leaves, its place in towers; -1: none), where it flies from and to, its
// colour and layer (f), when it leaves (t0) and the dollars below it on the tower it lands on (z).
// In chapter 4 the tower it lands on is its payer
function planPayers(data, t, plan) {
  const companies = data.companies;
  const back = rowCompanies(data, 'ord', plan.n);
  // how far back the row of the orders stands: 22 % of the canvas higher up
  const behind = (plan.H * 0.22) / (ROOT * TILT * plan.u);
  data.fly = { t, towers: [], blocks: [], end: t };
  back.forEach((q, k) => {
    const c = companies[q.i];
    const w = plan.back.at[k] / plan.u / ROOT;
    const to = { x: CX + w - behind, y: CY - w - behind };
    const shown = c.show > 0.5;
    data.fly.towers.push({
      name: q.name,
      f: q.f,
      color: c.color,
      to,
      from: shown ? { x: c.x, y: c.y } : to,
      b: c.b > 0.1 ? c.b : SIDE,
      b1: plan.wide / plan.u / ROOT / 2,
      a0: shown ? c.a : 0,
      usd: q.usd,
    });
    // the tower itself gives way to its stand-in at the back
    if (shown) {
      c.show = 0;
      c.lift = 0;
      c.lab = 0;
    }
  });
  // the orders to companies outside the row come from beside it
  const aside = { x: CX + besideRow(plan) - behind, y: CY - besideRow(plan) - behind };
  // The blocks of each tower at the back, and with null one pass more: the orders to companies
  // outside the row of the orders
  back.concat(null).forEach((q, k) => {
    let j = 0; // the blocks of this tower so far: they leave one after the other
    const deals = data.list.filter(
      (l) => l.g === 'ord' && (q ? l.to === q.name : !back.some((line) => line.name === l.to)) && l.usd >= 1,
    );
    for (const l of deals) {
      for (let v = l.usd; v > 0.01; v -= STOREY) {
        data.fly.blocks.push({
          usd: Math.min(v, STOREY),
          onto: plan.list.findIndex((line) => line.name === l.by),
          leaves: q ? k : -1,
          from: q ? data.fly.towers[k].to : aside,
          color: DISTRICT[l.f]?.color || GREY,
          f: l.f,
          t0: t + 950 + k * 35 + j * 54,
        });
        j++;
      }
    }
  });
  // the blocks pile up on their payer in the order in which they land
  const stacked = {}; // the dollars that have landed on each payer so far
  data.fly.blocks.sort((a, b) => a.t0 - b.t0);
  for (const block of data.fly.blocks) {
    block.z = stacked[block.onto] || 0;
    stacked[block.onto] = block.z + block.usd;
    if (block.onto >= 0) block.to = rowSpot(block.onto, plan);
    else block.to = { x: CX + besideRow(plan), y: CY - besideRow(plan) };
    data.fly.end = Math.max(data.fly.end, block.t0 + SOAR);
  }
  // the payers go to their places, flat, and appear when the first blocks come
  companies.forEach((c, i) => {
    const r = plan.list.findIndex((q) => q.i === i);
    c.tw = [];
    c.hop = 0;
    if (r < 0) {
      if (c.show > 0.02) c.tw.push({ w: { show: 0, lab: 0 }, t0: t, d: 420, ease: EASE.io });
      return;
    }
    const at = rowSpot(r, plan);
    const gone = c.show > 0.02 ? 420 : 0;
    if (gone) c.tw.push({ w: { show: 0, lab: 0 }, t0: t, d: gone, ease: EASE.io });
    c.tw.push(
      { w: { ...at, a: 0, p: 0, lab: 0 }, t0: t + gone, d: 1, ease: EASE.out },
      { w: { show: 1 }, t0: t + 700, d: 200, ease: EASE.out },
    );
  });
}

// Chapter 5 begins at time t: the rounds fly in, one block each, the oldest first, from the
// investor that also gets orders or from beside the row; then the orders fly out, in blocks of one
// storey, to those investors. data.fly as in planPayers, without towers at the back. A block lands on
// the r-th tower of the row (onto)
function planRounds(data, t, plan) {
  const companies = data.companies;
  const aside = { x: CX + besideRow(plan) - 2, y: CY - besideRow(plan) - 2 };
  // where a company of the row stands, else beside the row
  const place = (i) => {
    const r = plan.list.findIndex((q) => q.i === i);
    return r < 0 ? aside : rowSpot(r, plan);
  };
  let sent = 0; // the rounds so far: they fly one after the other
  data.fly = { t, towers: [], blocks: [], end: t };
  plan.list.forEach((q, r) => {
    let z = 0;
    if (q.lab === undefined) {
      for (const l of dealsOf(data, 'fund', q.i).reverse()) {
        // the place in data.companies of the company of the round that stands in the row as an
        // investor of this lab, if there is one
        const backerPlace = l.ks.find((i) => plan.list.some((line) => line.lab === q.i && line.i === i));
        data.fly.blocks.push({
          usd: l.usd,
          onto: r,
          z,
          from: backerPlace === undefined ? aside : place(backerPlace),
          to: place(q.i),
          color: l.tone || DISTRICT[l.pf]?.color || GREY,
          f: backerPlace === undefined ? l.pf : companies[backerPlace].floor,
          t0: t + 1150 + sent * 150,
        });
        sent++;
        z += l.usd;
      }
    } else {
      for (let v = q.usd, j = 0; v > 0.01; v -= STOREY, j++) {
        const usd = Math.min(v, STOREY);
        data.fly.blocks.push({
          usd,
          onto: r,
          z,
          from: place(q.lab),
          to: place(q.i),
          color: companies[q.lab].color,
          f: companies[q.lab].floor,
          t0: t + 2150 + r * 60 + j * 70,
        });
        z += usd;
      }
    }
  });
  data.fly.end = Math.max(t, ...data.fly.blocks.map((block) => block.t0 + SOAR));
  // the towers of the row go to their places and become flat; the blocks build them up again
  companies.forEach((c, i) => {
    const r = plan.list.findIndex((q) => q.i === i);
    c.tw = [];
    c.hop = 0;
    if (r < 0) {
      if (c.show > 0.02) c.tw.push({ w: { show: 0, lab: 0 }, t0: t, d: 420, ease: EASE.io });
      return;
    }
    if (c.show > 0.02) {
      c.tw.push(
        { w: { lab: 0 }, t0: t, d: 120, ease: EASE.out },
        { w: { a: 0, p: 0 }, t0: t, d: 850, ease: EASE.io },
        { w: rowSpot(r, plan), t0: t + 120, d: 900, ease: EASE.io, hop: plan.u * 0.6 },
      );
    } else {
      Object.assign(c, rowSpot(r, plan), { a: 0, p: 0, lab: 0 });
      c.tw.push({ w: { show: 1 }, t0: t + 700, d: 200, ease: EASE.out });
    }
  });
}

// One moment t of the flight of chapter 4 or 5: each tower of the row is as tall as the blocks that
// have landed on it. When the flight is over, the towers get their full height and their names
function updateFlight(data, t, plan) {
  const flight = data.fly;
  if (t >= flight.end) {
    data.fly = null;
    plan.list.forEach((q, r) => {
      const c = data.companies[q.i];
      Object.assign(c, rowSpot(r, plan), { show: 1, a: q.usd, p: 0 });
      c.tw = [{ w: { lab: 1 }, t0: t, d: 260, ease: EASE.out }];
    });
    return;
  }
  const landedHere = plan.list.map(() => 0);
  for (const block of flight.blocks) {
    if (block.onto >= 0 && t >= block.t0 + SOAR) landedHere[block.onto] += block.usd;
  }
  plan.list.forEach((q, r) => {
    if (t > flight.t + 1000) data.companies[q.i].a = landedHere[r];
  });
}

// Plays the timetables at time t. A move takes its start values at its first frame. True while a
// move lasts or waits
function runTimetables(data, t) {
  let busy = false;
  for (const c of data.companies) {
    c.tw = c.tw.filter((move) => {
      if (t < move.t0) {
        busy = true;
        return true;
      }
      // the values at its start (from), taken in its first frame
      move.from ??= Object.fromEntries(Object.keys(move.w).map((key) => [key, c[key]]));
      const done = Math.min(1, (t - move.t0) / move.d); // the share of its time that has passed
      const eased = move.ease(done); // the share of its way
      for (const key in move.w) {
        c[key] = done < 1 ? move.from[key] + (move.w[key] - move.from[key]) * eased : move.w[key];
      }
      if (move.hop) c.hop = done < 1 ? Math.sin(Math.PI * eased) * move.hop : 0;
      if (done < 1) busy = true;
      return done < 1;
    });
  }
  return busy;
}
// ---------- drawing a chapter

// Dollars in billions, as exactly as a ranking shows them: "$2,290 bn", "$157.2 bn", "$44 bn",
// "$350 m", "$1.5 m", "$500 k". Below $1000 it is "$0"
function exact(v) {
  if (v < 1e-6) return '$0';
  if (v >= 1000) return '$' + Math.round(v).toLocaleString('en-US') + ' bn';
  if (v >= 100) return '$' + v.toFixed(v % 1 > 0.04 && v % 1 < 0.96 ? 1 : 0) + ' bn';
  if (v >= 1) return '$' + v.toFixed(1).replace(/\.0$/, '') + ' bn';
  if (v >= 0.001) return '$' + (v * 1000).toFixed(v < 0.01 ? 1 : 0).replace(/\.0$/, '') + ' m';
  return '$' + (v * 1e6).toFixed(0) + ' k';
}
// The dollars of a deal, with the word before them where its filing gives one: "up to $44 bn"
const amountText = (l) => (l.q ? l.q + ' ' : '') + exact(l.usd);
// The name of a company under its tower, without "Inc." and the like, in at most two lines of `max`
// pixels in the font that paper has now. A word that is wider stands on a line of its own
function nameLines(paper, name, max) {
  const words = name.replace(/,? (Inc\.|Ltd\.?|LLC|Corp\.?|Holdings?)$/, '').split(' ');
  const lines = [''];
  for (const word of words) {
    const n = lines.length - 1;
    const longer = lines[n] ? lines[n] + ' ' + word : word;
    if (paper.measureText(longer).width <= max || !lines[n]) lines[n] = longer;
    else lines.push(word);
  }
  return lines.slice(0, 2);
}
const MONTH = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
// Where no line of months (chapter 3) or of groups (chapter 5) stands below the row, the opened
// tower names its layer there
const namesLayer = (shot) => !shot.row.months.length;

// In a chapter a tower is grey while another one is opened or a list is open
const greyed = (shot, i) => (shot.sel !== null && i !== shot.sel) || shot.list;
// The colour of tower c, the i-th company, in a chapter
const toneOf = (shot, c, i) => (greyed(shot, i) ? '#cfd2d9' : c.color);
// The height of tower c in a chapter, in pixels: never less than a sliver while it shows
const towerHeight = (shot, c) => Math.max(shot.ch === RANKING ? 1.2 : 2.5, c.a * shot.zk) * c.show;

// Chapters 1 to 6: the towers of the city or of a row, the flight of chapters 4 and 5, and the
// numbers and names. `shot` holds the camera and what to draw: the time t, the chapter ch, its row,
// the opened tower sel, the tower under the pointer hov, and list, whether a list below the
// sentence is open. Gives the faces of each tower as { i, faces }, so that a click can find it.
// For the tests it puts the numbers and names of a ranking into shot.marks, each as { i, text, x, y,
// w, h }: the number on each tower, the lines of its name, and the names of the rounds of chapter 5
// (with round: 1). The names of chapter 1, the amounts of the rounds, the layer of an opened tower
// and the amounts beside it are not marked
function drawChapter(paper, data, shot) {
  const { u, f, ch, row } = shot;
  const tools = pen(paper, shot);
  // What the steps below share. towers: those in sight from the back to the front, and those of a
  // row, which stand equally far back, from left to right; roof: the height of the top of each
  // tower, in pixels; amountTags: the amounts beside an opened tower, [text, company, z]; roundTags:
  // in chapter 5 each round beside its lab, [{ label, who }, company, z]; hits: the faces of each tower
  const scene = {
    paper,
    data,
    shot,
    tools,
    z0: u * SLAB_HEIGHT * f, // the top of the slabs, while they show
    towers: data.companies
      .map((c, i) => ({ c, i, z: tools.depth(c.x, c.y) }))
      .filter((tower) => tower.c.show > 0.02)
      .sort((a, b) => (Math.abs(a.z - b.z) > 0.01 ? a.z - b.z : a.c.x - b.c.x)),
    roof: {},
    amountTags: [],
    roundTags: [],
    hits: [],
  };
  if (ch === INTRO) return drawIntro(scene);
  if (ch === PROOF) return drawProof(scene);
  if (data.fly) drawBackTowers(scene);
  if (ch === RANKING && row.months.length) drawMonthLine(scene);
  if (f < 0.99 && ch === RANKING) drawTiles(scene);
  for (const { c } of scene.towers) shade(paper, shot, c, towerHeight(shot, c), scene.z0);
  for (const tower of scene.towers) drawTower(scene, tower);
  if (data.fly) drawBlocksInFlight(scene);
  // The words on the canvas
  paper.textBaseline = 'alphabetic';
  paper.lineJoin = 'round';
  paper.textAlign = 'center';
  shot.marks = [];
  if (ch === RANKING) writeRankingWords(scene);
  else writeCityNames(scene);
  paper.textAlign = 'left';
  return scene.hits;
}
// ---------- the intro and chapter 7 (spec 019)

// The intro shows what the project does, on the ground of the city: the filings that the model has
// read, one tile each, on a field, in rows by their filing day, the oldest at the back (spec 020);
// those that it marked as reporting a deal turn dark; then the deals that count rise as flat tiles
// in the colour of the layer of whoever receives them, those read from filings on the field in the
// row of their day, those of the two lists beside it. A tile is a deal, not its dollars. FIELD: the
// side of the field, in units of the ground; LISTS: the part of the ground beside it, from x0 to x1;
// DAY_GAP: the gap between the rows of two days
const FIELD = 12.4;
const LISTS = { x0: 13.8, x1: 19.2 };
const DAY_GAP = 0.22;
// When each part begins and how long it takes, in milliseconds after the intro began
const INTRO_TIMES = { tiles: 1200, mark: 1500, marked: 600, rise: 2400, lists: 2900, end: 4400 };
// The share of the way of a part that begins at `from` and takes d milliseconds
const partDone = (since, from, d) => Math.max(0, Math.min(1, (since - from) / d));
// "16 Dec" for "2026-12-16"
const shortDay = (date) => Number(date.slice(8)) + ' ' + MONTH[Number(date.slice(5, 7)) - 1];
// The deals that count, read from filings and taken from the lists, each with the colour of its
// receiver's layer; one read from a filing also with its day
function introDeals(data) {
  const ranked = data.list.filter((l) => l.g === 'inv' || l.g === 'ord');
  const colour = (l) => DISTRICT[l.f]?.color || GREY;
  const read = ranked.filter((l) => l.from === 'filing');
  const fromFilings = read.map((l) => ({ color: colour(l), day: l.day }));
  const fromLists = ranked.filter((l) => l.from !== 'filing').map(colour);
  return { fromFilings, fromLists };
}
// The tiles of a row that the model marked: as many as it marked, spread at fixed places that look
// random, each row in its own way (seed)
function markedTiles(n, marked, seed) {
  const taken = [];
  const used = new Set();
  for (let j = 0; j < Math.min(n, marked); j++) {
    let k = Math.floor(fixedRandom(j, seed) * n);
    while (used.has(k)) k = (k + 1) % n;
    used.add(k);
    taken.push(k);
  }
  return taken;
}
// The rows of the field (spec 020): each filing day of proof.days is a band of lines of tiles
// across the field, the oldest at the back. The cells are as small as they must be for all bands to
// fit into the field. Gives the side of a cell, how many cells stand across, and each row with its
// day, the filings read and marked on it, its first line (y0, in units of the ground), how many
// lines it has, and which of its tiles are marked
function introLayout(proof) {
  const days = proof.days?.length ? proof.days : [['', proof.read, proof.flagged]];
  // how deep the bands are with n cells across, with the gaps between them
  const depth = (n) => {
    const lines = days.reduce((sum, [, read]) => sum + Math.ceil(read / n), 0);
    return lines * (FIELD / n) + (days.length - 1) * DAY_GAP;
  };
  let across = Math.max(1, Math.ceil(Math.sqrt(proof.read)));
  while (depth(across) > FIELD) across++;
  const cell = FIELD / across;
  let y0 = 0;
  const rows = days.map(([date, read, marked], d) => {
    const lines = Math.ceil(read / across);
    const row = { day: date, read, marked, y0, lines, marks: markedTiles(read, marked, 11 + d) };
    y0 += lines * cell + DAY_GAP;
    return row;
  });
  return { cell, across, rows };
}
function drawIntro(scene) {
  const { paper, data, shot, tools } = scene;
  const { toScreen, polygon, box } = tools;
  const { u, fs, W } = shot;
  const since = shot.t - (data.intro?.t0 ?? -1e9);
  const proof = data.proof;
  const { cell, across, rows } = introLayout(proof);
  const allLines = rows.reduce((sum, row) => sum + row.lines, 0) || 1;
  const dark = partDone(since, INTRO_TIMES.mark, INTRO_TIMES.marked);
  const side = cell * 0.78;
  // a square on the ground, from x, y with the given side
  const square = (x, y, s) => [
    toScreen(x, y),
    toScreen(x + s, y),
    toScreen(x + s, y + s),
    toScreen(x, y + s),
  ];
  // where tile k of a row lies: its corner at the back
  const spot = (row, k) => [(k % across) * cell, row.y0 + Math.floor(k / across) * cell];
  // the filings: a tile each, line by line from the back, so the days come one after the other. at:
  // when the first line of each row shows
  const grey = mix('#d7dae2', '#eceef3', dark);
  let before = 0; // the lines of the rows before
  for (const row of rows) {
    row.at = (before / allLines) * INTRO_TIMES.tiles;
    for (let k = 0; k < row.read; k++) {
      const line = before + Math.floor(k / across);
      const shown = partDone(since, (line / allLines) * INTRO_TIMES.tiles, 250);
      if (!shown) continue;
      paper.globalAlpha = shown;
      polygon(square(...spot(row, k), side), grey);
    }
    before += row.lines;
  }
  paper.globalAlpha = 1;
  // the marked ones turn dark
  for (const row of rows) {
    if (!dark) break;
    for (const k of row.marks) polygon(square(...spot(row, k), side), mix(grey, INK, dark));
  }
  // the last day has a frame, once it is there
  const last = rows[rows.length - 1];
  const lastEnd = last.y0 + last.lines * cell; // the front edge of its row
  if (last.read && since > last.at + 250) {
    const [x0, y0, x1] = [-0.12, last.y0 - 0.12, FIELD + 0.12];
    const corners = [toScreen(x0, y0), toScreen(x1, y0), toScreen(x1, lastEnd), toScreen(x0, lastEnd)];
    polygon(corners, null, INK, 1.2);
  }
  // the deals that count rise as flat tiles: those read from filings on the marked tiles of the row
  // of their day (after the marked ones, on other tiles of it), those of the lists beside the field
  const { fromFilings, fromLists } = introDeals(data);
  const flat = u * 0.12;
  const placed = new Map(); // how many deals each row holds so far
  fromFilings.forEach(({ color, day }, j) => {
    const row = rows.find((r) => r.day === day) || last;
    const n = placed.get(row) || 0;
    placed.set(row, n + 1);
    const up = partDone(since, INTRO_TIMES.rise + j * 40, 400);
    if (!up || !row.read) return;
    const k = row.marks[n] ?? Math.floor(fixedRandom(n, 13) * row.read);
    const [x0, y0] = spot(row, k);
    const x = x0 - cell * 0.6;
    const y = y0 - cell * 0.6;
    box(x, y, x + cell * 2, y + cell * 2, 0, flat * up, mix(color, '#ffffff', 0.18), color);
  });
  const width = LISTS.x1 - LISTS.x0;
  const step = Math.min(1.1, 0.9 * Math.sqrt((width * FIELD) / Math.max(1, fromLists.length)));
  const listAcross = Math.max(1, Math.floor(width / step));
  fromLists.forEach((color, j) => {
    const up = partDone(since, INTRO_TIMES.lists + j * 20, 300);
    if (!up) return;
    const x = LISTS.x0 + (j % listAcross) * step;
    const y = Math.floor(j / listAcross) * step;
    const s = step * 0.72;
    box(x, y, x + s, y + s, 0, flat * up, mix(color, '#ffffff', 0.18), color);
  });
  // the words, once their part is there: the first and the last day beside their rows, what the
  // field is under it, and what the deals beside it are
  paper.textBaseline = 'alphabetic';
  paper.lineJoin = 'round';
  // beside the left end of a row: left of it where there is room, else at the left edge of the
  // canvas, under the front edge of the row, which falls to the right
  const beside = (row, text, weight) => {
    setFont(paper, weight, fs);
    const w = paper.measureText(text).width;
    const [x, y] = toScreen(0, row.y0 + (row.lines * cell) / 2);
    if (x - 12 - w >= 4) {
      paper.textAlign = 'right';
      write(paper, text, x - 12, y + fs / 3, INK);
    } else {
      const front = row.y0 + row.lines * cell;
      const [edgeX] = toScreen(0, front);
      // how far along the front edge, in units of the ground, the right end of the text stands
      const along = Math.max(0, (4 + w - edgeX) / (tools.cos * tools.scale));
      paper.textAlign = 'left';
      write(paper, text, 4, toScreen(along, front)[1] + fs + 6, INK);
    }
  };
  const first = rows[0];
  if (rows.length > 1 && first.day && since > first.at + 250) beside(first, shortDay(first.day), 600);
  if (last.day && since > last.at + 250) {
    beside(last, `${shortDay(last.day)}: ${last.read.toLocaleString('en-US')} filings`, 700);
  }
  setFont(paper, 600, fs);
  paper.textAlign = 'center';
  const [fx, fy] = toScreen(FIELD, FIELD);
  const filings = `${proof.read.toLocaleString('en-US')} filings read`;
  if (since > INTRO_TIMES.tiles) write(paper, filings, fx, fy + 26, INK);
  // the front corner of the deals of the lists
  const [lx, ly] = toScreen(LISTS.x0 + listAcross * step, Math.ceil(fromLists.length / listAcross) * step);
  if (since > INTRO_TIMES.lists) write(paper, `${fromLists.length} deals of two lists`, lx, ly + 26, INK);
  paper.textAlign = 'left';
  return [];
}
// The intro still moves
const introMoves = (now) => state.ch === INTRO && data.intro && now - data.intro.t0 < INTRO_TIMES.end;

// Chapter 7: where the dollars come from, a tower for each source side by side, each as tall as
// its dollars, with its number above it and its name below. The lists are grey, the filings read
// here are ink. On a phone its words fill the screen, and the sentence says what the towers would
// show, so they are left out. PROOF_STEP: how far apart they stand, in units of the ground
const PROOF_STEP = 3.2;
function drawProof(scene) {
  const { paper, data, shot, tools } = scene;
  const { toScreen, brick } = tools;
  const { u, H, W } = shot;
  if (W < PHONE) return [];
  const by = data.said.from;
  const parts = [
    { name: data.sources[0].name, usd: by[data.sources[0].id], color: '#8d93a3' },
    { name: data.sources[1].name, usd: by[data.sources[1].id], color: '#b9bcc8' },
    { name: 'SEC filings read here', usd: by.filing, color: INK },
  ];
  const largest = Math.max(...parts.map((part) => part.usd), 1);
  const zk = (H * (W < PHONE ? 0.24 : 0.46)) / largest;
  const half = 0.9;
  paper.textAlign = 'center';
  paper.textBaseline = 'alphabetic';
  paper.lineJoin = 'round';
  parts.forEach((part, k) => {
    const x = CX + (k - 1) * PROOF_STEP;
    const y = CY - (k - 1) * PROOF_STEP;
    const h = Math.max(2, part.usd * zk);
    const top = mix(part.color, '#ffffff', 0.18);
    const grid = h > 7 ? STOREY * zk : 0;
    brick(x - half, y - half, x + half, y + half, 0, h, top, part.color, grid, STOREY * zk);
    const [cx, base] = toScreen(x + half, y + half);
    const roof = toScreen(x - half, y - half, h)[1];
    setFont(paper, 700, W < PHONE ? 16 : 22);
    write(paper, exact(part.usd), cx, roof - 12, INK);
    setFont(paper, 600, W < PHONE ? 11 : 13);
    const lines = nameLines(paper, part.name, u * 3.4);
    lines.forEach((line, i) => write(paper, line, cx, base + 22 + i * 16, INK));
  });
  paper.textAlign = 'left';
  return [];
}

// Chapter 4: the towers of the orders at the back, which give their blocks away. They go back and
// grow to their dollars in 850 milliseconds
function drawBackTowers(scene) {
  const { shot, z0 } = scene;
  const { brick } = scene.tools;
  const { t, zk } = shot;
  const flight = scene.data.fly;
  const moved = EASE.io(Math.min(1, (t - flight.t) / 850)); // the share of their way back
  // the dollars that each tower at the back still holds: what it has grown to, without the blocks
  // that have left it
  const left = flight.towers.map((tower) => tower.a0 + (tower.usd - tower.a0) * moved);
  for (const block of flight.blocks) {
    if (block.leaves >= 0 && t >= block.t0) left[block.leaves] -= block.usd;
  }
  flight.towers.forEach((tower, k) => {
    const x = tower.from.x + (tower.to.x - tower.from.x) * moved;
    const y = tower.from.y + (tower.to.y - tower.from.y) * moved;
    const half = tower.b + (tower.b1 - tower.b) * moved; // its half width
    const h = Math.max(0, left[k]) * zk;
    if (h > 0.6) {
      const z = z0 * (1 - moved);
      const top = mix(tower.color, '#ffffff', 0.18);
      const grid = h > 7 ? STOREY * zk : 0;
      brick(x - half, y - half, x + half, y + half, z, z + h, top, tower.color, grid, STOREY * zk);
    }
  });
}
// The line below the row: the months of chapter 3, the groups of chapter 5. It shows as the slabs
// of the city fade
function drawMonthLine(scene) {
  const { paper, shot } = scene;
  const { W, f, row } = shot;
  const y = row.base + row.axis;
  paper.globalAlpha = 1 - f;
  paper.textAlign = 'center';
  paper.textBaseline = 'alphabetic';
  for (const label of row.months) {
    paper.fillStyle = label.bold ? INK : '#b9bcc8';
    paper.beginPath();
    paper.moveTo(W / 2 + (label.from + 3), y);
    paper.lineTo(W / 2 + (label.to - 3), y);
    paper.lineTo(W / 2 + (label.to - 3), y + 2);
    paper.lineTo(W / 2 + (label.from + 3), y + 2);
    paper.closePath();
    paper.fill();
    setFont(paper, label.bold ? 700 : 400, W < PHONE ? 11 : 14);
    paper.fillStyle = label.bold ? INK : '#85828e';
    // a group by its text, a month by its short name: "Dec" for "2026-12"
    const text = label.text || MONTH[Number(label.month.slice(5)) - 1];
    paper.fillText(text, W / 2 + (label.from + label.to) / 2, y + 18);
  }
  paper.globalAlpha = 1;
}
// A ranking: a flat tile under each tower, while the slabs of the city fade
function drawTiles(scene) {
  const { paper, shot } = scene;
  const { box } = scene.tools;
  const { f, u, row } = shot;
  const half = (row.pitch / u / ROOT / 2) * 0.97;
  for (const { c, i } of scene.towers) {
    const tone = toneOf(shot, c, i);
    paper.globalAlpha = (1 - f) * c.show;
    const top = mix(tone, '#ffffff', 0.8);
    const side = mix(tone, '#ffffff', 0.3);
    box(c.x - half, c.y - half, c.x + half, c.y + half, -7, 0, top, side);
  }
  paper.globalAlpha = 1;
}
// One tower of a chapter: while the blocks of chapter 1 fall, standing apart into its deals, or
// whole. Then in chapter 6 the outline of its full height, and the outline of its top where it is
// opened or pointed at
function drawTower(scene, { c, i }) {
  const { data, shot } = scene;
  const { ch, sel, hov, zk, row, list: listOpen } = shot;
  const { toScreen, polygon, brick } = scene.tools;
  const tone = toneOf(shot, c, i);
  const corners = [c.x - c.b, c.y - c.b, c.x + c.b, c.y + c.b];
  const top = mix(tone, '#ffffff', 0.18);
  const faces = [];
  // an opened tower, and each tower of chapter 5 (row.rounds has the lines of names of its
  // rounds), stands apart into its deals
  const hasDeals = ch === RANKING && c.deals && c.deals.length;
  const apart = hasDeals && (row.rounds[i] || (c.open > 0.01 && c.deals.length > 1));
  if (data.rain) {
    // before its first block falls a tower is not drawn, and a click finds nothing there
    if (shot.t < c.at) return;
    scene.roof[i] = drawRainTower(scene, c, corners, top, tone, faces);
  } else if (apart) {
    scene.roof[i] = drawApartTower(scene, c, i, corners, tone, faces);
  } else {
    const z = scene.z0 + c.lift + c.hop;
    const h = towerHeight(shot, c);
    faces.push(...brick(...corners, z, z + h, top, tone, h > 7 ? STOREY * zk : 0, STOREY * zk));
    scene.roof[i] = z + h;
  }
  // Chapter 6: the outline of the full tower above what is left of it
  if (row?.ghost && c.open < 0.01 && c.lab > 0.9) drawGhost(scene, c, i, corners, tone);
  // the outline of the top of the opened or pointed tower
  const r = scene.roof[i];
  const pointedInCity = ch === CITY && (i === sel || i === hov);
  const pointedInRow = ch === RANKING && i === hov && sel === null && !listOpen;
  if (pointedInCity || pointedInRow) {
    const [x0, y0, x1, y1] = corners;
    const lid = [toScreen(x0, y0, r), toScreen(x1, y0, r), toScreen(x1, y1, r), toScreen(x0, y1, r)];
    polygon(lid, null, INK, 2.5);
  }
  scene.hits.push({ i, faces });
}
// Chapter 1, while the blocks fall: what has landed of tower c, and the blocks still falling onto
// it, each fading in as it starts. Gives the height of its top
function drawRainTower(scene, c, corners, top, tone, faces) {
  const { paper, shot, z0 } = scene;
  const { box, brick } = scene.tools;
  const { t, u, zk } = shot;
  const arrived = landed(c, t);
  const blocks = Math.ceil(c.rec / STOREY);
  const z1 = z0 + Math.max(2.5, arrived * zk);
  const grid = arrived * zk > 7 ? STOREY * zk : 0;
  faces.push(...brick(...corners, z0, z1, top, tone, grid, STOREY * zk));
  // each block that has not landed yet, by its number: 0 is the lowest block of the tower
  for (let block = Math.ceil(arrived / STOREY); block < blocks; block++) {
    const fallen = (t - c.at - block * BEAT) / FALL; // how far it has fallen, from 0 to 1
    if (fallen <= 0) break;
    const low = z0 + block * STOREY * zk + (1 - fallen * fallen) * u * 6;
    paper.globalAlpha = Math.min(1, fallen * 5);
    const high = low + (Math.min(c.rec, (block + 1) * STOREY) - block * STOREY) * zk;
    box(...corners, low, high, top, tone, 0);
    paper.globalAlpha = 1;
  }
  return z1;
}
// An opened tower, and each tower of chapter 5: block by block, apart as far as the tower is open.
// Collects the amounts beside it (amountTags), in chapter 5 the rounds beside a lab (roundTags).
// Gives the height of its top.
// The deals come with the top block first (dealsOf), so the walk goes from the last deal to the
// first, from the bottom up. The blocks show no more than the tower's dollars (c.a), which grow
// while the tower rises: `rest` is what is left of them for the blocks still to come. So the lower
// blocks fill first, and the walk stops at the first block that would get nothing, once one block
// is drawn
function drawApartTower(scene, c, i, corners, tone, faces) {
  const { shot, amountTags, roundTags } = scene;
  const { brick } = scene.tools;
  const { zk, fs, row } = shot;
  let z = scene.z0 + c.lift + c.hop;
  let below = null; // the height of the block drawn before, which stands below; null: none yet
  let rest = c.a;
  const lines = row.rounds[i]; // chapter 5: the lines of names of each round
  const count = c.deals.length;
  for (let k = count - 1; k >= 0; k--) {
    const l = c.deals[k];
    const usd = Math.min(l.usd, rest);
    rest -= usd;
    if (usd <= 0 && below !== null) break;
    const hb = Math.max(2, usd * zk); // its height in pixels, at least 2
    const color = greyed(shot, i) ? tone : l.tone || tone;
    if (below !== null) {
      // the gap to the block below, deal k + 1, as far as the tower is open. It is wider where the
      // blocks are low, so that their amounts can be read, and in chapter 5 where the rounds have
      // more lines of names (gapOf, roundGap)
      const gap = lines ? roundGap(below, hb, lines[k + 1], lines[k], row.roundFont) : gapOf(below, hb, fs);
      z += c.open * gap;
    }
    const grid = hb > STOREY * zk * 1.2 ? STOREY * zk : 0;
    const blockTop = mix(color, '#ffffff', 0.18);
    faces.push(...brick(...corners, z, z + hb, blockTop, color, grid, STOREY * zk));
    if (c.open > 0.5 && (count > 1 || (lines && row.roundRoom && l.g === 'inv'))) {
      const label = amountText(l);
      if (lines && row.roundRoom) {
        roundTags.push([{ label: count > 1 ? label : '', who: l.who }, c, z + hb / 2]);
      } else {
        // a payer's orders, summed by receiver, have a receiver and no day
        amountTags.push([(l.to && !l.day ? l.to + '  ' : '') + exact(l.usd), c, z + hb / 2]);
      }
    }
    z += hb;
    below = hb;
  }
  return z;
}
// Chapter 6: the outline of the full tower c above what is left of it
function drawGhost(scene, c, i, corners, tone) {
  const { toScreen, polygon } = scene.tools;
  const full = scene.shot.row.ghost[i];
  const z2 = scene.z0 + full * scene.shot.zk;
  const r = scene.roof[i];
  if (full - c.a > 0.05) {
    const [x0, y0, x1, y1] = corners;
    const bottom = [toScreen(x0, y1, r), toScreen(x1, y1, r), toScreen(x1, y0, r)];
    const lid = [toScreen(x0, y1, z2), toScreen(x1, y1, z2), toScreen(x1, y0, z2), toScreen(x0, y0, z2)];
    const line = mix(tone, '#ffffff', 0.45);
    const outline = [bottom[0], bottom[1], bottom[2], lid[2], lid[3], lid[0]];
    polygon(outline, mix(tone, '#ffffff', 0.93), line, 1.2);
    polygon([lid[0], lid[1], lid[2], lid[3]], null, line, 1.2);
    polygon([bottom[1], lid[1]], null, line, 1.2);
  }
}
// Chapters 4 and 5: the blocks in flight, on an arc
function drawBlocksInFlight(scene) {
  const { shot } = scene;
  const { brick } = scene.tools;
  const { t, u, zk, row } = shot;
  for (const block of scene.data.fly.blocks) {
    const flown = (t - block.t0) / SOAR; // the share of its time in the air
    if (flown <= 0 || flown >= 1) continue;
    const along = EASE.io(flown) * 0.6 + flown * 0.4; // the share of its way
    const x = block.from.x + (block.to.x - block.from.x) * along;
    const y = block.from.y + (block.to.y - block.from.y) * along;
    const half = row.wide / u / ROOT / 2;
    const z = block.z * zk * along + u * 2.6 * 4 * along * (1 - along);
    const top = mix(block.color, '#ffffff', 0.18);
    const z1 = z + block.usd * zk;
    brick(x - half, y - half, x + half, y + half, z, z1, top, block.color, 0, STOREY * zk);
  }
}
// A ranking: the number on top of each tower, the name below it, all numbers in one size and all
// names in another, so that the widest number and the longest name fit their slot. Then the rounds
// of chapter 5 beside their labs, and the amounts beside an opened tower
function writeRankingWords(scene) {
  const { paper, shot, towers } = scene;
  const { fs, row } = shot;
  setFont(paper, 700, row.numberFont);
  const widest = Math.max(1, ...towers.map((tower) => paper.measureText(exact(tower.c.a)).width));
  const numberSize = Math.min(row.numberFont, (row.numberFont * (row.pitch - 8)) / widest);
  let nameSize = fs;
  setFont(paper, 600, nameSize);
  const widestLine = (c) => {
    const lines = nameLines(paper, c.name, row.pitch - 10);
    return Math.max(...lines.map((line) => paper.measureText(line).width));
  };
  const longest = Math.max(1, ...towers.map((tower) => widestLine(tower.c)));
  if (longest > row.pitch - 6) nameSize *= (row.pitch - 6) / longest;
  const beside = placeAmountTags(scene);
  for (const tower of towers) writeTowerWords(scene, tower, numberSize, nameSize, beside);
  paper.globalAlpha = 1;
  paper.textBaseline = 'middle';
  paper.textAlign = 'left';
  writeRoundTags(scene);
  paper.globalAlpha = 1;
  for (const tag of beside) {
    setFont(paper, 700, fs + 1);
    write(paper, tag.text, tag.x, tag.y, INK, 5);
  }
}
// The amounts beside an opened tower, measured in the font they are written in: on its right, or
// on its left where the canvas ends. Each as { text, x, y, w }
function placeAmountTags(scene) {
  const { paper, shot } = scene;
  const { toScreen } = scene.tools;
  const { W, u, cam, fs } = shot;
  const scale = u * cam.z;
  setFont(paper, 700, fs + 1);
  return scene.amountTags.map(([text, c, z]) => {
    const [x, y] = toScreen(c.x, c.y, z);
    const w = paper.measureText(text).width;
    const gap = c.b * ROOT * scale + 8;
    const onTheLeft = x + gap + w > W - 6;
    return { text, x: onTheLeft ? x - gap - w : x + gap, y, w };
  });
}
// The number on top of tower c and the lines of its name below it, as far as they show (c.lab). For
// the opened or pointed tower also its layer, where no line of months or groups stands below the
// row. A grey word that the card of an opened tower covers is left out, so that no half word shows
// at the card's edge, and a grey number gives way to the amounts beside an opened tower (beside)
function writeTowerWords(scene, { c, i }, numberSize, nameSize, beside) {
  const { paper, data, shot, roof } = scene;
  const { toScreen } = scene.tools;
  const { W, sel, hov, u, cam, tilt, row } = shot;
  if (c.lab < 0.02) return;
  const scale = u * cam.z;
  const grey = greyed(shot, i);
  paper.globalAlpha = c.lab;
  const x = toScreen(c.x, c.y)[0];
  const y = toScreen(c.x, c.y, roof[i])[1] - c.b * ROOT * scale * tilt - 9;
  const nameY = toScreen(c.x, c.y)[1] + (row.pitch / 2) * tilt + 12 + nameSize;
  const ink = grey ? '#8b8e99' : INK;
  const cover = shot.cover;
  const under = (x, y, w, h) =>
    grey && cover && x + w / 2 > cover[0] && x - w / 2 < cover[2] && y > cover[1] && y - h < cover[3];
  setFont(paper, 700, numberSize);
  const label = exact(c.a); // its number
  const labelWidth = paper.measureText(label).width;
  // whether an amount beside the opened tower (a tag of `beside`) stands on the grey number
  const onLabel = (tag) =>
    grey &&
    tag.x < x + labelWidth / 2 + 4 &&
    tag.x + tag.w > x - labelWidth / 2 - 4 &&
    tag.y > y - numberSize - 10 &&
    tag.y < y + 10;
  if (!under(x, y, labelWidth, numberSize) && !beside.some(onLabel)) {
    write(paper, label, x, y, ink);
    shot.marks.push({ i, text: label, x, y, w: labelWidth, h: numberSize });
  }
  setFont(paper, 600, nameSize);
  const lines = nameLines(paper, c.name, row.pitch - 10);
  lines.forEach((line, k) => {
    const lineY = nameY + k * (nameSize + 3);
    if (under(x, lineY, paper.measureText(line).width, nameSize)) return;
    write(paper, line, x, lineY, ink);
    shot.marks.push({ i, text: line, x, y: lineY, w: paper.measureText(line).width, h: nameSize });
  });
  if (namesLayer(shot) && (i === sel || (i === hov && sel === null))) {
    setFont(paper, 600, nameSize - 1);
    const layer = layerName(data, c.floor);
    const halfWidth = paper.measureText(layer).width / 2 + 4;
    const layerX = Math.max(halfWidth, Math.min(W - halfWidth, x)); // inside the canvas
    write(paper, layer, layerX, nameY + lines.length * (nameSize + 3) + 1, TEXT[c.color]);
  }
}
// Chapter 5: beside each round of a lab its amount and the names of its investors
function writeRoundTags(scene) {
  const { paper, data, shot } = scene;
  const { toScreen } = scene.tools;
  const { row } = shot;
  for (const [round, c, z] of scene.roundTags) {
    const size = row.roundFont;
    const [x, y] = toScreen(c.x, c.y, z);
    const x0 = x + row.wide / 2 + 14;
    const pad = round.label ? size * 7 : 0;
    const names = wrap(round.who, Math.floor((row.roundRoom - size * 7) / (size * 0.53)));
    const i = data.companies.indexOf(c);
    const ink = greyed(shot, i) ? '#8b8e99' : INK;
    setFont(paper, 700, size);
    if (round.label) write(paper, round.label, x0, y, ink);
    setFont(paper, 400, size);
    names.forEach((line, k) => {
      const lineY = y + (k - (names.length - 1) / 2) * (size + 3);
      write(paper, line, x0 + pad, lineY, ink);
      const w = paper.measureText(line).width;
      shot.marks.push({ i, text: line, x: x0 + pad + w / 2, y: lineY + size / 2, w, h: size, round: 1 });
    });
  }
}
// Chapter 1: the names of the largest towers, as many as fit without covering each other. The
// opened and the pointed tower first, with their dollars
function writeCityNames(scene) {
  const { paper, shot, towers, roof } = scene;
  const { toScreen } = scene.tools;
  const { W, sel, hov, u, cam, tilt, fs } = shot;
  const scale = u * cam.z;
  const used = []; // the rectangles taken so far, [left, top, width, height]
  const order = towers
    .slice()
    .sort((a, b) => (b.i === sel) - (a.i === sel) || (b.i === hov) - (a.i === hov) || b.c.a - a.c.a);
  for (const { c, i } of order) {
    const strong = i === sel || i === hov;
    if (c.lab < 0.02 || !(strong || c.a >= shot.minName)) continue;
    setFont(paper, strong ? 700 : 600, fs);
    const text = strong ? c.name + '  ' + exact(c.a) : c.name;
    const point = toScreen(c.x, c.y, roof[i]); // the middle of its roof
    const w = paper.measureText(text).width;
    const x = Math.max(w / 2 + 6, Math.min(W - w / 2 - 6, point[0]));
    const y = point[1] - scale * c.b * tilt * ROOT - 7;
    const place = [x - w / 2 - 4, y - fs, w + 8, fs + 6];
    if (!strong && used.some((taken) => overlaps(place, taken))) continue;
    used.push(place);
    paper.globalAlpha = c.lab;
    write(paper, text, x, y, INK);
  }
  paper.globalAlpha = 1;
}
// ---------- the words of the chapters, all from the data

// "A", "A and B", "A, B and C"
function joinNames(names) {
  if (names.length < 2) return names.join('');
  return names.slice(0, -1).join(', ') + ' and ' + names[names.length - 1];
}

// The words of ranking g: [first sentence, second sentence, small line]. A sentence is a list of
// texts and of lists of names, which the page writes in bold and joins as "A, B and C". The second
// sentence is null in every ranking now; writeChapterWords() would write one in italics. The names
// and the numbers come with the data (data.said); here they get their words. A name with a full
// stop of its own at the end of a sentence gets a second one, as in whereItGoes
function chapterWords(data, g) {
  const said = data.said[g];
  const one = said?.names?.length === 1;
  const nothing = (text) => [[text], null, ''];
  if (g === 'inv') {
    if (!said.names.length) return nothing('No investment is counted here yet.');
    if (said.share > 50) return [['Investors put most of their money into ', said.names, '.'], null, ''];
    return [['The most investment goes to ', said.names, '.'], null, ''];
  }
  if (g === 'ord') {
    if (!said.names.length) return nothing('No order is counted here yet.');
    return [['', said.names, ` ${one ? 'gets' : 'get'} the most orders.`], null, ''];
  }
  if (g === 'pay') {
    if (!said.names.length) return nothing('No order is counted here yet.');
    const sentence = ['', said.names, ` ${one ? 'is' : 'are'} behind ${said.share}% of all orders.`];
    return [sentence, null, 'What their own customers pay them is not in this data.'];
  }
  if (g === 'fund') {
    if (!data.labs.length) return nothing('No order is counted here yet, so there is no largest payer.');
    if (!said) {
      return [['These are the rounds behind ', data.labs, '.'], null, 'Agreed in the deals counted here.'];
    }
    // said.more: a round names more payers than the sentence
    const others = said.more ? [...said.others, 'others'] : said.others;
    const orders = `, and ${said.lab} orders ${exact(Math.round(said.orders))} from them.`;
    let together = '';
    if (said.together && others.length) {
      together = `, ${exact(said.together)} of it together with ${joinNames(others)}`;
    }
    const small = `Their rounds bring ${said.upto ? 'up to ' : ''}${exact(said.rounds)}${together}.`;
    return [['', said.names, ' put money into ', [said.lab], orders], null, small];
  }
  if (g === 'dep') {
    const cut = data.cut;
    // the companies left without orders: less than $50 m left counts as none
    const none = data.rank.dep.filter((q) => ordersLeft(q, cut) < 0.05);
    if (!data.labs.length) return nothing('No order is counted here yet.');
    const small = 'This subtracts agreed orders. It is no forecast.';
    if (!cut.length) return [['Switch ', data.labs, ' off and see which orders go.'], null, small];
    const who = cut.length > 1 ? ['Without both, ', [], ''] : ['Without ', cut, ', '];
    // the first order of $1 bn or more that a payer switched off shares with another payer
    const shared = data.list.filter((l) => l.g === 'ord' && l.n > 1 && cut.includes(l.by) && l.usd >= 1)[0];
    let also = '';
    if (shared) {
      const coBuyers = shared.who.split(/, /).filter((name) => name !== shared.by);
      // a receiver whose name ends in a full stop ("Inc.") gets a second one, as in whereItGoes;
      // that goes to Q (contract of package 018, Step 5b)
      also = ` ${coBuyers.join(' and ')} is co-buyer at ${shared.to}.`;
    }
    let rest;
    if (none.length > 1) rest = ` and ${none.length - 1} more have no orders left here.`;
    else if (none.length) rest = ' has no orders left here.';
    else rest = 'every company keeps some orders.';
    return [[...who, none.length ? [none[0].name] : [], rest], null, small + also];
  }
  // chapter 3, the newcomers
  const { payer, most, count } = said;
  const months = 'January February March April May June July August September October November December';
  const since = months.split(' ')[Number(data.new.since.slice(5)) - 1];
  const small = `First seen here since ${since}: cloud and data centre companies with $1 bn or more.`;
  if (!count) return [[`No new name got its first money here since ${since}.`], null, small];
  if (count === 1) {
    if (most) return [['The one new name gets most of its money from ', [payer], '.'], null, small];
    return [[`1 new name got its first money here since ${since}.`], null, small];
  }
  if (most * 2 > count) {
    return [[`${most} of the ${count} new names get most of their money from `, [payer], '.'], null, small];
  }
  return [[`${count} new names got their first money here since ${since}.`], null, small];
}
// The total of chapter 1: "$2.29 trillion"
const trillion = (v) => '$' + (v / 1000).toFixed(2) + ' trillion';

// ---------- the page: what the visitor sees and does
prepare(data);
// The element of the page with this id
const $ = (id) => document.getElementById(id);
const canvas = $('city');
const paper = canvas.getContext('2d');
// reduced motion: every move ends at once, and Explore stands still
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
// What the visitor chose, and what follows from it:
// - ch: where on its path the page is: CITY (1), the city of chapter 1; RANKING (2), a ranking of
//   chapters 2 to 6, which g names; EXPLORE ('x')
// - g: the ranking: 'inv' and 'ord' (chapter 2: investments and orders), 'new' (chapter 3), 'pay'
//   (chapter 4), 'fund' (chapter 5), 'dep' (chapter 6). In chapter 1 and in Explore it is the one of
//   PATH
// - view: what Explore shows: 'city', 'world', or 'usa', the United States from near
// - measure: what the towers of Explore show: 'rec', what a company receives, or 'pay', what it
//   pays (spec 020)
// - zoom and pan: how far a map of Explore is zoomed in (ZOOM), and how far its middle has moved,
//   { x, y } in units of the ground (spec 020). Every view button and the way into Explore set them
//   back to 1 and NO_PAN
// - turn: how far the visitor has turned the city or the map, in radians (chapter 1 and Explore)
// - sel: the place in data.companies of the opened tower, or null
// - hov: the place of the tower under the pointer or with the focus, or null
// - grp: in Explore the opened layer ({ floor }) or country ({ country }), or null
// - list: what is open below the sentence of a ranking: null (nothing), 'rest' (the rest of the
//   ranking), 'off' (what is not ranked, in chapter 3 what is not shown), or { name }, a company
//   of the rest with its deals
// - top: the room of the sentence above the towers on a phone, in pixels
// - cover, which paint() adds in a ranking: where the card of an opened tower or of a list stands
//   on the canvas, [left, top, right, bottom] in pixels, or null
const state = {
  ch: INTRO,
  g: 'inv',
  view: 'city',
  measure: 'rec',
  zoom: 1,
  pan: NO_PAN,
  turn: 0,
  sel: null,
  hov: null,
  grp: null,
  list: null,
  top: 272,
};
let W = 0;
let H = 0;
let pixelRatio = 1; // device pixels per pixel of the page, at most 2
let hits = []; // the faces of each tower in the last frame, for a click
let lastTime = 0; // the time of the last frame
let frameAsked = 0; // the frame that the browser will run, 0 if none
// The whole shot of the last frame (shotOf): its camera, with what it drew. null before the first
// frame and after a resize. It keeps its old name, which the tests read
let cameraNow = null;
let cameraMove = null; // the camera's move in a chapter: { from, t, d, ease }
let groundKey = ''; // the camera and the opened group with which the ground was drawn
let cardBeside = true; // the window is wider than CARD_BESIDE: the card of Explore stands beside the map
// the first frame starts the intro, or the rain of chapter 1; start() sets it again for the rain
let firstFrame = true;
// Explore begins in the city, as chapter 1 shows it, and turns to the world map WORLD_AFTER
// milliseconds later (spec 020): when that is, 0 when nothing waits for it
const WORLD_AFTER = 900;
let worldAt = 0;
// The ground has a canvas of its own: drawFrame() draws it again only when the camera or the opened
// group has changed, or the font has come
const groundCanvas = document.createElement('canvas');
const groundPaper = groundCanvas.getContext('2d');
const inStory = () => state.ch !== EXPLORE; // in the intro and chapters 1 to 7, not in Explore
// The loop of frames runs only while something moves (in Explore always: see approachTarget);
// wake() asks for the next frame
const wake = () => {
  if (!frameAsked) frameAsked = requestAnimationFrame(frame);
};

// Elements of the page. el(tag, attributes, ...contents): an element with its attributes (css: what
// the script sets on its style) and what it holds, texts and elements. A text from the data is
// always a text, never markup. Lists in the contents are flattened, and empty contents left out
const contents = (list) => list.flat(9).filter((k) => k || k === 0);
const fill = (element, ...list) => element.replaceChildren(...contents(list));
function el(tag, attributes, ...list) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes || {})) {
    if (name === 'css') Object.assign(element.style, value);
    else if (value !== undefined) element.setAttribute(name, value);
  }
  element.append(...contents(list));
  return element;
}
// A link to a source, in a new tab
const sourceLink = (url, text) => el('a', { href: url, target: '_blank', rel: 'noopener' }, text);
// Whether company c has a place in the view of Explore: the city, or the map
const inView = (c) => (state.view === 'city' ? c.city : c.lon !== null);
// "16 Dec 2026" for "2026-12-16"
const day = (date) =>
  Number(date.slice(8)) + ' ' + MONTH[Number(date.slice(5, 7)) - 1] + ' ' + date.slice(0, 4);

// The header: the last run, with or without something new, at full length and short, and the dialog
// of the newest deals. It says that the data grow every filing day (spec 020)
function writeHeader() {
  const run = data.run;
  const short = (date) => day(date).slice(0, -5); // without the year
  const at = short(run.at.slice(0, 10));
  const word = (text) => el('span', { class: 'word' }, text);
  let news = 'nothing new';
  if (run.new) news = `${run.new} new`;
  else if (run.last) news = 'nothing new since ' + short(run.last);
  const read = run.read ? run.read + ' filings read, ' : '';
  const full = `${at}, ${run.at.slice(11)} UTC, ${read}${news}`;
  fill(
    $('asof'),
    el('span', { class: 'far' }, word('Updated every filing day: '), full),
    el('span', { class: 'near2' }, word('Updated '), `${at}, ${run.new ? news : 'nothing new'}`),
  );
  // a day with nothing new names the last day with news: its full line needs more room
  $('asof').classList.toggle('quiet', !run.new && !!run.last);
  const lowerFirst = (text) => text.charAt(0).toLowerCase() + text.slice(1);
  const item = (l) => {
    const when = el('small', null, day(l.day));
    return el('li', null, when, sourceLink(l.src, l.title), el('b', null, lowerFirst(l.amount)));
  };
  // The data hold every deal from filings, the newest first. The window shows eight
  const items = data.news.slice(0, 8).map(item);
  fill($('newest'), items);
}
writeHeader();
// The legend: each layer with its colour
const swatchOf = (layer) => el('i', { class: 'sw', css: { background: DISTRICT[layer.id].color } });
fill($('legend'), data.floors.map((layer) => el('span', null, swatchOf(layer), layer.name)));

// ---------- Explore: the card, and what the visitor does there

// The list of the companies of the view, the most dollars first
function companyPicker() {
  const options = data.companies
    .map((c, i) => ({ c, i }))
    .filter(({ c }) => inView(c))
    .sort((a, b) => b.c.vol - a.c.vol)
    .map(({ c, i }) => el('option', { value: i, selected: i === state.sel ? '' : undefined }, c.name));
  return el(
    'select',
    { id: 'pick', 'aria-label': 'Choose a company' },
    el('option', { value: '' }, 'Choose a company'),
    options,
  );
}
// What x (a company, a layer, a country) receives and pays, in large figures
function twoSums(x) {
  const big = (text) => el('p', { class: text === x.less ? 'big less' : 'big' }, text);
  return el(
    'div',
    { class: 'row' },
    el('div', null, big(amount(x, 'rec')), el('small', null, 'receives')),
    el('div', null, big(amount(x, 'pay')), el('small', null, 'pays')),
  );
}
// A line of the card, and the last one before the list of companies
const note = (...list) => el('small', null, ...list);
const lastNote = (...list) => el('small', { css: { marginBottom: '12px' } }, ...list);
// A country that opens with a click
const countryButton = (name) => el('button', { 'data-land': name }, name);
// The head of a table, and one of its cells
const tableHead = (...names) => el('thead', null, el('tr', null, names.map((name) => el('th', null, name))));
const cell = (content) => el('td', null, content);
// The five countries whose companies receive and pay the most, in the order of the data
// (country_rows in page/story_data.py sorts them by what they receive and pay together)
function countryTable() {
  const rows = data.countries
    .slice(0, 5)
    .map((x) => el('tr', null, cell(countryButton(x.id)), cell(amount(x, 'rec')), cell(amount(x, 'pay'))));
  return el('table', null, tableHead('Head office in', 'receives', 'pays'), el('tbody', null, rows));
}

// What the map shows, in the card of the world and of the United States
const WHERE =
  'A tower stands at the head office, not where the money gets spent. ' +
  'A round of several investors stands at the first one.';

// The lines of the card of the opened company i: its two sums, its head office on the map, the
// note on a round of several payers, and its partners, up to six
function companyLines(i, world) {
  const c = data.companies[i];
  const links = data.links.filter((l) => l.p === i || l.r === i);
  // a partner as a button that opens it
  const partner = (l) => {
    const other = l.p === i ? l.to : l.from;
    return el(
      'li',
      null,
      el(
        'button',
        { 'data-go': other.id },
        el('i', { class: 'sw', css: { background: other.color } }),
        el('span', null, l.p === i ? 'to ' + other.name : 'from ' + l.who),
        l.usd ? el('em', null, money(l.usd)) : el('em', { class: 'less' }, LESS.company),
      ),
    );
  };
  const round = data.links.some((l) => l.p === i && plural(l.who));
  const roundNote =
    'A deal of several payers stands here in full, because its source names this company first and gives ' +
    'no shares.';
  return [
    twoSums(c),
    world && c.place ? note(`Head office in ${c.place}, ${c.country}`) : '',
    // Never shows: startTowers() in prepare() has put the tower's share of standing apart into
    // c.open, over the data's dollars agreed but not final, and in Explore that share is 0. That
    // goes to Q (contract of package 018, Step 5b)
    c.open ? note(`Another ${money(c.open)} is agreed but not final, so it is not in the tower.`) : '',
    round ? note(roundNote) : '',
    links.length
      ? el('ul', null, links.slice(0, 6).map(partner))
      : lastNote('Its partners have no tower: their head office is not known.'),
  ];
}
// The lines of the card of the opened layer or country (group): its two sums and its companies
function groupLines(group) {
  const x = group.floor
    ? data.floors.find((layer) => layer.id === group.floor)
    : countryOf(data, group.country);
  const who = x.n === 1 ? 'One company has' : x.n + ' companies have';
  return [twoSums(x), lastNote(`${who} final deals in dollars here.`)];
}
// The lines of the card of the United States: their two sums, and what comes from abroad
function usaLines() {
  const x = countryOf(data, 'United States');
  const abroad = data.abroad
    .slice(0, 4)
    .map(([name, v]) => el('tr', null, cell(countryButton(name)), cell(v ? money(v) : LESS.abroad)));
  return [
    twoSums(x),
    note(`by ${x.n} companies, most of it among themselves. ${WHERE}`),
    el('table', null, tableHead('From abroad, by head office', 'pays in'), el('tbody', null, abroad)),
  ];
}
// The lines of the card of the world map: the total, and the five largest countries
function worldLines() {
  return [
    el('p', { class: 'big' }, money(data.total)),
    note(`in ${data.deals} final deals. ${WHERE} ${data.said.world.seats} companies are on the map.`),
    countryTable(),
  ];
}
// The lines of the card of the city: the total, what the city shows, and how to read it: a storey
// as in chapter 1 (spec 020)
function cityLines() {
  const city = data.said.city;
  const lines = 'linear-gradient(#2b66ff 0 11px,#ffffff80 11px)'; // a storey of a blue tower
  const storey = el('i', { class: 'sw', css: { background: lines } });
  return [
    el('p', { class: 'big' }, money(data.total)),
    note(
      `in ${data.deals} final deals. Agreed, not necessarily paid. ` +
        `The city shows ${city.companies} companies and ${city.share}% of the dollars between them.`,
    ),
    el('div', { class: 'key' }, storey, `One storey: $${STOREY} bn`),
  ];
}

// The sentence and the card of Explore: of the opened company, of the opened layer or country, of
// the United States, of the world, or of the city
function card() {
  const sel = state.sel;
  const world = state.view !== 'city';
  const grp = state.grp || (state.view === 'usa' ? { country: 'United States' } : null);
  const [first, second] = exploreSentence(data, sel, grp, world, state.measure);
  $('say').className = first.includes('less than') ? 'less' : '';
  fill($('say'), first, second ? el('i', null, second) : '');
  let lines;
  if (sel !== null) lines = companyLines(sel, world);
  else if (state.grp) lines = groupLines(state.grp);
  else if (state.view === 'usa') lines = usaLines();
  else if (world) lines = worldLines();
  else lines = cityLines();
  // an opened company, layer or country has a button back to the whole city or map
  let back = '';
  if (sel !== null || state.grp) back = state.view === 'city' ? 'Back to the whole city' : 'Back to the map';
  // The card ends with the link "All deals" in every state
  fill(
    $('card'),
    lines,
    companyPicker(),
    back ? el('button', { class: 'back', id: 'back' }, back) : '',
    el('p', { class: 'all' }, el('a', { href: 'report.html' }, 'All deals')),
  );
  $('stage').classList.toggle('map', world);
  for (const button of document.querySelectorAll('[data-view]')) {
    button.setAttribute('aria-pressed', button.dataset.view === state.view);
  }
  for (const button of document.querySelectorAll('[data-measure]')) {
    button.setAttribute('aria-pressed', button.dataset.measure === state.measure);
  }
  // the city turns, a map moves and zooms (spec 020)
  const how = world ? 'Drag to move, zoom with + and −' : 'Drag to turn';
  $('hint').textContent = `Point at a tower to see who pays it. ${how}`;
  wake();
}
// Another view of Explore, as it opens: not turned, moved or zoomed
function setView(view) {
  Object.assign(state, { view, turn: 0, zoom: 1, pan: NO_PAN });
}
// The city, the world or the United States, with nothing opened but a company that is there
function showView(view) {
  setView(view);
  state.grp = null;
  state.hov = null;
  if (state.sel !== null && !inView(data.companies[state.sel])) state.sel = null;
  card();
}
// The towers of Explore show what a company receives ('rec') or what it pays ('pay')
function showMeasure(measure) {
  state.measure = measure;
  card();
}
// Zooms a map of Explore by `factor` towards the point px, py of the canvas, within ZOOM: the point
// of the ground under it stays where it is (spec 020). Without a point it zooms towards the middle
function zoomMap(factor, px, py) {
  if (state.ch !== EXPLORE || state.view === 'city') return;
  const zoom = Math.max(ZOOM.min, Math.min(ZOOM.max, state.zoom * factor));
  const k = zoom / state.zoom; // the factor within the limits
  if (k === 1) return;
  const camera = cameraFor(data, state, W, H, cardBeside);
  const point = px === undefined ? { x: camera.cx, y: camera.cy } : groundPoint(camera, px, py);
  state.zoom = zoom;
  const toward = 1 - 1 / k; // the share of the way to the point that the middle goes
  movePan(state.pan.x + (point.x - camera.cx) * toward, state.pan.y + (point.y - camera.cy) * toward);
}
// Moves the middle of a map to `pan` from where it opens, as far as the land of the map reaches:
// from 170 degrees west to 170 degrees east, from 70 degrees north to 50 degrees south
function movePan(x, y) {
  const middle = mapMiddle(state.view);
  const within = (v, from, to) => Math.max(from, Math.min(to, v));
  state.pan = {
    x: within(x, mapX(-170) - middle.x, mapX(170) - middle.x),
    y: within(y, mapY(70) - middle.y, mapY(-50) - middle.y),
  };
  wake();
}
// Moves a map with a drag of dx, dy pixels on the canvas from where it stood at `from` (a pan): the
// land under the pointer goes with it. The drag is turned back by the camera's angle, and its
// height grows by the tilt
function dragMap(from, dx, dy) {
  const camera = cameraFor(data, state, W, H, cardBeside);
  const scale = camera.u * camera.z;
  const X = dx / scale;
  const Y = dy / (scale * camera.tilt);
  const cos = Math.cos(camera.ang);
  const sin = Math.sin(camera.ang);
  movePan(from.x - (X * cos + Y * sin), from.y - (-X * sin + Y * cos));
}
// A company opens, or closes when it is open. Where it has no place in the view, the view changes
function selectCompany(i) {
  const c = data.companies[i];
  state.grp = null;
  state.sel = i === state.sel ? null : i;
  if (state.sel !== null) {
    if (!inView(c)) setView(c.lon !== null ? 'world' : 'city');
    else if (state.view === 'usa' && c.country !== 'United States') setView('world');
  }
  card();
}
// A layer or a country opens, or closes when it is open. The United States on the world map open
// their own view
function selectGroup(group) {
  const same = state.grp && group && state.grp.floor === group.floor && state.grp.country === group.country;
  if (group && group.country === 'United States' && state.view === 'world' && state.sel === null) {
    return showView('usa');
  }
  // the map of the United States opens no country
  if (group && state.view === 'usa' && group.country) group = null;
  state.sel = null;
  state.grp = same ? null : group;
  card();
}
// A view chosen by the visitor: Explore no longer waits to turn to the world map
$('views').addEventListener('click', (e) => {
  const button = e.target.closest('[data-view]');
  if (button) {
    worldAt = 0;
    showView(button.dataset.view);
  }
});
// What the towers show, and the zoom of a map (spec 020)
$('tools').addEventListener('click', (e) => {
  const measure = e.target.closest('[data-measure]');
  const zoom = e.target.closest('[data-zoom]');
  if (measure) showMeasure(measure.dataset.measure);
  else if (zoom) zoomMap(zoom.dataset.zoom === 'in' ? ZOOM_STEP : 1 / ZOOM_STEP);
});
// A click in the card: a partner, a country, or "Back"
$('card').addEventListener('click', (e) => {
  const partner = e.target.closest('[data-go]');
  const country = e.target.closest('[data-land]');
  if (partner) {
    selectCompany(Number(partner.dataset.go));
  } else if (country) {
    state.sel = null;
    const name = country.dataset.land;
    if (name === 'United States') {
      showView('usa');
    } else {
      if (state.view === 'usa') setView('world');
      state.grp = { country: name };
      card();
    }
  } else if (e.target.id === 'back') {
    state.sel = null;
    state.grp = null;
    card();
  }
});
// A company chosen in the list; the list keeps the focus, although card() has made it anew
$('card').addEventListener('change', (e) => {
  if (e.target.id === 'pick') {
    const value = e.target.value;
    // The empty choice ("Choose a company") closes the company: state.sel becomes null, and card()
    // writes the card of the whole view. Any other choice opens its company (selectCompany), and
    // card() writes the same card once more. state.sel becomes null first also for any other
    // choice, because selectCompany toggles: choosing the company that is open must keep it open
    state.sel = null;
    if (value !== '') selectCompany(Number(value));
    card();
    $('pick').focus();
  }
});

// Whether the point x, y lies inside the polygon p: a line from it to the right crosses p's edges
// an odd number of times
function insidePolygon(p, x, y) {
  let inside = false;
  for (let i = 0; i < p.length; i++) {
    const j = i === 0 ? p.length - 1 : i - 1; // the corner before corner i: the edge from j to i
    const crosses = (p[i][1] > y) !== (p[j][1] > y);
    if (crosses && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) {
      inside = !inside;
    }
  }
  return inside;
}
// Where the pointer of an event is on the canvas
function pointerAt(e) {
  const box = canvas.getBoundingClientRect();
  return [e.clientX - box.left, e.clientY - box.top];
}
// The tower at x, y of the canvas, or null. The towers in front were drawn last, so they are asked
// first
function towerAt(x, y) {
  for (let i = hits.length - 1; i >= 0; i--) {
    if (hits[i].faces.some((face) => insidePolygon(face, x, y))) return hits[i].i;
  }
  return null;
}
// A drag that turns the city or moves a map: where it started, the turn and the pan at its start,
// and whether it has moved
let drag = null;
// The pointers on the canvas, by their id: where each is, [x, y] of the window. Two of them on a map
// zoom it (spec 020): pinch holds their distance, their middle on the canvas, the zoom and the pan
// when they began
const pointers = new Map();
let pinch = null;
// Chapter 1 and Explore can be turned
const turnable = () => state.ch === CITY || state.ch === EXPLORE;
// A map of Explore is shown: a drag moves it, and it zooms
const onMap = () => state.ch === EXPLORE && state.view !== 'city';
// The city turns all the way round, the map at most 0.7 either way
const limitTurn = (a) => (state.ch === CITY || state.view === 'city' ? a : Math.max(-0.7, Math.min(0.7, a)));
canvas.addEventListener('pointerdown', (e) => {
  pointers.set(e.pointerId, [e.clientX, e.clientY]);
  if (pointers.size === 2 && onMap()) {
    // a second finger: the two zoom the map, and nothing opens when they lift
    const [a, b] = [...pointers.values()];
    const box = canvas.getBoundingClientRect();
    const middle = [(a[0] + b[0]) / 2 - box.left, (a[1] + b[1]) / 2 - box.top];
    pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, middle, zoom: state.zoom, pan: state.pan };
    if (drag) drag.moved = true;
    return;
  }
  drag = { x: e.clientX, y: e.clientY, a: state.turn, pan: state.pan, moved: false };
  try {
    canvas.setPointerCapture(e.pointerId);
  } catch {
    // a pointer that has gone already cannot be captured; the drag works without it
  }
});
// Two fingers on a map: as they part or close, the map zooms towards the point between them where
// they began, and it follows that point as they move
function pinchMap() {
  const [a, b] = [...pointers.values()];
  const box = canvas.getBoundingClientRect();
  const middle = [(a[0] + b[0]) / 2 - box.left, (a[1] + b[1]) / 2 - box.top];
  state.zoom = pinch.zoom;
  state.pan = pinch.pan;
  zoomMap(Math.hypot(a[0] - b[0], a[1] - b[1]) / pinch.d, ...pinch.middle);
  dragMap(state.pan, middle[0] - pinch.middle[0], middle[1] - pinch.middle[1]);
}
canvas.addEventListener('pointermove', (e) => {
  if (pointers.has(e.pointerId)) pointers.set(e.pointerId, [e.clientX, e.clientY]);
  if (pinch && pointers.size === 2) {
    pinchMap();
    return;
  }
  if (drag) {
    const dx = e.clientX - drag.x; // pixels across since the drag began
    const dy = e.clientY - drag.y; // and down
    if (Math.hypot(dx, dy) > 5) drag.moved = true;
    if (drag.moved && turnable() && !data.rain && !pinch) {
      if (onMap()) dragMap(drag.pan, dx, dy);
      else state.turn = limitTurn(drag.a - dx * 0.006);
      canvas.classList.add('drag');
      wake();
    }
    return;
  }
  // the pointer is a hand over a tower, and in Explore over a layer or a country
  const [x, y] = pointerAt(e);
  const i = towerAt(x, y);
  const overGround = !inStory() && !!(cameraNow && groundAt(data, cameraNow, x, y));
  canvas.classList.toggle('hot', i !== null || overGround);
  if (i !== state.hov) {
    state.hov = i;
    wake();
  }
});
// A click that was no drag: a tower opens, or in Explore a layer or a country
canvas.addEventListener('pointerup', (e) => {
  pointers.delete(e.pointerId);
  if (drag && !(drag.moved && turnable())) {
    const [x, y] = pointerAt(e);
    const i = towerAt(x, y);
    if (inStory()) pickTower(i);
    else if (i !== null) selectCompany(i);
    else selectGroup(cameraNow && groundAt(data, cameraNow, x, y));
  }
  endDrag();
});
// The end of a drag, and of two fingers once one of them has lifted: the finger that stays moves
// nothing until it lifts too
function endDrag() {
  drag = null;
  if (pointers.size < 2) pinch = null;
  canvas.classList.remove('drag');
}
canvas.addEventListener('pointercancel', (e) => {
  pointers.delete(e.pointerId);
  endDrag();
});
// The wheel zooms a map towards the pointer (spec 020). A line of the wheel counts as 16 pixels
canvas.addEventListener(
  'wheel',
  (e) => {
    if (!onMap()) return;
    e.preventDefault();
    const pixels = e.deltaY * (e.deltaMode === 1 ? 16 : 1);
    zoomMap(Math.exp(-pixels * 0.0015), ...pointerAt(e));
  },
  { passive: false },
);
canvas.addEventListener('pointerleave', () => {
  state.hov = null;
  wake();
});
// In Explore the arrow keys turn the city or the map
canvas.addEventListener('keydown', (e) => {
  const turn = { ArrowLeft: 0.12, ArrowRight: -0.12 }[e.key]; // in radians
  if (turn && !inStory()) {
    state.turn = limitTurn(state.turn + turn);
    wake();
    e.preventDefault();
  }
});
// ---------- chapters

// The places of the path through the page: chapter 1, the six rankings of chapters 2 to 6, and
// Explore. Places count from 0, and chapter 2 has two places, 1 (investments) and 2 (orders), which
// share its button; so places 3 to 6 are chapters 3 to 6. The chapter buttons hold a place
// (data-go-to). The button "Next" names the place after the one shown
const PATH = [
  [CITY, 'inv'], // How big?
  [RANKING, 'inv'], // Who gets it?
  [RANKING, 'ord'], // Where do the orders go?
  [RANKING, 'new'], // Who is new?
  [RANKING, 'pay'], // Who pays?
  [RANKING, 'fund'], // Who funds them?
  [RANKING, 'dep'], // Who depends on them?
  [PROOF, 'proof'], // How do we know?
  [EXPLORE, 'dep'], // Explore
];
const NEXT = [
  'Who gets it?',
  'Where do the orders go?',
  'Who is new?',
  'Who pays?',
  'Who funds them?',
  'Who depends on them?',
  'How do we know?',
  'Explore',
];
// The place of PATH that is shown
function placeNow() {
  if (state.ch === INTRO) return -1; // before the path: the arrow and Next lead to place 0
  if (state.ch === CITY) return 0;
  if (state.ch === PROOF) return 7;
  if (state.ch === EXPLORE) return 8;
  return { inv: 1, ord: 2, new: 3, pay: 4, fund: 5, dep: 6 }[state.g];
}
// A company's name in bold, in the colour of its layer
const nameColor = (name) => {
  const c = data.companies.find((c) => c.name === name);
  return c ? TEXT[c.color] : INK;
};
const boldName = (name) => el('b', { css: { color: nameColor(name) } }, name);
// The row of the ranking that is shown
const rowNow = () => rowOf(data, W, H, state.top, state.g, state.sel);
// What planChapter needs besides the state (its `plan`): the row, the row of the orders, the height
// of the canvas, the camera's unit, the chapter before (was: CITY, RANKING or EXPLORE), and whether
// to jump to the end
const planInput = (was, jump) => ({
  ...rowNow(),
  back: rowOf(data, W, H, state.top, 'ord'),
  H,
  u: cameraFor(data, state, W, H, cardBeside).u,
  was,
  jump,
});

// Goes to a place of PATH. The camera moves there in 1.35 seconds, from one ranking to another in 1
// millisecond, so at once
function goTo(place) {
  if (state.ch === INTRO && place === 0) return start();
  const [ch, g] = PATH[place];
  const was = state.ch;
  if (place === placeNow() && state.sel === null && !state.list) return;
  // a flight or a rain that is still going ends here; what has landed of the rain stays
  data.fly = null;
  if (data.rain) {
    const t = performance.now();
    for (const c of data.companies) {
      if (c.city) c.a = landed(c, t);
    }
    data.rain = null;
  }
  Object.assign(state, { ch, g, sel: null, hov: null, grp: null, list: null, turn: 0 });
  data.cut = [];
  // Explore begins with the towers of chapter 1 in the city, then turns to the world map, with
  // reduced motion at once (spec 020)
  worldAt = 0;
  if (ch === EXPLORE) {
    setView(calm ? 'world' : 'city');
    state.measure = 'rec';
    if (!calm) worldAt = performance.now() + WORLD_AFTER;
  }
  paint();
  // The words fade in after the towers (the style in page/story.py): after 3 seconds where blocks
  // fly first ('late': chapters 4 and 5), else after about 1.5 seconds. They fade when the page
  // comes to a ranking from chapter 1 or Explore, and whenever chapter 3 or 4 begins. From one
  // ranking to another they show at once, also from chapter 4 to chapter 5 while its blocks fly, as
  // in the prototype; that goes to Q (contract of package 018, Step 5b). The class is added after
  // paint(), which sets the class of the stage anew (paintStage)
  if (ch === RANKING && (was !== RANKING || g === 'new' || g === 'pay')) {
    $('stage').classList.add({ pay: 'late', fund: 'late', new: 'fresh', dep: 'fresh' }[g] || 'arrive');
  }
  const t = performance.now();
  cameraMove = null;
  if (!calm && cameraNow && ch !== EXPLORE) {
    const d = was === RANKING && ch === RANKING ? 1 : 1350;
    cameraMove = { from: { ...cameraNow }, t, d, ease: EASE.io };
  }
  if (ch === EXPLORE) {
    for (const c of data.companies) {
      c.tw = [];
      c.hop = 0;
      c.open = 0;
      c.p = 0;
    }
  } else if (ch !== PROOF) {
    // chapter 7 draws no tower of a company: they wait where they are for the next chapter
    planChapter(data, state, t, planInput(was, calm));
  }
  wake();
}
// Leaves the intro for chapter 1: its rain starts with the next frame, as on a first visit
function start() {
  if (state.ch !== INTRO) return;
  state.ch = CITY;
  state.g = 'inv';
  firstFrame = true;
  paint();
  wake();
}
// The name at the top leads back to the intro, which plays again from its start
function showIntro() {
  if (state.ch === INTRO) return;
  data.fly = null;
  data.rain = null;
  data.cut = [];
  worldAt = 0;
  Object.assign(state, { ch: INTRO, g: 'inv', sel: null, hov: null, grp: null, list: null, turn: 0 });
  startTowers(data);
  for (const c of data.companies) c.tw = [];
  data.intro = { t0: calm ? -1e9 : performance.now() };
  cameraMove = null;
  paint();
  wake();
}
// Chapter 6: one of the two largest payers is switched off or on again, and the towers sink or rise
// to what is left
function switchPayer(name) {
  if (state.g !== 'dep' || state.ch !== RANKING) return;
  state.sel = null;
  state.list = null;
  if (data.cut.includes(name)) {
    data.cut = data.cut.filter((payer) => payer !== name);
  } else {
    // in the order of data.labs, so that the sentence names them in that order
    const byLab = (a, b) => data.labs.indexOf(a) - data.labs.indexOf(b);
    data.cut = [...data.cut, name].sort(byLab);
  }
  const t = performance.now();
  rowNow().list.forEach((q, r) => {
    const c = data.companies[q.i];
    const a = ordersLeft(q, data.cut);
    // a move of the height that is not over gives way to this one
    for (const move of c.tw) delete move.w.a;
    c.tw.push({ w: { a }, t0: t + r * 35, d: 800, ease: EASE.io });
    if (calm) {
      c.a = a;
      c.tw = [];
    }
  });
  paint();
  wake();
}
// A click on tower i in chapters 1 to 6, or on none (null): it opens, or closes when it is open.
// Not while blocks fall or fly, nor on a tower of a ranking that still moves. In a ranking the
// camera follows in 450 milliseconds
function pickTower(i) {
  if (data.rain || data.fly) return;
  if (state.ch === RANKING && i !== null && data.companies[i].tw.length) return;
  state.sel = i === state.sel ? null : i;
  state.list = null;
  state.hov = null;
  if (state.ch === RANKING && !calm && cameraNow) {
    cameraMove = { from: { ...cameraNow }, t: performance.now(), d: 450, ease: EASE.io };
  }
  if (state.ch === RANKING) paint();
  wake();
}

// ---------- the words below the sentence: deals and lists

const sourceOf = (l) => sourceLink(l.src, l.via);
// The deals that are not ranked: what each one is (WHAT), and why it does not count (WHY_NOT).
// 'unstated': the kind of the deal was not confirmed in its filing
const WHAT = {
  guarantee: 'A guarantee by',
  takeover: 'A takeover by',
  lease: 'Equipment on lease from',
  backlog: 'A backlog of orders from',
  unstated: 'A deal with',
};
const WHY_NOT = {
  guarantee: 'It brings no cash.',
  takeover: 'It pays the old owners.',
  lease: 'It is neither cash nor an order.',
  backlog: 'It adds up all the orders the company has, not one deal.',
  unstated: 'Its kind was not confirmed in the filing.',
};
// "Inc." ends a sentence by itself
const endSentence = (text) => (text.endsWith('.') ? text : text + '.');
// A deal in the list of an opened tower; `lost`: chapter 6, an order of a payer that is switched
// off. Where the ledger says how many years a deal runs, its amount says so (spec 019)
function dealItem(l, lost) {
  const what = WHAT[l.g];
  const words = what ? what + ' ' + endSentence(l.who) + ' ' + WHY_NOT[l.g] + ' Not counted.' : l.who;
  const term = l.y ? ` over ${l.y} ${l.y === 1 ? 'year' : 'years'}` : '';
  return el(
    'li',
    { class: what ? 'off' : lost ? 'lost' : undefined },
    el('b', null, amountText(l) + term),
    el('span', null, words),
    el('small', null, day(l.day) + ' · ', sourceOf(l)),
  );
}
// An order of an opened payer, with the payers that order together with it
function orderItem(l) {
  const together = l.n > 1 ? `, ordered by ${l.who.replace(/, ([^,]*)$/, ' and $1')} together` : '';
  return el(
    'li',
    null,
    el('b', null, amountText(l)),
    el('span', null, `${l.to}${together}`),
    el('small', null, day(l.day) + ' · ', sourceOf(l)),
  );
}
// The lines of the ranking whose companies have no tower in the row, and their dollars
function restOfRanking() {
  const inRow = rowNow().list;
  const rest = data.rank[state.g].filter((q) => !inRow.includes(q));
  let usd = 0;
  for (const q of rest) usd += q.usd;
  return { lines: rest, usd };
}
const KIND = {
  guarantee: ['a guarantee', 'guarantees'],
  takeover: ['a takeover', 'takeovers'],
  lease: ['a lease', 'leases'],
  backlog: ['a backlog', 'backlogs'],
  unstated: ['a deal of unconfirmed kind', 'deals of unconfirmed kind'],
};
// The deals that are not ranked, the words for their kinds ("a guarantee, takeovers and a lease"),
// and why
const notRanked = data.list.filter((l) => WHAT[l.g]);
const notRankedKinds = joinNames(
  Object.keys(KIND)
    .map((kind) => {
      const n = notRanked.filter((l) => l.g === kind).length;
      return n ? KIND[kind][n > 1 ? 1 : 0] : '';
    })
    .filter(Boolean),
);
// Why: each reason that one of them has, in one sentence
const hasKind = (...kinds) => notRanked.some((l) => kinds.includes(l.g));
const reasons = [
  hasKind('guarantee', 'takeover', 'lease') ? 'the companies get no cash and no order' : '',
  hasKind('backlog') ? 'a backlog adds up many orders' : '',
  hasKind('unstated') ? 'the kind of the deal was not confirmed' : '',
].filter(Boolean);
const notRankedReason = reasons.length
  ? reasons[0].charAt(0).toUpperCase() + reasons.join(', or ').slice(1) + '.'
  : '';
// The words on the two switches of chapter 2
const SWITCH = { inv: 'Investments', ord: 'Orders' };

// Everything that is text: the class of the stage, the chapter buttons, the sentence and what
// stands below it, the buttons below the row, and a real button over each tower. fit() runs twice:
// first to take back the places of the last ranking, before chapter 1 and Explore return, then
// once all words of a ranking stand, before the card is measured
function paint() {
  const ch = state.ch;
  const open = state.sel !== null || state.list;
  paintStage(open);
  const say = $('say');
  const under = $('under');
  fill(under);
  $('shut').hidden = !(open && ch === RANKING);
  fit();
  $('ways').hidden = ch !== PROOF;
  if (ch === EXPLORE) return card();
  if (ch === INTRO) return writeIntro(say, under);
  if (ch === PROOF) return writeProof(say, under);
  if (ch === CITY) return writeTotal(say, under);
  for (const button of document.querySelectorAll('[data-g]')) {
    const g = button.dataset.g; // 'inv' or 'ord'
    button.setAttribute('aria-pressed', g === state.g);
    fill(button, SWITCH[g] + ' ', el('span', null, exact(Math.round(data.sum[g]))));
  }
  // the company of the opened tower, or of a line of the list of the rest
  const company = state.sel !== null ? data.companies[state.sel].name : state.list && state.list.name;
  if (company) {
    // the blocks that the opened tower comes apart into (drawChapter)
    if (state.sel !== null) data.companies[state.sel].deals = dealsOf(data, state.g, state.sel);
    writeCompany(company, say, under);
  } else if (state.list === 'rest') {
    writeRest(say, under);
  } else if (state.list === 'off' && state.g === 'new') {
    writeNotShown(say, under);
  } else if (state.list === 'off') {
    writeNotRanked(say, under);
  } else {
    writeChapterWords(say, under);
  }
  paintButtonsBelow();
  fill($('rank'), rowNow().list.map(towerButton));
  fit();
  // where the card of an opened tower or list stands on the canvas: no grey word is drawn half
  // under it
  if (open) {
    const canvasBox = canvas.getBoundingClientRect();
    const cardBox = $('tale').getBoundingClientRect();
    state.cover = [
      cardBox.left - canvasBox.left,
      cardBox.top - canvasBox.top,
      cardBox.right - canvasBox.left,
      cardBox.bottom - canvasBox.top,
    ];
  } else {
    state.cover = null;
  }
}
// The class of the stage, the chapter buttons and the button "Next"
function paintStage(open) {
  const ch = state.ch;
  let classes = ch === EXPLORE ? 'x' : 'story c' + ch + ' g-' + state.g;
  if (open && ch === RANKING) classes += ' open';
  if (state.list && ch === RANKING) classes += ' long';
  $('stage').className = classes;
  // the two places of chapter 2 share its button. data-go-to is a text, and == compares it with the
  // number of the place
  for (const button of document.querySelectorAll('[data-go-to]')) {
    const on = button.dataset.goTo == (placeNow() === 2 ? 1 : placeNow());
    button.setAttribute('aria-current', on ? 'step' : 'false');
  }
  $('next').hidden = ch === EXPLORE;
  if (ch === INTRO) $('next').textContent = 'Start';
  else if (ch !== EXPLORE) $('next').textContent = 'Next: ' + NEXT[placeNow()];
}
// The intro: the question, why this project is there, and three lines on what its picture shows,
// which come one after the other with it (the style in page/story.py): what a filing is, which of
// them report a deal, and when a deal counts, with the colours of the six layers (spec 020)
function writeIntro(say, under) {
  say.className = 'intro';
  fill(say, 'Who pays for the AI boom?');
  const proof = data.proof;
  const { fromFilings, fromLists } = introDeals(data);
  const swatch = (background) => el('i', { class: 'sw', css: { background } });
  const span = proof.first ? ` from ${shortDay(proof.first)} to ${shortDay(proof.last)}` : '';
  const line = (k, color, text) => el('p', { class: 'line l' + k }, swatch(color), el('span', null, text));
  const layers = data.floors.map((layer) => el('span', null, swatchOf(layer), layer.name));
  fill(
    under,
    el(
      'p',
      null,
      'Billions are promised every month. Who promised them to whom is spread over thousands of ' +
        'company filings. This project reads them every filing day and shows it.',
    ),
    line(
      1,
      '#d7dae2',
      'Companies must report large agreements to the SEC. These reports are filings: ' +
        `${proof.read.toLocaleString('en-US')} filings read${span}, a row for each filing day.`,
    ),
    line(2, INK, `${proof.flagged} of them report a deal: a language model reads each one and marks those.`),
    line(
      3,
      'linear-gradient(90deg,#e0489b 0 33%,#ffbf1f 33% 66%,#2b66ff 66%)',
      'A deal counts once it is final, names both sides and states dollars: ' +
        `${fromFilings.length} from these filings, ${fromLists.length} more from two public lists. ` +
        'Its colour is the layer of the company that receives the money:',
    ),
    el('div', { class: 'layers l3' }, layers),
  );
}
// How long ago the last run started, in words: "3 hours ago"
function agoText(at) {
  const hours = Math.round((Date.now() - Date.parse(at.replace(' ', 'T') + ':00Z')) / 36e5);
  if (!(hours >= 1)) return 'less than an hour ago';
  if (hours < 48) return hours === 1 ? 'an hour ago' : `${hours} hours ago`;
  return `${Math.round(hours / 24)} days ago`;
}
// Chapter 7: where the dollars come from, how the filings are read and checked, the last run, and
// the two lists with their licence
function writeProof(say, under) {
  say.className = 'mid';
  const by = data.said.from;
  const lists = data.total - by.filing;
  fill(say, `Two public lists bring ${exact(lists)}, the filings read here ${exact(by.filing)}.`);
  const proof = data.proof;
  const run = data.run;
  const short = (date) => day(date).slice(0, -5); // without the year
  const span = proof.first ? ` from ${short(proof.first)} to ${short(proof.last)}` : '';
  const licence = () => sourceLink(data.licence.url, data.licence.name);
  const credits = data.sources.flatMap((source, i) => [
    i ? ' and ' : '',
    sourceLink(source.url, source.name),
    ` (${source.by})`,
  ]);
  fill(
    under,
    el(
      'p',
      null,
      `A language model reads every new filing at the SEC: ${proof.read.toLocaleString('en-US')}${span}. ` +
        `It marked ${proof.flagged} as reporting a deal and quotes each one, and a program finds every ` +
        'quote word for word in its filing.',
    ),
    el(
      'p',
      null,
      `A person labelled ${proof.person.rows} of them without seeing the model's answer: the same as the ` +
        `model for ${proof.person.first} at first, and for ${proof.person.final} after a second look at ` +
        `the quote. Of ${proof.lists.checked} deals of the two lists that have a filing, ` +
        `${proof.lists.agree} agree with it.`,
    ),
    el(
      'p',
      null,
      `Last run: ${day(run.at.slice(0, 10))}, ${run.at.slice(11)} UTC, ${agoText(run.at)}. `,
      `${run.read} filings read that day, ${run.new} new deals. `,
      el('button', { id: 'newest-open', type: 'button' }, 'Newest deals'),
    ),
    el(
      'p',
      { class: 'credits' },
      ...credits,
      ', both ',
      licence(),
      '. Investors can pay for orders with money they put in, so a dollar can count twice.',
    ),
  );
}
// Chapter 1: the total, which moveChapter() counts up while the blocks fall, and what it is
function writeTotal(say, under) {
  say.className = 'one';
  fill(
    say,
    el('span', null, `${data.deals} final deals add up to`),
    el('strong', { id: 'num', 'aria-hidden': 'true' }, trillion(data.total)),
    el('span', { class: 'vh' }, trillion(data.total) + '.'),
  );
  fill(under, el('p', null, 'What was agreed, not what was paid.'));
}
// The list of the rest of the ranking: the companies without a tower in the row, each a button
// that opens its deals
function writeRest(say, under) {
  const rest = restOfRanking();
  say.className = 'mid';
  const pay = state.g === 'pay';
  const usd = exact(rest.usd);
  if (rest.lines.length === 1) say.textContent = `1 more company ${pay ? 'is behind' : 'has'} ${usd}.`;
  else say.textContent = `${rest.lines.length} more companies ${pay ? 'are behind' : 'share'} ${usd}.`;
  const item = (q) => {
    const name = el('span', null, q.name);
    const button = el('button', { 'data-co': q.name }, name, el('b', null, exact(q.usd)));
    return el('li', null, button);
  };
  fill(under, el('ul', { class: 'cols' }, rest.lines.map(item)));
}
// Chapter 3: the companies that got their first money in this time and are not shown, and why
function writeNotShown(say, under) {
  const out = data.new.out;
  say.className = 'mid';
  const its = out.length === 1 ? 'its' : 'their';
  say.textContent = `${out.length} more got ${its} first money here in this time.`;
  const why = (newcomer) => {
    if (newcomer.seen) return 'not new, in this data since ' + day(newcomer.seen);
    if (newcomer.f === 'unplaced') return 'new here, not placed on a layer yet';
    return 'not a cloud or data centre company (' + layerName(data, newcomer.f) + ')';
  };
  const item = (newcomer) =>
    el(
      'li',
      null,
      el('b', null, exact(newcomer.usd)),
      el('span', null, `${newcomer.name}: ${why(newcomer)}`),
      el('small', null, day(newcomer.day)),
    );
  fill(under, el('ul', null, out.map(item)));
}
// The deals that are not ranked, each with what it is and why it does not count
function writeNotRanked(say, under) {
  say.className = 'mid';
  fill(say, `${exact(Math.round(data.sum.off))} are not ranked.`, el('i', null, notRankedReason));
  const item = (l) => {
    const what = l.g === 'unstated' ? endSentence(l.who) + ' ' + WHY_NOT[l.g] : l.who;
    return el(
      'li',
      null,
      el('b', null, amountText(l)),
      el('span', null, `${l.to}: ${WHAT[l.g].toLowerCase()} ${what}`),
      el('small', null, day(l.day) + ' · ', sourceOf(l)),
    );
  };
  fill(under, el('ul', null, notRanked.map(item)));
}
// The words of the chapter, with the names in bold, joined as "A, B and C"
function writeChapterWords(say, under) {
  const [first, second, small] = chapterWords(data, state.g);
  const before = (i, list) => (i ? (i < list.length - 1 ? ', ' : ' and ') : '');
  const names = (list) => list.map((name, i) => [before(i, list), boldName(name)]);
  // a part of a sentence is a text, or a list of names
  const put = (sentence) => sentence.map((part) => (Array.isArray(part) ? names(part) : part));
  say.className = '';
  fill(say, put(first), second ? el('i', null, put(second)) : '');
  fill(under, small ? el('p', null, small) : '');
}
// The buttons below the row: the switches of chapter 6, one for each of the two largest payers, the
// rest of the ranking, and what is not ranked (in chapter 3: not shown)
function paintButtonsBelow() {
  const switchOf = (name) =>
    el('button', { 'data-cut': name, 'aria-pressed': data.cut.includes(name) }, 'Without ' + name);
  fill($('cut'), data.labs.map(switchOf));
  const rest = restOfRanking();
  $('rest').hidden = !rest.lines.length || data.cut.length > 0;
  $('rest').textContent = `${rest.lines.length} more, ${exact(rest.usd)}`;
  const notShown = state.g === 'new' ? data.new.out : notRanked; // what the button below the row lists
  $('off').hidden = ['pay', 'fund', 'dep'].includes(state.g) || !notShown.length;
  if (state.g === 'new') {
    $('off').textContent = 'Not shown: ' + joinNames(data.new.out.map((newcomer) => newcomer.name));
  } else {
    $('off').textContent = `${exact(Math.round(data.sum.off))} not ranked: ${notRankedKinds}`;
  }
}
// A real button over the tower of line q, the k-th of the row, as tall as the tower with its number
// and name, for the keyboard and a screen reader
function towerButton(q, k) {
  const row = rowNow();
  // from 18 pixels above its number to 52 pixels below the baseline, over its name
  const up = q.usd * row.zk + row.wide * TILT + row.numberFont + 18;
  const place = {
    left: W / 2 + row.at[k] - row.pitch / 2 + 'px',
    top: row.base - up + 'px',
    width: row.pitch + 'px',
    height: up + 52 + 'px',
  };
  let what = layerName(data, q.f);
  if (state.g === 'fund') {
    const from = q.lab === undefined ? ' from ' : ' in orders from ';
    what = dealsOf(data, 'fund', q.i).map((l) => amountText(l) + from + l.who).join('; ');
  }
  const label = el('span', { class: 'vh' }, `${q.name}, ${exact(worth(data, state.g, q))}, ${what}`);
  const button = el('button', { 'data-pick': q.i, 'aria-pressed': q.i === state.sel, css: place }, label);
  return el('li', null, button);
}
// The sentence and the list of deals of an opened tower, or of a company of the list of the rest
function writeCompany(company, say, under) {
  const pay = state.g === 'pay';
  const dep = state.g === 'dep';
  const fund = state.g === 'fund';
  // chapter 5: the line of the company; false in the other chapters
  const line = fund && data.rank.fund.find((q) => q.name === company);
  // its line names no lab: a lab of chapter 5 itself, or any company outside chapter 5, where line
  // is false and false?.lab undefined
  const noLab = line?.lab === undefined;
  // its deals of this ranking: a payer's orders; the orders it gets; in chapter 5 a lab's rounds or
  // the orders of the lab; in chapter 3 all it gets
  let belongs;
  if (pay) belongs = (l) => l.g === 'ord' && l.by === company;
  else if (dep) belongs = (l) => l.g === 'ord' && l.to === company;
  else if (fund) {
    const ofLine = (l) => (line.lab === undefined ? l.g === 'inv' : l.g === 'ord' && l.p === line.lab);
    belongs = (l) => l.to === company && ofLine(l);
  } else belongs = (l) => l.to === company && (state.g === 'new' ? !WHAT[l.g] : l.g === state.g);
  const deals = data.list.filter(belongs);
  // and below them its deals that are not ranked, where it receives investments or orders
  const withUnranked = !pay && !dep && noLab;
  const others = withUnranked ? data.list.filter((l) => l.to === company && WHAT[l.g]) : [];
  let v = 0;
  for (const l of deals) v += l.usd;
  say.className = 'mid';
  const gets = {
    inv: 'from investors',
    ord: 'in orders',
    new: 'so far',
    fund: noLab ? 'from investors' : 'in orders from ' + data.companies[line.lab].name,
    dep: 'in orders',
  }[state.g];
  fill(say, boldName(company), ` ${pay ? `is behind orders of ${exact(v)}` : `gets ${exact(v)} ${gets}`}.`);
  if (dep && data.cut.length) {
    const kept = ordersLeft(data.rank.dep.find((q) => q.name === company), data.cut);
    fill(say, boldName(company), ` keeps ${exact(kept)} of ${exact(v)}.`);
  }
  const item = (l) => (pay ? orderItem(l) : dealItem(l, dep && data.cut.includes(l.by)));
  fill(under, el('ul', null, deals.map(item), others.map((l) => dealItem(l))));
}

// Where the style of page/story.py puts the top of the card of an opened tower or of an open list
// (#tale), in pixels from the top of the canvas: CARD_TOP from 700 pixels up (.open #tale), and
// CARD_TOP_PHONE below (.open #tale under max-width: 699px). fit() gives the card its height from
// there. In chapters 3 to 5, and from 700 to 980 pixels, the style puts it elsewhere: see fit()
const CARD_TOP = 124;
const CARD_TOP_PHONE = 104;

// The places of the sentence, the switches and the card. The sentence stands right of the tall
// towers; an opened tower has its card beside it, over the grey ones
function fit() {
  const tale = $('tale');
  const switches = $('switch');
  const cut = $('cut');
  tale.style.cssText = '';
  switches.style.cssText = '';
  cut.style.cssText = '';
  if (state.ch !== RANKING) return;
  const row = rowNow();
  const phone = W < PHONE;
  // the left end of the row
  let x0 = Math.max(28, W * 0.03);
  if (row.at.length) x0 = W / 2 + row.at[0] - row.pitch / 2;
  else if (row.months.length) x0 = W / 2 + row.months[0].from;
  // the top of a tower of n dollars, with its number
  const top = (n) => n * row.zk + row.wide * TILT + row.numberFont + 30;
  const k = state.sel === null ? -1 : row.list.findIndex((q) => q.i === state.sel);
  if (phone) {
    // On a phone the card of an opened tower stands above it, from CARD_TOP_PHONE down to 40
    // pixels above the top of the lifted tower with its number. That is the most the card may
    // grow; the limit is never below 190 pixels
    if (k >= 0) {
      const room = row.base - top(row.list[k].usd) - unitNow() * OPEN_LIFT - 40 - CARD_TOP_PHONE;
      tale.style.maxHeight = Math.max(190, room) + 'px';
    }
    return;
  }
  // The sentence begins after the first towers whose tops reach the upper 46 % of the canvas, at
  // most three. dollarsOf(i): the dollars of the i-th tower; in chapter 2 the larger of the two
  // rankings, which share one scale; in chapters 3 and 5 none, so the sentence begins at the left
  const dollarsOf = (i) => {
    if (state.g === 'pay' || state.g === 'dep') return row.list[i]?.usd || 0;
    if (state.g === 'new' || state.g === 'fund') return 0;
    return Math.max(...['inv', 'ord'].map((g) => data.rank[g][i]?.usd || 0));
  };
  let i = 0;
  while (i < 3 && row.base - top(dollarsOf(i)) < H * 0.46) i++;
  const edge = Math.max(28, W * 0.03);
  const left = x0 + (i ? i + 0.75 : 0) * row.pitch;
  tale.style.left = left + 'px';
  switches.style.left = left + 'px';
  cut.style.left = left + 'px';
  tale.style.right = edge + 'px';
  // An opened tower left of the middle has its card on its right, any other one on its left
  if (k >= 0 && row.at[k] < row.pitch / 4) {
    const after = W / 2 + row.at[k] + row.pitch / 2 + row.numberFont * (state.g === 'pay' ? 6 : 3);
    tale.style.left = Math.max(state.g === 'new' || state.g === 'fund' ? 0 : left, after) + 'px';
  } else if (k >= 0) {
    tale.style.left = edge + 'px';
    tale.style.right = W / 2 - row.at[k] + row.pitch / 2 + 6 + 'px';
  }
  // The card may reach from CARD_TOP to 96 pixels above the bottom of the canvas. So it does in
  // chapters 2 and 6 above 980 pixels. In chapters 3 to 5 the style puts the opened card at 84
  // pixels (.g-new.open #tale, .g-pay.open #tale, .g-fund.open #tale), so there it reaches 40
  // pixels less far down. From 700 to 980 pixels the style puts it at 150 pixels in chapters 2 and
  // 6 (.c2 #tale) and at 104 in chapters 3 to 5, so it may reach 26 pixels further down, or 20 less
  if (k >= 0 || state.list) tale.style.maxHeight = H - CARD_TOP - 96 + 'px';
}
// The camera's unit now
const unitNow = () => cameraFor(data, state, W, H, cardBeside).u;

// Every click on a button of the page outside the card of Explore. clicked(selector): the clicked
// element, or the one around it, that the selector matches
document.addEventListener('click', (e) => {
  const clicked = (selector) => e.target.closest(selector);
  const cutButton = clicked('[data-cut]');
  if (cutButton) {
    // the focus stays on the switch, which paint() has made anew
    const name = cutButton.dataset.cut;
    switchPayer(name);
    [...$('cut').children].find((button) => button.dataset.cut === name)?.focus({ preventScroll: true });
    return;
  }
  const chapter = clicked('[data-go-to]');
  if (chapter) {
    // the button of chapter 2 leaves its ranking of orders where it is
    goTo(chapter.dataset.goTo === '1' && placeNow() === 2 ? 2 : Number(chapter.dataset.goTo));
    return;
  }
  const switched = clicked('[data-g]');
  if (switched) {
    goTo(switched.dataset.g === 'inv' ? 1 : 2);
    return;
  }
  if (clicked('#next')) {
    goTo(placeNow() + 1);
    return;
  }
  if (clicked('#shut')) {
    if (state.sel !== null) {
      pickTower(state.sel);
    } else {
      state.list = null;
      paint();
      wake();
    }
    return;
  }
  if (clicked('#rest') || clicked('#off')) {
    state.sel = null;
    state.list = clicked('#rest') ? 'rest' : 'off';
    paint();
    wake();
    return;
  }
  const rest = clicked('[data-co]');
  if (rest) {
    state.list = { name: rest.dataset.co };
    paint();
    wake();
    return;
  }
  const tower = clicked('[data-pick]');
  if (tower) {
    const i = tower.dataset.pick;
    pickTower(Number(i));
    document.querySelector(`[data-pick="${i}"]`).focus({ preventScroll: true });
    return;
  }
  // the name leads to the intro, the last run to chapter 7; the two dialogs open with their
  // buttons, and close with "Close" or a click beside them, on their backdrop
  if (clicked('#home')) showIntro();
  else if (clicked('#asof')) goTo(PATH.findIndex(([ch]) => ch === PROOF));
  else if (clicked('#law')) $('legal').showModal();
  else if (clicked('#newest-open')) $('news').showModal();
  else {
    const closes = (id) => e.target === $(id) || ($(id).open && clicked('.done'));
    const dialog = ['news', 'legal'].find(closes);
    if (dialog) $(dialog).close();
  }
});
// The tower whose button has the focus or the pointer is the one pointed at
for (const [type, on] of [['focusin', 1], ['focusout', 0], ['pointerover', 1], ['pointerout', 0]]) {
  $('rank').addEventListener(type, (e) => {
    const button = e.target.closest('[data-pick]');
    state.hov = on && button ? Number(button.dataset.pick) : null;
    wake();
  });
}
// The keys: Escape closes an opened tower or list, the arrows go from place to place. Not while a
// dialog is open, in the list of companies, or with a key such as Ctrl
document.addEventListener('keydown', (e) => {
  if (e.defaultPrevented || $('news').open || $('legal').open) return;
  if (e.target.matches('select,input') || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === 'Escape' && inStory() && (state.sel !== null || state.list)) {
    if (state.sel !== null) {
      pickTower(state.sel);
    } else {
      state.list = null;
      paint();
      wake();
    }
  }
  // the place that the key leads to: the next or the one before, if there is one
  const place = placeNow() + ({ ArrowRight: 1, ArrowLeft: -1 }[e.key] || 0);
  if (place !== placeNow() && PATH[place]) {
    e.preventDefault();
    goTo(place);
  }
});

// ---------- the loop of frames

// A new size of the canvas: everything is measured again, the camera jumps, and a ranking stands at
// once
const resizeWatch = new ResizeObserver(() => {
  pixelRatio = Math.min(2, devicePixelRatio || 1);
  W = canvas.clientWidth;
  H = canvas.clientHeight;
  cardBeside = innerWidth > CARD_BESIDE;
  for (const surface of [canvas, groundCanvas]) {
    surface.width = W * pixelRatio;
    surface.height = H * pixelRatio;
  }
  groundKey = '';
  cameraNow = null;
  cameraMove = null;
  if (state.ch === RANKING) {
    paint();
    data.fly = null;
    planChapter(data, state, 0, planInput(RANKING, true));
  }
  wake();
});
resizeWatch.observe(canvas);

// The parts of the camera that move
const CAMERA_PARTS = ['m', 'f', 'ang', 'tilt', 'ox', 'oy', 'zk', 'cx', 'cy', 'z'];
// How close a part of the camera must come to its target in Explore to be there, in its own unit
function tolerance(part) {
  if (part === 'ox' || part === 'oy') return 0.1; // pixels
  if (part === 'zk') return 0.00001; // pixels per billion dollars
  return 0.0001; // shares (m, f), radians (ang), the tilt, units of the ground (cx, cy), the zoom (z)
}

// One frame at time `now` (milliseconds): the camera, the motion of the towers, the ground and the
// towers. It asks for the next frame only while something moves (busy)
function frame(now) {
  frameAsked = 0;
  // the seconds since the last frame, at most 0.034; 0.016 in the first frame and after a pause of
  // 200 milliseconds or more
  let dt = 0.016;
  if (lastTime && now - lastTime < 200) dt = Math.min(0.034, (now - lastTime) / 1000);
  lastTime = now;
  if (!W) return;
  // Explore turns from the city to the world map, unless the visitor has opened something there
  if (worldAt && now >= worldAt) {
    worldAt = 0;
    const untouched = state.view === 'city' && state.sel === null && !state.grp;
    if (state.ch === EXPLORE && untouched) showView('world');
  }
  const target = cameraFor(data, state, W, H, cardBeside);
  if (firstFrame) {
    firstFrame = false;
    if (state.ch === INTRO) data.intro = { t0: calm ? -1e9 : now };
    else beginPage(now, target);
  }
  const { camera, moving } = inStory() ? followCameraMove(now, target) : approachTarget(dt, target);
  let busy = moving;
  if (data.rain) {
    busy = true;
    if (now >= data.rain.end) endRain(now);
  }
  if (inStory()) busy = moveChapter(now, dt, camera.u) || busy;
  else busy = moveExplore(dt, camera.u) || worldAt > 0 || busy;
  const shot = shotOf(data, state, camera, W, H, now);
  // in Explore the arcs stay below the sentence, which stands over the canvas
  if (!inStory()) {
    shot.ceiling = $('tale').getBoundingClientRect().bottom - canvas.getBoundingClientRect().top;
  }
  cameraNow = shot;
  hits = drawFrame(shot);
  if (busy) wake();
}
// The first frame starts the rain of chapter 1, and the camera comes down from above while it
// lasts. With reduced motion the towers of the city stand at once, with their names
function beginPage(now, target) {
  if (!calm) {
    rain(data, now);
    const from = { ...target, ang: target.ang - 0.62, tilt: 0.62, z: 0.82 };
    cameraMove = { from, t: now, d: Math.max(1, data.rain.end - now), ease: EASE.out };
  } else {
    for (const c of data.companies) {
      c.lab = 1;
      c.show = c.city;
    }
  }
}
// In a chapter the camera follows its move to the end. Its progress stays between 0 and 1, also in
// a frame stamped before the move began (spec 018, the one correction of the prototype). Gives the
// camera of this frame, and whether it still moves
function followCameraMove(now, target) {
  const camera = { u: target.u };
  const progress = cameraMove ? Math.max(0, Math.min(1, (now - cameraMove.t) / cameraMove.d)) : 1;
  const eased = cameraMove ? cameraMove.ease(progress) : 1;
  for (const part of CAMERA_PARTS) {
    if (progress < 1) {
      const from = cameraMove.from[part];
      camera[part] = from + (target[part] - from) * eased;
    } else {
      camera[part] = target[part];
    }
  }
  if (progress >= 1) {
    cameraMove = null;
    return { camera, moving: false };
  }
  return { camera, moving: true };
}
// In Explore the camera goes a share of the rest of its way in each frame, the turn and the move of
// a map faster while they are dragged. It goes all of its way at once with reduced motion, and in
// the first frame after the window changed its size, when there is no shot of a last frame yet
// (resizeWatch). Gives the camera of this frame, and whether it is still on its way
function approachTarget(dt, target) {
  const camera = { u: target.u };
  const slow = calm || !cameraNow ? 1 : 1 - Math.exp(-dt * 4.2);
  const fast = calm || !cameraNow ? 1 : 1 - Math.exp(-dt * 16);
  const from = cameraNow || target;
  for (const part of CAMERA_PARTS) {
    const way = target[part] - from[part]; // the rest of its way
    // a drag turns the city or moves a map, two fingers zoom it: the camera follows them closely
    const followed = (drag || pinch) && ['ang', 'cx', 'cy', 'z'].includes(part);
    const share = followed ? fast : slow;
    camera[part] = Math.abs(way) < tolerance(part) ? target[part] : from[part] + way * share;
  }
  const moving = CAMERA_PARTS.some((part) => camera[part] !== target[part]);
  return { camera, moving };
}
// The end of the rain: every tower has its dollars, and its name comes
function endRain(now) {
  data.rain = null;
  for (const c of data.companies) {
    if (c.city) {
      c.a = c.rec;
      c.tw = [{ w: { lab: 1 }, t0: now, d: 300, ease: EASE.out }];
    }
  }
}
// The motion of chapters 1 to 6 in one frame: the timetables, the flight of chapters 4 and 5, the
// towers that float and stand apart, and the counter of chapter 1. u: the camera's unit. True while
// something moves
function moveChapter(now, dt, u) {
  let busy = runTimetables(data, now) || introMoves(now);
  if (data.fly) {
    updateFlight(data, now, planInput(RANKING));
    busy = true; // also in the frame in which it ends: then the names come
  }
  if (floatTowers(dt, u)) busy = true;
  // chapter 1: the counter grows with the blocks that have landed
  if (state.ch === CITY) {
    let all = 0;
    for (const c of data.companies) all = all + (c.city ? c.rec : 0);
    let landedNow = all;
    if (data.rain) {
      landedNow = 0;
      for (const c of data.companies) landedNow = landedNow + (c.city && now >= c.at ? landed(c, now) : 0);
    }
    $('num').textContent = trillion(all ? (data.total * landedNow) / all : data.total);
  }
  return busy;
}
// The opened tower floats and stands apart into its deals. The towers of chapter 5 stand apart
// too, without floating, once their flight is over and they stand still. With reduced motion at
// once. True while one moves
function floatTowers(dt, u) {
  let busy = false;
  data.companies.forEach((c, i) => {
    const on = i === state.sel;
    const want = on ? u * (state.ch === RANKING ? OPEN_LIFT : OPEN_LIFT_CITY) : 0;
    const standing = !c.tw.some((move) => 'x' in move.w); // no move of its place is left
    const inChapter5 =
      state.g === 'fund' && state.ch === RANKING && !data.fly && c.show > 0.5 && c.deals && standing;
    const open = on || inChapter5 ? 1 : 0;
    if (calm) {
      c.lift = want;
      c.open = open;
    } else {
      // two half steps of the spring
      for (let j = 0; j < 2; j++) {
        if (spring(c, want, dt / 2)) busy = true;
      }
      if (c.open !== open) {
        c.open += (open - c.open) * (1 - Math.exp(-dt * 9));
        if (Math.abs(c.open - open) < 0.004) c.open = open;
        busy = true;
      }
    }
  });
  return busy;
}
// The motion of Explore in one frame: two half steps, with reduced motion one step that ends every
// move. u: the camera's unit. True while a tower moves: the lines stand still (spec 020)
function moveExplore(dt, u) {
  const steps = calm ? 1 : 2;
  const goal = {
    world: state.view !== 'city',
    near: state.view === 'usa' && !inStory(),
    zoom: state.zoom,
    measure: state.measure,
    sel: state.sel,
    hov: state.hov,
    grp: state.grp,
    calm,
    pace: calm ? 1e6 : 4.2,
  };
  let moving = false;
  for (let i = 0; i < steps; i++) moving = stepExplore(data, goal, calm ? 1 : dt / steps, u) || moving;
  return moving;
}
// Draws a shot: the ground, which has a canvas of its own and is drawn again only when the camera or
// the opened group has changed (groundKey), or the font has come, then the towers. Gives the faces of
// each tower, for a click
function drawFrame(shot) {
  const opened = state.grp && (state.grp.floor || state.grp.country);
  const { m, f, ang, tilt, ox, oy, cx, cy, z } = shot;
  const key = [m, f, ang, tilt, ox, oy, cx, cy, z, opened].join();
  if (key !== groundKey) {
    groundKey = key;
    groundPaper.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    groundPaper.clearRect(0, 0, W, H);
    ground(groundPaper, data, shot);
  }
  // The ground canvas is in device pixels already, so it is copied without a scale; only then is
  // the canvas scaled to pixels of the page for the towers
  paper.setTransform(1, 0, 0, 1, 0, 0);
  paper.clearRect(0, 0, canvas.width, canvas.height);
  paper.drawImage(groundCanvas, 0, 0);
  paper.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
  return inStory() ? drawChapter(paper, data, shot) : drawExplore(paper, data, shot);
}

paint();
// The font can come after the first picture. The ground is then drawn again too, although the
// camera has not moved: the names of its layers stand in its picture
document.fonts?.ready.then(() => {
  groundKey = '';
  wake();
});
wake();
