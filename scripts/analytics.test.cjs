const test = require('node:test');
const assert = require('node:assert/strict');
const {randomUUID} = require('node:crypto');
const A = require('../analytics.js');
const config = {...require('../analytics-config.json'),enabled:true,privacyReviewed:true};
const base = 'https://dralexkoh.github.io/buytrigger-card-desk/';
test('country notice requires a fresh opt-in and only the new consented client requests country lookup',()=>{
  const w=windowAt(),out=[];
  w.localStorage.setItem(A.PREFERENCE_KEY,JSON.stringify({version:'2026-11-03-v1',choice:'granted',expires:Date.now()+86400000}));
  const c=A.createController(w,config,e=>out.push(e));c.routeRendered();assert.equal(out.length,0);
  c.choose('granted');c.routeRendered();assert.equal(out[0].version,2);assert.ok(!('country_code' in out[0]));
  const declined=windowAt();declined.localStorage.setItem(A.PREFERENCE_KEY,JSON.stringify({version:'2026-11-03-v1',choice:'denied',expires:Date.now()+86400000}));
  const previousDecline=A.createController(declined,config,()=>assert.fail('A prior decline must remain silent'));assert.equal(previousDecline.consent,'denied');previousDecline.routeRendered();
});
test('coarse referral categories recognise mobile apps and other websites without URL or search leakage',()=>{
  for(const [url,source] of [['https://lm.facebook.com/l.php?email=SECRET','facebook'],['https://www.tiktok.com/@somebody','tiktok'],['https://old.reddit.com/r/PokemonTCG/','reddit'],['https://www.google.co.jp/search?q=SECRET','google'],['https://example.org/private?email=SECRET','other_referral'],['https://buytrigger.cards/#desk','direct_unknown'],['https://dralexkoh.github.io/buytrigger-card-desk/','direct_unknown'],['javascript:alert(1)','direct_unknown'],['','direct_unknown']]){
    const w=windowAt(),out=[];w.document.referrer=url;const c=A.createController(w,config,e=>out.push(e));c.choose('granted');c.routeRendered();assert.equal(out[0].referrer_channel,source);assert.ok(!JSON.stringify(out).includes('SECRET'));
  }
});
test('Drops direct and hash routes have their own reporting category',()=>{
  const data={articles:[]};
  for(const suffix of ['drops.html','index.html#drops']){
    assert.deepEqual(A.resolveRoute(base+suffix,config,data),{id:'drops',url:'/drops',title:'Drops'});
  }
});
function storage() { const items=new Map(); return {writes:0,getItem:k=>items.get(k)||null,setItem(k,v){this.writes++;items.set(k,v);}}; }
function windowAt(path='index.html') {
  return {location:new URL(path,base),document:{body:{dataset:{}},referrer:'https://www.google.com/search?q=SECRET'},crypto:{randomUUID},navigator:{},innerWidth:390,localStorage:storage(),sessionStorage:storage(),BT_EDITORIAL:{articles:[{slug:'welcome',sources:[{url:'https://www.psacard.com/services'}]}]},MODERN_PREVIEW_DATA:{cards:[{id:1}]},BT_TOP50:{cards:[{id:2}]}};
}
function controller(path) {const win=windowAt(path),out=[];return {win,out,controller:A.createController(win,config,p=>out.push(p))};}
test('inactive or unreviewed config and other products cannot collect',()=>{
  assert.equal(A.validConfig({...config,enabled:false},base),false);
  assert.equal(A.validConfig({...config,privacyReviewed:false},base),false);
  for(const href of ['https://cards.alexkoh.me/','http://127.0.0.1:8000/','https://dralexkoh.github.io/another-repo/','https://dralexkoh.github.io/buytrigger-card-desk-evil/']) assert.equal(A.validConfig(config,href),false);
  assert.equal(A.validConfig({...config,collectorEndpoint:'https://bad.example/functions/v1/cards-traffic-ingest'},base),false);
});
test('custom domains and legacy project normalize the same pages and still require local consent',()=>{
  for(const origin of ['https://buytrigger.cards/','https://www.buytrigger.cards/',base]){
    const win=windowAt(),out=[];
    win.location=new URL('tcg-modern-index.html?utm_source=x&utm_medium=social&utm_campaign=modern_index&bt_analytics=qa#cards',origin);
    assert.equal(A.validConfig(config,win.location.href),true);
    const c=A.createController(win,config,event=>out.push(event));
    c.routeRendered();assert.equal(out.length,0);assert.equal(win.localStorage.writes,0);
    c.choose('granted');c.routeRendered();
    assert.deepEqual(out.map(event=>[event.event,event.page]),[['page_view','/tcg-modern-index'],['index_open','/tcg-modern-index']]);
    assert.ok(out.every(event=>event.qa && event.utm_source==='x'));
    win.location=new URL('stories/welcome/',origin);c.routeRendered();
    assert.equal(out.at(-1).page,'/stories/welcome/');
    c.choose('denied');win.location=new URL('top-50.html',origin);c.routeRendered();
    assert.equal(out.at(-1).page,'/stories/welcome/');
  }
  for(const href of ['http://buytrigger.cards/','https://buytrigger.cards.evil.example/','https://www.buytrigger.cards.evil.example/','https://other.buytrigger.cards/','https://buytrigger.cards:8443/']){
    assert.equal(A.validConfig(config,href),false);
  }
});
test('no events or storage writes before choice; decline stays silent',()=>{
  const {win,out,controller:c}=controller(); c.routeRendered(); c.track('cta_click',{destination:'modern'});
  assert.equal(out.length,0); assert.equal(win.localStorage.writes,0); assert.equal(win.sessionStorage.writes,0);
  c.choose('denied');c.routeRendered();assert.equal(out.length,0);assert.equal(win.localStorage.writes,1);
});
test('one page view per real hash route; back navigation counts; no query leakage',()=>{
  const {win,out,controller:c}=controller('index.html?email=SECRET&gclid=PRIVATE#home');
  c.choose('granted');c.routeRendered();c.routeRendered();assert.equal(out.length,1);
  win.location=new URL('index.html#journal',base);c.routeRendered();c.routeRendered();
  win.location=new URL('index.html#home',base);c.routeRendered();
  assert.deepEqual(out.map(x=>x.page),['/','/journal','/']);
  assert.ok(!JSON.stringify(out).includes('SECRET'));assert.ok(!JSON.stringify(out).includes('PRIVATE'));
  assert.ok(out.every(x=>x.referrer_channel==='google'));
});
test('index anchors do not create duplicate views; exactly one index_open',()=>{
  const {win,out,controller:c}=controller('tcg-modern-index.html#performance');c.choose('granted');c.routeRendered();
  win.location=new URL('tcg-modern-index.html#cards',base);c.routeRendered();
  assert.deepEqual(out.map(x=>x.event),['page_view','index_open']);
});
test('direct story and hash story normalize to one catalogue-backed page',()=>{
  const {win,out,controller:c}=controller('stories/welcome/');c.choose('granted');c.routeRendered();
  win.location=new URL('index.html#read/welcome',base);c.routeRendered();assert.equal(out.length,1);assert.equal(out[0].page,'/stories/welcome/');
  win.location=new URL('index.html#read/my-email-secret',base);c.routeRendered();assert.equal(out.at(-1).page,'/story-not-found');
  assert.ok(!JSON.stringify(out).includes('my-email-secret'));
});
test('only reviewed campaigns survive; arbitrary query data and click IDs never pass',()=>{
  const {out,controller:c}=controller('index.html?utm_source=x&utm_medium=social&utm_campaign=launch_2026_11&utm_content=welcome&email=SECRET&fbclid=SECRET');
  c.choose('granted');c.routeRendered();assert.equal(out[0].utm_content,'welcome');assert.ok(!JSON.stringify(out).includes('SECRET'));
  const d=controller('index.html?utm_source=my_email&utm_medium=social&utm_campaign=launch_2026_11');d.controller.choose('granted');d.controller.routeRendered();assert.equal(d.out[0].utm_source,undefined);
});
test('event properties are controlled; calculator values and user identity cannot pass',()=>{
  const {out,controller:c}=controller('tcg-modern-index.html');c.choose('granted');c.routeRendered();
  assert.equal(c.track('card_research_open',{index:'modern',card:'secret'}),false);
  assert.equal(c.track('card_research_open',{index:'modern',card:'1',email:'SECRET',price:500}),true);
  assert.deepEqual(out.at(-1).props,{index:'modern',card:'1'});
  assert.equal(c.track('login',{user_id:'SECRET'}),false);assert.equal(c.track('source_outbound',{source:'private.example'}),false);
  assert.equal(c.track('source_outbound',{source:'www.psacard.com',url:'secret'}),true);
  assert.ok(!JSON.stringify(out).includes('SECRET'));
});
test('approved campaign and QA labels follow public journeys, never private or outbound links',()=>{
  const current=base+'index.html?utm_source=x&utm_medium=social&utm_campaign=launch_2026_11&email=SECRET&bt_analytics=qa';
  const data={articles:[{slug:'welcome'}],modern:[],top50:[]};
  const target=new URL(A.taggedDestination('tcg-modern-index.html',current,config,data));
  assert.equal(target.searchParams.get('utm_source'),'x');assert.equal(target.searchParams.get('bt_analytics'),'qa');assert.equal(target.searchParams.get('email'),null);
  assert.equal(A.taggedDestination('https://cards.alexkoh.me/',current,config,data),'https://cards.alexkoh.me/');
  assert.equal(A.taggedDestination('https://www.psacard.com/',current,config,data),'https://www.psacard.com/');
});
test('revoking consent stops new events immediately; blocked storage uses memory',()=>{
  const {win,out,controller:c}=controller();c.choose('granted');c.routeRendered();c.choose('denied');
  win.location=new URL('index.html#journal',base);c.routeRendered();assert.equal(out.length,1);
  const blocked=windowAt();Object.defineProperty(blocked,'localStorage',{get(){throw new Error('blocked')}});
  const cc=A.createController(blocked,config,()=>{});cc.choose('granted');assert.doesNotThrow(()=>cc.routeRendered());
});
test('DNT, global privacy control, local exclusion and QA labels remain explicit',()=>{
  for(const mode of ['dnt','gpc','local','query']){
    const w=windowAt(mode==='query'?'index.html?bt_analytics=off':'index.html');
    if(mode==='dnt')w.navigator.doNotTrack='1';if(mode==='gpc')w.navigator.globalPrivacyControl=true;if(mode==='local')w.localStorage.setItem(A.EXCLUSION_KEY,'1');
    const out=[],c=A.createController(w,config,x=>out.push(x));c.choose('granted');c.routeRendered();assert.equal(out.length,0);
  }
  const {out,controller:c}=controller('index.html?bt_analytics=qa');c.choose('granted');c.routeRendered();assert.equal(out[0].qa,true);
});
test('calculator counts a useful action once per route, never its input values',()=>{
  assert.deepEqual(A.resolveRoute(base+'grading-calculator.html',config,{articles:[]}),A.resolveRoute(base+'index.html#calculator',config,{articles:[]}));
  const {out,controller:c}=controller('index.html#targets');c.choose('granted');c.routeRendered();
  c.track('calculator_used',{amount:300},'calculator_used');c.track('calculator_used',{},'calculator_used');
  assert.deepEqual(out.map(x=>x.event),['page_view','calculator_used']);assert.equal(out[1].props,undefined);
});
async function bootDOM(){
  const win=windowAt(),calls=[],elements=[];
  const element=tag=>({tag,children:[],listeners:{},attributes:{},modalOpens:0,append(...children){this.children.push(...children);},setAttribute(k,v){this.attributes[k]=v;},addEventListener(event,fn){this.listeners[event]=fn;},showModal(){this.open=true;this.modalOpens++;},close(){this.open=false;},remove(){this.removed=true;}});
  const doc=win.document;doc.currentScript={src:base+'analytics.js'};doc.head=element('head');doc.body=Object.assign(element('body'),{dataset:{},style:{}});doc.createElement=tag=>{const e=element(tag);e.getBoundingClientRect=()=>({height:e.className==='bt-analytics-banner'?48:0,width:0,top:0,left:0,right:0,bottom:0});elements.push(e);return e;};doc.querySelector=()=>null;doc.addEventListener=()=>{};
  win.addEventListener=()=>{};win.setInterval=()=>{};win.fetch=async(url,opts)=>{calls.push({url,opts});return {ok:true,json:async()=>config};};
  A.boot(win);await new Promise(resolve=>setImmediate(resolve));
  return {win,calls,elements,dialog:elements.find(x=>x.tag==='dialog'),banner:elements.find(x=>x.className==='bt-analytics-banner')};
}
test('first visit shows a non-modal banner, preserves browsing, and sends nothing before choice',async()=>{
  const {win,calls,elements,dialog,banner}=await bootDOM();
  assert.equal(calls.length,1);assert.equal(calls[0].url,base+'analytics-config.json');assert.equal(win.localStorage.writes,0);assert.equal(elements.filter(x=>x.tag==='script').length,0);
  assert.ok(banner);assert.equal(banner.attributes.role,'region');assert.equal(dialog.modalOpens,0);assert.ok(!dialog.open);
  assert.equal(win.document.body.style.paddingBottom,'48px');
  const css=elements.find(x=>x.tag==='style').textContent;
  assert.match(css,/\.bt-analytics-banner\{[^}]*position:fixed/);assert.match(css,/bottom:0/);
  assert.match(css,/body:has\(\.bt-analytics-banner\)/);assert.doesNotMatch(css,/bt-analytics-banner-space/);
  win.location=new URL('index.html#journal',base);win.BTAnalytics.routeRendered();assert.equal(calls.length,1);assert.equal(win.localStorage.writes,0);assert.equal(dialog.modalOpens,0);
  const choices=elements.find(x=>x.className==='bt-analytics-banner-choices').children;
  assert.deepEqual(choices.map(x=>x.textContent),['Decline','Allow']);assert.ok(choices.every(x=>x.tag==='button'&&!x.className));
  const accept=choices.find(x=>x.textContent==='Allow');accept.listeners.click();
  assert.equal(calls.length,2);assert.equal(calls[1].opts.credentials,'omit');assert.equal(calls[1].opts.referrerPolicy,'no-referrer');
  assert.equal(JSON.parse(calls[1].opts.body).event,'page_view');assert.equal(JSON.parse(calls[1].opts.body).page,'/journal');
  assert.equal(banner.removed,true);assert.equal(win.document.body.style.paddingBottom,'');
});
test('decline removes the banner and remains silent; full preferences require an explicit action',async()=>{
  const {win,calls,elements,dialog,banner}=await bootDOM();
  const prefs=elements.find(x=>x.textContent==='Preferences');prefs.listeners.click();assert.equal(dialog.modalOpens,1);assert.equal(calls.length,1);
  elements.find(x=>x.textContent==='Close').listeners.click();assert.ok(!dialog.open);assert.ok(!banner.removed);
  elements.find(x=>x.className==='bt-analytics-banner-choices').children[0].listeners.click();
  assert.equal(banner.removed,true);assert.equal(win.document.body.style.paddingBottom,'');assert.equal(calls.length,1);assert.equal(win.BTAnalytics.status().consent,'denied');
  const footer=elements.find(x=>x.textContent==='Visitor statistics preferences');footer.listeners.click();assert.equal(dialog.modalOpens,2);
  elements.find(x=>x.textContent==='Allow statistics').listeners.click();assert.equal(calls.length,2);assert.equal(win.BTAnalytics.status().consent,'granted');
});

test('30th Anniversary price page resolves to its own route',()=>{
  const data={articles:[]};
  const expected={id:'prices:thirtieth-anniversary',url:'/prices/thirtieth-anniversary/',title:'30th Anniversary raw prices'};
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/thirtieth-anniversary/',config,data),expected);
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/thirtieth-anniversary/index.html',config,data),expected);
  assert.deepEqual(A.resolveRoute(base+'prices/thirtieth-anniversary/',config,data),expected);
});
test('TCG Modern price page resolves to its own route',()=>{
  const data={articles:[]};
  const expected={id:'prices:tcg-modern',url:'/prices/tcg-modern/',title:'TCG Modern raw market guide prices'};
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/tcg-modern/',config,data),expected);
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/tcg-modern/index.html',config,data),expected);
  assert.deepEqual(A.resolveRoute(base+'prices/tcg-modern/',config,data),expected);
});
test('Delta Reign price page resolves to its own route',()=>{
  const data={articles:[]};
  const expected={id:'prices:delta-reign',url:'/prices/delta-reign/',title:'Delta Reign raw prices'};
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/delta-reign/',config,data),expected);
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/delta-reign/index.html',config,data),expected);
  assert.deepEqual(A.resolveRoute(base+'prices/delta-reign/',config,data),expected);
});
test('SV 151 price page resolves to its own route',()=>{
  const data={articles:[]};
  const expected={id:'prices:sv-151',url:'/prices/sv-151/',title:'SV 151 raw prices'};
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/sv-151/',config,data),expected);
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/sv-151/index.html',config,data),expected);
  assert.deepEqual(A.resolveRoute(base+'prices/sv-151/',config,data),expected);
});
test('Prismatic Evolutions price page resolves to its own route',()=>{
  const data={articles:[]};
  const expected={id:'prices:prismatic-evolutions',url:'/prices/prismatic-evolutions/',title:'Prismatic Evolutions raw prices'};
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/prismatic-evolutions/',config,data),expected);
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/prismatic-evolutions/index.html',config,data),expected);
  assert.deepEqual(A.resolveRoute(base+'prices/prismatic-evolutions/',config,data),expected);
  assert.equal(A.resolveRoute('https://buytrigger.cards/prices/not-a-set/',config,data),null);
});
test('Delta Reign index resolves to its own route',()=>{
  const data={articles:[]};
  const expected={id:'delta-reign',url:'/delta-reign',title:'Delta Reign Index'};
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/delta-reign-index.html',config,data),expected);
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/index.html#delta-reign',config,data),expected);
  assert.deepEqual(A.resolveRoute(base+'delta-reign-index.html',config,data),expected);
});
test('SV 151 index resolves to its own route',()=>{
  const data={articles:[]};
  const expected={id:'sv-151',url:'/sv-151',title:'SV 151 Index'};
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/sv-151-index.html',config,data),expected);
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/index.html#sv-151',config,data),expected);
  assert.deepEqual(A.resolveRoute(base+'sv-151-index.html',config,data),expected);
});
test('Prismatic Evolutions index resolves to its own route',()=>{
  const data={articles:[]};
  const expected={id:'prismatic-evolutions',url:'/prismatic-evolutions',title:'Prismatic Evolutions Index'};
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prismatic-evolutions-index.html',config,data),expected);
  assert.deepEqual(A.resolveRoute('https://buytrigger.cards/index.html#prismatic-evolutions',config,data),expected);
  assert.deepEqual(A.resolveRoute(base+'prismatic-evolutions-index.html',config,data),expected);
});
test('Paldean Fates, Crown Zenith, Fusion Strike, Surging Sparks and Destined Rivals resolve to their own routes',()=>{
  const data={articles:[]};
  for(const [slug,title,indexTitle] of [
    ['paldean-fates','Paldean Fates raw prices','Paldean Fates Index'],
    ['crown-zenith','Crown Zenith raw prices','Crown Zenith Index'],
    ['fusion-strike','Fusion Strike raw prices','Fusion Strike Index'],
    ['surging-sparks','Surging Sparks raw prices','Surging Sparks Index'],
    ['destined-rivals','Destined Rivals raw prices','Destined Rivals Index'],
  ]){
    assert.deepEqual(A.resolveRoute('https://buytrigger.cards/prices/'+slug+'/',config,data),{id:'prices:'+slug,url:'/prices/'+slug+'/',title});
    assert.deepEqual(A.resolveRoute('https://buytrigger.cards/'+slug+'-index.html',config,data),{id:slug,url:'/'+slug,title:indexTitle});
    assert.deepEqual(A.resolveRoute('https://buytrigger.cards/index.html#'+slug,config,data),{id:slug,url:'/'+slug,title:indexTitle});
  }
});
test('reddit, discord, substack and embed are accepted campaign sources; an unlisted source is dropped',()=>{
  for (const source of ['reddit','discord','substack','embed']) {
    const {out,controller:c}=controller('index.html?utm_source='+source+'&utm_medium=social&utm_campaign=launch_2026_11');
    c.choose('granted');c.routeRendered();
    assert.equal(out[0].utm_source,source);
    assert.equal(out[0].utm_medium,'social');
    assert.equal(out[0].utm_campaign,'launch_2026_11');
  }
  const dropped=controller('index.html?utm_source=myspace&utm_medium=social&utm_campaign=launch_2026_11');
  dropped.controller.choose('granted');dropped.controller.routeRendered();
  assert.equal(dropped.out[0].utm_source,undefined);
  assert.equal(dropped.out[0].utm_medium,undefined);
  assert.equal(dropped.out[0].utm_campaign,undefined);
});
test('guess-the-price and price-it-sunday are accepted campaign content; an unlisted content value is dropped',()=>{
  assert.deepEqual(require('../analytics-config.json').campaignContent,['launch','profile','story','index','top50','guess-the-price','price-it-sunday','news','feature']);
  for (const content of ['launch','profile','story','index','top50','guess-the-price','price-it-sunday','news','feature']) {
    const {out,controller:c}=controller('index.html?utm_source=x&utm_medium=social&utm_campaign=launch_2026_11&utm_content='+content);
    c.choose('granted');c.routeRendered();
    assert.equal(out[0].utm_content,content);
    assert.equal(out[0].utm_source,'x');
    assert.equal(out[0].utm_medium,'social');
    assert.equal(out[0].utm_campaign,'launch_2026_11');
  }
  const dropped=controller('index.html?utm_source=x&utm_medium=social&utm_campaign=launch_2026_11&utm_content=unlisted-creative');
  dropped.controller.choose('granted');dropped.controller.routeRendered();
  assert.equal(dropped.out[0].utm_content,undefined);
  assert.equal(dropped.out[0].utm_source,'x');
  assert.equal(dropped.out[0].utm_medium,'social');
  assert.equal(dropped.out[0].utm_campaign,'launch_2026_11');
});
test('s12a card slugs are kept when they match the pattern within 48 characters; other content is dropped',()=>{
  assert.deepEqual(require('../analytics-config.json').campaignContentPatterns,['^s12a-[a-z0-9]+(?:-[a-z0-9]+)*$']);
  const withinLimit='s12a-'+'a'.repeat(43);
  assert.equal(withinLimit.length,48);
  const overLimit='s12a-'+'a'.repeat(44);
  assert.equal(overLimit.length,49);
  const query=content=>'index.html?utm_source=x&utm_medium=social&utm_campaign=launch_2026_11&utm_content='+encodeURIComponent(content);
  for (const content of ['s12a-cynthia','s12a-mew-ex',withinLimit]) {
    const {out,controller:c}=controller(query(content));
    c.choose('granted');c.routeRendered();
    assert.equal(out[0].utm_content,content);
    assert.equal(out[0].utm_source,'x');
    assert.equal(out[0].utm_medium,'social');
    assert.equal(out[0].utm_campaign,'launch_2026_11');
  }
  for (const content of ['S12A-Cynthia','s12a-','s12a-<script>',overLimit,'unlisted-creative']) {
    const dropped=controller(query(content));
    dropped.controller.choose('granted');dropped.controller.routeRendered();
    assert.equal(dropped.out[0].utm_content,undefined);
    assert.equal(dropped.out[0].utm_source,'x');
    assert.equal(dropped.out[0].utm_medium,'social');
    assert.equal(dropped.out[0].utm_campaign,'launch_2026_11');
  }
});

// Canonical route identities exclude private query content.
test('advertising enquiries have their own category without leaking email or query',()=>{
 const {win,out,controller:c}=controller('index.html?email=PRIVATE#advertise');
 c.routeRendered();assert.equal(out.length,0);c.choose('granted');c.routeRendered();
 assert.equal(out.length,1);assert.equal(out[0].page,'/advertise');assert.ok(!JSON.stringify(out).includes('PRIVATE'));
});
