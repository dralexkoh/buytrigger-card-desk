const {test}=require('node:test');
const assert=require('node:assert/strict');
const {validateConfig,validateFeed,upsideCard,watchCard,referenceBlock,japanSection,japanTally,japanScenario,scenarioFor,isFreshRaw,isFreshEnglishRaw,isFreshShoppingTrip,expectedMarginMinor,psaGradingMinor,convertMinor,PSA_VALUE_MAX_USD,JAPAN_SHOPPING_TRIP_HEADING}=require('../public-targets.js');
const datedConfig=require('../public-targets-config.json');
const legacyConfig=require('./fixtures/public-targets/config-main-2026-11-18.json');
const legacyHtml=require('./fixtures/public-targets/legacy-upside-html.json');
const feedEn=require('./fixtures/public-targets/feed-watch-en.json');
const feedJa=require('./fixtures/public-targets/feed-watch-ja.json');
const packets=require('./fixtures/public-targets/db-packet-cases.json');
const ecb=require('./fixtures/public-targets/ecb-frankfurter-2026-11-18.json');

const now=Date.parse('2026-11-06T12:00:00Z');
const card={
 id:'synthetic-card',name:'Synthetic <script>card</script>',set:'Test set',number:'001',printing:'Holo',
 language:'en',image:'assets/public-targets/test.webp',gradingTier:'Value',
 rawMinor:2000,gradingMinor:4000,psa10Minor:6500,returnPostageFromMinor:500,
 checkedAt:'2026-11-06T11:00:00Z',validUntil:'2026-11-07T11:00:00Z',soldOn:'2026-11-05',
 rawUrl:'https://www.ebay.co.uk/itm/123456789012',saleUrl:'https://www.ebay.co.uk/itm/123456789013?nordt=true',
 gradingUrl:'https://thesubcenter.co.uk/product/psa-value/',imageSourceUrl:'https://assets.pokemon.com/test.webp'
};
const feed=(cards=[card])=>({schemaVersion:2,generatedAt:'2026-11-06T12:00:00.000001+00:00',refreshAfterSeconds:300,cards});

test('only the approved Cards endpoint may be configured',()=>{
 const endpoint='https://ukblxmvsqihnnyysvxes.supabase.co/functions/v1/public-card-targets';
 assert.equal(validateConfig({schemaVersion:1,enabled:true,endpoint}).endpoint,endpoint);
 assert.equal(validateConfig(datedConfig).review.psaUpside.length,40);
 assert.equal(datedConfig.review.psaUpside.filter(c=>c.kind==='watch').length,15);
 for(const value of [endpoint+'?token=secret',endpoint+'#secret',endpoint.replace('ukblxmvsqihnnyysvxes','another-project'),endpoint.replace('https:','http:'),endpoint.replace('https://','https://user:secret@')]){
  assert.throws(()=>validateConfig({schemaVersion:1,enabled:true,endpoint:value}));
 }
 assert.throws(()=>validateConfig({schemaVersion:1,enabled:false,endpoint}));
});

test('both languages show the conditional PSA 10 margin and the break-even postage warning',()=>{
 assert.deepEqual(validateFeed(feed(),'en',now),[card]);
 const japanese={...card,language:'ja'};
 assert.deepEqual(validateFeed(feed([japanese]),'ja',now),[japanese]);
 const html=upsideCard(card,card.checkedAt);
 assert.match(html,/Best case<\/dt><dd>-£5<\/dd>/);
 assert.match(html,/Expected margin<\/dt><dd>-£27\.35<\/dd>/);
 assert.match(html,/wipes out the best-case margin/);
 assert.match(html,/Entry and grading checked 6 Nov 2026/);
 assert.match(html,/PSA 10 sale on 5 Nov 2026/);
 assert.match(html,/Neither figure includes postage or selling fees/);
 assert.match(html,/&lt;script&gt;/);
 assert.doesNotMatch(html,/<script>|PSA 9/);
 assert.throws(()=>validateFeed(feed([{...card,psa10Minor:0}]),'en',now));
});

test('rejects the old feed, private fields, unverified URLs, invalid prices and dates',()=>{
 assert.throws(()=>validateFeed({...feed(),schemaVersion:1},'en',now));
 for(const [key,value] of [
  ['notes','PRIVATE'],['owner_id','SECRET'],['psa9Minor',1000],['rawMinor',0],['psa10Minor',true],
  ['image','assets/public-targets/../secret.jpg'],['imageSourceUrl','https://private.example/photo.jpg'],
  ['saleUrl',card.saleUrl+'&token=private'],['rawUrl',card.saleUrl.split('?')[0]],['gradingTier','Standard'],
  ['checkedAt','2026-11-06T13:00:00Z'],['checkedAt','2026-02-30T11:00:00Z'],['soldOn','2026-11-07'],
  ['validUntil','2026-11-06T12:00:00Z'],['validUntil','2026-11-13T11:00:01Z'],['language','ja']
 ]){
  assert.throws(()=>validateFeed(feed([{...card,[key]:value}]),'en',now),key);
 }
});

test('empty feed is valid and stale feeds or repeated exact printings are rejected',()=>{
 assert.deepEqual(validateFeed(feed([]),'en',now),[]);
 assert.throws(()=>validateFeed(feed(),'en',now+300000));
 assert.throws(()=>validateFeed(feed([card,card]),'en',now));
 assert.throws(()=>validateFeed(feed([card,{...card,id:'other-seller',printing:'holo'}]),'en',now));
});

function withClock(frozen,run){
 const real=Date.now;
 Date.now=()=>frozen;
 try{return run();}
 finally{Date.now=real;}
}
function packetFeed(entry){
 const at=Date.parse(entry.checkedAt)+1000;
 return [{schemaVersion:2,generatedAt:new Date(at).toISOString(),refreshAfterSeconds:300,cards:[entry]},at];
}

test('saved main config still validates and every legacy card renders a best-case and expected margin',()=>{
 withClock(Date.parse('2026-11-20T00:00:00Z'),()=>{
  assert.equal(validateConfig(legacyConfig).review.psaUpside.length,25);
 });
 for(const entry of legacyConfig.review.psaUpside){
  const html=upsideCard(entry,entry.checkedAt??legacyConfig.review.checkedAt,datedConfig.fx);
  assert.match(html,/Best case/,entry.id);
  assert.match(html,/Expected margin/,entry.id);
  if(entry.language==='en')assert.doesNotMatch(html,/target-badge-watch|More evidence|US\$|¥|Best case \(US\$\)/);
  else{
   assert.match(html,/¥/);
   assert.match(html,/Best case \(US\$\)/);
   assert.match(html,/UK PSA 10 sale<\/dt>/);
   assert.match(html,/Converted at £1 = ¥209\.93 and £1 = US\$1\.3168 \(ECB, 18 Nov 2026\)/);
   assert.doesNotMatch(html,/PSA 10 sale \(converted\)|target-badge-watch|More evidence/);
  }
 }
});

function withoutReference(html){
 return html.replace(/<div class="target-reference">[\s\S]*?<\/div>/,'');
}
test('widened config keeps the 25 legacy cards and renders 15 watch cards from saved figures',()=>{
 withClock(Date.parse('2026-12-20T12:00:00Z'),()=>{
  assert.equal(validateConfig(datedConfig).review.psaUpside.length,40);
 });
 const watch=datedConfig.review.psaUpside.filter(entry=>entry.kind==='watch');
 const legacy=datedConfig.review.psaUpside.filter(entry=>entry.kind!=='watch');
 const fx=datedConfig.fx;
 assert.equal(watch.length,15);
 assert.equal(watch.filter(entry=>entry.language==='en').length,7);
 assert.equal(watch.filter(entry=>entry.language==='ja').length,8);
 for(const entry of legacy){
  const html=upsideCard(entry,entry.checkedAt??datedConfig.review.checkedAt,fx);
  assert.match(html,/Best case/,entry.id);
  assert.match(html,/Expected margin/,entry.id);
 }
 const wartortle=upsideCard(legacy.find(entry=>entry.id==='wartortle-sv2a-171-ja'),'2026-12-06',fx);
 assert.match(wartortle,/Raw delivered<\/dt><dd>¥1,980<\/dd>/);
 assert.match(wartortle,/PSA Value grading<\/dt><dd>¥10,497<\/dd>/);
 assert.match(wartortle,/Card \+ grading<\/dt><dd>¥12,476<\/dd>/);
 assert.match(wartortle,/UK PSA 10 sale<\/dt><dd>¥15,696<\/dd>/);
 assert.match(wartortle,/Best case<\/dt><dd>¥3,220<\/dd>/);
 assert.match(wartortle,/Expected margin<\/dt><dd>-¥2,603<\/dd>/);
 assert.match(wartortle,/Best case \(US\$\)<\/dt><dd>US\$20\.20<\/dd>/);
 const [gbpQuote,usdQuote]=ecb.quotes;
 assert.equal(fx.pairs.GBPUSD,String(gbpQuote.rates.USD));
 assert.equal(fx.pairs.GBPJPY,String(gbpQuote.rates.JPY));
 assert.equal(fx.pairs.USDJPY,String(usdQuote.rates.JPY));
 assert.equal(fx.observedOn,ecb.observedOn);
 assert.equal(fx.observedOn,'2026-11-18');
 assert.equal(fx.gradingMinor,5000);
 assert.equal(PSA_VALUE_MAX_USD,500);
 const english=watchCard(watch.find(entry=>entry.id==='vaporeon-swsh9tg-tg02-en'),'2026-11-18',fx);
 const japanese=watchCard(watch.find(entry=>entry.id==='flareon-s8b-188-ja'),'2026-11-18',fx);
 const soldOut=watchCard(watch.find(entry=>entry.id==='charizard-vstar-s12a-212-ja'),'2026-11-18',fx);
 assert.match(english,/<span class="kicker">WATCH · ENGLISH<\/span>/);
 assert.match(english,/Raw delivered<\/dt><dd>US\$18\.51<\/dd>/);
 assert.match(english,/PSA Standard grading<\/dt><dd>US\$85\.59<\/dd>/);
 assert.match(english,/Card \+ grading<\/dt><dd>US\$104\.10<\/dd>/);
 assert.match(english,/PSA 10 sale<\/dt><dd>US\$615<\/dd>/);
 assert.doesNotMatch(english,/UK PSA 10 sale/);
 assert.match(english,/Best case<\/dt><dd>US\$510\.90<\/dd>/);
 assert.match(english,/Expected margin<\/dt><dd>US\$273\.83<\/dd>/);
 assert.match(english,/Converted at £1 = US\$1\.3168 \(ECB, 18 Nov 2026\)/);
 assert.doesNotMatch(english,/¥|evidence-line|Profit \(US\$\)/);
 assert.match(japanese,/<span class="kicker">WATCH · JAPANESE<\/span>/);
 assert.match(japanese,/Raw delivered<\/dt><dd>¥1,480<\/dd>/);
 assert.match(japanese,/PSA Value grading<\/dt><dd>¥10,497<\/dd>/);
 assert.match(japanese,/Card \+ grading<\/dt><dd>¥11,977<\/dd>/);
 assert.match(japanese,/PSA 10 sale \(converted\)<\/dt><dd>¥10,362<\/dd>/);
 assert.doesNotMatch(japanese,/UK PSA 10 sale/);
 assert.match(japanese,/Best case<\/dt><dd>-¥1,615<\/dd>/);
 assert.match(japanese,/Best case \(US\$\)<\/dt><dd>-US\$10\.13<\/dd>/);
 assert.match(japanese,/Converted at £1 = ¥209\.93 and US\$1 = ¥159\.42 \(ECB, 18 Nov 2026\)/);
 assert.match(soldOut,/Raw delivered<\/dt><dd>—<\/dd>/);
 assert.match(soldOut,/PSA Value grading<\/dt><dd>¥10,497<\/dd>/);
 assert.match(soldOut,/Card \+ grading<\/dt><dd>—<\/dd>/);
 assert.match(soldOut,/PSA 10 sale \(converted\)<\/dt><dd>¥27,698<\/dd>/);
 assert.match(soldOut,/Best case<\/dt><dd>—<\/dd>/);
 assert.match(soldOut,/Expected margin<\/dt><dd>—<\/dd>/);
 const palafin=watchCard(watch.find(entry=>entry.id==='palafin-ex-sv8a-207-ja'),'2026-11-20',fx);
 assert.match(palafin,/<span class="kicker">WATCH · JAPANESE<\/span>/);
 assert.match(palafin,/Palafin ex \(イルカマンex\)/);
 assert.match(palafin,/Raw delivered<\/dt><dd>¥1,480<\/dd>/);
 assert.match(palafin,/PSA Value grading<\/dt><dd>¥10,497<\/dd>/);
 assert.match(palafin,/Card \+ grading<\/dt><dd>¥11,977<\/dd>/);
 assert.match(palafin,/PSA 10 sale \(converted\)<\/dt><dd>¥8,370<\/dd>/);
 assert.match(palafin,/Best case<\/dt><dd>-¥3,607<\/dd>/);
 assert.match(palafin,/Best case \(US\$\)<\/dt><dd>-US\$22\.63<\/dd>/);
 for(const entry of watch){
  const one=watchCard(entry,entry.checkedAt,fx);
  const legacyShape=upsideCard(legacy[0],legacy[0].checkedAt??datedConfig.review.checkedAt,fx);
  assert.equal((one.match(/<div(?: class="target-(?:profit|expected)")?><dt>/g)||[]).length,entry.language==='ja'?8:6,entry.id);
  assert.equal((one.match(/class="public-target"|class="target-picture"|class="target-copy"|class="target-printing"|class="target-summary"|class="target-date"|class="target-outcomes"|class="target-upside-figures"|class="target-context"/g)||[]).length,(legacyShape.match(/class="public-target"|class="target-picture"|class="target-copy"|class="target-printing"|class="target-summary"|class="target-date"|class="target-outcomes"|class="target-upside-figures"|class="target-context"/g)||[]).length,entry.id);
  assert.match(one,entry.language==='ja'?/>WATCH · JAPANESE</:/>WATCH · ENGLISH</);
  assert.match(one,/Converted at £1 = /);
  assert.doesNotMatch(one,/evidence-line|target-evidence|target-badge-watch|Unavailable|More evidence|Gem rate|sold in 30 days/);
 }
});

test('saved watch feeds pass for their own language and expire at the frozen clock',()=>{
 const fresh=Date.parse('2026-11-18T21:36:00Z');
 assert.equal(validateFeed(feedEn,'en',fresh).length,7);
 assert.throws(()=>validateFeed(feedEn,'ja',fresh));
 assert.equal(validateFeed(feedJa,'ja',fresh).length,7);
 assert.throws(()=>validateFeed(feedJa,'en',fresh));
 withClock(Date.parse('2026-11-20T00:00:00Z'),()=>{
  assert.throws(()=>validateFeed(feedEn,'en'));
  assert.throws(()=>validateFeed(feedJa,'ja'));
 });
 const upside={...card,id:'synthetic-beside-watch',checkedAt:'2026-11-18T21:30:00Z',validUntil:'2026-11-19T21:30:00Z',soldOn:'2026-11-18'};
 const mixed={schemaVersion:2,generatedAt:'2026-11-18T21:36:00.000Z',refreshAfterSeconds:300,cards:[upside,feedEn.cards[0]]};
 assert.equal(validateFeed(mixed,'en',fresh).length,2);
 const broken={...feedEn.cards[0],notes:'rejected'};
 assert.throws(()=>validateFeed({...mixed,cards:[feedEn.cards[0],broken]},'en',fresh));
});

test('saved database packet cases match the public validator',()=>{
 for(const [name,packet] of Object.entries(packets.bad)){
  const [data,at]=packetFeed(packet.public);
  if(name==='watch_wrong_gates'){
   assert.equal(validateFeed(data,packet.public.language,at).length,1);
   continue;
  }
  assert.throws(()=>validateFeed(data,packet.public.language,at),name);
 }
 for(const [name,packet] of Object.entries(packets.good)){
  const [data,at]=packetFeed(packet.public);
  assert.equal(validateFeed(data,packet.public.language,at).length,1,name);
 }
 const upside=upsideCard(packets.good.upside_gbp_with_usd_market_block.public,'2026-11-06T12:00:00Z',datedConfig.fx);
 assert.match(upside,/Best case<\/dt><dd>£/);
 assert.doesNotMatch(upside,/More evidence|US\$|evidence-line/);
 const populated=watchCard(packets.good.watch_with_psa_direct_pop.public,'2026-11-18T21:30:00Z',datedConfig.fx);
 assert.match(populated,/Raw delivered<\/dt><dd>US\$18\.51<\/dd>/);
 assert.match(populated,/Best case<\/dt><dd>US\$510\.90<\/dd>/);
 assert.doesNotMatch(populated,/1,234|Unavailable|Gem rate|evidence-line/);
});

test('English cards keep the UK line and add the 30 Nov reference block',()=>{
 const fs=require('node:fs');
 const path=require('node:path');
 const site=fs.readFileSync(path.join(__dirname,'..','site.js'),'utf8');
 assert.match(site,/None of these cards passed the earlier downside review/);
 assert.match(site,/Grading scenarios/);
 assert.match(site,/data-reference-checked="2026-11-30"/);
 assert.match(site,/undervalued\.html/);
 assert.match(site,/undervalued-japanese\.html/);
 assert.match(site,/undervalued-japan-shopping\.html/);
 assert.match(site,/undervalued-future-grails\.html/);
 assert.match(site,/'English'/);
 assert.match(site,/'Japanese'/);
 assert.match(site,/'Japan Shopping List'/);
 assert.match(site,/'Future Grails'/);
 const english=datedConfig.review.psaUpside.filter(card=>card.language==='en'&&card.kind!=='watch');
 assert.equal(english.length,15);
 assert.equal(JAPAN_SHOPPING_TRIP_HEADING,'Japan Shopping Trip List');
 const charizard=referenceBlock(english.find(card=>card.id==='charizard-ex-sv03-215-en'));
 assert.match(charizard,/PSA 10 now: \$175 median, 10 sales to 26 Nov 2026 \(<a href="https:\/\/courtyard\.io\/prices\/pokemon\/2023-pokemon-obf-en-obsidian-flames\/2023-pokemon-obf-en-obsidian-flames-charizard-ex-ultra-rare-215">Courtyard<\/a>\)/);
 assert.match(charizard,/CGC Pristine 10: \$166 \(≈£126\.51\) median, 3 sales in 90 days, last 21 Oct 2026\. With £15 CGC grading, leaves ≈£89\.53 before postage and selling costs\./);
 assert.match(charizard,/Raw guide today: \$16\.45 \(TCGplayer market via <a href="https:\/\/tcgcsv\.com\/tcgplayer\/3\/23228\/prices">TCGCSV<\/a>, 30 Nov\)/);
 const cleffa=referenceBlock(english.find(card=>card.id==='cleffa-sv03-202-en'));
 assert.match(cleffa,/thin: 1 sale\./);
 const snorlax=referenceBlock(english.find(card=>card.id==='snorlax-sv045-202-en'));
 assert.match(snorlax,/thin: 2 sales\./);
 const zoroark=referenceBlock(english.find(card=>card.id==='zoroark-sv105w-143-en'));
 const cgc=zoroark.split('</p>')[1];
 assert.match(cgc,/CGC Pristine 10: <a href="https:\/\/courtyard\.io\/[^"]+">no recent verified comp<\/a>$/);
 assert.doesNotMatch(cgc,/\$|£/);
 assert.match(referenceBlock(english.find(card=>card.id==='drowzee-sv01-210-en')),/No recent CGC Pristine 10 comp\./);
 assert.match(referenceBlock(english.find(card=>card.id==='wailord-sv09-162-en')),/The old raw listing link is gone \(404\)\./);
 assert.match(referenceBlock(english.find(card=>card.id==='suicune-v-swsh12pt5gg-gg38-en')),/The old raw listing is out of stock\./);
 const broken={...english[0],reference:{...english[0].reference,rawGuide:{...english[0].reference.rawGuide,sourceUrl:'https://www.ebay.co.uk/itm/123456789012'}}};
 withClock(Date.parse('2026-12-20T12:00:00Z'),()=>{
  assert.throws(()=>validateConfig({...datedConfig,review:{...datedConfig.review,psaUpside:datedConfig.review.psaUpside.map(card=>card.id===broken.id?broken:card)}}));
 });
});

test('Japan Shopping Trip List is all Japanese printings with yen and pound figures on every row',()=>{
 const trip=datedConfig.japanShoppingTrip;
 assert.equal(trip.cards.length,64);
 const original=trip.cards.filter(card=>card.picker==='original'),added=trip.cards.filter(card=>card.picker==='added');
 assert.deepEqual(original.map(card=>card.name),[
  'Pikachu','Charizard EX','Pikachu','Jirachi','Charizard','M Gengar EX',
  "Kanazawa's Pikachu","Shibuya's Pikachu",'Pretend Comedian Pikachu','Armored Mewtwo','Charizard EX','Umbreon','Pikachu',
  'Mega Gengar ex','Mega Dragonite ex',
  'Umbreon ex','Pikachu ex','Magikarp','Sylveon ex',"Team Rocket's Mewtwo ex",'Leafeon ex','Glaceon ex',
  'Espeon ex','Vaporeon ex','Flareon ex','Mega Lucario ex','Eevee ex','Jolteon ex',
  'Mewtwo VSTAR','Yu Nagaba Pikachu',"Hiroshima's Pikachu",'Yu Nagaba Umbreon',"Tohoku's Pikachu",
  "Fukuoka's Pikachu",'Charizard VSTAR','Yu Nagaba Sylveon','Detective Pikachu & Growlithe',"Red's Pikachu"
 ]);
 assert.equal(added.length,26);
 const at=Date.parse('2026-12-20T12:00:00Z');
 const html=japanSection(trip,trip.fx,at);
 assert.match(html,/<h2 id="japan-trip-title">Japan Shopping Trip List<\/h2>/);
 assert.equal(JAPAN_SHOPPING_TRIP_HEADING,'Japan Shopping Trip List');
 assert.match(html,/data-reference-checked="2026-12-20"/);
 assert.match(html,/<h2 id="japan-h2h-title">Alex vs Oscar<\/h2>/);
 assert.match(html,/<h2 id="japan-picks-original-title">Alex&#39;s Picks<\/h2>|<h2 id="japan-picks-original-title">Alex's Picks<\/h2>/);
 assert.match(html,/<h2 id="japan-picks-added-title">Oscar's Picks<\/h2>/);
 assert.ok(html.indexOf('japan-picks-original')<html.indexOf('japan-picks-added'));
 assert.match(html,/36 of 38 rows priced/);
 assert.match(html,/The original ten, plus 22 added 19 Dec 2026 and 6 added 20 Dec 2026 · 38 printings/);
 assert.match(html,/23 of 26 rows priced/);
 assert.equal((html.match(/JAPANESE · RESEARCH WATCH/g)||[]).length,64);
 assert.doesNotMatch(html,/ENGLISH · RESEARCH WATCH/);
 assert.ok(added.every(card=>card.language==='ja'&&card.raw&&card.raw.currency==='JPY'));
 assert.equal(added.filter(card=>card.enEquivalent).length,19);
 assert.match(html,/Pound figures use one rate, £1 = ¥209\.76 = \$1\.3013 \(\$1 = ¥161\.20\), the ECB reference rate via frankfurter of 10 Dec 2026\./);
 assert.match(html,/Japanese printing of the same art as English Surging Sparks 242\/191/);
 assert.ok(html.indexOf('id="pick-japan-trip-pikachu-smp-200"')<html.indexOf('id="pick-japan-trip-kanazawa-pikachu'));
 const friendly=html.slice(html.indexOf('id="pick-japan-trip-pikachu-smp-200"'),html.indexOf('id="pick-japan-trip-charizard-ex-xyp-213"'));
 assert.match(friendly,/SM-P · 200\/SM-P · Pokémon Card Friendly Shop · purchase promo · 2018/);
 assert.match(friendly,/Raw guide<\/dt><dd>¥29,800 · £142\.07<\/dd>/);
 assert.match(friendly,/Shop price<\/dt><dd>¥19,800 · £94\.39 · 20 Dec<\/dd>/);
 assert.match(friendly,/PSA 10 \(no Pristine sales\)<\/dt><dd>\$692\.50 · £532\.16<\/dd>/);
 assert.match(friendly,/Expected margin<\/dt><dd>£138\.86<\/dd>/);
 const uniqlo=html.slice(html.indexOf('id="pick-japan-trip-charizard-ex-xyp-213"'),html.indexOf('id="pick-japan-trip-pikachu-smp-114"'));
 assert.match(uniqlo,/XY-P · 213\/XY-P · Uniqlo · T-shirt campaign promo · 2016/);
 assert.match(uniqlo,/Stretch alert<\/dt><dd>¥59,800 · £285\.09<\/dd>/);
 assert.match(uniqlo,/Card Rush on 20 Dec 2026, all sold out: clean copy ¥59,800, A- ¥29,800, B ¥9,990, PSA 9 ¥19,800\./);
 assert.match(uniqlo,/PSA 10 now: \$1,000 median, 1 sale, 8 Nov to 8 Nov 2026\. Thin\./);
 assert.match(uniqlo,/Best case<\/dt><dd>£418\.37<\/dd>/);
 const alola=html.slice(html.indexOf('id="pick-japan-trip-pikachu-smp-114"'),html.indexOf('id="pick-japan-trip-jirachi-smp-089"'));
 assert.match(alola,/PSA 10 now: \$1,032\.50 median, 2 sales, 30 Sept to 1 Oct 2026\. Thin\./);
 assert.match(alola,/Expected margin<\/dt><dd>£359\.02<\/dd>/);
 const jirachi=html.slice(html.indexOf('id="pick-japan-trip-jirachi-smp-089"'),html.indexOf('id="pick-japan-trip-charizard-smp-366"'));
 assert.match(jirachi,/Raw guide<\/dt><dd>¥39,800 · £189\.74<\/dd>/);
 assert.match(jirachi,/PSA 10 \(no Pristine sales\)<\/dt><dd>\$935 · £718\.51<\/dd>/);
 const filmCharizard=html.slice(html.indexOf('id="pick-japan-trip-charizard-smp-366"'),html.indexOf('id="pick-japan-trip-m-gengar-ex-xyp-079"'));
 assert.match(filmCharizard,/PSA grading<\/dt><dd>£50<\/dd>/);
 assert.match(filmCharizard,/Best case<\/dt><dd>£166\.39<\/dd>/);
 const oldGengar=html.slice(html.indexOf('id="pick-japan-trip-m-gengar-ex-xyp-079"'),html.indexOf('id="pick-japan-trip-kanazawa-pikachu'));
 assert.match(oldGengar,/Stretch alert<\/dt><dd>¥79,800 · £380\.43<\/dd>/);
 assert.match(oldGengar,/CGC Pristine 10 median \$636 from 1 sale, 26 Nov to 26 Nov 2026\. Thin\./);
 assert.match(oldGengar,/Expected margin<\/dt><dd>-£25\.60<\/dd>/);
 const kanazawa=html.slice(html.indexOf('id="pick-japan-trip-kanazawa-pikachu'),html.indexOf('id="pick-japan-trip-shibuya-pikachu'));
 assert.match(kanazawa,/S-P · 147\/S-P · Pokémon Center Kanazawa · box promo, no mark · 2020/);
 assert.match(kanazawa,/Stretch alert<\/dt><dd>¥82,800 · £394\.74<\/dd>/);
 assert.match(kanazawa,/Shop price<\/dt><dd>¥89,800 · £428\.11 · 19 Dec<\/dd>/);
 assert.match(kanazawa,/Expected margin<\/dt><dd>-£80\.12<\/dd>/);
 const shibuya=html.slice(html.indexOf('id="pick-japan-trip-shibuya-pikachu'),html.indexOf('id="pick-japan-trip-comedian-pikachu'));
 assert.match(shibuya,/PSA 10 \(no Pristine sales\)<\/dt><dd>\$676 · £519\.48<\/dd>/);
 assert.match(shibuya,/PSA grading<\/dt><dd>£65<\/dd>/);
 const armored=html.slice(html.indexOf('id="pick-japan-trip-armored-mewtwo'),html.indexOf('id="pick-japan-trip-charizard-ex-xyp-030'));
 assert.match(armored,/film promo, sealed copy · 2019/);
 assert.match(armored,/from 1 sale, 24 Nov to 24 Nov 2026\. Thin\./);
 const oldUmbreon=html.slice(html.indexOf('id="pick-japan-trip-umbreon-bwp'),html.indexOf('id="pick-japan-trip-pikachu-smp-214'));
 assert.match(oldUmbreon,/Not yet priced/);
 assert.match(oldUmbreon,/Raw guide<\/dt><dd>¥13,800 · £65\.79<\/dd>/);
 const gengar=html.slice(html.indexOf('id="pick-japan-trip-mega-gengar'),html.indexOf('id="pick-japan-trip-mega-dragonite'));
 assert.match(gengar,/Raw guide<\/dt><dd>¥32,800 · £156\.37<\/dd>/);
 assert.match(gengar,/Shop price<\/dt><dd>¥39,800 · £189\.74 · 19 Dec<\/dd>/);
 assert.match(gengar,/CGC Pristine 10<\/dt><dd>\$346 · £265\.89<\/dd>/);
 assert.match(gengar,/Best case<\/dt><dd>£94\.52<\/dd>/);
 assert.match(gengar,/Expected margin<\/dt><dd>£10\.78<\/dd>/);
 const dragonite=html.slice(html.indexOf('id="pick-japan-trip-mega-dragonite'),html.indexOf('id="pick-japan-trip-umbreon-ex'));
 assert.match(dragonite,/M2a · 246\/193 · MEGA Dream ex · SAR · 2025/);
 assert.match(dragonite,/Raw guide<\/dt><dd>¥15,800 · £75\.32<\/dd>/);
 assert.match(dragonite,/Shop price<\/dt><dd>¥17,800 · £84\.86 · 19 Dec<\/dd>/);
 assert.match(dragonite,/Expected margin<\/dt><dd>£1\.95<\/dd>/);
 const umbreon=html.slice(html.indexOf('id="pick-japan-trip-umbreon-ex'),html.indexOf('id="pick-japan-trip-pikachu-ex-m2a'));
 assert.match(umbreon,/SV8a · 217\/187 · Terastal Festival ex · SAR · 2024/);
 assert.match(umbreon,/Raw guide<\/dt><dd>¥45,800 · £218\.34<\/dd>/);
 assert.match(umbreon,/Shop price<\/dt><dd>¥49,800 · £237\.41 · 19 Dec<\/dd>/);
 assert.match(umbreon,/Expected margin<\/dt><dd>-£14\.20<\/dd>/);
 const lucario=html.slice(html.indexOf('id="pick-japan-trip-mega-lucario'),html.indexOf('id="pick-japan-trip-eevee-ex'));
 assert.match(lucario,/PSA 10 \(no Pristine sales\)<\/dt><dd>\$109 · £83\.76<\/dd>/);
 assert.match(lucario,/PSA grading<\/dt><dd>£50<\/dd>/);
 const mewtwo=html.slice(html.indexOf('id="pick-japan-trip-mewtwo-vstar'),html.indexOf('id="pick-japan-trip-yu-nagaba-pikachu'));
 assert.match(mewtwo,/Raw guide<\/dt><dd>¥12,000 · £57\.21<\/dd>/);
 assert.match(mewtwo,/Shop price<\/dt><dd>¥12,800 · £61\.02 · 19 Dec<\/dd>/);
 assert.match(mewtwo,/CGC Pristine 10<\/dt><dd>\$154\.50 · £118\.73<\/dd>/);
 assert.match(mewtwo,/PSA 10<\/dt><dd>\$156\.50 · £120\.26<\/dd>/);
 assert.doesNotMatch(mewtwo,/Raw in pounds/);
 assert.match(mewtwo,/Best case<\/dt><dd>£46\.52<\/dd>/);
 assert.match(mewtwo,/Expected margin<\/dt><dd>£9\.04<\/dd>/);
 const tinkaton=html.slice(html.indexOf('id="pick-japan-trip-tinkaton'),html.indexOf('id="pick-japan-trip-ditto'));
 assert.match(tinkaton,/JAPANESE/);
 assert.match(tinkaton,/Shop price<\/dt><dd>¥4,980 · £23\.74 · 19 Dec<\/dd>/);
 assert.match(tinkaton,/Thin\./);
 const red=html.slice(html.indexOf('id="pick-japan-trip-reds-pikachu'));
 assert.match(red,/class="pill">Watch only</);
 const swablu=html.slice(html.indexOf('id="pick-japan-trip-swablu'),html.indexOf('id="pick-japan-trip-psyduck'));
 assert.match(swablu,/Not yet priced/);
 assert.match(swablu,/PSA 10: no completed sales found\./);
 const quaquaval=html.slice(html.indexOf('id="pick-japan-trip-quaquaval'),html.indexOf('id="pick-japan-trip-tinkaton'));
 assert.match(quaquaval,/PSA grading<\/dt><dd>£50<\/dd>/);
 assert.match(quaquaval,/PSA 10 \(no Pristine sales\)<\/dt><dd>\$50 · £38\.42<\/dd>/);
 for(const id of ['hydreigon','alolan-exeggutor']){
  const row=html.slice(html.indexOf('id="pick-japan-trip-'+id),html.indexOf('id="pick-japan-trip-'+id)+2500);
  assert.match(row,/Not yet priced/);
  assert.match(row,/Shop price<\/dt><dd>¥/);
 }
 assert.doesNotMatch(html,/ceiling|budget|school|buy up to|holdings|receipt|usual raw|goldengem|pokedealfinder|fanaticscollect|pricecharting/i);
 assert.doesNotMatch(html,/assets\/public-targets\/(?!japan-trip-)/);
});

test('Japan Shopping tallies add only priced rows and match the published mix',()=>{
 const trip=datedConfig.japanShoppingTrip,at=Date.parse('2026-12-20T12:00:00Z');
 const alex=japanTally(trip.cards.filter(card=>card.picker==='original'),trip.fx,at);
 const oscar=japanTally(trip.cards.filter(card=>card.picker==='added'),trip.fx,at);
 assert.deepEqual([alex.priced,alex.total,oscar.priced,oscar.total],[36,38,23,26]);
 assert.deepEqual([alex.raw,alex.best,alex.expected],[376441,451292,156881]);
 assert.deepEqual([oscar.raw,oscar.best,oscar.expected],[29742,28643,-2567]);
 assert.equal(alex.top.name,'Pikachu');
 assert.equal(alex.top.number,'114/SM-P');
 assert.equal(oscar.top.name,'Tinkaton ex');
 const mewtwo=trip.cards.find(card=>card.id==='japan-trip-mewtwo-vstar-s12a-221');
 const scene=japanScenario(mewtwo,trip.fx,at);
 assert.equal(scene.expected,expectedMarginMinor(scene.ten,scene.psa10,scene.raw,1500));
 for(const card of trip.cards){
  const s=japanScenario(card,trip.fx,at);
  if(!s)continue;
  assert.equal(s.best,s.ten-s.raw-s.fee,card.id);
 }
 const stale=japanScenario({...mewtwo,raw:{...mewtwo.raw,observedOn:'2026-11-20'}},trip.fx,at);
 assert.equal(stale,null);
});

test('raw prices older than 14 days are hidden on English, Japanese and Japan Shopping List pages',()=>{
 const at=Date.parse('2026-12-06T12:00:00Z');
 const ja=datedConfig.review.psaUpside.filter(card=>card.language==='ja'&&card.kind!=='watch');
 assert.equal(ja.length,10);
 for(const card of ja){
  assert.equal(card.checkedAt,'2026-12-06',card.id);
  assert.equal(isFreshRaw(card,at),true,card.id);
  assert.match(card.rawUrl,/^https:\/\/yuyu-tei\.jp\/sell\/poc\/card\//,card.id);
 }
 const wartortle=ja.find(card=>card.id==='wartortle-sv2a-171-ja');
 assert.equal(isFreshRaw({...wartortle,checkedAt:'2026-11-06'},Date.parse('2026-11-20T12:00:00Z')),true);
 assert.equal(isFreshRaw({...wartortle,checkedAt:'2026-11-06'},Date.parse('2026-11-21T12:00:00Z')),false);
 assert.equal(isFreshRaw({...wartortle,checkedAt:'2026-11-06'},at),false);
 const en=datedConfig.review.psaUpside.filter(card=>card.language==='en'&&card.kind!=='watch');
 assert.equal(en.length,15);
 for(const card of en) assert.equal(isFreshRaw(card,at),true,card.id);
 assert.equal(isFreshEnglishRaw(en[0],at),true);
 const watches=datedConfig.review.psaUpside.filter(card=>card.kind==='watch');
 assert.ok(watches.length>0);
 for(const card of watches) assert.equal(isFreshRaw(card,at),false,card.id);
 assert.equal(isFreshShoppingTrip(datedConfig.japanShoppingTrip,at),true);
 assert.equal(isFreshShoppingTrip(datedConfig.japanShoppingTrip,Date.parse('2027-01-03T12:00:00Z')),true);
 assert.equal(isFreshShoppingTrip(datedConfig.japanShoppingTrip,Date.parse('2027-01-04T12:00:00Z')),false);
 assert.equal(isFreshShoppingTrip({checkedAt:'2026-11-01'},at),false);
 assert.equal(isFreshShoppingTrip(null,at),false);
});

test('Future Grails tab lists 33 English cards with PSA 10 pop, gem rate and eBay links',()=>{
 const fs=require('node:fs');
 const path=require('node:path');
 const root=path.join(__dirname,'..');
 const roster=require('../future-grails.json');
 assert.equal(roster.cards.length,33);
 assert.equal(roster.priceSource,'PriceCharting');
 assert.equal(roster.priceCheckedAt,'2026-12-23');
 assert.equal(roster.popSource,'PSA Population Report');
 assert.equal(roster.popUpdatedAt,'2026-12-22');
 assert.equal(roster.defaultSort,'gemRateAsc');
 assert.match(roster.summary,/Low-Gem English Future Grails/);
 assert.match(roster.summary,/33 verified English cards/);
 const names=roster.cards.map(card=>card.name);
 assert.deepEqual(names,['Armarouge','Greavard','Scizor','Slowpoke','Riolu','Ralts','Maushold','Drowzee','Charizard VSTAR','Charizard VMAX','Charizard V','Tyranitar','Marill','Magikarp','Ninetales','Raichu','Gloom','Cleffa','Kirlia','Larvitar','Pidgeotto','Pikachu','Lechonk','Charmander','Charmander','Pikachu','Snorlax','Psyduck','Poliwhirl','Groudon','Gastly','Mimikyu','Mimikyu V']);
 assert.equal(new Set(roster.cards.map(card=>card.id)).size,33);
 for(const card of roster.cards){
  assert.equal(card.language,'en',card.id);
  assert.match(card.image,/^assets\/public-targets\/future-grail-[a-z0-9-]+-en\.webp$/);
  assert.equal(fs.existsSync(path.join(root,card.image)),true,card.image);
  assert.equal(typeof card.psa10Pop,'number');
  assert.equal(typeof card.gradedPop,'number');
  assert.equal(typeof card.gemRate,'number');
  assert.ok(card.gemRate>0 && card.gemRate<60,card.id);
  assert.ok(card.psa10Pop>0 && card.psa10Pop<=card.gradedPop,card.id);
  assert.equal(Number((card.psa10Usd/card.rawUsd).toFixed(1)),card.multiplier,card.id);
 }
 const armarouge=roster.cards[0];
 assert.equal(armarouge.psa10Pop,319);
 assert.equal(armarouge.gradedPop,4199);
 assert.equal(armarouge.gemRate,7.6);
 assert.equal(armarouge.rawUsd,13);
 assert.equal(armarouge.psa10Usd,699.11);
 const htmlPath=path.join(root,'dist','undervalued-future-grails.html');
 if(fs.existsSync(htmlPath)){
  const html=fs.readFileSync(htmlPath,'utf8');
  assert.match(html,/Future Grails/);
  assert.match(html,/English PSA 10 Pop/);
  assert.match(html,/English Gem Rate/);
  assert.match(html,/319 \/ 4,199 graded/);
  assert.match(html,/7\.6%/);
  assert.match(html,/PriceCharting \(checked 23 Dec 2026\)/);
  assert.match(html,/PSA Population Report \(updated 22 Dec 2026\)/);
  assert.match(html,/aria-current="page" href="undervalued-future-grails\.html">Future Grails/);
  assert.equal((html.match(/class="public-target future-grail"/g)||[]).length,33);
  assert.equal((html.match(/Find Raw on eBay/g)||[]).length,33);
  assert.equal((html.match(/Find PSA 10 on eBay/g)||[]).length,33);
  assert.match(html,/campid=5339239680/);
  assert.match(html,/customid=uvfg-raw/);
  assert.match(html,/customid=uvfg-psa10/);
  assert.match(html,/Affiliate link/);
  assert.match(html,/33 English cards/);
  assert.match(html,/Larvitar/);
  assert.match(html,/Gastly/);
  assert.match(html,/33\.6%/);
  assert.match(html,/Mimikyu V/);
  assert.match(html,/160\/091/);
  assert.match(html,/148\/163/);
  assert.match(html,/58\.9%/);
  assert.match(html,/36\.9%/);
  assert.doesNotMatch(html,/pokeinvest|ceiling|budget|\boscar\b|school|buy up to|holdings|receipt|usual raw/i);
  for(const page of ['undervalued.html','undervalued-japanese.html','undervalued-japan-shopping.html']){
   const other=fs.readFileSync(path.join(root,'dist',page),'utf8');
   assert.match(other,/undervalued-future-grails\.html/);
   assert.match(other,/>Future Grails</);
  }
 }
 assert.doesNotMatch(JSON.stringify(roster),/pokeinvest|ceiling|budget|\boscar\b|school|buy up to|holdings|receipt|usual raw/i);
});
