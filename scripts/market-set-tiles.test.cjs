const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'shared-market.js'), 'utf8');
const sandbox = { window: {}, document: { addEventListener() {}, hidden: true, querySelector() { return null; } } };
vm.runInNewContext(source, sandbox);
const html = sandbox.window.BTSharedMarket.hub();

// English launch day from each tracker's baselineDate, except 30th Anniversary:
// the expansion released 16 September 2026. 8 October 2026 is only the index baseline.
const expected = [
  ['Delta Reign Index (2026)', 'delta-reign-index.html', 'delta-reign'],
  ['30th Anniversary Index (2026)', '30th-anniversary-index.html', 'thirtieth'],
  ['Pitch Black Index (2026)', 'pitch-black-index.html', 'pitch-black'],
  ['Chaos Rising Index (2026)', 'chaos-rising-index.html', 'chaos-rising'],
  ['Perfect Order Index (2026)', 'perfect-order-index.html', 'perfect-order'],
  ['Ascended Heroes Index (2026)', 'ascended-heroes-index.html', 'ascended-heroes'],
  ['Phantasmal Flames Index (2025)', 'phantasmal-flames-index.html', 'phantasmal-flames'],
  ['Mega Evolution Index (2025)', 'mega-evolution-index.html', 'mega-evolution'],
  ['Black Bolt Index (2025)', 'black-bolt-index.html', 'black-bolt'],
  ['White Flare Index (2025)', 'white-flare-index.html', 'white-flare'],
  ['Destined Rivals Index (2025)', 'destined-rivals-index.html', 'destined-rivals'],
  ['Journey Together Index (2025)', 'journey-together-index.html', 'journey-together'],
  ['Prismatic Evolutions Index (2025)', 'prismatic-evolutions-index.html', 'prismatic-evolutions'],
  ['Surging Sparks Index (2024)', 'surging-sparks-index.html', 'surging-sparks'],
  ['Stellar Crown Index (2024)', 'stellar-crown-index.html', 'stellar-crown'],
  ['Shrouded Fable Index (2024)', 'shrouded-fable-index.html', 'shrouded-fable'],
  ['Twilight Masquerade Index (2024)', 'twilight-masquerade-index.html', 'twilight-masquerade'],
  ['Temporal Forces Index (2024)', 'temporal-forces-index.html', 'temporal-forces'],
  ['Paldean Fates Index (2024)', 'paldean-fates-index.html', 'paldean-fates'],
  ['Paradox Rift Index (2023)', 'paradox-rift-index.html', 'paradox-rift'],
  ['SV 151 Index (2023)', 'sv-151-index.html', 'sv-151'],
  ['Obsidian Flames Index (2023)', 'obsidian-flames-index.html', 'obsidian-flames'],
  ['Paldea Evolved Index (2023)', 'paldea-evolved-index.html', 'paldea-evolved'],
  ['Scarlet & Violet Index (2023)', 'scarlet-violet-index.html', 'scarlet-violet'],
  ['Crown Zenith Index (2023)', 'crown-zenith-index.html', 'crown-zenith'],
  ['Silver Tempest Index (2022)', 'silver-tempest-index.html', 'silver-tempest'],
  ['Lost Origin Index (2022)', 'lost-origin-index.html', 'lost-origin'],
  ['Astral Radiance Index (2022)', 'astral-radiance-index.html', 'astral-radiance'],
  ['Brilliant Stars Index (2022)', 'brilliant-stars-index.html', 'brilliant-stars'],
  ['Fusion Strike Index (2021)', 'fusion-strike-index.html', 'fusion-strike'],
  ['Celebrations Index (2021)', 'celebrations-index.html', 'celebrations'],
  ['Evolving Skies Index (2021)', 'evolving-skies-index.html', 'evolving-skies'],
  ['Chilling Reign Index (2021)', 'chilling-reign-index.html', 'chilling-reign'],
  ['Battle Styles Index (2021)', 'battle-styles-index.html', 'battle-styles'],
];

function tiles(markup) {
  return [...markup.matchAll(/<article class="set-tracker-tile">([\s\S]*?)<\/article>/g)].map(m => m[1]);
}

test('market set tiles show the English release year, newest first', () => {
  const found = tiles(html);
  assert.equal(found.length, expected.length);
  found.forEach((tile, i) => {
    const [title, href, asof] = expected[i];
    assert.equal(tile.match(/<h3>(.*?)<\/h3>/)[1], title);
    assert.equal(tile.match(/href="([^"]+)"/)[1], href);
    assert.equal(tile.match(/data-market-asof="([^"]+)"/)[1], asof);
  });
});

test('benchmark headings stay without a release year', () => {
  assert.match(html, /<h3>TCG Modern Index<\/h3>/);
  assert.match(html, /<h3>BlueChip Index<\/h3>/);
  assert.equal(tiles(html).length, 34);
});

test('the six mega-era tiles still point at their trackers', () => {
  const hrefs = tiles(html).map(tile => tile.match(/href="([^"]+)"/)[1]);
  for (const slug of ['ascended-heroes', 'pitch-black', 'mega-evolution', 'chaos-rising', 'phantasmal-flames', 'perfect-order']) {
    assert.ok(hrefs.includes(`${slug}-index.html`), slug);
  }
});

test('the six missing Scarlet & Violet tiles sit with that era', () => {
  const hrefs = tiles(html).map(tile => tile.match(/href="([^"]+)"/)[1]);
  for (const slug of ['scarlet-violet', 'paradox-rift', 'temporal-forces', 'shrouded-fable', 'stellar-crown', 'journey-together']) {
    assert.ok(hrefs.includes(`${slug}-index.html`), slug);
  }
});

test('the five missing Sword & Shield tiles sit with that era', () => {
  const hrefs = tiles(html).map(tile => tile.match(/href="([^"]+)"/)[1]);
  for (const slug of ['brilliant-stars', 'astral-radiance', 'chilling-reign', 'battle-styles', 'celebrations']) {
    assert.ok(hrefs.includes(`${slug}-index.html`), slug);
  }
});

test('the 30th card page title is unchanged', () => {
  assert.match(source, /<h1>30th Anniversary <em>Index\.<\/em><\/h1>/);
  assert.match(source, /Expansion released 16 September 2026\./);
});
