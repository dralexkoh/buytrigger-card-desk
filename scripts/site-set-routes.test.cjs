const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const site = fs.readFileSync(path.join(__dirname, '..', 'site.js'), 'utf8');
const pairs = [...site.matchAll(/\[?'([a-z0-9-]+)'\]?:\(\)=>window\.(BT[A-Za-z0-9]+)\.page\(\)/g)].map(m => [m[1], m[2]]);

test('site.js has set tracker page routes to check', () => {
  const routes = pairs.map(p => p[0]);
  for (const r of ['surging-sparks', 'ascended-heroes', 'pitch-black', 'mega-evolution', 'chaos-rising', 'phantasmal-flames', 'perfect-order', 'paldea-evolved', 'obsidian-flames', 'twilight-masquerade', 'black-bolt', 'white-flare', 'evolving-skies', 'silver-tempest', 'lost-origin', 'scarlet-violet', 'paradox-rift', 'temporal-forces', 'shrouded-fable', 'stellar-crown', 'journey-together', 'brilliant-stars', 'astral-radiance', 'chilling-reign', 'battle-styles', 'celebrations']) {
    assert.ok(routes.includes(r), `missing page route ${r}`);
  }
});

test('every set tracker route is mounted and unmounted by render()', () => {
  for (const [route, global] of pairs) {
    assert.ok(
      site.includes(`if(route==='${route}')window.${global}?.mount()`),
      `${route}-index.html would stay on "Loading": render() never calls window.${global}.mount()`
    );
    assert.ok(site.includes(`window.${global}?.unmount()`), `${route}: render() never calls window.${global}.unmount()`);
  }
});
