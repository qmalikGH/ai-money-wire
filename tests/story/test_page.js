// The start page in a stand-in for the browser (tests/story/browser.js): page/site/story.js with the
// markup of page/site/index.html and the fixed data of tests/story/data.json, at three sizes of window,
// with and without reduced motion ("calm").
//
// It goes through every chapter and every jump from one chapter to another, also in the middle of a
// move. It counts the rain of chapter 1, opens towers (and sees how far their card may grow), switches
// the payers of chapter 6 off and on, walks through Explore and turns it, and after each of these the
// loop of the page must come to a real stop. Then come the buttons over the towers, the rest of a
// ranking, the list of companies in Explore, and the cases of spec 018, some on variants of the data
// that the test makes: chapter 5 after a frame stamped before the click, the words that fade in after a
// move, a deal of unconfirmed kind, a company without a layer, what chapter 3 does not show, no
// newcomer, the ground drawn again when the font comes, sums below the steps of the rounding, "and
// others" in chapter 5, the dialog "Legal", the labels of the card, its button back and the line "All
// deals".
//
// The cases and their expectations are those of the prototype's test-ui.js, written for the same data.
// Run: node tests/story/test_page.js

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

// The sizes of window: a desktop, a laptop and a phone
const SIZES = [
  [1440, 900],
  [1200, 609],
  [390, 844],
];
// The places of the path through the page (PATH in story.js): 0 is chapter 1, 1 to 6 the rankings of
// chapters 2 to 6, 7 is chapter 7 and 8 Explore; the intro stands before them. RANKING_AT names the
// ranking of each place
const RANKING_AT = ['', 'inv', 'ord', 'new', 'pay', 'fund', 'dep'];
const PROOF_PLACE = 7;
const EXPLORE_PLACE = 8;
// The sentence of Explore about the city, as the page writes it (its two parts without a space)
const CITY_SENTENCE = 'SB Energy receives the most.OpenAI and SoftBank pay for all of it.';
// The least share of the way that one frame of 16 ms turns Explore while it is dragged. The page turns
// 23 % of it (all of it with reduced motion); without the drag's speed it would be 6.5 %
const DRAG_SHARE = 0.15;

// The page with data that differ from data.json in what `change` does to them
const variant = (change, options) => {
  const d = freshData();
  change(d);
  return open({ ...options, data: d });
};
// The text of the element with this id
const text = (page, id) => page.$(id).textContent;
// A click on the first element that the selector finds; a missing one fails
const press = (page, selectors) => {
  const element = page.$$(selectors)[0];
  check(element, `nothing to click at ${selectors}`);
  if (element) page.click(element);
};
// A click on the button over the tower of company i, which opens or closes it
const tower = (page, i) => press(page, `[data-pick="${i}"]`);
// The dollars of the counter of chapter 1, '$2.29 trillion', in trillions
const trillions = (counter) => parseFloat(counter.replace('$', ''));
// The middle of a tower on the canvas, between the left and the right end of its faces
function middleOf(faces) {
  const xs = faces.flat().map((point) => point[0]);
  return (Math.min(...xs) + Math.max(...xs)) / 2;
}
// How tall the card of the opened tower of a ranking may grow (#tale's max-height), in pixels, as fit()
// in story.js sets it. On a desktop it may reach from CARD_TOP down to 96 pixels above the bottom of the
// canvas. On a phone it stands above the tower, from CARD_TOP_PHONE down to 40 pixels above the top of
// the lifted tower with its number (the tower's height, its roof, the number and 30 pixels), and the
// limit is never below 190 pixels
function cardReach(page) {
  const { data, state, rowOf, cameraNow, PHONE, CARD_TOP, CARD_TOP_PHONE, TILT, OPEN_LIFT } = page.api;
  const [W, H] = page.size();
  if (W >= PHONE) return H - CARD_TOP - 96;
  const row = rowOf(data, W, H, state.top, state.g, state.sel);
  const q = row.list.find((line) => line.i === state.sel);
  const towerTop = q.usd * row.zk + row.wide * TILT + row.numberFont + 30;
  const lifted = cameraNow.u * OPEN_LIFT;
  return Math.max(190, row.base - towerTop - lifted - 40 - CARD_TOP_PHONE);
}

// A ranking at rest: the loop has stopped, nothing flies, and the towers are those of the ranking, as
// many as its row holds (rowOf), each as tall as its dollars and with its name and number fully shown
function still(page, g, at) {
  const { data, state, rowOf } = page.api;
  const [W, H] = page.size();
  const n = rowOf(data, W, H, state.top, g).n;
  const byDollars = (list) => list.slice().sort((a, b) => b.usd - a.usd);
  const list = g === 'new' ? byDollars(data.rank.new).slice(0, n) : data.rank[g].slice(0, n);
  check(!page.waiting(), `${at} ${g}: the loop does not stop`);
  check(!data.fly, `${at} ${g}: blocks still fly`);
  const shown = data.companies.filter((c) => c.show > 0.02).length;
  check(shown === list.length, `${at} ${g}: ${shown} towers stand instead of ${list.length}`);
  for (const q of list) {
    const c = data.companies[q.i];
    check(Math.abs(c.a - q.usd) < 1e-9, `${at} ${g}: ${q.name} is not as tall as its dollars`);
    // its height is drawn times show
    check(c.show === 1, `${at} ${g}: ${q.name} is only partly shown, so it is drawn too low`);
    check(c.lab === 1, `${at} ${g}: the name and number of ${q.name} do not fully show`);
  }
}

// Every ordered pair of places once, in one walk from place to place: 0 1 0 2 0 3 ... (an Euler
// circuit). So each jump starts from a chapter at rest, as when a visitor clicks from one chapter to
// another
function walk(n) {
  const next = Array.from({ length: n }, (_, x) => [...Array(n).keys()].filter((y) => y !== x));
  const stack = [0];
  const path = [];
  while (stack.length) {
    const x = stack[stack.length - 1];
    if (next[x].length) stack.push(next[x].shift());
    else path.push(stack.pop());
  }
  return path.reverse();
}

// No text, attribute or style of the page shows NaN, undefined, null or an object, and nothing went
// wrong on the canvas: nothing drawn at a place that is no number, and no picture that never ends
function clean(page, at) {
  const bad = /NaN|undefined|null|\[object/;
  const found = [];
  for (const e of page.document.body.elements()) {
    if (e.localName === 'script') continue; // the data block: JSON has its own null
    for (const n of e.childNodes) if (typeof n.data === 'string' && bad.test(n.data)) found.push(n.data);
    for (const [name, value] of e.attributes) if (bad.test(value)) found.push(`${name}="${value}"`);
    if (bad.test(e.style.cssText)) found.push(e.style.cssText);
  }
  check(!found.length, `${at}: the page shows ${found[0]}`);
  check(!page.paper.wrong.length, `${at}: ${page.paper.wrong[0]}`);
}

// ---------- the path through the page, as the prototype's test-ui.js walked it
for (const [W, H] of SIZES) {
  for (const calm of [false, true]) {
    const at = `${W}${calm ? ' calm' : ''}`;
    const page = open({ width: W, height: H, calm });
    const { api } = page;
    const { data, state } = api;
    // a key, and the frames until the loop stops
    const key = (k) => {
      page.key(k);
      return page.frames();
    };

    // Chapter 1: the blocks fall, and the counter counts them up to the total; then the loop stops.
    // The counter is read every 250 ms while the blocks fall, and once when the last has landed. With
    // reduced motion no block falls, and the counter shows the total at once
    const counted = [];
    do {
      page.frames(250);
      counted.push(trillions(text(page, 'num')));
    } while (data.rain);
    page.frames();
    check(!page.waiting(), at + ': chapter 1 does not stop');
    if (!calm) {
      const total = counted.at(-1); // when the last block has landed
      const first = counted[0]; // 250 ms into the rain
      check(first < total, `${at}: 250 ms into the rain the counter shows $${first} trillion, the total`);
      const neverDown = counted.every((v, k) => !k || v >= counted[k - 1]);
      const steps = new Set(counted).size;
      const readings = counted.join(', ');
      check(neverDown && steps > 2, `${at}: the counter does not count up with the blocks: ${readings}`);
    }
    const far = page.$$('#asof .far')[0]?.textContent;
    const daily = 'Updated every filing day: 16 Dec, 18:13 UTC, 379 filings read, 5 new';
    check(far === daily, `${at}: wrong header line: ${far}`);
    const near = page.$$('#asof .near2')[0]?.textContent;
    check(near === 'Updated 16 Dec, 5 new', `${at}: wrong short header line: ${near}`);
    const counter = text(page, 'num');
    check(counter === '$2.29 trillion', `${at}: the counter ends at ${counter}, not at the total`);
    const countsDeals = text(page, 'say').startsWith(`${data.deals} final deals add up to`);
    check(countsDeals, `${at}: chapter 1 does not count the ${data.deals} deals of the data`);
    // a tower that shows is as tall as what it receives
    const asTall = (c) => c.show < 0.5 || Math.abs(c.a - c.rec) < 1e-6;
    check(data.companies.every(asTall), at + ': chapter 1: a tower is not as tall as its dollars');
    clean(page, at + ' chapter 1');

    // a tower of the city opens: it floats OPEN_LIFT_CITY units above the ground; and it closes
    const sbEnergy = data.rank.ord[0].i; // SB Energy, the tower that receives the most orders
    api.pickTower(sbEnergy);
    page.frames();
    const cityLift = data.companies[sbEnergy].lift / api.cameraNow.u;
    check(state.sel === sbEnergy, at + ': a tower of the city does not open');
    const floats = Math.abs(cityLift - api.OPEN_LIFT_CITY) < 1e-9;
    const units = cityLift.toFixed(2);
    check(floats, `${at}: an opened tower of the city floats ${units} units, not OPEN_LIFT_CITY`);
    api.pickTower(sbEnergy);
    page.frames();
    const down = state.sel === null && data.companies[sbEnergy].lift === 0;
    check(down && !page.waiting(), at + ': the tower of the city does not close');

    // to chapter 2 and between its two rankings
    key('ArrowRight');
    still(page, 'inv', at);
    key('ArrowRight');
    still(page, 'ord', at);
    key('ArrowLeft');
    still(page, 'inv', at);

    // The largest receiver of investments opens into its rounds, floating OPEN_LIFT units above its
    // place, with a card that may grow as far as fit() lets it (cardReach), and closes again
    const first = data.rank.inv[0].i;
    tower(page, first);
    page.frames();
    check(state.sel === first && !page.waiting(), at + ': the largest receiver of investments does not open');
    const lift = data.companies[first].lift / api.cameraNow.u;
    const lifted = Math.abs(lift - api.OPEN_LIFT) < 1e-9;
    check(lifted, `${at}: the opened tower of a ranking floats ${lift.toFixed(2)} units, not OPEN_LIFT`);
    const reach = parseFloat(page.$('tale').style.maxHeight);
    const room = cardReach(page);
    const grows = `${reach.toFixed(1)} px, not ${room.toFixed(1)} px`;
    check(Math.abs(reach - room) < 1e-6, `${at}: the card of the opened tower may grow to ${grows}`);
    const under = text(page, 'under');
    const investors = /Andreessen Horowitz/.test(under) && /Nvidia/.test(under);
    const guarantee = /Not counted/.test(under);
    check(investors && guarantee, at + ': the opened tower does not name its investors and the guarantee');
    key('Escape');
    const closed = state.sel === null && data.companies[first].lift === 0;
    check(closed && !page.waiting(), at + ': the tower does not close with Escape');

    // a move interrupted in the middle, twice
    page.key('ArrowRight');
    page.frames(300);
    page.key('ArrowLeft');
    page.frames(200);
    key('ArrowRight');
    still(page, 'ord', at);

    // chapter 3: a newcomer opens
    key('ArrowRight');
    still(page, 'new', at);
    const newcomer = data.rank.new[0].i;
    tower(page, newcomer);
    page.frames();
    const soFar = /so far/.test(text(page, 'say')); // its sentence: what it got so far
    check(state.sel === newcomer && soFar && !page.waiting(), at + ': a newcomer does not open');

    // chapter 4: the largest payer opens into its orders, with the one that pays together with it
    key('ArrowRight');
    still(page, 'pay', at);
    const payer = data.rank.pay[0].i;
    tower(page, payer);
    page.frames();
    check(data.companies[payer].open === 1, at + ': the largest payer does not open');
    const coBuyer = /SB Energy, ordered by OpenAI and SoftBank together/.test(text(page, 'under'));
    check(coBuyer, at + ': the opened payer does not name its co-buyer');
    tower(page, payer);
    page.frames();
    check(state.sel === null && !page.waiting(), at + ': the payer does not close');

    // every jump from one place to another
    const path = walk(9);
    api.goTo(path[0]);
    page.frames();
    for (const to of path.slice(1)) {
      api.goTo(to);
      page.frames();
      if (to === EXPLORE_PLACE || to === PROOF_PLACE) {
        check(!page.waiting(), `${at} jump: place ${to} does not come to rest`);
        continue;
      }
      if (to) still(page, RANKING_AT[to], `${at} jump`);
      else check(!page.waiting(), `${at} jump: chapter 1 does not stop`);
    }

    // jumps in the middle of a move, and a list that is open when the chapter changes
    api.goTo(0);
    page.frames();
    api.goTo(4);
    page.frames(1500);
    api.goTo(3);
    page.frames(400);
    api.goTo(4);
    page.frames(900);
    api.goTo(1);
    page.frames();
    still(page, 'inv', at);
    api.goTo(4);
    page.frames();
    press(page, '#rest');
    check(state.list === 'rest' && !page.$('shut').hidden, at + ': the rest of the payers does not open');
    api.goTo(3);
    page.frames();
    const listClosed = state.list === null && page.$('shut').hidden;
    check(listClosed, at + ': the list of the rest stays open in chapter 3');
    still(page, 'new', at);
    api.goTo(4);
    page.frames();

    // chapter 5: the rounds stand apart, and the first one opens
    key('ArrowRight');
    still(page, 'fund', at);
    const apart = data.rank.fund.every((q) => data.companies[q.i].open === 1);
    check(apart, at + ': the rounds do not stand apart');
    const lab = data.rank.fund[0].i;
    tower(page, lab);
    page.frames();
    const rounds = text(page, 'under');
    const named = /Andreessen Horowitz/.test(rounds) && /Not counted/.test(rounds);
    check(named && !page.waiting(), at + ': the first lab does not open into its rounds');
    tower(page, lab);
    page.frames();

    // chapter 6: switch the two payers off and on, also in the middle of a move
    key('ArrowRight');
    still(page, 'dep', at);
    const most = api.rowOf(data, W, H, state.top, 'dep').n; // the towers of the row
    // the dollars that the tower of line q loses without the payers of `cut`
    const lostBy = (q, cut) => cut.reduce((sum, name) => sum + (q.lost[name] || 0), 0);
    // whether every tower of the row keeps its orders less those of the payers of `cut`
    const keepsTheRest = (cut) =>
      data.rank.dep.slice(0, most).every((q) => {
        const kept = q.usd - lostBy(q, cut);
        return Math.abs(data.companies[q.i].a - kept) < 1e-6;
      });
    // a click on the switch of one payer, and the frames for `ms` or until the loop stops
    const without = (name, ms) => {
      press(page, `[data-cut="${name}"]`);
      return page.frames(ms);
    };
    without('Anthropic');
    const onlyOpenAI = keepsTheRest(['Anthropic']);
    check(onlyOpenAI, at + ': without Anthropic, a tower keeps other orders than those of OpenAI');
    check(!page.waiting(), at + ': without Anthropic, the loop does not stop');
    const noneLeft = /no orders left here/.test(text(page, 'say'));
    check(noneLeft, at + ': without Anthropic, the sentence does not say who has no orders left');
    without('OpenAI', 250);
    without('Anthropic');
    const onlyAnthropic = keepsTheRest(['OpenAI']);
    check(onlyAnthropic, at + ': without OpenAI, a tower keeps other orders than those of Anthropic');
    check(!page.waiting(), at + ': without OpenAI, the loop does not stop');
    tower(page, data.rank.dep[1].i);
    page.frames();
    const keeps = /keeps/.test(text(page, 'say'));
    const lostOrders = page.$$('#under li.lost').length > 0;
    check(keeps && lostOrders, at + ': the opened tower does not show the orders it lost');
    without('OpenAI');
    still(page, 'dep', at);
    without('OpenAI', 300);
    api.goTo(5);
    page.frames(900);
    api.goTo(6);
    page.frames();
    check(data.cut.length === 0, at + ': a payer stays switched off after the chapter changed');
    still(page, 'dep', at);

    // Explore: it begins in the city and ends on the world map, with reduced motion at once (spec
    // 020). It moves until it rests, in each of its three views. At rest it draws no line and stops;
    // with a company opened its lines stand still, so it stops too (spec 020)
    page.key('ArrowRight');
    page.frames();
    check(state.ch === api.PROOF, at + ': Next does not lead from chapter 6 to chapter 7');
    check(!page.waiting(), at + ': chapter 7 does not come to rest');
    page.key('ArrowRight');
    page.frames(calm ? 0 : 300);
    const begins = state.view;
    check(begins === (calm ? 'world' : 'city'), `${at}: Explore begins in the view ${begins}`);
    page.frames(8000);
    check(state.ch === api.EXPLORE, at + ': Next does not lead from chapter 7 to Explore');
    check(state.view === 'world', `${at}: Explore ends in the view ${state.view}, not on the world map`);
    check(!page.waiting(), at + ': Explore does not come to rest');
    const largestPayer = data.rank.pay[0].i;
    api.selectCompany(largestPayer);
    page.frames(8000);
    check(!page.waiting(), at + ': Explore does not rest with a company opened');
    api.selectCompany(largestPayer);
    for (const view of ['world', 'usa', 'city']) {
      press(page, `[data-view="${view}"]`);
      page.frames(6000);
      check(!page.waiting(), `${at}: Explore does not come to rest in the view ${view}`);
    }
    // where every tower of the city stands: as tall as what it receives (spec 020)
    const whole = (c) => !c.city || Math.abs(c.a - c.rec) < 0.1;
    check(data.companies.every(whole), at + ': Explore: a tower is not as tall as its dollars');
    clean(page, at + ' Explore');

    // A drag of 100 pixels to the right turns the city (the view of the last button pressed), which
    // stands at rest: in the first frame the camera goes at least DRAG_SHARE of the way
    const turnBefore = state.turn;
    const angleBefore = api.cameraNow.ang;
    page.pointer('pointerdown', W / 2, H / 2);
    page.pointer('pointermove', W / 2 + 100, H / 2);
    page.step();
    const way = state.turn - turnBefore; // the turn that the drag asks for
    const turned = api.cameraNow.ang - angleBefore; // the turn of the camera in that frame
    const share = turned / way;
    page.pointer('pointerup', W / 2 + 100, H / 2);
    const percent = `${(share * 100).toFixed(1)} %`;
    check(share >= DRAG_SHARE, `${at}: one frame of a drag turns Explore ${percent} of the way, too slowly`);

    // all the way back to chapter 1, through chapter 7
    key('ArrowLeft');
    const inProof = state.ch === api.PROOF && !page.waiting();
    check(inProof, at + ': the arrow does not lead from Explore to chapter 7');
    for (const g of ['dep', 'fund', 'pay', 'new', 'ord']) {
      key('ArrowLeft');
      still(page, g, at);
    }
    key('ArrowLeft');
    key('ArrowLeft');
    check(state.ch === api.CITY && !page.waiting(), at + ': the way back does not end in chapter 1 at rest');
    // a tower of chapter 1 as before: as tall as what it receives, or not there
    const again = (c) => {
      if (!c.city) return c.show === 0;
      return Math.abs(c.a - c.rec) < 1e-6 && c.p === 0 && c.show === 1;
    };
    check(data.companies.every(again), at + ': chapter 1 does not stand as before');

    // a narrower window
    key('ArrowRight');
    page.resize(W - 40, H);
    page.frames();
    still(page, 'inv', at + ' narrower');
    clean(page, at + ' at the end');

    // "Next" while the blocks of chapter 1 still fall
    const early = open({ width: W, height: H, calm });
    early.frames(700);
    early.key('ArrowRight');
    early.frames();
    const top = early.api.data.rank.inv[0];
    const atRest = !early.waiting() && early.api.data.companies[top.i].a === top.usd;
    check(atRest, at + ': Next during the rain does not end in chapter 2 at rest');
  }
}

// ---------- two clicks on "Next" in quick succession, as a visitor makes them: the second comes while
// the towers of the first still fade, and the ranking still ends with every tower as tall as its
// dollars (spec 019)
for (const gap of [150, 250, 350]) {
  const page = open({ calm: false });
  page.frames();
  press(page, '#next');
  page.frames(gap);
  press(page, '#next');
  page.frames();
  still(page, 'ord', `two clicks ${gap} ms apart`);
}

// ---------- the buttons over the towers, for the keyboard and a screen reader: in every ranking, at
// three sizes, each stands over its tower, its middle on the middle of the tower as the last frame drew
// it (drawChapter with the shot of that frame gives the faces of each tower)
for (const [W, H] of SIZES) {
  const page = open({ width: W, height: H, calm: true });
  const { api } = page;
  page.frames();
  for (let place = 1; place <= 6; place++) {
    api.goTo(place);
    page.frames();
    const hits = api.drawChapter(new Paper(), api.data, api.cameraNow);
    for (const button of page.$$('[data-pick]')) {
      const i = Number(button.getAttribute('data-pick'));
      const middle = parseFloat(button.style.left) + parseFloat(button.style.width) / 2;
      const faces = hits.find((hit) => hit.i === i)?.faces || [];
      const beside = Math.abs(middle - middleOf(faces));
      const name = api.data.companies[i].name;
      const where = `${W} ${RANKING_AT[place]}: the button over ${name}`;
      check(beside < 0.5, `${where} stands ${beside.toFixed(1)} px beside the middle of its tower`);
    }
  }
}

// ---------- the button "Next" names the place it leads to. Chapter 2 has two places: its investments,
// then its orders
{
  const page = open({ calm: true });
  page.frames();
  const names = [
    'Who gets it?',
    'Where do the orders go?',
    'Who is new?',
    'Who pays?',
    'Who funds them?',
    'Who depends on them?',
    'How do we know?',
    'Explore',
  ];
  for (let place = 0; place < names.length; place++) {
    if (place > 0) page.api.goTo(place);
    page.frames();
    const words = text(page, 'next');
    const expected = `Next: ${names[place]}`;
    check(words === expected, `place ${place}: the button reads "${words}", not "${expected}"`);
  }
}

// ---------- the rest of a ranking in words, from its button ("5 more, $1.7 bn"): the companies without a
// tower "share" their dollars, and the payers of chapter 4 "are behind" theirs
{
  const page = open({ calm: true });
  page.frames();
  // the places of the rankings with a rest, and the verb of each
  const verbs = [
    [1, 'share'],
    [2, 'share'],
    [4, 'are behind'],
    [6, 'share'],
  ];
  for (const [place, verb] of verbs) {
    page.api.goTo(place);
    page.frames();
    const [count, usd] = text(page, 'rest').split(' more, ');
    press(page, '#rest');
    const expected = `${count} more companies ${verb} ${usd}.`;
    const got = text(page, 'say');
    const g = RANKING_AT[place];
    check(got === expected, `${g}: the rest of the ranking reads "${got}", not "${expected}"`);
  }
}

// ---------- the list of companies in Explore: a company chosen in it opens; the empty choice, "Choose a
// company", closes it again, and the sentence is that of the city once more. With reduced motion Explore
// comes to rest in a frame or two, so half a second of frames is plenty after each step
{
  const page = open({ calm: true });
  page.frames();
  page.api.goTo(EXPLORE_PLACE);
  page.frames(500);
  press(page, '[data-view="city"]');
  page.frames(500);
  // a choice in the list: the place of a company in data.companies, or '' for none
  const choose = (value) => {
    const pick = page.$('pick');
    pick.value = value;
    page.change(pick);
    page.frames(500);
  };
  const openai = page.api.data.rank.inv[0].i;
  choose(openai);
  check(page.api.state.sel === openai, 'the list of companies does not open OpenAI');
  choose('');
  check(page.api.state.sel === null, 'the empty choice of the list keeps OpenAI open');
  const sentence = text(page, 'say');
  check(sentence === CITY_SENTENCE, 'after the empty choice of the list, wrong sentence: ' + sentence);
}

// ---------- spec 018

// The freeze of chapter 5: a frame can be stamped before the click that started the move. From
// chapters 2, 4 and 6 the camera's move lasts 1 ms, so its progress would be far below 0 and its scale
// negative. Every frame must keep a scale above 0, and the loop must end. A frame that would never end
// is stopped by the canvas of the stand-in, and clean() reports it
for (const [W, H] of [SIZES[0], SIZES[2]]) {
  const page = open({ width: W, height: H });
  page.frames();
  for (const from of [1, 2, 4, 6]) {
    const at = `${W} chapter 5 from place ${from}`;
    page.api.goTo(from);
    page.frames();
    press(page, '[data-go-to="5"]');
    page.step(page.now() - 8);
    let lowest = page.api.cameraNow.zk;
    let n = 0;
    while (page.waiting() && n < 3000) {
      page.step();
      lowest = Math.min(lowest, page.api.cameraNow.zk);
      n++;
    }
    check(lowest > 0, `${at}: a frame with ${lowest.toFixed(1)} px per bn`);
    still(page, 'fund', at);
    clean(page, at);
  }
}

// The words fade in after the towers: the class of the stage after each move. They fade when the page
// comes to a ranking from chapter 1 or Explore, and whenever chapter 3 or 4 begins; later where blocks
// fly first
{
  const page = open({ calm: true });
  page.frames();
  const moves = [
    [1, 'story c2 g-inv arrive'],
    [2, 'story c2 g-ord'],
    [3, 'story c2 g-new fresh'],
    [4, 'story c2 g-pay late'],
    [5, 'story c2 g-fund'],
    [6, 'story c2 g-dep'],
    [7, 'story c7 g-proof'],
    [8, 'x map'],
    [6, 'story c2 g-dep fresh'],
    [0, 'story c1 g-inv'],
    [5, 'story c2 g-fund late'],
  ];
  for (const [place, expected] of moves) {
    page.api.goTo(place);
    page.frames();
    const got = page.$('stage').className;
    check(got === expected, `place ${place}: the stage has the classes "${got}", not "${expected}"`);
  }
}

// What is not ranked, today and with a deal of unconfirmed kind
{
  const page = open({ calm: true });
  page.frames();
  page.api.goTo(1);
  page.frames();
  const button = text(page, 'off');
  const kinds = '$200 bn not ranked: a guarantee, takeovers and a lease';
  check(button === kinds, 'not ranked, wrong button: ' + button);
  press(page, '#off');
  const sentence = page.$('say').childNodes[0].textContent;
  check(sentence === '$200 bn are not ranked.', 'not ranked, wrong sentence: ' + text(page, 'say'));
  const reason = page.$$('#say i')[0]?.textContent;
  const noCash = 'The companies get no cash and no order.';
  check(reason === noCash, 'not ranked, wrong reason: ' + text(page, 'say'));
}
{
  const page = variant((d) => (d.list.find((l) => l.g === 'guarantee').g = 'unstated'), { calm: true });
  page.frames();
  page.api.goTo(1);
  page.frames();
  tower(page, page.api.data.rank.inv[0].i);
  page.frames();
  const off = page.$$('#under li.off').map((li) => li.textContent);
  const deal = 'A deal with Nvidia. Its kind was not confirmed in the filing. Not counted.';
  check(off.some((t) => t.includes(deal)), 'unstated, the card does not name the deal: ' + off);
  page.key('Escape');
  page.frames();
  const button = text(page, 'off');
  const expected = '$200 bn not ranked: takeovers, a lease and a deal of unconfirmed kind';
  check(button === expected, 'unstated, wrong button: ' + button);
  press(page, '#off');
  const reason = 'The companies get no cash and no order, or the kind of the deal was not confirmed.';
  check(page.$$('#say i')[0]?.textContent === reason, 'unstated, wrong reason: ' + text(page, 'say'));
  const listed = page.$$('#under li').map((li) => li.textContent);
  const line = 'OpenAI: a deal with Nvidia. Its kind was not confirmed in the filing.';
  check(listed.some((t) => t.includes(line)), 'unstated, the list does not name the deal: ' + listed[0]);
  clean(page, 'unstated');
}

// What chapter 3 does not show, and why: a company without a layer is "new here", and one company is
// counted in the singular
{
  const page = open({ calm: true });
  page.frames();
  page.api.goTo(3);
  page.frames();
  const button = text(page, 'off');
  check(button === 'Not shown: Broadcom, Alphabet and Qualcomm', 'not shown, wrong button: ' + button);
  press(page, '#off');
  const sentence = text(page, 'say');
  const three = '3 more got their first money here in this time.';
  check(sentence === three, 'not shown, wrong sentence: ' + sentence);
  const listed = page.$$('#under li').map((li) => li.textContent).join(' | ');
  const qualcomm = 'Qualcomm: not a cloud or data centre company (Chips & hardware)';
  check(listed.includes(qualcomm), 'not shown, wrong reason for Qualcomm: ' + listed);
  const alphabet = 'Alphabet: not new, in this data since 23 Oct 2025';
  check(listed.includes(alphabet), 'not shown, wrong reason for Alphabet: ' + listed);
}
{
  const page = variant(
    (d) => {
      const c = d.companies.find((c) => c.name === 'Qualcomm');
      c.floor = 'unplaced';
      c.city = 0;
      const lines = [...Object.values(d.rank).flat(), ...d.new.out]; // of the rankings and of "Not shown"
      for (const q of lines) if (q.name === 'Qualcomm') q.f = 'unplaced';
      for (const l of d.list) if (l.to === 'Qualcomm') l.f = 'unplaced';
    },
    { calm: true },
  );
  const { data } = page.api;
  const qualcomm = data.companies.findIndex((c) => c.name === 'Qualcomm');
  page.frames();
  check(data.companies[qualcomm].show === 0, 'unplaced: Qualcomm stands in the city');
  page.api.goTo(2);
  page.frames();
  const label = page.$$(`[data-pick="${qualcomm}"] .vh`)[0]?.textContent;
  const expected = 'Qualcomm, $60 bn, not on a layer yet';
  check(label === expected, 'unplaced, wrong label of the button over the tower: ' + label);
  tower(page, qualcomm);
  page.frames();
  const says = page.paper.texts.some((t) => t.s === 'not on a layer yet');
  check(says, 'unplaced: the opened tower does not say "not on a layer yet"');
  page.api.goTo(3);
  page.frames();
  press(page, '#off');
  const listed = page.$$('#under li').map((li) => li.textContent).join(' | ');
  const newHere = listed.includes('Qualcomm: new here, not placed on a layer yet');
  check(newHere, 'unplaced, "Not shown" does not say that Qualcomm is new here: ' + listed);
  clean(page, 'unplaced');
}
for (const [out, expected] of [
  [1, '1 more got its first money here in this time.'],
  [2, '2 more got their first money here in this time.'],
]) {
  const page = variant((d) => (d.new.out = d.new.out.slice(0, out)), { calm: true });
  page.frames();
  page.api.goTo(3);
  page.frames();
  press(page, '#off');
  check(text(page, 'say') === expected, `${out} not shown, wrong sentence: ${text(page, 'say')}`);
}

// No newcomer at all: chapter 3 stands without towers and comes to rest, also on the way through
for (const calm of [false, true]) {
  const at = `no newcomer${calm ? ' calm' : ''}`;
  // the data without any newcomer
  const noNewcomer = (d) => {
    d.new.in = [];
    d.said.new = { payer: '', most: 0, count: 0 };
  };
  const page = variant(noNewcomer, { calm });
  page.frames();
  for (const place of [2, 3, 4, 3, 1, 3, 6, 3, 0, 3]) {
    page.api.goTo(place);
    page.frames();
    if (place) still(page, RANKING_AT[place], at);
    else check(!page.waiting(), `${at}: chapter 1 does not stop`);
  }
  const sentence = text(page, 'say');
  const noNewName = 'No new name got its first money here since July.';
  check(sentence === noNewName, `${at}, wrong sentence: ${sentence}`);
  const small = text(page, 'under');
  const expected = 'First seen here since July: cloud and data centre companies with $1 bn or more.';
  check(small === expected, `${at}, wrong small line: ${small}`);
  check(page.$('rest').hidden && !page.$('off').hidden, `${at}: wrong buttons below the row`);
  clean(page, at);
}

// The font can come after the first picture. The ground, which writes the names of the layers, is then
// drawn once more, although the camera has not moved
{
  const page = open({ calm: true, lateFont: true });
  page.frames();
  const { data, groundPaper } = page.api;
  const before = groundPaper.pictures;
  page.fontArrives();
  page.frames();
  const names = groundPaper.texts.map((t) => t.s);
  const again = groundPaper.pictures === before + 1 && data.floors.every((f) => names.includes(f.name));
  check(again, 'the ground is not drawn again with the names of the layers when the font comes');
}

// Sums below $1 m in Explore: "less than $1 m", never "$0" or "none" where a partner paid
{
  const page = open({ calm: true });
  page.frames();
  page.api.goTo(EXPLORE_PLACE);
  page.frames();
  press(page, '[data-view="world"]');
  const pick = page.$('pick');
  pick.value = page.api.data.companies.findIndex((c) => c.name === 'Brightline Interactive, Inc./NV');
  page.change(pick);
  page.frames();
  check(page.$('say').className === 'less', 'less: the sentence is not set apart');
  const sentence = text(page, 'say');
  const expected = 'Brightline Interactive, Inc./NV receives less than $1 m.Metron, Inc. pays for all of it.';
  check(sentence === expected, 'less, wrong sentence: ' + sentence);
  const big = page.$$('#card .big').map((p) => `${p.className}: ${p.textContent}`);
  check(big.join(' | ') === 'big less: less than $1 m | big: none', 'less, wrong sums: ' + big);
  const partner = page.$$('#card li em').map((em) => `${em.className}: ${em.textContent}`);
  check(partner.join(' | ') === 'less: less than $1 m', 'less, wrong partner: ' + partner);
  check(!/\$0/.test(text(page, 'card')), 'less: the card says $0');
}

// A layer or a country that receives less than $10 m, and a payer abroad of less than $100 m: "less
// than" the step to which the data round them, never "$0" or "none"
{
  const page = variant(
    (d) => {
      const power = d.floors.find((f) => f.id === 'power');
      Object.assign(power, { rec: 0, pay: 0 });
      d.countries.find((c) => c.id === 'Greece').rec = 0;
      d.abroad.find(([name]) => name === 'France')[1] = 0;
    },
    { calm: true },
  );
  page.frames();
  page.api.goTo(EXPLORE_PLACE);
  page.frames();
  // the two big sums of the card, each with its classes
  const sums = () => {
    const big = page.$$('#card .big').map((p) => `${p.className}: ${p.textContent}`);
    return big.join(' | ');
  };
  page.api.selectGroup({ floor: 'power' });
  const layer = 'Power & land receives less than $10 m.Burtech Acquisition Corp II pays the largest part.';
  check(text(page, 'say') === layer, 'less, a layer, wrong sentence: ' + text(page, 'say'));
  const layerSums = 'big less: less than $10 m | big less: less than $10 m';
  check(sums() === layerSums, 'less, a layer, wrong sums: ' + sums());
  press(page, '[data-view="world"]');
  page.api.selectGroup({ country: 'Greece' });
  const country = 'Companies in Greece receive less than $10 m.Quick Capital, LLC pays for all of it.';
  check(text(page, 'say') === country, 'less, a country, wrong sentence: ' + text(page, 'say'));
  check(sums() === 'big less: less than $10 m | big: none', 'less, a country, wrong sums: ' + sums());
  press(page, '[data-view="usa"]');
  const rows = page.$$('#card tbody tr'); // the countries that pay companies in the United States
  const abroad = rows.map((tr) => tr.children.map((td) => td.textContent).join(': '));
  const france = abroad.includes('France: less than $100 m');
  check(france, 'less, abroad, wrong line of France: ' + abroad.join(' | '));
  check(!/\$0/.test(text(page, 'card')), 'less, abroad: the card says $0');
}

// "and others" in chapter 5, when a round names more payers than the sentence
{
  const page = variant((d) => (d.said.fund.more = true), { calm: true });
  page.frames();
  page.api.goTo(5);
  page.frames();
  const expected = 'Their rounds bring up to $44 bn, $15 bn of it together with Nvidia and others.';
  check(text(page, 'under') === expected, 'fund.more, wrong small line: ' + text(page, 'under'));
}

// The dialog "Legal": its two links and its line, closed again; the chapters do not move while it is
// open
{
  const page = open({ calm: true });
  page.frames();
  const legal = page.$('legal');
  press(page, '#law');
  check(legal.open, 'Legal does not open');
  const links = page.$$('#legal a').map((a) => `${a.getAttribute('href')} ${a.textContent}`);
  const expected = 'legal.html Legal notice | privacy.html Privacy notice';
  check(links.join(' | ') === expected, 'Legal, wrong links: ' + links);
  const noAdvice = legal.textContent.includes('Nothing here is investment advice.');
  check(noAdvice, 'Legal does not say that nothing here is investment advice');
  page.key('ArrowRight');
  page.frames();
  check(page.api.state.ch === page.api.CITY, 'a chapter moves while Legal is open');
  press(page, '#legal .done');
  check(!legal.open, 'Legal does not close');
  press(page, '#law');
  page.click(legal); // a click beside the dialog, on its backdrop
  check(!legal.open, 'Legal does not close from its backdrop');
}

// The card of Explore: its two sums, what is received and what is paid, each under its label; "All
// deals" as its last line, in every state of the card; and for an opened company, layer or country a
// button back to the whole city or map, which closes it
for (const [W, H] of [SIZES[0], SIZES[2]]) {
  const page = open({ width: W, height: H, calm: true });
  const { api } = page;
  page.frames();
  api.goTo(EXPLORE_PLACE);
  page.frames();
  press(page, '[data-view="city"]');
  page.frames();
  // the two sums of the card, each as "label sum", against what is expected in this state of the card
  const sums = (expected, what) => {
    const sum = (d) => `${d.children[1].textContent} ${d.children[0].textContent}`;
    const got = page.$$('#card .row div').map(sum).join(' | ');
    check(got === expected, `${W} ${what}: wrong sums of the card: ${got}`);
  };
  // the last line of the card, after the frames of this state: the link "All deals" to the report
  const last = (what) => {
    page.frames();
    const line = page.$('card').children.at(-1);
    const link = line?.children[0];
    const paragraph = line?.localName === 'p' && line.classList.contains('all');
    const toReport = link?.getAttribute('href') === 'report.html' && link.textContent === 'All deals';
    check(paragraph && toReport, `${W} ${what}: the card does not end in "All deals"`);
  };
  // the button back to the whole city or map in this state of the card: its words, and a click on it,
  // which closes what is open and writes the card of the whole city or map, without a Back button
  const back = (expected, what) => {
    const button = page.$('back');
    check(button, `${W} ${what}: the card has no Back button`);
    if (!button) return;
    const words = button.textContent;
    check(words === expected, `${W} ${what}: the Back button reads "${words}", not "${expected}"`);
    page.click(button);
    const closed = api.state.sel === null && api.state.grp === null;
    check(closed, `${W} ${what}: Back does not close ${what}`);
    check(!page.$('back'), `${W} ${what}: after Back the card still shows ${what}`);
  };
  last('city');
  api.selectCompany(api.data.rank.inv[0].i);
  sums('receives $227 bn | pays $762 bn', 'OpenAI');
  last('a company');
  back('Back to the whole city', 'a company');
  last('back');
  api.selectGroup({ floor: 'money' });
  sums('receives $940 m | pays $375 bn', 'a layer');
  last('a layer');
  back('Back to the whole city', 'a layer');
  press(page, '[data-view="world"]');
  last('world');
  press(page, '[data-land="Japan"]');
  sums('receives none | pays $131 bn', 'a country');
  last('a country');
  back('Back to the map', 'a country');
  press(page, '[data-view="usa"]');
  sums('receives $2.19 tn | pays $2.07 tn', 'USA');
  last('USA');
}

// ---------- the maps of Explore (spec 020): the buttons "+" and "−", the wheel and two fingers zoom a map
// within 1 and 6, the wheel towards the pointer; a drag moves the map with the pointer and opens nothing;
// every view button sets the zoom and the move back. In the city the wheel does nothing and a drag turns
// it. The switch "Pays" makes each tower of the city as tall as what its company pays
for (const calm of [false, true]) {
  const at = calm ? 'maps calm' : 'maps';
  const [W, H] = SIZES[0];
  const page = open({ width: W, height: H, calm });
  const { api } = page;
  const { state, data } = api;
  page.frames();
  api.goTo(EXPLORE_PLACE);
  page.frames(8000);
  check(state.view === 'world' && state.zoom === 1, `${at}: Explore does not open on the world map, unzoomed`);
  check(/zoom/.test(text(page, 'hint')), `${at}: the hint on the map says ${text(page, 'hint')}`);
  press(page, '[data-zoom="in"]');
  page.frames();
  check(state.zoom > 1, `${at}: "+" does not zoom in`);
  check(!page.waiting(), `${at}: the map does not come to rest after "+"`);
  for (let k = 0; k < 9; k++) press(page, '[data-zoom="in"]');
  check(state.zoom === 6, `${at}: "+" zooms to ${state.zoom}, not at most to 6`);
  for (let k = 0; k < 9; k++) press(page, '[data-zoom="out"]');
  check(state.zoom === 1, `${at}: "−" zooms to ${state.zoom}, not at least to 1`);
  page.frames();
  // the point of the ground under a point of the canvas, as the camera will see it
  const groundAt = (x, y) => api.groundPoint(api.cameraFor(data, state, W, H, true), x, y);
  const same = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) < 1e-9;
  const before = groundAt(900, 400);
  page.wheel(900, 400, -300);
  check(state.zoom > 1 && same(groundAt(900, 400), before), `${at}: the wheel does not zoom towards the pointer`);
  page.frames();
  check(!page.waiting(), `${at}: the map does not come to rest after the wheel`);
  const grabbed = groundAt(800, 500);
  page.pointer('pointerdown', 800, 500);
  page.pointer('pointermove', 740, 540);
  page.pointer('pointerup', 740, 540);
  const moved = same(groundAt(740, 540), grabbed) && state.turn === 0;
  check(moved, `${at}: a drag does not move the map with the pointer`);
  check(state.sel === null && !state.grp, `${at}: a drag on the map opens something`);
  // two fingers 200 pixels apart, then 300
  const zoomBefore = state.zoom;
  page.pointer('pointerdown', 600, 450, 1);
  page.pointer('pointerdown', 800, 450, 2);
  page.pointer('pointermove', 900, 450, 2);
  page.pointer('pointerup', 900, 450, 2);
  page.pointer('pointerup', 600, 450, 1);
  const pinched = Math.abs(state.zoom - Math.min(6, zoomBefore * 1.5)) < 1e-9;
  check(pinched, `${at}: two fingers zoom from ${zoomBefore} to ${state.zoom}`);
  check(state.sel === null && !state.grp, `${at}: two fingers on the map open something`);
  page.frames();
  check(!page.waiting(), `${at}: the map does not come to rest after two fingers`);
  press(page, '[data-view="usa"]');
  check(state.zoom === 1 && state.pan.x === 0 && state.pan.y === 0, `${at}: a view button does not set the zoom back`);
  press(page, '[data-view="city"]');
  page.frames();
  page.wheel(900, 400, -300);
  check(state.zoom === 1, `${at}: the wheel zooms the city`);
  page.pointer('pointerdown', 700, 450);
  page.pointer('pointermove', 800, 450);
  page.pointer('pointerup', 800, 450);
  check(state.turn !== 0 && state.pan.x === 0, `${at}: a drag in the city does not turn it`);
  press(page, '[data-measure="pay"]');
  page.frames(8000);
  const paid = data.companies.every((c) => !c.city || Math.abs(c.a - c.pay) < 0.1);
  check(state.measure === 'pay' && paid, `${at}: with "Pays" a tower is not as tall as what its company pays`);
  check(!page.waiting(), `${at}: Explore does not come to rest after "Pays"`);
  clean(page, at);
}

// ---------- the intro (spec 019): the page opens on it, it plays once and comes to rest, "Start" leads to
// the rain of chapter 1, and the name at the top leads back to it
for (const calm of [false, true]) {
  const at = calm ? 'intro calm' : 'intro';
  const page = open({ calm, intro: true });
  const { api } = page;
  const { state, data } = api;
  page.frames();
  check(state.ch === api.INTRO, `${at}: the page does not open on the intro`);
  check(text(page, 'say') === 'Who pays for the AI boom?', `${at}: the intro asks ${text(page, 'say')}`);
  check(text(page, 'next') === 'Start', `${at}: the button reads "${text(page, 'next')}", not "Start"`);
  // its three lines (spec 020): what a filing is, which report a deal, when a deal counts, with the
  // names of the six layers
  const lines = text(page, 'under');
  const said = [
    'These reports are filings',
    `${data.proof.read.toLocaleString('en-US')} filings read`,
    `${data.proof.flagged} of them report a deal`,
    'A deal counts once it is final',
    ...data.floors.map((layer) => layer.name),
  ];
  const missing = said.filter((words) => !lines.includes(words));
  check(!missing.length, `${at}: the intro does not say "${missing[0]}"`);
  check(!page.waiting(), `${at}: the intro does not come to rest`);
  check(page.$('ways').hidden, `${at}: the ways of chapter 7 show in the intro`);
  clean(page, at);
  press(page, '#next');
  page.frames(300);
  check(state.ch === api.CITY && (calm || data.rain), `${at}: Start does not begin the rain of chapter 1`);
  page.frames();
  press(page, '#home');
  page.frames();
  check(state.ch === api.INTRO, `${at}: the name does not lead back to the intro`);
}

// ---------- chapter 7 (spec 019): the sources and how the filings were checked; the last run at the top
// leads there, its button opens the newest deals, and the arrow leads on to Explore
{
  const page = open({ calm: true });
  const { api } = page;
  const { state, data } = api;
  page.frames();
  press(page, '#asof');
  page.frames();
  check(state.ch === api.PROOF, 'the last run at the top does not lead to chapter 7');
  check(text(page, 'say').startsWith('Two public lists bring'), `chapter 7 says ${text(page, 'say')}`);
  const under = text(page, 'under');
  const proof = data.proof;
  const said = [
    `the same as the model for ${proof.person.first} at first, and for ${proof.person.final}`,
    `${proof.lists.agree} agree with it`,
    `${data.run.read} filings read that day, ${data.run.new} new deals`,
    data.sources[0].name,
    data.licence.name,
  ];
  for (const words of said) check(under.includes(words), `chapter 7 does not say "${words}"`);
  check(!page.$('ways').hidden, 'chapter 7 does not show the ways to the method, the code and all deals');
  check(!page.waiting(), 'chapter 7 does not come to rest');
  clean(page, 'chapter 7');
  press(page, '#newest-open');
  check(page.$('news').open, 'Newest deals does not open from chapter 7');
  press(page, '#news .done');
  page.key('ArrowRight');
  page.frames();
  check(state.ch === api.EXPLORE, 'the arrow does not lead from chapter 7 to Explore');
}

console.log(`${failed ? failed + ' failed' : 'page ok'}, ${process.uptime().toFixed(0)} s`);
process.exitCode = failed ? 1 : 0;
