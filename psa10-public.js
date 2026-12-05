/* Public PSA 10 reference prices from the existing CardZ route.
   The browser calls that route only. It does not call CardZ.
   A failed read stays on "No PSA 10 data" and never shows 0. */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  const host = root || (typeof globalThis === 'undefined' ? this : globalThis);
  host.BTPsa10 = api;
  if (host.document && host.document.documentElement) {
    const start = () => api.mount(host.document);
    if (host.document.readyState === 'loading') host.document.addEventListener('DOMContentLoaded', start);
    else start();
  }
})(typeof globalThis === 'undefined' ? this : globalThis, function () {
  'use strict';

  const ROUTE = 'https://ukblxmvsqihnnyysvxes.supabase.co/functions/v1/card-market-view?view=cardz-psa10-public';
  const DATA_URL = 'https://cardzmarketcap.com/data';
  const LICENCE_URL = 'https://creativecommons.org/licenses/by/4.0/';
  const MAX_AGE_DAYS = 14;
  const LABEL = 'PSA 10 reference price';
  const MISSING = 'No PSA 10 data';
  const CARD_RE = /^en-tcg-modern-(\d+)-holofoil$/;
  const CMC_RE = /^https:\/\/cardzmarketcap\.com\/card\/(cmc_[0-9a-f]{24})$/;
  const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const TOP_KEYS = [
    'schemaVersion', 'available', 'view', 'index', 'grade', 'currency', 'label',
    'source', 'sourceHome', 'licence', 'licenceUrl', 'effectiveDay', 'credit',
    'count', 'rows', 'generatedAt', 'sourceVersion',
  ];
  const ROW_KEYS = [
    'card_id', 'public_id', 'name', 'number', 'set', 'language', 'printing',
    'grade', 'psa10_last_sale_usd', 'currency', 'as_of', 'status', 'confidence',
    'cardz_url', 'label', 'credit',
  ];
  const FORBIDDEN = new Set([
    'owner_id', 'item_id', 'run_id', 'holding_id', 'details', 'rationale',
    'review_note', 'payload', 'cost', 'notes', 'photos',
  ]);
  /* Checked 5 Dec 2026. These cmc_ pages returned 404 at least once, including
     intermittent misses, so the credit links to the CardZ data page instead. */
  const UNREACHABLE = new Set([
    'cmc_6d7812d71f4ccc3b87da357d',
    'cmc_6f64cbe455fddbe858fe2699',
    'cmc_641841452edd3fb9f5b92d26',
    'cmc_64ba6185644dcf2c60bb7382',
    'cmc_735ae8ccb34ac2b25af3ef5e',
    'cmc_79786e43f51b8ed3f1713478',
    'cmc_1dd38ba22bcfad01ccba0cf2',
    'cmc_4354d944805d3f3bf01558a8',
    'cmc_ba4607efae8fc5f44a176622',
    'cmc_dcd1e3c85ae09c85de08ac6e',
  ]);
  const ACCEPTED_LABELS = new Set(['PSA 10 reference price', 'PSA 10 · last sale (CardZ)']);

  function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[ch]));
  }

  function sameKeys(value, keys) {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return false;
    const present = Object.keys(value);
    return present.length === keys.length && keys.every((key) => Object.prototype.hasOwnProperty.call(value, key));
  }

  function forbidden(value, found) {
    if (!value || typeof value !== 'object') return;
    if (Array.isArray(value)) {
      value.forEach((item) => forbidden(item, found));
      return;
    }
    Object.keys(value).forEach((key) => {
      if (FORBIDDEN.has(String(key).toLowerCase())) found.push(key);
      forbidden(value[key], found);
    });
  }

  function positive(value) {
    return typeof value === 'number' && Number.isFinite(value) && value > 0;
  }

  function productId(value) {
    const match = String(value ?? '').match(/(\d+)(?!.*\d)/);
    return match ? match[1] : '';
  }

  function formatDay(iso) {
    if (!DATE_RE.test(iso || '')) return '';
    const year = Number(iso.slice(0, 4));
    const month = Number(iso.slice(5, 7));
    const day = Number(iso.slice(8, 10));
    if (month < 1 || month > 12 || day < 1 || day > 31) return '';
    return day + ' ' + MONTHS[month - 1] + ' ' + year;
  }

  function ageDays(asOf, today) {
    if (!DATE_RE.test(asOf || '') || !DATE_RE.test(today || '')) return null;
    const age = Math.round((Date.parse(today + 'T00:00:00Z') - Date.parse(asOf + 'T00:00:00Z')) / 86400000);
    return Number.isFinite(age) ? age : null;
  }

  function todayIso(now) {
    return (now ? new Date(now) : new Date()).toISOString().slice(0, 10);
  }

  function cardHref(url) {
    const match = CMC_RE.exec(url || '');
    if (!match || UNREACHABLE.has(match[1])) return DATA_URL;
    return url;
  }

  function money(amount) {
    return new Intl.NumberFormat('en-US', {
      style: 'currency', currency: 'USD', minimumFractionDigits: 2, maximumFractionDigits: 2,
    }).format(amount);
  }

  function centsNote(amount) {
    const cents = Math.round(amount * 100) / 100;
    return Math.abs(amount - cents) > 1e-6 ? ' Shown in USD to the cent.' : '';
  }

  function creditHtml(options) {
    const day = formatDay(options && options.asOf);
    if (!day) return '';
    const href = cardHref(options.url);
    const note = options && options.note ? options.note : '';
    return '<p class="psa10-credit">' + LABEL + ': <a href="' + esc(href) + '" target="_blank" rel="noopener noreferrer">CardZ Marketcap (cardzmarketcap.com)</a>, data as of ' + esc(day) + '. <a href="' + LICENCE_URL + '" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>.' + esc(note) + '</p>';
  }

  function missingHtml() {
    return '<span class="psa10-label">' + LABEL + '</span><b class="psa10-amount">' + MISSING + '</b>';
  }

  function shownHtml(row) {
    const note = centsNote(row.price);
    return '<span class="psa10-label">' + LABEL + '</span><b class="psa10-amount">' + esc(money(row.price)) + '</b><small class="psa10-date">' + esc(formatDay(row.asOf)) + '</small>' + creditHtml({ asOf: row.asOf, url: row.url, note: note });
  }

  function indexRows(payload) {
    const found = [];
    forbidden(payload, found);
    if (found.length || !sameKeys(payload, TOP_KEYS)) return null;
    if (payload.schemaVersion !== 1 || payload.available !== true) return null;
    if (payload.view !== 'cardz-psa10-public' || payload.index !== 'tcg-modern') return null;
    if (payload.grade !== 'PSA 10' || payload.currency !== 'USD' || payload.licence !== 'CC BY 4.0') return null;
    if (!ACCEPTED_LABELS.has(payload.label) || payload.source !== 'CardZ Marketcap') return null;
    if (payload.licenceUrl !== LICENCE_URL || payload.sourceHome !== 'https://cardzmarketcap.com') return null;
    const rows = payload.rows;
    if (!Array.isArray(rows) || payload.count !== rows.length || rows.length > 100) return null;
    const byId = new Map();
    for (const row of rows) {
      if (!sameKeys(row, ROW_KEYS)) return null;
      const match = CARD_RE.exec(row.card_id || '');
      if (!match || byId.has(match[1])) return null;
      if (!positive(row.psa10_last_sale_usd) || row.currency !== 'USD') return null;
      if (!DATE_RE.test(row.as_of || '') || !formatDay(row.as_of)) return null;
      if (row.status !== 'ok' && row.status !== 'stale') return null;
      if (row.grade !== 'PSA 10' || !ACCEPTED_LABELS.has(row.label)) return null;
      if (!CMC_RE.test(row.cardz_url || '')) return null;
      if (row.language !== 'English' || row.printing !== 'Holofoil') return null;
      byId.set(match[1], {
        productId: match[1],
        price: row.psa10_last_sale_usd,
        asOf: row.as_of,
        url: row.cardz_url,
        status: row.status,
      });
    }
    return byId;
  }

  function viewFor(row, today) {
    if (!row || !positive(row.price)) return { kind: 'missing' };
    const age = ageDays(row.asOf, today);
    if (age === null || age < 0) return { kind: 'missing' };
    if (age > MAX_AGE_DAYS) return { kind: 'hide' };
    return { kind: 'show', html: shownHtml(row) };
  }

  let mounted = false;
  let loaded = 'wait';
  let byId = new Map();
  let loading = null;

  function nodeId(node) {
    return node.getAttribute('data-psa10-product') || productId(node.getAttribute('data-psa10-key'));
  }

  function nextState(node, today) {
    if (loaded === 'wait') return { state: 'wait' };
    if (loaded !== 'ok') return { state: 'closed', html: missingHtml() };
    const row = byId.get(nodeId(node));
    if (!row) return { state: 'missing', html: missingHtml() };
    const view = viewFor(row, today);
    if (view.kind === 'hide') return { state: 'hide:' + row.asOf, remove: true };
    if (view.kind !== 'show') return { state: 'closed', html: missingHtml() };
    return { state: 'show:' + row.productId + ':' + row.asOf + ':' + row.price, html: view.html };
  }

  function paint(doc, today) {
    if (!doc || !doc.querySelectorAll) return;
    const day = today || todayIso();
    doc.querySelectorAll('.psa10-ref').forEach((node) => {
      const next = nextState(node, day);
      if (node.getAttribute('data-psa10-state') === next.state) return;
      node.setAttribute('data-psa10-state', next.state);
      if (next.remove) {
        node.remove();
        return;
      }
      if (next.html) node.innerHTML = next.html;
    });
  }

  function ensureLoaded(doc) {
    if (loading || loaded === 'ok' || loaded === 'error') return loading;
    if (typeof fetch !== 'function') {
      loaded = 'error';
      paint(doc);
      return Promise.resolve();
    }
    loading = fetch(ROUTE, { method: 'GET', credentials: 'omit', cache: 'no-store' })
      .then((response) => {
        if (!response || !response.ok) throw new Error('route');
        return response.json();
      })
      .then((payload) => {
        const indexed = indexRows(payload);
        if (!indexed) throw new Error('contract');
        byId = indexed;
        loaded = 'ok';
      })
      .catch(() => {
        byId = new Map();
        loaded = 'error';
      })
      .then(() => {
        doc.querySelectorAll('.psa10-ref').forEach((node) => node.removeAttribute('data-psa10-state'));
        paint(doc);
      });
    return loading;
  }

  function mount(doc) {
    if (mounted || !doc || !doc.body) return;
    mounted = true;
    const observer = new MutationObserver(() => {
      if (doc.querySelector('.psa10-ref')) ensureLoaded(doc);
      paint(doc);
    });
    observer.observe(doc.body, { childList: true, subtree: true });
    if (doc.querySelector('.psa10-ref')) ensureLoaded(doc);
    paint(doc);
  }

  function reset() {
    mounted = false;
    loaded = 'wait';
    byId = new Map();
    loading = null;
  }

  function renderSlots(doc, indexed, status, today) {
    const previousLoaded = loaded;
    const previousRows = byId;
    loaded = status;
    byId = indexed || new Map();
    try {
      if (doc && doc.querySelectorAll) {
        doc.querySelectorAll('.psa10-ref').forEach((node) => node.removeAttribute('data-psa10-state'));
      }
      paint(doc, today);
    } finally {
      loaded = previousLoaded;
      byId = previousRows;
    }
  }

  return {
    ROUTE: ROUTE,
    DATA_URL: DATA_URL,
    LICENCE_URL: LICENCE_URL,
    MAX_AGE_DAYS: MAX_AGE_DAYS,
    LABEL: LABEL,
    MISSING: MISSING,
    UNREACHABLE: UNREACHABLE,
    productId: productId,
    formatDay: formatDay,
    ageDays: ageDays,
    cardHref: cardHref,
    creditHtml: creditHtml,
    missingHtml: missingHtml,
    indexRows: indexRows,
    viewFor: viewFor,
    money: money,
    mount: mount,
    paint: paint,
    renderSlots: renderSlots,
    reset: reset,
  };
});
