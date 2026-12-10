const {test}=require('node:test');
const assert=require('node:assert/strict');
const {validateConfig,validateFeed,upsideCard,watchCard,referenceBlock,japanSection,japanScenario,scenarioFor,isFreshRaw,isFreshEnglishRaw,isFreshShoppingTrip,expectedMarginMinor,psaGradingMinor,convertMinor,PSA_VALUE_MAX_USD,JAPAN_SHOPPING_TRIP_HEADING}=require('../public-targets.js');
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
 withClock(Date.parse('2026-12-06T12:00:00Z'),()=>{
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
 assert.match(site,/'English'/);
 assert.match(site,/'Japanese'/);
 assert.match(site,/'Japan Shopping List'/);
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
 withClock(Date.parse('2026-12-06T12:00:00Z'),()=>{
  assert.throws(()=>validateConfig({...datedConfig,review:{...datedConfig.review,psaUpside:datedConfig.review.psaUpside.map(card=>card.id===broken.id?broken:card)}}));
 });
});

test('Japan Shopping Trip List stays public-safe and uses the heading constant',()=>{
 const trip=datedConfig.japanShoppingTrip;
 assert.equal(trip.cards.length,36);
 assert.deepEqual(trip.cards.slice(0,10).map(card=>card.name),[
  'Mewtwo VSTAR','Yu Nagaba Pikachu',"Hiroshima's Pikachu",'Yu Nagaba Umbreon',"Tohoku's Pikachu",
  "Fukuoka's Pikachu",'Charizard VSTAR','Yu Nagaba Sylveon','Detective Pikachu & Growlithe',"Red's Pikachu"
 ]);
 const html=japanSection(trip,datedConfig.fx);
 assert.match(html,/<h2 id="japan-trip-title">Japan Shopping Trip List<\/h2>/);
 assert.equal(JAPAN_SHOPPING_TRIP_HEADING,'Japan Shopping Trip List');
 assert.match(html,/Research watch for Japanese and English printings\. Prices are guides, not offers; a real copy&#39;s condition decides any deal\. Reference sales via Courtyard, checked 30 Nov 2026\. Cards added 10 Dec 2026 are not yet priced\./);
 assert.match(html,/data-reference-checked="2026-11-30"/);
 const mewtwo=html.slice(html.indexOf('id="pick-japan-trip-mewtwo'),html.indexOf('id="pick-japan-trip-yu-nagaba-pikachu'));
 assert.match(mewtwo,/class="target-upside-figures"/);
 assert.match(mewtwo,/Raw guide<\/dt><dd>¥12,000<\/dd>/);
 assert.match(mewtwo,/Approx\. in pounds<\/dt><dd>£57\.32<\/dd>/);
 assert.match(mewtwo,/CGC grading<\/dt><dd>£15\.00<\/dd>/);
 assert.match(mewtwo,/CGC Pristine 10<\/dt><dd>\$159\.50<\/dd>/);
 assert.match(mewtwo,/class="target-profit"><dt>Best case<\/dt><dd>£49\.23<\/dd>/);
 assert.match(mewtwo,/target-expected"><dt>Expected margin<\/dt><dd>£10\.78<\/dd>/);
 assert.match(mewtwo,/about £121\.55/);
 assert.match(mewtwo,/PSA 10 now: \$163 median, 9 sales to 27 Nov 2026\./);
 assert.match(mewtwo,/Courtyard CGC Pristine 10<\/a>/);
 const detective=html.slice(html.indexOf('id="pick-japan-trip-detective'),html.indexOf('id="pick-japan-trip-reds'));
 assert.match(detective,/class="pill yellow">Stretch alert</);
 assert.match(detective,/Stretch alert<\/dt><dd>¥24,000<\/dd>/);
 assert.match(detective,/Approx\. in pounds<\/dt><dd>£114\.65<\/dd>/);
 assert.match(detective,/CGC Pristine 10<\/dt><dd>\$280<\/dd>/);
 assert.match(detective,/Best case<\/dt><dd>£83\.73<\/dd>/);
 assert.match(detective,/Expected margin<\/dt><dd>£18\.44<\/dd>/);
 assert.match(detective,/about £213\.38/);
 assert.match(detective,/Japan A-condition raw median ¥25,800 from 55 sales in November \(Alex&#39;s PDF benchmark\)/);
 const red=html.slice(html.indexOf('id="pick-japan-trip-reds-pikachu'));
 assert.match(red,/class="pill">Watch only</);
 assert.match(red,/Watch only: no raw guide set/);
 assert.match(red,/Japan A-condition raw median ¥95,000 from 5 sales in November \(Alex&#39;s PDF benchmark\)/);
 assert.match(red,/PSA 10 now: \$950 median, 9 sales to 26 Nov 2026\./);
 assert.match(red,/CGC Pristine 10<\/dt><dd>\$1,000<\/dd>/);
 assert.match(red,/Approx\. in pounds<\/dt><dd>£762\.08<\/dd>/);
 assert.doesNotMatch(red,/leaving|Japan shop raw guide|Est\. margin/);
 assert.doesNotMatch(mewtwo.split('<details>')[0],/Courtyard/);
 assert.doesNotMatch(html,/ceiling|budget|\bOscar\b|school|buy up to|holdings|receipt|usual raw|goldengem|pokedealfinder|fanaticscollect/i);
 assert.doesNotMatch(html,/assets\/public-targets\/(?!japan-trip-)/);
});

test('English headlines use the sales median, TCGCSV raw, and the $500 PSA Value cap',()=>{
 const fx=datedConfig.fx;
 const charizard=datedConfig.review.psaUpside.find(card=>card.id==='charizard-ex-sv03-215-en');
 const html=upsideCard(charizard,charizard.checkedAt||'2026-11-06',fx);
 assert.match(html,/PSA 10 \(10-sale median\)/);
 assert.match(html,/Raw \(TCGCSV market\)/);
 assert.match(html,/Raw price 30 Nov 2026 \(TCGCSV marketPrice\)/);
 const scene=scenarioFor(charizard,fx);
 assert.equal(scene.psa10Kind,'median');
 assert.equal(scene.rawSource,'tcgcsv');
 assert.equal(scene.feeMinor,5000);
 assert.equal(psaGradingMinor(50000),5000);
 assert.equal(psaGradingMinor(50001),6500);
 assert.equal(isFreshEnglishRaw(charizard,Date.parse('2026-12-05T12:00:00Z')),true);
 const stale={...charizard,reference:{...charizard.reference,checkedAt:'2026-11-01',rawGuide:{...charizard.reference.rawGuide,observedOn:'2026-11-01'}}};
 assert.equal(isFreshEnglishRaw(stale,Date.parse('2026-12-05T12:00:00Z')),false);
});

test('Japan Shopping expected margins match the published mix to the nearest pound',()=>{
 const fx=datedConfig.fx;
 const checks={
  'Yu Nagaba Pikachu':38,"Tohoku's Pikachu":32,"Hiroshima's Pikachu":25,'Yu Nagaba Umbreon':24,'Yu Nagaba Sylveon':23,
  'Detective Pikachu & Growlithe':19,'Charizard VSTAR':18,"Fukuoka's Pikachu":11,'Mewtwo VSTAR':11
 };
 let expected=0,spent=0;
 for(const card of datedConfig.japanShoppingTrip.cards){
  const scene=japanScenario(card,fx);
  if(!scene)continue;
  expected+=scene.expected;
  spent+=scene.raw+scene.fee;
  assert.ok(Math.abs(scene.expected/100-checks[card.name])<1,card.name+' '+scene.expected/100);
 }
 assert.ok(Math.abs(expected/100-200)<2,'total expected');
 assert.ok(Math.abs(spent/100-720)<5,'total spent');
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
 assert.equal(isFreshShoppingTrip(datedConfig.japanShoppingTrip,Date.parse('2026-12-14T12:00:00Z')),true);
 assert.equal(isFreshShoppingTrip(datedConfig.japanShoppingTrip,Date.parse('2026-12-15T12:00:00Z')),false);
 assert.equal(isFreshShoppingTrip({checkedAt:'2026-11-01'},at),false);
 assert.equal(isFreshShoppingTrip(null,at),false);
});
