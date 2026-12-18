// Перевірка: жодна відповідь, що з'являється після кліку, не зсуває сторінку.
// Запуск: node tools/jump_probe.mjs <file.html> [width=360]
// Для кожної вкладки-дня (.tab[data-d], якщо є) клікає кожну видиму кнопку один раз у вікні 360 px (з --mute-audio)
// і друкує JUMP [...] для кожного кліку, після якого змінився document.body.scrollHeight.
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const file = process.argv[2];
const W = +(process.argv[3] || 360);
if (!file) { console.error('usage: node tools/jump_probe.mjs <file.html> [width]'); process.exit(2); }
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const port = 9300 + Math.floor(Math.random() * 500);
const prof = mkdtempSync(join(tmpdir(), 'jump-'));
const chrome = spawn(CHROME, ['--headless=new', '--mute-audio', '--disable-gpu', `--remote-debugging-port=${port}`,
  `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
let target;
for (let i = 0; i < 50 && !target; i++) {
  try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page'); } catch { await sleep(200); }
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener('open', r));
let id = 0; const pending = new Map();
ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m.result); pending.delete(m.id); } });
const send = (method, params = {}) => new Promise(r => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async expr => (await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })).result?.value;
await send('Emulation.setDeviceMetricsOverride', { width: W, height: 800, deviceScaleFactor: 1, mobile: true });
await send('Page.enable');
await send('Page.navigate', { url: pathToFileURL(resolve(file)).href });
await sleep(1500);
await ev(`window.HTMLMediaElement.prototype.play=()=>Promise.resolve();window.speechSynthesis&&speechSynthesis.cancel&&0;0`);
const H = () => ev('document.body.scrollHeight');
const days = await ev(`[...document.querySelectorAll('.tab[data-d]')].map(t=>t.dataset.d)`) || [];
let clicks = 0, jumps = 0;
for (const d of (days.length ? days : [null])) {
  if (d) { await ev(`document.querySelector('.tab[data-d="${d}"]').click()`); await sleep(400); }
  // видимі кнопки цього дня (не вкладки й не «Наступний день» — вони самі міняють сторінку; не вимкнені), у порядку документа; індекси беремо один раз
  const list = await ev(`(()=>{const o=[];document.querySelectorAll('button').forEach((b,i)=>{const r=b.getBoundingClientRect();
    if(b.disabled||b.classList.contains('tab')||b.classList.contains('nextbtn')||r.width===0||r.height===0||b.closest('[hidden]'))return;
    o.push([i,(b.className+' '+b.textContent.trim()).slice(0,40)])});return o})()`);
  for (const [i, t] of list) {
    const ok = await ev(`(()=>{const b=document.querySelectorAll('button')[${i}];return !!b&&!b.disabled&&b.getBoundingClientRect().width>0})()`);
    if (!ok) continue;
    const h0 = await H();
    await ev(`document.querySelectorAll('button')[${i}].click()`);
    await sleep(150);
    const h1 = await H();
    clicks++;
    if (h1 !== h0) { jumps++; console.log('JUMP', JSON.stringify([d ? 'day' + d : '', i, t, h0, h1, h1 - h0])); }
  }
}
console.log(`clicks=${clicks} jumps=${jumps}`);
ws.close(); chrome.kill();
process.exit(0);
