// Зимове повторення, v4. Один скрипт на всю сторінку: 10 днів-вкладок, завдання, ігри, сніговики, збереження.
(() => {
'use strict';
const KEY = 'winter-revision:';
const SUFFIX = ' Спробуй ще раз 🙂';
const SB_SUFFIX = ' Ще раз 🙂'; // у «Склади речення» підказки довші, тож закінчення коротше
const PARTS = 8;
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

// ── Звук: запис із блогу audio/<slug>.mp3, лише на 🔊 і в іграх ──
const AUDIO_BASE = new URL('../audio/', location.href);
const player = new Audio();
const slug = t => t.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
// Окремі слова озвучує диктор Fly High (audio/fh/), речення — наш голос (audio/).
const FH = new Set(/*FH*/[]);
function speak(text) {
  player.pause();
  const s = slug(text);
  player.src = new URL((FH.has(s) ? 'fh/' : '') + s + '.mp3?v=3', AUDIO_BASE).href;
  player.currentTime = 0;
  player.play().catch(() => {});
}
document.addEventListener('click', e => {
  const b = e.target.closest('[data-say]');
  if (b && !b.disabled) speak(b.dataset.say);
});

// ── Збереження: ключ на половину теми = день (winter-revision:b3w) ──
const store = {
  get: k => { try { return localStorage.getItem(KEY + k); } catch (e) { return null; } },
  set: (k, v) => { try { localStorage.setItem(KEY + k, v); } catch (e) {} },
};
const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
function shake(node) {
  node.classList.remove('nope'); void node.offsetWidth; node.classList.add('nope');
  node.addEventListener('animationend', () => node.classList.remove('nope'), { once: true });
}

// ── Сніговик: малюємо в коді, 8 частин ──
const NS = 'http://www.w3.org/2000/svg';
function svgEl(tag, attrs, parent) {
  const n = document.createElementNS(NS, tag);
  for (const k in attrs) n.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(n);
  return n;
}
function drawItem(item, g) {
  if (item === 'apple') {
    svgEl('circle', { cx: 50, cy: 22, r: 8, fill: '#e03131', stroke: '#a61e1e', 'stroke-width': 1.5 }, g);
    svgEl('path', { d: 'M50 14 L52 8', stroke: '#6b4423', 'stroke-width': 2, fill: 'none' }, g);
    svgEl('ellipse', { cx: 56, cy: 10, rx: 5, ry: 2.6, fill: '#37b24d', transform: 'rotate(-25 56 10)' }, g);
  } else if (item === 'crown') {
    svgEl('polygon', { points: '37,30 37,16 44,23 50,12 56,23 63,16 63,30', fill: '#ffd43b', stroke: '#c98f00', 'stroke-width': 1.5, 'stroke-linejoin': 'round' }, g);
    svgEl('circle', { cx: 50, cy: 25, r: 2.2, fill: '#e03131' }, g);
  } else if (item === 'question') {
    svgEl('ellipse', { cx: 78, cy: 20, rx: 17, ry: 13, fill: '#fff', stroke: '#2f7de1', 'stroke-width': 2 }, g);
    svgEl('polygon', { points: '68,29 63,38 76,31', fill: '#fff', stroke: '#2f7de1', 'stroke-width': 2, 'stroke-linejoin': 'round' }, g);
    svgEl('polygon', { points: '66,29 77,29 68,32', fill: '#fff' }, g);
    const t = svgEl('text', { x: 78, y: 28, 'text-anchor': 'middle', 'font-size': 22, 'font-weight': 800, fill: '#2f7de1', 'font-family': 'sans-serif' }, g);
    t.textContent = '?';
  } else if (item === 'kite') {
    svgEl('path', { d: 'M82 36 Q86 46 88 54', stroke: '#6b4423', 'stroke-width': 1.3, fill: 'none' }, g);
    svgEl('polygon', { points: '82,4 94,18 82,36 70,18', fill: '#ff6b6b', stroke: '#c92a2a', 'stroke-width': 1.5, 'stroke-linejoin': 'round' }, g);
    svgEl('polygon', { points: '82,4 94,18 82,18', fill: '#ffd43b' }, g);
    svgEl('polygon', { points: '82,18 94,18 82,36', fill: '#4dabf7' }, g);
    svgEl('path', { d: 'M82 36 l-3 5 l4 2 l-3 5', stroke: '#c92a2a', 'stroke-width': 1.5, fill: 'none' }, g);
  } else if (item === 'butterfly') {
    svgEl('ellipse', { cx: 41, cy: 17, rx: 9, ry: 6, fill: '#ff8fd0', stroke: '#c2255c', 'stroke-width': 1.2, transform: 'rotate(-20 41 17)' }, g);
    svgEl('ellipse', { cx: 59, cy: 17, rx: 9, ry: 6, fill: '#ffa94d', stroke: '#d9480f', 'stroke-width': 1.2, transform: 'rotate(20 59 17)' }, g);
    svgEl('ellipse', { cx: 50, cy: 19, rx: 2, ry: 7, fill: '#343a40' }, g);
    svgEl('path', { d: 'M49 12 L46 6 M51 12 L54 6', stroke: '#343a40', 'stroke-width': 1.2, fill: 'none' }, g);
  }
}
function buildSnowman(box) {
  const w = '#fff', st = '#8fb0d8';
  const svg = svgEl('svg', { viewBox: '0 0 100 130', role: 'img', 'aria-label': 'Сніговик' });
  svgEl('ellipse', { cx: 50, cy: 125, rx: 36, ry: 4.5, fill: '#cfe0f5' }, svg);
  const parts = [];
  const part = () => { const g = svgEl('g', { class: 'part' }, svg); parts.push(g); return g; };
  let g = part(); svgEl('circle', { cx: 50, cy: 100, r: 26, fill: w, stroke: st, 'stroke-width': 2 }, g);
  g = part(); svgEl('circle', { cx: 50, cy: 68, r: 19, fill: w, stroke: st, 'stroke-width': 2 }, g);
  g = part(); svgEl('circle', { cx: 50, cy: 42, r: 14, fill: w, stroke: st, 'stroke-width': 2 }, g);
  g = part();
  svgEl('circle', { cx: 44, cy: 38, r: 2, fill: '#23304a' }, g); svgEl('circle', { cx: 56, cy: 38, r: 2, fill: '#23304a' }, g);
  svgEl('path', { d: 'M43 47 Q50 53 57 47', stroke: '#23304a', 'stroke-width': 1.8, fill: 'none', 'stroke-linecap': 'round' }, g);
  g = part(); svgEl('polygon', { points: '50,42 67,45 50,48', fill: '#ff8a1f', stroke: '#c25e00', 'stroke-width': 1 }, g);
  g = part();
  svgEl('rect', { x: 33, y: 54, width: 34, height: 8, rx: 4, fill: box.dataset.scarf }, g);
  svgEl('rect', { x: 58, y: 58, width: 8, height: 18, rx: 3, fill: box.dataset.scarf }, g);
  g = part();
  svgEl('path', { d: 'M33 66 L12 56 M20 60 L14 50', stroke: '#6b4423', 'stroke-width': 3, 'stroke-linecap': 'round', fill: 'none' }, g);
  const arm = svgEl('g', { class: 'arm-r' }, g);
  svgEl('path', { d: 'M67 66 L88 54 M80 58 L86 48', stroke: '#6b4423', 'stroke-width': 3, 'stroke-linecap': 'round', fill: 'none' }, arm);
  [66, 76, 86].forEach(y => svgEl('circle', { cx: 50, cy: y, r: 2.4, fill: '#23304a' }, g));
  g = part(); drawItem(box.dataset.item, g);
  box.appendChild(svg);
  box._parts = parts;
}
function setParts(box, n) {
  box._parts.forEach((p, i) => p.classList.toggle('on', i < n));
  box.classList.toggle('full', n >= PARTS);
}

// ── Половина блоку: рахує кроки, ліпить сніговика, зберігає «готово» ──
const halves = {};
class Half {
  constructor(root) {
    this.root = root; this.id = root.dataset.half;
    this.box = $('.snowman', root); buildSnowman(this.box);
    this.label = $('.hlabel', root);
    this.units = $$('.q:not(.sample)', root).length + $$('[data-units]', root).reduce((s, n) => s + (+n.dataset.units), 0);
    this.count = 0; this.seen = new Set();
    this.wasDone = store.get(this.id) === '1';
    this.finished = false;
    if (this.wasDone) { setParts(this.box, PARTS); this.say('❄️ Пройдено'); this.root.classList.add('isdone'); }
    else this.say('Сніговик: 0 з ' + PARTS);
    halves[this.id] = this;
  }
  say(t) { this.label.textContent = t; }
  // Кожна одиниця (завдання, гра-пара, кулька, будиночок…) рахується лише раз: повтор гри нічого не додає
  step(uid) {
    if (uid !== undefined && this.seen.has(uid)) return;
    // Пройдений день лишається пройденим: повтор гри чи завдання не зменшує сніговика, підпис і ✓
    if (this.wasDone || this.finished) return;
    if (uid !== undefined) this.seen.add(uid);
    this.count++;
    const n = this.count >= this.units ? PARTS : Math.min(PARTS - 1, Math.ceil(PARTS * this.count / this.units));
    setParts(this.box, n);
    if (this.count >= this.units) {
      this.finished = true;
      this.root.classList.add('isdone');
      this.say('❄️ Готово!');
      store.set(this.id, '1');
      refreshTabs();
    } else this.say('Сніговик: ' + n + ' з ' + PARTS);
  }
}
$$('.half').forEach(h => new Half(h));
const halfOf = node => halves[node.closest('.half').dataset.half];
const uidOf = (node, sub) => $$('.q:not(.sample),.hbox,.sb:not(.sample),.wown,.game', node.closest('.half')).indexOf(node) + (sub === undefined ? '' : ':' + sub);
const isDone = id => store.get(id) === '1';

// ── Вкладки днів: День 1 = тема 1 «Слова», День 2 = тема 1 «Граматика», … День 10 = тема 5 «Граматика» ──
const tabs = $$('.tab'), blocks = $$('.block');
const DAYS = 10;
const dayKey = d => 'b' + Math.ceil(d / 2) + (d % 2 ? 'w' : 'g');
const dayDone = d => isDone(dayKey(d));
function refreshTabs() {
  let all = true;
  tabs.forEach(t => {
    const ok = dayDone(+t.dataset.d);
    t.classList.toggle('on', ok);
    if (!ok) all = false;
  });
  $('.trophy').classList.toggle('show', all);
}
function showDay(d, scroll) {
  const n = Math.ceil(d / 2), h = d % 2 ? 'w' : 'g';
  blocks.forEach(b => { b.hidden = +b.dataset.b !== n; });
  $$('.half', $('#b' + n)).forEach(x => { x.hidden = x.dataset.h !== h; });
  tabs.forEach(t => { const on = +t.dataset.d === d; t.classList.toggle('sel', on); t.setAttribute('aria-selected', on); });
  try { history.replaceState(null, '', '#d' + d); } catch (e) {}
  if (scroll) $('#b' + n + h).scrollIntoView({ block: 'start' });
}
tabs.forEach(t => t.addEventListener('click', () => showDay(+t.dataset.d, true)));
$$('[data-goto]').forEach(b => b.addEventListener('click', () => showDay(+b.dataset.goto, true)));
{
  const m = /^#d(10|[1-9])$/.exec(location.hash), mb = /^#b([1-5])$/.exec(location.hash);
  let first = 1;
  for (let d = 1; d <= DAYS; d++) { if (!dayDone(d)) { first = d; break; } }
  showDay(m ? +m[1] : mb ? 2 * +mb[1] - 1 : first, false);
  refreshTabs();
  window.addEventListener('hashchange', () => {
    const a = /^#d(10|[1-9])$/.exec(location.hash), b = /^#b([1-5])$/.exec(location.hash);
    const d = a ? +a[1] : b ? 2 * +b[1] - 1 : 0;
    if (d && !$('.tab.sel[data-d="' + d + '"]')) showDay(d, false);
  });
}

// ── Завдання з вибором: кожен хибний варіант має своє пояснення ──
$$('.quiz').forEach(quiz => {
  const qs = $$('.q:not(.sample):not(.unq)', quiz), score = $('.score', quiz);
  let done = 0, first = 0;
  qs.forEach(q => {
    const result = $('.result', q);
    let missed = false;
    $$('.choice', q).forEach(c => c.addEventListener('click', () => {
      if (q.dataset.done) return;
      if (c.dataset.ok === undefined) {
        missed = true; c.classList.add('wrong'); shake(c);
        result.textContent = (c.dataset.why || '') + SUFFIX; result.className = 'result bad';
        return;
      }
      $$('.choice.wrong', q).forEach(x => x.classList.toggle('wrong', false));
      c.classList.add('right'); q.dataset.done = '1'; q.classList.add('solved');
      const g = $('.gap', q);
      if (g) { g.textContent = c.textContent; g.classList.add('filled'); }
      result.textContent = '✅ ' + q.dataset.res; result.className = 'result ok';
      done++; if (!missed) first++;
      if (score) score.textContent = done === qs.length ? '🎉 Готово! З першої спроби: ' + first + ' з ' + qs.length : 'Зроблено: ' + done + ' з ' + qs.length;
      halfOf(q).step(uidOf(q));
    }));
  });
});

// ── «Збери слово»: літери по порядку ──
$$('.unq:not(.sample)').forEach(q => {
  const word = q.dataset.word, slots = $$('.slot', q), result = $('.result', q), score = $('.score', q.closest('.quiz'));
  let pos = 0;
  $$('.ltr', q).forEach(b => b.addEventListener('click', () => {
    if (q.dataset.done || b.classList.contains('used')) return;
    const l = b.textContent;
    if (l !== word[pos]) {
      shake(b);
      result.textContent = (pos === 0 ? 'Слово «' + q.dataset.ua + '» починається не з «' + l + '».' : 'Після «' + word.slice(0, pos) + '» тут не «' + l + '».') + SUFFIX;
      result.className = 'result bad';
      return;
    }
    slots[pos].textContent = l; slots[pos].classList.add('filled'); b.classList.add('used'); pos++;
    result.textContent = ''; result.className = 'result';
    if (pos < word.length) return;
    q.dataset.done = '1'; q.classList.add('solved');
    result.textContent = '✅ ' + q.dataset.res; result.className = 'result ok';
    const all = $$('.q:not(.sample)', q.closest('.quiz')), d = all.filter(x => x.dataset.done).length;
    if (score) score.textContent = d === all.length ? '🎉 Готово!' : 'Зроблено: ' + d + ' з ' + all.length;
    halfOf(q).step(uidOf(q));
  }));
});

// ── Будиночки: слово — до будиночка (перетягнути або натиснути слово, потім будиночок) ──
$$('.hbox').forEach(box => {
  const tiles = $$('.tile', box), houses = $$('.house', box), st = $('.status', box);
  const status = (t, kind) => { st.textContent = t; st.className = 'status ' + (kind || ''); };
  let sel = null, done = 0;
  tiles.forEach(t => t.addEventListener('click', () => {
    if (t.dataset.dragged) { delete t.dataset.dragged; return; }
    tiles.forEach(x => x.classList.remove('sel'));
    sel = sel === t ? null : t;
    if (sel) sel.classList.add('sel');
    houses.forEach(h => h.classList.toggle('wait', !!sel && !h.classList.contains('full')));
    status(sel ? 'Тепер натисни будиночок 🏠' : '');
  }));
  houses.forEach(h => h.addEventListener('click', () => place(h)));
  function place(h) {
    if (h.classList.contains('full')) return;
    if (!sel) { status('Спершу натисни слово внизу 👇'); return; }
    if (sel.textContent !== h.dataset.pos) {
      shake(h);
      status(sel.textContent + ' — це про «' + sel.dataset.pron + '» (' + sel.dataset.ua + '), а не про «' + h.dataset.pron + '».' + SUFFIX, 'bad');
      return;
    }
    h.classList.add('full'); $('.door', h).textContent = h.dataset.pos;
    sel.classList.remove('sel'); sel.classList.add('gone'); sel.disabled = true;
    sel = null; done++;
    houses.forEach(x => x.classList.remove('wait'));
    status(done === houses.length ? '🎉 Усі будиночки заселено!' : '✅ ' + h.dataset.pron + ' → ' + h.dataset.pos + ' · Зроблено: ' + done + ' з ' + houses.length, 'ok');
    halfOf(box).step(uidOf(box, houses.indexOf(h)));
  }
  const houseAt = (x, y) => document.elementsFromPoint(x, y).map(e => e.closest('.house')).find(h => h && !h.classList.contains('full') && !h.classList.contains('demo'));
  tiles.forEach(t => t.addEventListener('pointerdown', e => {
    if (t.disabled) return;
    const sx = e.clientX, sy = e.clientY;
    let moved = false, over = null;
    t.setPointerCapture(e.pointerId);
    const move = ev => {
      const dx = ev.clientX - sx, dy = ev.clientY - sy;
      if (!moved && Math.hypot(dx, dy) < 10) return;
      moved = true; t.classList.add('moving'); t.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
      const h = houseAt(ev.clientX, ev.clientY);
      if (h !== over) { if (over) over.classList.remove('over'); over = h; if (over) over.classList.add('over'); }
    };
    const up = ev => {
      t.removeEventListener('pointermove', move); t.removeEventListener('pointerup', up); t.removeEventListener('pointercancel', up);
      if (over) over.classList.remove('over');
      t.classList.remove('moving'); t.style.transform = '';
      if (!moved) return;
      t.dataset.dragged = '1';
      setTimeout(() => delete t.dataset.dragged, 400);
      const h = ev.type === 'pointerup' && houseAt(ev.clientX, ev.clientY);
      if (!h) return;
      tiles.forEach(x => x.classList.remove('sel'));
      sel = t;
      place(h);
      if (sel) { sel.classList.remove('sel'); sel = null; houses.forEach(x => x.classList.remove('wait')); }
    };
    t.addEventListener('pointermove', move); t.addEventListener('pointerup', up); t.addEventListener('pointercancel', up);
  }));
});

// ── Письмо, крок 1: склади речення (плитки по порядку або перетягни на лінію) ──
$$('.sb:not(.sample)').forEach(card => {
  const toks = JSON.parse(card.dataset.tokens), why = JSON.parse(card.dataset.why);
  const slots = $$('.bslot', card), tiles = $$('.btile', card), built = $('.built', card), result = $('.result', card);
  const idx = $$('.sb:not(.sample)', card.parentNode).indexOf(card);
  let pos = 0;
  function place(t) {
    if (card.dataset.done || t.disabled) return;
    const w = t.textContent;
    if (w !== toks[pos]) {
      shake(t); t.classList.add('wrongb'); setTimeout(() => t.classList.remove('wrongb'), 700);
      result.textContent = ((why[pos] && why[pos][w]) || '') + SB_SUFFIX; result.className = 'result bad';
      return;
    }
    slots[pos].classList.add('filled'); slots[pos].removeAttribute('aria-hidden');
    t.classList.add('used'); t.disabled = true; pos++;
    result.textContent = ''; result.className = 'result';
    if (pos < toks.length) return;
    card.dataset.done = '1'; card.classList.add('solved');
    result.textContent = '✅ ' + card.dataset.res; result.className = 'result ok';
    const li = $('.copyl li[data-i="' + idx + '"]', card.closest('.half'));
    if (li) li.classList.add('on');
    halfOf(card).step(uidOf(card));
  }
  const onLine = (x, y) => { const r = built.getBoundingClientRect(); return x >= r.left - 12 && x <= r.right + 12 && y >= r.top - 16 && y <= r.bottom + 16; };
  tiles.forEach(t => {
    t.addEventListener('click', () => { if (t.dataset.dragged) { delete t.dataset.dragged; return; } place(t); });
    t.addEventListener('pointerdown', e => {
      if (t.disabled || card.dataset.done) return;
      const sx = e.clientX, sy = e.clientY;
      let moved = false;
      t.setPointerCapture(e.pointerId);
      const move = ev => {
        const dx = ev.clientX - sx, dy = ev.clientY - sy;
        if (!moved && Math.hypot(dx, dy) < 10) return;
        moved = true; t.classList.add('moving'); t.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
        built.classList.toggle('over', onLine(ev.clientX, ev.clientY));
      };
      const up = ev => {
        t.removeEventListener('pointermove', move); t.removeEventListener('pointerup', up); t.removeEventListener('pointercancel', up);
        built.classList.remove('over'); t.classList.remove('moving'); t.style.transform = '';
        if (!moved) return;
        t.dataset.dragged = '1';
        setTimeout(() => delete t.dataset.dragged, 400);
        if (ev.type === 'pointerup' && onLine(ev.clientX, ev.clientY)) place(t);
      };
      t.addEventListener('pointermove', move); t.addEventListener('pointerup', up); t.addEventListener('pointercancel', up);
    });
  });
});

// ── Письмо, крок 3: «Я написав(-ла)» рахується в сніговика ──
$$('.wown').forEach(box => {
  const btn = $('.wdone', box), res = $('.wres', box);
  btn.addEventListener('click', () => {
    if (box.dataset.done) return;
    box.dataset.done = '1'; btn.disabled = true; btn.textContent = '✅ Записано';
    res.textContent = 'Молодець! Перевір: велика літера на початку, ' + (box.dataset.q === '1' ? 'крапка чи «?» в кінці.' : 'крапка в кінці.');
    halfOf(box).step(uidOf(box));
  });
});

// ── Гра «Пам'ять»: слово ↔ картинка ──
$$('.game[data-game="memory"]').forEach(box => {
  const words = JSON.parse(box.dataset.words);
  const grid = $('.grid', box), peek = $('.peekall', box), mv = $('.moves', box), msg = $('.gmsg', box), party = $('.party', box), ptext = $('.ptext', box);
  const half = halfOf(box);
  let open = [], moves = 0, found = 0, busy = false;
  const dword = c => '«' + c.w.en + '» — це ' + c.w.ua;
  function deal() {
    grid.textContent = ''; open = []; moves = 0; found = 0; busy = false;
    mv.textContent = 'Спроб: 0'; msg.textContent = ''; ptext.textContent = ''; peek.disabled = false; peek.textContent = '👀 Показати всі';
    $$('.again', box).forEach(n => n.remove());
    shuffle(words.flatMap(w => [{ w, pic: false }, { w, pic: true }])).forEach(c => {
      const b = document.createElement('button');
      b.className = 'mc'; b.type = 'button';
      b.setAttribute('aria-label', 'Картка');
      b.innerHTML = '<span class="back">?</span><span class="face">' + (c.pic ? '<img src="' + c.w.img + '" alt="">' : '<span class="w" lang="en">' + c.w.en + '</span>') + '</span>';
      b.c = c; grid.appendChild(b);
      b.addEventListener('click', () => flip(b));
    });
  }
  function flip(b) {
    if (busy || b.classList.contains('up') || b.classList.contains('done')) return;
    b.classList.add('up'); speak(b.c.w.en); open.push(b);
    if (open.length < 2) return;
    moves++; mv.textContent = 'Спроб: ' + moves;
    const [x, y] = open; open = [];
    if (x.c.w === y.c.w && x.c.pic !== y.c.pic) {
      x.classList.replace('up', 'done'); y.classList.replace('up', 'done');
      msg.textContent = '✅ ' + x.c.w.en + ' — ' + x.c.w.ua;
      half.step(uidOf(box, x.c.w.en));
      if (++found === words.length) {
        ptext.textContent = '🎉 Усі ' + words.length + ' пар за ' + moves + ' спроб!';
        peek.disabled = true;
        const again = document.createElement('button');
        again.className = 'peekall again'; again.type = 'button'; again.textContent = '🔁 Ще раз';
        again.addEventListener('click', deal);
        party.appendChild(again);
      }
    } else {
      busy = true;
      const same = x.c.pic === y.c.pic;
      msg.textContent = 'Не пара: ' + (same
        ? (x.c.pic ? 'на цих картинках — ' + x.c.w.ua + ' і ' + y.c.w.ua : dword(x.c) + ', а «' + y.c.w.en + '» — ' + y.c.w.ua)
        : dword((x.c.pic ? y : x).c) + ', а на картинці — ' + (x.c.pic ? x : y).c.w.ua) + '.' + SUFFIX;
      setTimeout(() => { x.classList.remove('up'); y.classList.remove('up'); busy = false; }, 1400);
    }
  }
  peek.addEventListener('click', () => {
    if (busy) return;
    peek.disabled = true; busy = true; peek.classList.add('counting');
    const hidden = $$('.mc', grid).filter(b => !b.classList.contains('done') && !b.classList.contains('up'));
    hidden.forEach(b => b.classList.add('up'));
    let t = 4; peek.textContent = '👀 Запам\'ятай! ' + t;
    const tick = setInterval(() => {
      if (--t > 0) { peek.textContent = '👀 Запам\'ятай! ' + t; return; }
      clearInterval(tick); peek.classList.remove('counting');
      hidden.forEach(b => b.classList.remove('up'));
      busy = false; peek.disabled = found === words.length; peek.textContent = '👀 Показати всі';
    }, 1000);
  });
  deal();
});

// ── Звукові ефекти ігор: синтезуємо у браузері (без mp3), AudioContext — лише після дотику ──
let ac = null;
function ctx() {
  if (!ac) { const A = window.AudioContext || window.webkitAudioContext; if (A) ac = new A(); }
  if (ac && ac.state === 'suspended') ac.resume();
  return ac;
}
function tone(freq, dur, type = 'sine', vol = .25, slide = 0) {
  const c = ctx(); if (!c) return;
  const o = c.createOscillator(), g = c.createGain();
  o.type = type; o.frequency.value = freq;
  if (slide) o.frequency.exponentialRampToValueAtTime(slide, c.currentTime + dur);
  g.gain.setValueAtTime(vol, c.currentTime);
  g.gain.exponentialRampToValueAtTime(.001, c.currentTime + dur);
  o.connect(g).connect(c.destination); o.start(); o.stop(c.currentTime + dur);
}
function noise(dur, vol = .5) {
  const c = ctx(); if (!c) return;
  const b = c.createBuffer(1, Math.ceil(c.sampleRate * dur), c.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length) ** 3;
  const s = c.createBufferSource(), g = c.createGain(); g.gain.value = vol;
  s.buffer = b; s.connect(g).connect(c.destination); s.start();
}
const sfx = {
  pop: () => { noise(.16, .55); tone(900, .12, 'triangle', .2, 300); },
  boop: () => tone(220, .22, 'sine', .16, 150),
};

// ── Гра «Кульки»: послухай слово і лопни кульку з цією картинкою ──
$$('.game[data-game="balloons"]').forEach(box => {
  const words = JSON.parse(box.dataset.words), ROUNDS = +box.dataset.units;
  const CONFUSE = JSON.parse(box.dataset.confuse || '[]'); // групи схожих картинок: у раунді не більше однієї з групи
  const BALLOONS = 4;
  const sky = $('.sky', box), start = $('.gstart', box), msg = $('.gmsg', box), stat = $('.gstat', box);
  const COLORS = ['#ff6b6b', '#4dabf7', '#51cf66', '#ffd43b', '#b197fc', '#ffa94d'];
  const half = halfOf(box);
  let target = null, queue = [], hits = 0, miss = 0, locked = false, running = false;
  const hud = () => { stat.textContent = 'Лопнуто: ' + hits + ' з ' + ROUNDS + ' · Промахів: ' + miss; };
  const confusable = (a, b) => CONFUSE.some(g => g.includes(a.en) && g.includes(b.en));
  // Раунд: ціль і ще 3 слова, чиї картинки не схожі на ціль і одна на одну
  function pickOthers(t) {
    const others = [];
    shuffle(words.filter(w => w !== t)).forEach(w => {
      if (others.length < BALLOONS - 1 && !confusable(t, w) && !others.some(o => confusable(o, w))) others.push(w);
    });
    return others;
  }
  function newRound() {
    const t = queue.shift(); target = t; locked = false; sky.dataset.target = t.en;
    const others = pickOthers(t);
    const colors = shuffle(COLORS);
    sky.textContent = '';
    shuffle([t, ...others]).forEach((w, i) => {
      const b = document.createElement('button');
      b.className = 'bln'; b.type = 'button'; b.style.setProperty('--c', colors[i]); b.style.setProperty('--d', (i * 0.35) + 's');
      b.setAttribute('aria-label', 'Кулька');
      b.innerHTML = '<span class="bbody"><img class="bpic" src="' + w.img + '" alt=""></span><span class="bstr"></span>';
      b.w = w;
      b.addEventListener('click', () => shoot(b));
      sky.appendChild(b);
    });
    msg.textContent = 'Послухай слово 🔊 і лопни кульку з цією картинкою.';
    setTimeout(() => { if (running) speak(t.en); }, 250);
  }
  // Лопання: кулька набрякає й гасне на місці (слот лишається порожнім, висота не стрибає), 9 уламків розлітаються
  function burst(b) {
    const body = $('.bbody', b), r = body.getBoundingClientRect(), s = sky.getBoundingClientRect();
    const cx = r.left - s.left + r.width / 2, cy = r.top - s.top + r.height / 2, col = getComputedStyle(b).getPropertyValue('--c');
    $$('.bln.wrongb', sky).forEach(x => x.classList.remove('wrongb'));
    b.classList.add('popped'); b.disabled = true;
    const fl = document.createElement('i'); fl.className = 'popflash';
    fl.append('POP!', document.createElement('br'), b.w.en);
    // напис лишається в колонці своєї кульки: ширина колонки, шрифт зменшується, поки слово влазить (з запасом на збільшення 1.15)
    const colW = b.getBoundingClientRect().width, maxW = Math.max(40, colW - 6) / 1.15;
    fl.style.width = maxW + 'px'; sky.appendChild(fl);
    let fs = 26; fl.style.fontSize = fs + 'px';
    while (fs > 10 && fl.scrollWidth > maxW + 0.5) { fs -= 1; fl.style.fontSize = fs + 'px'; }
    Object.assign(fl.style, { left: cx + 'px', top: cy + 'px' });
    for (let i = 0; i < 9; i++) {
      const p = document.createElement('i'); p.className = 'shard';
      const a = (i / 9) * Math.PI * 2 + Math.random() * .5, d = 46 + Math.random() * 44;
      Object.assign(p.style, { left: cx + 'px', top: cy + 'px', background: col });
      p.style.setProperty('--dx', Math.cos(a) * d + 'px'); p.style.setProperty('--dy', Math.sin(a) * d + 'px');
      p.style.setProperty('--rot', (Math.random() * 360 | 0) + 'deg');
      sky.appendChild(p);
    }
    setTimeout(() => { $$('.shard,.popflash', sky).forEach(n => n.remove()); }, 600);
  }
  function shoot(b) {
    if (locked || !running) return;
    if (b.w !== target) {
      miss++; hud(); shake(b); b.classList.add('wrongb'); sfx.boop();
      msg.textContent = 'Це — ' + b.w.ua + ' (' + b.w.en + '). Послухай ще раз 🔊';
      return;
    }
    locked = true; hits++; hud();
    sfx.pop(); burst(b); speak(target.en);
    msg.textContent = '✅ ' + target.en + ' — ' + target.ua;
    half.step(uidOf(box, hits - 1));
    if (hits >= ROUNDS) { setTimeout(finish, 900); return; }
    setTimeout(newRound, 1300);
  }
  function finish() {
    running = false; sky.textContent = '';
    msg.textContent = '🎉 Усі кульки лопнуто! Промахів: ' + miss;
    start.disabled = false; start.textContent = '🔁 Ще раз';
  }
  function begin() {
    running = true; hits = 0; miss = 0; hud();
    queue = shuffle(words).slice(0, ROUNDS);
    start.disabled = true; start.textContent = '🎈 Лопай!';
    newRound();
  }
  start.addEventListener('click', begin);
  $('.greplay', box).addEventListener('click', () => { if (running && target) speak(target.en); });
  hud();
});
})();
