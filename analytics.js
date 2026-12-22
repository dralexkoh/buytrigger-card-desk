/* Public publication analytics only. No private portfolio or stock CRM data. */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else if (root && root.document) api.boot(root);
})(typeof window === 'undefined' ? null : window, function () {
  'use strict';
  const PREFERENCE_KEY = 'buytrigger.cards.analytics.preference.v1';
  const EXCLUSION_KEY = 'buytrigger.cards.analytics.exclude.v1';
  const CONSENT_DAYS = 180;
  const COLLECTOR = 'https://brzawmbpwkdundruicca.supabase.co/functions/v1/cards-traffic-ingest';
  const PAGES = Object.freeze({home:'Home',desk:'Newsroom',journal:'Features',targets:'Undervalued cards',japan:'Japanese cards','japan-shopping':'Japan Shopping List','future-grails':'Future Grails',method:'Sources and methods',funding:'Funding',privacy:'Privacy',drops:'Drops',calculator:'Grading calculator',market:'All indices',thirtieth:'30th Anniversary Index','delta-reign':'Delta Reign Index','sv-151':'SV 151 Index','prismatic-evolutions':'Prismatic Evolutions Index','paldean-fates':'Paldean Fates Index','crown-zenith':'Crown Zenith Index','fusion-strike':'Fusion Strike Index','surging-sparks':'Surging Sparks Index','destined-rivals':'Destined Rivals Index','ascended-heroes':'Ascended Heroes Index','pitch-black':'Pitch Black Index','mega-evolution':'Mega Evolution Index','chaos-rising':'Chaos Rising Index','phantasmal-flames':'Phantasmal Flames Index','perfect-order':'Perfect Order Index','paldea-evolved':'Paldea Evolved Index','obsidian-flames':'Obsidian Flames Index','twilight-masquerade':'Twilight Masquerade Index','black-bolt':'Black Bolt Index','white-flare':'White Flare Index','evolving-skies':'Evolving Skies Index','silver-tempest':'Silver Tempest Index','lost-origin':'Lost Origin Index','scarlet-violet':'Scarlet & Violet Index','paradox-rift':'Paradox Rift Index','temporal-forces':'Temporal Forces Index','shrouded-fable':'Shrouded Fable Index','stellar-crown':'Stellar Crown Index','journey-together':'Journey Together Index','brilliant-stars':'Brilliant Stars Index','astral-radiance':'Astral Radiance Index','chilling-reign':'Chilling Reign Index','battle-styles':'Battle Styles Index','celebrations':'Celebrations Index',advertise:'Advertise'});
  const PRICE_PAGES = Object.freeze({'thirtieth-anniversary':'30th Anniversary raw prices','tcg-modern':'TCG Modern raw market guide prices','delta-reign':'Delta Reign raw prices','sv-151':'SV 151 raw prices','prismatic-evolutions':'Prismatic Evolutions raw prices','paldean-fates':'Paldean Fates raw prices','crown-zenith':'Crown Zenith raw prices','fusion-strike':'Fusion Strike raw prices','surging-sparks':'Surging Sparks raw prices','destined-rivals':'Destined Rivals raw prices','ascended-heroes':'Ascended Heroes raw prices','pitch-black':'Pitch Black raw prices','mega-evolution':'Mega Evolution raw prices','chaos-rising':'Chaos Rising raw prices','phantasmal-flames':'Phantasmal Flames raw prices','perfect-order':'Perfect Order raw prices','paldea-evolved':'Paldea Evolved raw prices','obsidian-flames':'Obsidian Flames raw prices','twilight-masquerade':'Twilight Masquerade raw prices','black-bolt':'Black Bolt raw prices','white-flare':'White Flare raw prices','evolving-skies':'Evolving Skies raw prices','silver-tempest':'Silver Tempest raw prices','lost-origin':'Lost Origin raw prices','scarlet-violet':'Scarlet & Violet raw prices','paradox-rift':'Paradox Rift raw prices','temporal-forces':'Temporal Forces raw prices','shrouded-fable':'Shrouded Fable raw prices','stellar-crown':'Stellar Crown raw prices','journey-together':'Journey Together raw prices','brilliant-stars':'Brilliant Stars raw prices','astral-radiance':'Astral Radiance raw prices','chilling-reign':'Chilling Reign raw prices','battle-styles':'Battle Styles raw prices','celebrations':'Celebrations raw prices'});
  const SOURCES = Object.freeze({
    'google.com':'google', 'www.google.com':'google', 'www.google.co.uk':'google',
    'bing.com':'bing', 'www.bing.com':'bing', 'duckduckgo.com':'duckduckgo',
    'x.com':'x', 'www.x.com':'x', 't.co':'x', 'threads.net':'threads',
    'www.threads.net':'threads', 'threads.com':'threads', 'www.threads.com':'threads',
    'instagram.com':'instagram', 'www.instagram.com':'instagram', 'l.instagram.com':'instagram',
    'facebook.com':'facebook', 'www.facebook.com':'facebook', 'l.facebook.com':'facebook',
    'm.facebook.com':'facebook', 'lm.facebook.com':'facebook', 'm.youtube.com':'youtube', 'youtu.be':'youtube', 'old.reddit.com':'reddit', 'm.reddit.com':'reddit', 'tiktok.com':'tiktok', 'www.tiktok.com':'tiktok', 'vm.tiktok.com':'tiktok', 'google.co.uk':'google', 'www.google.co.jp':'google', 'www.google.com.sg':'google', 'www.google.com.au':'google', 'www.google.ca':'google', 'www.google.de':'google', 'www.google.fr':'google',
    'reddit.com':'reddit', 'www.reddit.com':'reddit', 'youtube.com':'youtube', 'www.youtube.com':'youtube'
  });
  const safeSlug = value => typeof value === 'string' && /^[a-z0-9][a-z0-9-]{0,99}$/.test(value);
  const listed = (items, value) => Array.isArray(items) && items.includes(value);
  const CONTENT_PATTERN_MAX = 48;
  function patternedContent(patterns, value) {
    if (typeof value !== 'string' || value.length > CONTENT_PATTERN_MAX || !Array.isArray(patterns)) return false;
    return patterns.some(pattern => {
      if (typeof pattern !== 'string' || !pattern) return false;
      try { return new RegExp(pattern).test(value); } catch (_) { return false; }
    });
  }
  function storageFor(win,kind) { try { return win[kind]; } catch (_) { return null; } }
  function read(storage, key) { try { return storage?.getItem(key); } catch (_) { return null; } }
  function write(storage, key, value) { try { storage?.setItem(key, value); } catch (_) { /* Memory preference remains effective. */ } }
  function permittedSite(config, href) {
    let url; try { url = new URL(href); } catch (_) { return null; }
    if (url.protocol !== 'https:' || !Array.isArray(config?.origins)) return null;
    return config.origins.find(site => site.origin === url.origin && typeof site.basePath === 'string' && /^\/(?:[a-z0-9-]+\/)*$/.test(site.basePath) && url.pathname.startsWith(site.basePath)) || null;
  }
  function validConfig(config, href) {
    return Boolean(config?.schemaVersion === 1 && config.enabled === true && config.provider === 'buytrigger-crm' &&
      config.privacyReviewed === true && config.collectorEndpoint === COLLECTOR &&
      /^\d{4}-\d{2}-\d{2}-v\d+$/.test(config.consentVersion || '') && permittedSite(config, href));
  }
  function catalogue(win) {
    const articles = (win.BT_EDITORIAL?.articles || []).filter(a => safeSlug(a.slug));
    return {articles, wire:(win.BT_EDITORIAL?.wire || []).filter(a => safeSlug(a.id)), retailerLinks:win.BT_TRAFFIC_CATALOGUE?.retailerLinks || [], modern:win.MODERN_PREVIEW_DATA?.cards || [], top50:win.BT_TOP50?.cards || [],commerce:win.BT_COMMERCE};
  }
  function resolveRoute(href, config, data, bodyRoute = '') {
    const site = permittedSite(config, href); if (!site) return null;
    const url = new URL(href), path = url.pathname.slice(site.basePath.length);
    if (path === 'tcg-modern-index.html') return {id:'modern', url:'/tcg-modern-index', title:'TCG Modern Index', index:'modern'};
    if (path === 'top-50.html') return {id:'top50', url:'/top-50', title:'Top 50', index:'top50'};
    const standalone = {'market.html':'market','30th-anniversary-index.html':'thirtieth','delta-reign-index.html':'delta-reign','sv-151-index.html':'sv-151','prismatic-evolutions-index.html':'prismatic-evolutions','paldean-fates-index.html':'paldean-fates','crown-zenith-index.html':'crown-zenith','fusion-strike-index.html':'fusion-strike','surging-sparks-index.html':'surging-sparks','destined-rivals-index.html':'destined-rivals','ascended-heroes-index.html':'ascended-heroes','pitch-black-index.html':'pitch-black','mega-evolution-index.html':'mega-evolution','chaos-rising-index.html':'chaos-rising','phantasmal-flames-index.html':'phantasmal-flames','perfect-order-index.html':'perfect-order','paldea-evolved-index.html':'paldea-evolved','obsidian-flames-index.html':'obsidian-flames','twilight-masquerade-index.html':'twilight-masquerade','black-bolt-index.html':'black-bolt','white-flare-index.html':'white-flare','evolving-skies-index.html':'evolving-skies','silver-tempest-index.html':'silver-tempest','lost-origin-index.html':'lost-origin','scarlet-violet-index.html':'scarlet-violet','paradox-rift-index.html':'paradox-rift','temporal-forces-index.html':'temporal-forces','shrouded-fable-index.html':'shrouded-fable','stellar-crown-index.html':'stellar-crown','journey-together-index.html':'journey-together','brilliant-stars-index.html':'brilliant-stars','astral-radiance-index.html':'astral-radiance','chilling-reign-index.html':'chilling-reign','battle-styles-index.html':'battle-styles','celebrations-index.html':'celebrations','grading-calculator.html':'calculator','drops.html':'drops','undervalued.html':'targets','undervalued-japanese.html':'japan','undervalued-japan-shopping.html':'japan-shopping','undervalued-future-grails.html':'future-grails','bluechip-raw-archive.html':'bluechip-archive'};
    if (standalone[path] && !url.hash) { const id=standalone[path]; return {id,url:'/'+id,title:PAGES[id] || 'BlueChip Raw archive'}; }
    const storyPath = /^stories\/([a-z0-9-]+)\/(?:index\.html)?$/.exec(path);
    const newsPath = /^news\/([a-z0-9-]+)\/(?:index\.html)?$/.exec(path);
    const pricePath = /^prices\/([a-z0-9-]+)\/(?:index\.html)?$/.exec(path);
    if (path === 'advertise/' || path === 'advertise/index.html') return {id:'advertise', url:'/advertise', title:PAGES.advertise};
    if (pricePath && Object.hasOwn(PRICE_PAGES, pricePath[1])) { const slug=pricePath[1]; return {id:'prices:'+slug, url:'/prices/'+slug+'/', title:PRICE_PAGES[slug]}; }
    if (path !== '' && path !== 'index.html' && path !== 'drops.html' && path !== 'grading-calculator.html' && !Object.hasOwn(standalone,path) && !storyPath && !newsPath) return null;
    const hash = /^#author-(alex-koh|oscar)$/.test(url.hash) && bodyRoute.startsWith('read/') ? '' : url.hash.slice(1);
    // These pages render hashes before body.data-route; mirror that rule.
    const requested = hash || bodyRoute || (path === 'drops.html' ? 'drops' : path === 'grading-calculator.html' ? 'calculator' : '') || (storyPath ? 'read/' + storyPath[1] : newsPath ? 'news/' + newsPath[1] : 'home');
    const parts = requested.split('/');
    if (parts[0] === 'top50') return null; // Renderer redirects; destination owns the view.
    if (parts[0] === 'read' || parts[0] === 'about') {
      const slug = parts[0] === 'about' ? 'welcome' : parts[1];
      const article = data.articles.find(a => a.slug === slug);
      return article ? {id:'article:' + slug, url:'/stories/' + slug + '/', title:'Story: ' + slug, article:slug} : {id:'story-not-found',url:'/story-not-found',title:'Story not found'};
    }
    if ((parts[0] === 'desk' || parts[0] === 'news') && parts[1]) {
      const brief=data.wire?.find(a => a.id===parts[1]);
      if (brief) return {id:'news:'+brief.id,url:'/news/'+brief.id+'/',title:brief.title};
    }
    // Keep canonical identities for tools, indices and editorial pages.
    const route = Object.hasOwn(PAGES, parts[0]) ? parts[0] : 'home';
    return {id:route, url:route === 'home' ? '/' : '/' + route, title:PAGES[route]};
  }
  function campaign(href, config, data) {
    const params = new URL(href).searchParams;
    const source = params.get('utm_source'), medium = params.get('utm_medium'), name = params.get('utm_campaign'), content = params.get('utm_content');
    if (!listed(config.campaignSources, source) || !listed(config.campaignMediums, medium) || !listed(config.campaigns, name)) return '';
    const clean = new URLSearchParams({utm_source:source,utm_medium:medium,utm_campaign:name});
    if (listed(config.campaignContent, content) || data.articles.some(a => a.slug === content) || patternedContent(config.campaignContentPatterns, content)) clean.set('utm_content', content);
    return '?' + clean.toString();
  }
  function referrer(value, ownOrigin) {
    try {
      const url = new URL(value);
      if (url.origin === ownOrigin || !SOURCES[url.hostname]) return '';
      return 'https://' + url.hostname + '/';
    } catch (_) { return ''; }
  }
  function sourceChannel(value, config, ownOrigin) {
    try {
      const url = new URL(value);
      if (!['http:','https:'].includes(url.protocol) || url.username || url.password) return 'direct_unknown';
      if (url.origin === ownOrigin || permittedSite(config,url.href)) return 'direct_unknown';
      return SOURCES[url.hostname] || 'other_referral';
    } catch (_) { return 'direct_unknown'; }
  }
  function taggedDestination(href, currentHref, config, data) {
    let destination;
    try { destination = new URL(href,currentHref); } catch (_) { return href; }
    if (!resolveRoute(destination.href,config,data)) return destination.href;
    const current = new URL(currentHref);
    const tags = new URLSearchParams(campaign(currentHref,config,data).slice(1));
    if (!campaign(destination.href,config,data)) for (const [key,value] of tags) destination.searchParams.set(key,value);
    // Controlled QA journeys stay labelled across public pages; never tag outbound/private links.
    if (current.searchParams.get('bt_analytics') === 'qa') destination.searchParams.set('bt_analytics','qa');
    return destination.href;
  }
  function approvedSourceHosts(data) {
    const hosts = new Set();
    const add = value => { try { const u = new URL(value); if (u.protocol === 'https:' && /^[a-z0-9.-]+$/.test(u.hostname)) hosts.add(u.hostname); } catch (_) {} };
    data.articles.forEach(a => (a.sources || []).forEach(s => add(s.url)));
    [...data.modern, ...data.top50].forEach(c => { add(c.imageSource); add(c.quotes?.Raw?.source); add(c.sources?.Raw); });
    ['tcgcsv.com','www.tcgcsv.com','api.tcgdex.net','tcgdex.net','www.psacard.com','press.pokemon.com','www.pokemon.com','pokemon.com','www.cgccards.com','www.cgccomics.com','www.ha.com','comics.ha.com','www.tcgplayer.com'].forEach(host => hosts.add(host));
    return hosts;
  }
  function retailerLink(href,data,article) {
    if (!article) return null;
    let u; try {u=new URL(href);} catch (_) {return null;}
    if (u.protocol!=='https:' || u.username || u.password) return null;
    return (data.retailerLinks || []).find(l => l.host===u.hostname && l.path===u.pathname && l.articles.includes(article)) || null;
  }
  function sanitizeEvent(name, props, route, data, hosts) {
    if (!route || !props || typeof props !== 'object') return null;
    const clean = {};
    switch (name) {
      case 'index_open': if (!['modern','top50'].includes(props.index)) return null; clean.index = props.index; break;
      case 'card_research_open': {
        if (!['modern','top50'].includes(props.index)) return null;
        const card = data[props.index].find(c => String(c.id) === String(props.card));
        if (!card || !Number.isSafeInteger(Number(card.id)) || Number(card.id) < 1) return null;
        clean.index = props.index; clean.card = String(card.id); break;
      }
      case 'calculator_used': if (!['calculator','targets'].includes(route.id)) return null; break;
      case 'source_outbound': if (!hosts.has(props.source)) return null; clean.source = props.source; break;
      case 'share_open': case 'share_caption_copy': case 'article_engaged':
        if (!data.articles.some(a => a.slug === props.article)) return null;
        clean.article = props.article;
        if (name === 'share_caption_copy') { if (!['x','threads','instagram'].includes(props.platform)) return null; clean.platform = props.platform; }
        break;
      case 'ad_served': case 'ad_impression': case 'ad_click':
        if (props.campaign_id==='vaultx-house-review' && route.id==='home' && props.slot_id==='HOME-01' && props.creative_id==='vaultx-binder-v1' && props.destination_id==='vaultx-review') {
          for (const key of ['campaign_id','slot_id','creative_id','destination_id']) clean[key]=props[key]; break;
        }
        if(!data.commerce?.ebay?.enabled||props.campaign_id!=='ebay-'+data.commerce.ebay.campaignId||!['HOME-01','DROPS-01'].includes(props.slot_id)||!data.commerce.placements?.[props.slot_id==='HOME-01'?'home':'drops']||!(/^[A-Za-z0-9_-]{1,80}$/).test(props.creative_id||'')||!(/^[A-Za-z0-9_-]{1,100}$/).test(props.destination_id||''))return null;
        for(const key of ['campaign_id','slot_id','creative_id','destination_id'])clean[key]=props[key];break;
      case 'retailer_click':
        if (props.retailer!=='amazon' || !route.article || !data.retailerLinks.some(l => l.id===props.link_id && l.articles.includes(route.article))) return null;
        clean.retailer='amazon'; clean.link_id=props.link_id; break;
      case 'cta_click':
        if (!['modern','top50','targets','journal','desk','japan','private_collection'].includes(props.destination)) return null;
        clean.destination = props.destination; break;
      default: return null;
    }
    return {name, data:clean};
  }
  function createController(win, config, transport) {
    const data = catalogue(win), hosts = approvedSourceHosts(data), site = permittedSite(config, win.location.href);
    const enabled = validConfig(config, win.location.href);
    let consent = 'unset', current = null, lastView = null, once = new Set(), sent = 0;
    const prefs = read(storageFor(win,'localStorage'), PREFERENCE_KEY);
    try {
      const p = JSON.parse(prefs);
      if ((p?.version === config.consentVersion || p?.choice === 'denied') && p.expires > Date.now() && ['granted','denied'].includes(p.choice)) consent = p.choice;
    } catch (_) {}
    function excluded() {
      return new URL(win.location.href).searchParams.get('bt_analytics') === 'off' || read(storageFor(win,'localStorage'), EXCLUSION_KEY) === '1' ||
        win.navigator?.globalPrivacyControl === true || win.navigator?.doNotTrack === '1';
    }
    function allowed() { return enabled && consent === 'granted' && !excluded() && Boolean(permittedSite(config, win.location.href)); }
    function payload(event) {
      const utm = new URLSearchParams(campaign(win.location.href,config,data).slice(1));
      const width = win.innerWidth || 0;
      const result = {version:2,event_id:win.crypto.randomUUID(),event:event?.name || 'page_view',page:current.url,
        referrer_channel:sourceChannel(win.document.referrer,config,site.origin),
        device:width && width < 700 ? 'phone' : width && width < 1100 && win.navigator.maxTouchPoints > 1 ? 'tablet' : 'desktop',
        qa:new URL(win.location.href).searchParams.get('bt_analytics') === 'qa'};
      ['utm_source','utm_medium','utm_campaign','utm_content'].forEach(key => { if (utm.has(key)) result[key] = utm.get(key); });
      if (event && Object.keys(event.data).length) result.props = event.data;
      return result;
    }
    function send(event) {
      if (!allowed() || !current) return false;
      transport(payload(event)); sent++; return true;
    }
    function track(name, props = {}, dedupeKey = '') {
      const event = sanitizeEvent(name, props, current, data, hosts);
      if (!event || (dedupeKey && once.has(dedupeKey))) return false;
      if (!send(event)) return false;
      if (dedupeKey) once.add(dedupeKey);
      return true;
    }
    function routeRendered() {
      const next = resolveRoute(win.location.href, config, data, win.document.body?.dataset?.route);
      if (!next) { current = null; return false; }
      if (current?.id !== next.id) once = new Set();
      current = next;
      if (!allowed() || lastView === next.id) return false;
      if (!send()) return false;
      lastView = next.id;
      if (next.index) track('index_open',{index:next.index},'index_open');
      return true;
    }
    function choose(choice) {
      if (!['granted','denied'].includes(choice)) return;
      consent = choice;
      write(storageFor(win,'localStorage'),PREFERENCE_KEY,JSON.stringify({version:config.consentVersion,choice,expires:Date.now() + CONSENT_DAYS * 86400000}));
      if (choice === 'denied') { lastView = null; once.clear(); }
    }
    return {enabled, allowed, excluded, routeRendered, track, choose,
      get route() { return current; }, get consent() { return consent; }, get sent() { return sent; },
      excludeThisBrowser(value) { write(storageFor(win,'localStorage'),EXCLUSION_KEY,value ? '1' : '0'); }
    };
  }
  function boot(win) {
    if (win.BTAnalytics) return;
    const doc = win.document, source = doc.currentScript?.src;
    if (!source) return;
    let config, controller, openDialog;
    const api = {routeRendered:() => controller?.routeRendered(),track:(name,props) => controller?.track(name,props),allowed:() => Boolean(controller?.allowed()),
      openPreferences:() => openDialog?.(), excludeThisBrowser:value => controller?.excludeThisBrowser(value),
      status:() => ({enabled:Boolean(controller?.enabled),consent:controller?.consent || 'unset',excluded:Boolean(controller?.excluded()),collectorConfigured:Boolean(controller?.enabled)})};
    win.BTAnalytics = api;
    function transmit(payload) {
      if (!controller.allowed()) return;
      // No auth cookies, tokens, external libraries, or full Referrer header.
      try { win.fetch(config.collectorEndpoint,{method:'POST',body:JSON.stringify(payload),keepalive:true,
        mode:'cors',credentials:'omit',referrerPolicy:'no-referrer',headers:{'content-type':'text/plain'}}).catch(() => {}); } catch (_) {}
    }
    function preferences() {
      let banner = null;
      const style = doc.createElement('style');
      style.textContent = '.bt-analytics-dialog{max-width:34rem;width:calc(100% - 2rem);padding:1.5rem;border:2px solid #111;border-radius:12px;background:#fff;color:#111;font:16px/1.5 system-ui,sans-serif}.bt-analytics-dialog::backdrop{background:#0008}.bt-analytics-dialog h2{margin:0 0 .8rem;font-size:1.5rem}.bt-analytics-dialog p{margin:.7rem 0}.bt-analytics-actions{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:1rem}.bt-analytics-dialog button,.bt-analytics-settings{font:inherit;padding:.65rem 1rem;border:2px solid #111;border-radius:6px;background:#fff;color:#111;cursor:pointer}.bt-analytics-dialog button:focus-visible,.bt-analytics-settings:focus-visible{outline:3px solid #B70000;outline-offset:3px}.bt-analytics-settings{font-size:.875rem;margin:.8rem;min-height:44px}.bt-analytics-banner{position:fixed;z-index:500;left:0;right:0;bottom:0;box-sizing:border-box;width:100%;margin:0;padding:2px max(16px,calc((100vw - 1248px)/2)) max(2px,env(safe-area-inset-bottom));border:0;border-top:3px solid #df242b;border-radius:0;background:#fff;color:#171719;box-shadow:none;font:13px/1.3 \'IBM Plex Sans\',Arial,sans-serif;display:flex;align-items:center;gap:10px 16px}.bt-analytics-banner p{margin:0;flex:1 1 auto;min-width:0;max-width:none;color:#171719}.bt-analytics-banner-links{display:flex;flex:0 0 auto;gap:14px;align-items:center;white-space:nowrap;font-size:13px}.bt-analytics-banner-links a,.bt-analytics-banner-links button{color:#171719;text-decoration:underline;text-underline-offset:3px}.bt-analytics-banner-choices{display:flex;flex:0 0 auto;gap:8px}.bt-analytics-banner button{font:600 13px/1.2 \'IBM Plex Sans\',Arial,sans-serif;min-height:36px;padding:4px 14px;border:1px solid #171719;border-radius:5px;background:#fff;color:#171719;cursor:pointer}.bt-analytics-banner button:focus-visible,.bt-analytics-banner a:focus-visible{outline:3px solid #B70000;outline-offset:2px}.bt-analytics-banner-choices button{min-width:5.75rem;flex:1 1 0}.bt-analytics-banner-links button{min-height:0;padding:2px 0;border:0;border-radius:0;background:transparent;font:13px/1.3 \'IBM Plex Sans\',Arial,sans-serif}body:has(.bt-analytics-banner){padding-bottom:40px}@media(max-width:720px){.bt-analytics-banner{display:flex;flex-wrap:nowrap;align-items:center;gap:6px;padding:2px 8px max(2px,env(safe-area-inset-bottom))}.bt-analytics-banner p{flex:1 1 auto;min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:12px;line-height:1.2}.bt-analytics-banner-links{flex:0 0 auto;gap:8px;font-size:12px}.bt-analytics-banner-choices{flex:0 0 auto;gap:6px}.bt-analytics-banner-choices button{min-height:36px;min-width:4.5rem;padding:6px 10px;font-size:13px;flex:1 1 0}body:has(.bt-analytics-banner){padding-bottom:44px}}';
      doc.head.append(style);
      const dialog = doc.createElement('dialog'); dialog.className = 'bt-analytics-dialog'; dialog.setAttribute('aria-labelledby','bt-analytics-title');
      const h = doc.createElement('h2'); h.id = 'bt-analytics-title'; h.textContent = 'Optional visitor statistics'; dialog.append(h);
      const p = doc.createElement('p'); p.textContent = 'May we count which public pages and tools readers use, which sources bring visits, approximate connection countries and hours, and labelled ad impressions, ad clicks and retailer-link clicks? Our own BuyTrigger counter uses a daily changing visitor estimate from connection and browser information, without advertising cookies. Country is estimated on our server using a local country database; visitor IP addresses are not sent to a geolocation API or stored in our analytics tables. We send no names, search text, calculator amounts or private collection data.'; dialog.append(p);
      const retention = doc.createElement('p'); retention.textContent = 'Detailed analytics older than 180 days are removed in a daily cleanup. Your choice is remembered on this browser for six months. You can change it at any time. Declining leaves all site features available.'; dialog.append(retention);
      const link = doc.createElement('a'); link.href = new URL('index.html#privacy',source).href; link.textContent = 'Privacy details'; link.addEventListener('click',() => dialog.close()); dialog.append(link);
      const status = doc.createElement('p'); status.setAttribute('aria-live','polite'); dialog.append(status);
      const actions = doc.createElement('div'); actions.className = 'bt-analytics-actions';
      function measuredBannerOffset() {
        if (!banner) return '';
        const measured = banner.getBoundingClientRect?.().height || banner.offsetHeight || 0;
        return measured ? Math.ceil(measured) + 'px' : '';
      }
      function syncBannerOffset() {
        const offset = measuredBannerOffset();
        if (doc.body?.style) doc.body.style.paddingBottom = offset;
        if (doc.documentElement?.style) doc.documentElement.style.scrollPaddingBottom = offset;
      }
      function releaseBannerOffset() {
        if (doc.body?.style) doc.body.style.paddingBottom = '';
        if (doc.documentElement?.style) doc.documentElement.style.scrollPaddingBottom = '';
      }
      function choose(choice) {
        controller.choose(choice);
        if (banner) { banner.remove(); banner = null; }
        win.removeEventListener?.('resize', syncBannerOffset);
        releaseBannerOffset();
        dialog.close();
        if (choice === 'granted') controller.routeRendered();
      }
      [['Decline statistics','denied'],['Allow statistics','granted']].forEach(([label,choice]) => {
        const button = doc.createElement('button'); button.type = 'button'; button.textContent = label;
        button.addEventListener('click',() => choose(choice));
        actions.append(button);
      });
      const close = doc.createElement('button'); close.type = 'button'; close.textContent = 'Close'; close.addEventListener('click',() => dialog.close()); actions.append(close); dialog.append(actions); doc.body.append(dialog);
      const settings = doc.createElement('button'); settings.type = 'button'; settings.className = 'bt-analytics-settings'; settings.textContent = 'Visitor statistics preferences';
      openDialog = () => { status.textContent = controller.excluded() ? 'Statistics are excluded for this browser or by its privacy preference.' : controller.consent === 'unset' ? 'No analytics is sent unless you allow it.' : controller.consent === 'granted' ? 'Current choice: allowed.' : 'Current choice: declined.'; if (!dialog.open) dialog.showModal(); };
      settings.addEventListener('click',openDialog); (doc.querySelector('footer') || doc.body).append(settings);
      if (controller.consent === 'unset' && !controller.excluded()) {
        banner = doc.createElement('section'); banner.className = 'bt-analytics-banner';
        banner.setAttribute('role','region'); banner.setAttribute('aria-label','Optional visitor statistics');
        const message = doc.createElement('p'); message.textContent = 'Optional page, source, country and ad impression/click statistics. Nothing is sent until you allow.'; banner.append(message);
        const choices = doc.createElement('div'); choices.className = 'bt-analytics-banner-choices';
        [['Decline','denied'],['Allow','granted']].forEach(([label,choice]) => {
          const button = doc.createElement('button'); button.type = 'button'; button.textContent = label;
          button.setAttribute('aria-label',label + ' statistics'); button.addEventListener('click',() => choose(choice)); choices.append(button);
        });
        banner.append(choices);
        const links = doc.createElement('div'); links.className = 'bt-analytics-banner-links';
        const privacy = doc.createElement('a'); privacy.href = link.href; privacy.textContent = 'Privacy details'; links.append(privacy);
        const preferences = doc.createElement('button'); preferences.type = 'button'; preferences.textContent = 'Preferences'; preferences.addEventListener('click',openDialog); links.append(preferences); banner.append(links);
        // Match body padding to the fixed bar so the footer can scroll clear, then drop it with the bar.
        // No focus move, modal opening, backdrop, inert state or page-scroll lock on first visit.
        doc.body.append(banner);
        syncBannerOffset();
        win.addEventListener?.('resize', syncBannerOffset);
        if (typeof win.requestAnimationFrame === 'function') win.requestAnimationFrame(syncBannerOffset);
        const fontsReady = doc.fonts && doc.fonts.ready;
        if (fontsReady && typeof fontsReady.then === 'function') fontsReady.then(syncBannerOffset).catch(() => {});
      }
    }
    function bindEvents() {
      win.addEventListener('bt:route-rendered',api.routeRendered);
      // Existing render listeners execute first. A duplicate explicit hook is deduplicated.
      win.addEventListener('hashchange',() => win.requestAnimationFrame(api.routeRendered));
      win.addEventListener('pageshow',api.routeRendered);
      const onLinkClick = event => {
        if (event.defaultPrevented || event.type==='auxclick' && event.button!==1) return;
        const target = event.target?.closest ? event.target : event.target?.parentElement; if (!target) return;
        const card = target.closest('[data-card]');
        if (card && controller.route?.index && doc.querySelector('#card-dialog[open]')) controller.track('card_research_open',{index:controller.route.index,card:card.dataset.card});
        const share = target.closest('[data-share-story]');
        if (share && doc.querySelector('#share-dialog[open]')) { controller.track('share_open',{article:share.dataset.shareStory}); }
        const anchor = target.closest('a[href]'); if (!anchor) return;
        let url; try { url = new URL(anchor.href,win.location.href); } catch (_) { return; }
        if (url.protocol !== 'https:' && url.protocol !== 'http:') return;
        if (url.hostname === 'cards.alexkoh.me') controller.track('cta_click',{destination:'private_collection'});
        else if (url.origin !== win.location.origin) {
          const link=retailerLink(url.href,catalogue(win),controller.route?.article);
          if (link) controller.track('retailer_click',{retailer:'amazon',link_id:link.id});
          else controller.track('source_outbound',{source:url.hostname});
        }
        else {
          const destination = resolveRoute(url.href,config,catalogue(win));
          if (destination) {
            anchor.href = taggedDestination(url.href,win.location.href,config,catalogue(win));
            controller.track('cta_click',{destination:destination.id});
          }
        }
      };
      doc.addEventListener('click',onLinkClick); doc.addEventListener('auxclick',onLinkClick);
      doc.addEventListener('bt:calculator-result', event => {
        if (event.target?.matches?.('.grading-tool')) controller.track('calculator_used', {}, 'calculator_used');
      });
      let activeId = '', visibleMs = 0, lastTick = Date.now(); const engaged = new Set();
      if (controller.consent === 'granted') { try { JSON.parse(read(storageFor(win,'sessionStorage'),'buytrigger.cards.analytics.engaged.v1') || '[]').filter(safeSlug).forEach(id => engaged.add(id)); } catch (_) {} }
      win.setInterval(() => {
        const now = Date.now(), delta = Math.min(2000,Math.max(0,now-lastTick)); lastTick = now;
        if (!controller.allowed()) { visibleMs = 0; return; }
        const id = controller.route?.article;
        if (id !== activeId) { activeId = id; visibleMs = 0; }
        if (!id || engaged.has(id) || doc.visibilityState !== 'visible' || !doc.hasFocus()) return;
        const body = doc.querySelector('.article-body'); if (!body) return;
        visibleMs += delta;
        const rect = body.getBoundingClientRect(), depth = (win.innerHeight - rect.top) / Math.max(1,rect.height);
        if (visibleMs >= 45000 && depth >= .75 && controller.track('article_engaged',{article:id})) {
          engaged.add(id); write(storageFor(win,'sessionStorage'),'buytrigger.cards.analytics.engaged.v1',JSON.stringify(Array.from(engaged)));
        }
      },1000);
    }
    const configURL = new URL('analytics-config.json',source);
    if (configURL.origin !== win.location.origin) return;
    win.fetch(configURL.href,{credentials:'omit',cache:'no-cache',referrerPolicy:'no-referrer'}).then(r => { if (!r.ok) throw new Error('No analytics configuration'); return r.json(); }).then(value => {
      config = value; controller = createController(win,config,transmit);
      if (!controller.enabled) return;
      preferences(); bindEvents();
      controller.routeRendered();
    }).catch(() => { /* No configuration means no analytics, no fallback provider. */ });
    return api;
  }
  return {retailerLink,boot,validConfig,permittedSite,resolveRoute,campaign,taggedDestination,referrer,sourceChannel,sanitizeEvent,approvedSourceHosts,createController,PREFERENCE_KEY,EXCLUSION_KEY};
});
