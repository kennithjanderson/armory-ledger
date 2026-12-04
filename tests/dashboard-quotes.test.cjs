const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {JSDOM} = require('jsdom');

const ROOT = path.resolve(__dirname, '..');
const rotationScript = fs.readFileSync(path.join(ROOT, 'app/static/js/dashboard-quotes.js'), 'utf8');
const preferenceScript = fs.readFileSync(path.join(ROOT, 'app/static/js/dashboard-quote-preferences.js'), 'utf8');
const adminScript = fs.readFileSync(path.join(ROOT, 'app/static/js/admin-dashboard-quotes.js'), 'utf8');

function dashboardDom({fetchImpl, initial = [], selected = 'one', reducedMotion = false} = {}) {
  const renderedQuote = initial.find(quote => quote.id === selected);
  const renderedText = renderedQuote?.quote || 'Initial quote';
  const renderedAttribution = renderedQuote
    ? `— ${renderedQuote.author || 'Unknown'}, ${renderedQuote.date || 'Unknown'}`
    : '— Initial author, 2026';
  const dom = new JSDOM(`<!doctype html><html><body>
    <aside id="dashboard-quote" data-preference="automatic" data-current-quote="${selected}">
      <h2>Liberty &amp; Legacy</h2><blockquote id="dashboard-quote-copy">${renderedText}</blockquote>
      <p id="dashboard-quote-attribution">${renderedAttribution}</p>
    </aside>
    <script id="dashboard-quotes-data" type="application/json">${JSON.stringify(initial)}</script>
    <section id="dashboard-summary">Inventory</section>
  </body></html>`, {url: 'https://armory.test/dashboard', runScripts: 'outside-only'});
  const {window} = dom;
  Object.defineProperty(window.document, 'hidden', {value: false, configurable: true});
  window.matchMedia = () => ({matches: reducedMotion});
  const intervals = [];
  const timeouts = [];
  const cleared = [];
  window.setInterval = (callback, delay) => { intervals.push({callback, delay}); return intervals.length; };
  window.clearInterval = id => cleared.push(id);
  window.setTimeout = (callback, delay) => { timeouts.push({callback, delay}); return timeouts.length; };
  window.clearTimeout = () => {};
  window.fetch = fetchImpl || (() => Promise.resolve({ok: true, json: async () => ({quotes: initial})}));
  window.eval(rotationScript);
  return {dom, window, intervals, timeouts, cleared};
}

async function settle() {
  await Promise.resolve();
  await Promise.resolve();
  await new Promise(resolve => setImmediate(resolve));
}

test('rotates every 60 seconds without immediate repetition and pauses while hidden', async () => {
  const quotes = [
    {id: 'one', quote: 'One', author: null, date: '1776'},
    {id: 'two', quote: 'Two', author: 'Author', date: null},
    {id: 'three', quote: 'Three', author: 'Third', date: '1787'},
  ];
  const run = dashboardDom({initial: quotes, selected: 'one'});
  await settle();
  assert.equal(run.intervals.length, 1);
  assert.equal(run.intervals[0].delay, 60000);

  run.window.Math.random = () => 0;
  run.intervals[0].callback();
  assert.equal(run.timeouts[0].delay, 180);
  run.timeouts[0].callback();
  assert.equal(run.window.document.getElementById('dashboard-quote-copy').textContent, 'Two');
  assert.equal(run.window.document.getElementById('dashboard-quote-attribution').textContent, '— Author, Unknown');

  run.intervals[0].callback();
  run.timeouts[1].callback();
  assert.equal(run.window.document.getElementById('dashboard-quote-copy').textContent, 'One');

  let hidden = false;
  Object.defineProperty(run.window.document, 'hidden', {get: () => hidden, configurable: true});
  hidden = true;
  run.window.document.dispatchEvent(new run.window.Event('visibilitychange'));
  assert.deepEqual(run.cleared, [1]);
  hidden = false;
  run.window.document.dispatchEvent(new run.window.Event('visibilitychange'));
  assert.equal(run.intervals.length, 2);
  assert.equal(run.intervals[1].delay, 60000);
  run.window.dispatchEvent(new run.window.Event('pagehide'));
  assert.ok(run.cleared.includes(2));
  run.dom.window.close();
});

test('one quote does not create a timer; empty feed hides quote, not dashboard', async () => {
  const single = dashboardDom({initial: [{id: 'only', quote: 'Only', author: null, date: null}], selected: 'only'});
  await settle();
  assert.equal(single.intervals.length, 0);
  assert.equal(single.window.document.getElementById('dashboard-quote-copy').textContent, 'Only');
  single.dom.window.close();

  const empty = dashboardDom({initial: [{id: 'old', quote: 'Old'}], fetchImpl: async () => ({ok: true, json: async () => ({quotes: []})})});
  await settle();
  assert.equal(empty.window.document.getElementById('dashboard-quote'), null);
  assert.equal(empty.window.document.getElementById('dashboard-summary').textContent, 'Inventory');
  empty.dom.window.close();
});

test('failed feed preserves initial server-rendered quote and reduced motion skips fade', async () => {
  const quotes = [{id: 'one', quote: 'Initial', author: null, date: null}, {id: 'two', quote: 'Next', author: null, date: null}];
  const failed = dashboardDom({initial: quotes, fetchImpl: async () => { throw new Error('offline'); }});
  await settle();
  assert.equal(failed.window.document.getElementById('dashboard-quote-copy').textContent, 'Initial');
  failed.dom.window.close();

  const reduced = dashboardDom({initial: quotes, reducedMotion: true});
  await settle();
  reduced.window.Math.random = () => 0;
  reduced.intervals[0].callback();
  assert.equal(reduced.window.document.getElementById('dashboard-quote-copy').textContent, 'Next');
  assert.equal(reduced.window.document.getElementById('dashboard-quote').classList.contains('is-fading'), false);
  reduced.dom.window.close();
});

test('preference form sends the selected value and CSRF token', async () => {
  const dom = new JSDOM(`<!doctype html><form id="dashboard-quote-preferences" data-endpoint="/api/settings/dashboard-quotes" data-csrf-token="csrf">
    <select name="preference"><option value="automatic">Auto</option><option value="disabled" selected>Off</option></select>
  </form><span id="dashboard-quote-preference-result"></span>`, {url: 'https://armory.test/settings', runScripts: 'outside-only'});
  let request;
  dom.window.fetch = async (url, options) => { request = {url, options}; return {ok: true}; };
  dom.window.eval(preferenceScript);
  dom.window.document.getElementById('dashboard-quote-preferences').dispatchEvent(new dom.window.Event('submit', {bubbles: true, cancelable: true}));
  await settle();
  assert.equal(request.url, '/api/settings/dashboard-quotes');
  assert.equal(request.options.headers['X-CSRF-Token'], 'csrf');
  assert.deepEqual(JSON.parse(request.options.body), {preference: 'disabled'});
  assert.equal(dom.window.document.getElementById('dashboard-quote-preference-result').textContent, 'Preference saved.');
  dom.window.close();
});

test('admin editor previews plain text and sends CSRF-protected values', async () => {
  const dom = new JSDOM(`<!doctype html><form id="dashboard-quote-form" data-id="" data-csrf-token="csrf">
    <textarea id="quote-text"></textarea><input id="quote-author"><input id="quote-date"><input type="checkbox" id="quote-active" checked>
    <button type="submit">Save</button></form><blockquote id="quote-preview-text"></blockquote><p id="quote-preview-attribution"></p><p id="dashboard-quote-form-error"></p>`,
    {url: 'https://armory.test/admin/quotes/new', runScripts: 'outside-only'});
  let request;
  dom.window.fetch = async (url, options) => { request = {url, options}; return {ok: true}; };
  dom.window.location.assign = () => {};
  dom.window.eval(adminScript);
  const quote = dom.window.document.getElementById('quote-text');
  quote.value = '<img src=x onerror=alert(1)>';
  quote.dispatchEvent(new dom.window.Event('input', {bubbles: true}));
  assert.equal(dom.window.document.getElementById('quote-preview-text').textContent, '<img src=x onerror=alert(1)>');
  assert.equal(dom.window.document.getElementById('quote-preview-text').querySelector('img'), null);
  dom.window.document.getElementById('dashboard-quote-form').dispatchEvent(new dom.window.Event('submit', {bubbles: true, cancelable: true}));
  await settle();
  assert.equal(request.url, '/admin/quotes');
  assert.equal(request.options.headers['X-CSRF-Token'], 'csrf');
  assert.equal(JSON.parse(request.options.body).quote, '<img src=x onerror=alert(1)>');
  dom.window.close();
});
