const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('fs');
const path = require('path');

const psa = require(path.join(__dirname, '..', 'psa10-public.js'));
const fixture = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures/cardz-psa10-public-2026-11-16.json'), 'utf8'));

function row(patch) {
  const copy = structuredClone(fixture.rows[0]);
  return Object.assign(copy, patch);
}

function payload(rows) {
  return Object.assign(structuredClone(fixture), { rows, count: rows.length });
}

function node(attrs) {
  return {
    attrs: Object.assign({}, attrs),
    innerHTML: '',
    removed: false,
    getAttribute(key) { return Object.prototype.hasOwnProperty.call(this.attrs, key) ? this.attrs[key] : null; },
    setAttribute(key, value) { this.attrs[key] = String(value); },
    removeAttribute(key) { delete this.attrs[key]; },
    remove() { this.removed = true; },
  };
}

function doc(nodes) {
  return { querySelectorAll() { return nodes.filter((item) => !item.removed); }, nodes };
}

test('product ids ignore the set number', () => {
  assert.equal(psa.productId('en-sv-151-517045-holofoil'), '517045');
  assert.equal(psa.productId('en-tcg-modern-517045-holofoil'), '517045');
  assert.equal(psa.productId('en-30th-713257-holofoil'), '713257');
});

test('the saved route indexes fifty approved prices and nothing else', () => {
  const indexed = psa.indexRows(fixture);
  assert.equal(indexed.size, 50);
  const charizard = indexed.get('517045');
  assert.ok(charizard.price > 0);
  assert.equal(charizard.asOf, '2026-11-16');
  assert.equal(Object.keys(charizard).sort().join(','), 'asOf,price,productId,status,url');
});

test('a bad row, a zero, or a forbidden field fails the whole read', () => {
  assert.equal(psa.indexRows(payload([row({ psa10_last_sale_usd: 0 })])), null);
  assert.equal(psa.indexRows(payload([row({ psa10_last_sale_usd: -5 })])), null);
  assert.equal(psa.indexRows(payload([row({ population: 10 })])), null);
  assert.equal(psa.indexRows(payload([row({ status: 'guess' })])), null);
  const broken = payload(fixture.rows);
  broken.available = false;
  assert.equal(psa.indexRows(broken), null);
});

test('a price older than 14 days is hidden and a missing card stays empty', () => {
  const indexed = psa.indexRows(fixture);
  const fresh = psa.viewFor(indexed.get('517045'), '2026-11-30');
  assert.equal(fresh.kind, 'show');
  assert.match(fresh.html, /\$/);
  assert.match(fresh.html, /data as of 16 Nov 2026/);
  assert.match(fresh.html, /CC BY 4\.0/);
  assert.equal(psa.viewFor(indexed.get('517045'), '2026-11-16').kind, 'show');
  assert.equal(psa.viewFor(indexed.get('517045'), '2026-11-30').kind, 'show');
  assert.equal(psa.viewFor(indexed.get('517045'), '2026-12-01').kind, 'hide');
  assert.equal(psa.viewFor(null, '2026-11-16').kind, 'missing');
  assert.equal(psa.viewFor({ price: 0, asOf: '2026-11-16' }, '2026-11-16').kind, 'missing');
});

test('credit links a working card page and falls back when the card link failed', () => {
  const good = 'https://cardzmarketcap.com/card/cmc_a9fb6241a0ce36d4018868fb';
  const bad = 'https://cardzmarketcap.com/card/cmc_79786e43f51b8ed3f1713478';
  assert.equal(psa.cardHref(good), good);
  assert.equal(psa.cardHref(bad), psa.DATA_URL);
  const html = psa.creditHtml({ asOf: '2026-12-04', url: bad });
  assert.match(html, /PSA 10 reference price: <a href="https:\/\/cardzmarketcap\.com\/data"/);
  assert.match(html, />CardZ Marketcap \(cardzmarketcap\.com\)<\/a>, data as of 4 Dec 2026\. <a href="https:\/\/creativecommons\.org\/licenses\/by\/4\.0\/"[^>]*>CC BY 4\.0<\/a>\./);
  assert.doesNotMatch(html, /last sale|sold|value|population|market cap|rank/i);
  assert.doesNotMatch(html, /<img|logo/i);
});

test('slots show the price, say there is no data, or remove a stale line', () => {
  const indexed = psa.indexRows(fixture);
  const priced = node({ 'data-psa10-product': '517045', class: 'psa10-ref' });
  const missing = node({ 'data-psa10-key': 'en-sv-151-502552-normal', class: 'psa10-ref' });
  const stale = node({ 'data-psa10-product': '517045', class: 'psa10-ref' });
  const page = doc([priced, missing]);
  psa.renderSlots(page, indexed, 'ok', '2026-11-20');
  assert.match(priced.innerHTML, /\$/);
  assert.equal(priced.innerHTML.includes('No PSA 10 data'), false);
  assert.match(missing.innerHTML, /No PSA 10 data/);
  assert.equal(missing.innerHTML.includes('$'), false);
  psa.renderSlots(doc([stale]), indexed, 'ok', '2026-12-04');
  assert.equal(stale.removed, true);
  const closed = node({ 'data-psa10-product': '517045' });
  psa.renderSlots(doc([closed]), null, 'error', '2026-11-20');
  assert.match(closed.innerHTML, /No PSA 10 data/);
  assert.equal(closed.innerHTML.includes('$'), false);
});

test('an extra fraction of a cent is named in the credit', () => {
  const indexed = psa.indexRows(payload([row({ psa10_last_sale_usd: 1.239, card_id: 'en-tcg-modern-517045-holofoil' })]));
  const view = psa.viewFor(indexed.get('517045'), '2026-11-16');
  assert.match(view.html, /\$1\.24/);
  assert.match(view.html, /Shown in USD to the cent\./);
});
