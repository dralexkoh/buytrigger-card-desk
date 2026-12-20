/* Public, reviewed card projections only. Never load an owner export here. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.BTPublicTargets=api;})(typeof window==='undefined'?globalThis:window,function(){
'use strict';
const APPROVED_ENDPOINT='https://ukblxmvsqihnnyysvxes.supabase.co/functions/v1/public-card-targets';
const REFRESH_SECONDS=300;
const MAX_EVIDENCE_AGE=7*86400_000;
const SOURCE_URLS={
 rawUrl:/^https:\/\/(?:www\.ebay\.co\.uk\/itm\/[0-9]{12}|(?:elite-tcg\.co\.uk|lockett-labs\.com|magicmadhouse\.co\.uk|totalcards\.net|tradezardz\.co\.uk|www\.nmdcollectables\.co\.uk)\/[a-zA-Z0-9/_.-]+(?:\?sku=[A-Za-z0-9-]{1,48})?|yuyu-tei\.jp\/sell\/poc\/card\/[a-z0-9-]+\/[0-9]{4,8})$/,
 gradingUrl:/^https:\/\/thesubcenter\.co\.uk\/product\/psa-(value|standard)\/$/,
 saleUrl:/^https:\/\/www\.ebay\.co\.uk\/itm\/[0-9]{12}(?:\?nordt=true)?$/,
 imageSourceUrl:/^https:\/\/(?:assets\.pokemon\.com|assets\.tcgdex\.net|www\.pokemon-card\.com)\/[a-zA-Z0-9/_.-]+\.(?:jpg|png|webp)$/
};
// One-line rename if Alex later confirms a different public heading.
const JAPAN_SHOPPING_TRIP_HEADING='Japan Shopping Trip List';
const COURTYARD_URL=/^https:\/\/courtyard\.io\/prices\/[a-z0-9/-]{1,240}$/;
const TCGCSV_URL=/^https:\/\/tcgcsv\.com\/tcgplayer\/3\/[0-9]{1,9}\/prices$/;
const OFFICIAL_CARD_URL=/^https:\/\/www\.pokemon-card\.com\/card-search\/details\.php\/card\/[0-9]{1,8}$/;
const USD_TEXT=/^\d{1,6}(?:\.\d{2})?$/;
const GBP_TEXT=/^\d{1,6}\.\d{2}$/;
const YEN_TEXT=/^\d{1,7}$/;
const PRIVATE_COPY=/(ceiling|budget|\boscar\b|school|buy up to|holdings|receipt|usual raw)/i;
const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function money(minor,currency='GBP'){
 if(minor===null)return '—';
 if(currency==='JPY')return new Intl.NumberFormat('ja-JP',{style:'currency',currency:'JPY',minimumFractionDigits:0,maximumFractionDigits:0}).format(minor).replaceAll('￥','¥');
 if(currency==='USD')return new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:minor%100?2:0}).format(minor/100).replace('$','US$');
 return new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP',maximumFractionDigits:minor%100?2:0}).format(minor/100);
}
const date=x=>new Date(x).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const object=x=>x&&typeof x==='object'&&!Array.isArray(x);
const exactKeys=(x,keys)=>object(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const calendarDay=x=>typeof x==='string'&&/^\d{4}-\d\d-\d\d$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString().slice(0,10)===x;
const timestamp=x=>typeof x==='string'&&/^\d{4}-\d\d-\d\dT(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d{1,6})?(Z|[+-]\d\d:\d\d)$/.test(x)&&calendarDay(x.slice(0,10))&&Number.isFinite(Date.parse(x));
const printingKey=c=>JSON.stringify([c.set,c.number,c.printing].map(value=>value.trim().toLowerCase()));
function validateConfig(c){
 const fields=['schemaVersion','enabled','endpoint'];if(c?.review!==undefined)fields.push('review');if(c?.fx!==undefined)fields.push('fx');if(c?.japanShoppingTrip!==undefined)fields.push('japanShoppingTrip');
 if(!exactKeys(c,fields)||c.schemaVersion!==1||typeof c.enabled!=='boolean'||(c.enabled?c.endpoint!==APPROVED_ENDPOINT:c.endpoint!==null))throw Error('Invalid public feed setup');
 if(c.fx!==undefined&&!validFx(c.fx))throw Error('Invalid exchange rates');
 if(c.japanShoppingTrip!==undefined&&!validJapanTrip(c.japanShoppingTrip))throw Error('Invalid Japan shopping trip');
 if(c.review!==undefined){
  const r=c.review,d=r?.checkedAt;
  const keys=['checkedAt','listingsChecked'];
  if(r?.findings!==undefined)keys.push('findings');
  if(r?.psaUpside!==undefined)keys.push('psaUpside');
  if(!exactKeys(r,keys)||!calendarDay(d)||Date.parse(d)>Date.now()||!exactKeys(r.listingsChecked,['en','ja'])||Object.values(r.listingsChecked).some(n=>!Number.isSafeInteger(n)||n<1||n>500))throw Error('Invalid dated review');
  if(r.findings!==undefined&&(!exactKeys(r.findings,['en','ja'])||Object.values(r.findings).some(lines=>
   !Array.isArray(lines)||lines.length<1||lines.length>3||lines.some(line=>typeof line!=='string'||!line.trim()||line.length>280)
  )))throw Error('Invalid review findings');
  if(r.psaUpside!==undefined&&(!Array.isArray(r.psaUpside)||r.psaUpside.length>100||
   !r.psaUpside.every(card=>validUpside(card,d))||new Set(r.psaUpside.map(card=>card.id)).size!==r.psaUpside.length
  ))throw Error('Invalid PSA upside examples');
  const valueFees=(r.psaUpside??[]).filter(card=>card.kind!=='watch'&&(card.gradingTier??'Value')==='Value').map(card=>card.gradingMinor);
  if((r.psaUpside??[]).some(card=>card.kind==='watch')&&(!c.fx||!valueFees.length||valueFees.some(fee=>fee!==c.fx.gradingMinor)))throw Error('Invalid exchange rates');
 }
 return c;
}
function validLegacyUpside(c,reviewDay,now=Date.now()){
 const live=reviewDay===null;
 const fields=['id','name','set','number','printing','language','image','rawMinor','gradingMinor','psa10Minor','returnPostageFromMinor','soldOn','rawUrl','gradingUrl','saleUrl','imageSourceUrl'];
 if(live||c?.gradingTier!==undefined)fields.push('gradingTier');
 if(live||c?.checkedAt!==undefined)fields.push('checkedAt');
 if(c?.reference!==undefined)fields.push('reference');
 if(live)fields.push('validUntil');
 if(!exactKeys(c,fields)||!['en','ja'].includes(c.language)||typeof c.id!=='string'||!/^[a-z0-9-]{1,100}$/.test(c.id))return false;
 if(c.gradingTier!==undefined&&!['Value','Standard'].includes(c.gradingTier))return false;
 if(!['name','set','number','printing'].every(k=>typeof c[k]==='string'&&c[k].trim()&&c[k].length<=120))return false;
 if(typeof c.image!=='string'||!/^assets\/public-targets\/[a-z0-9_-]+\.(jpg|png|webp)$/.test(c.image))return false;
 if(!['rawMinor','gradingMinor','psa10Minor','returnPostageFromMinor'].every(k=>Number.isSafeInteger(c[k])&&c[k]>0&&c[k]<=100_000_000))return false;
 const checkedAt=c.checkedAt===undefined?reviewDay:c.checkedAt;
 if(live){
  const checked=Date.parse(checkedAt),expires=Date.parse(c.validUntil);
  if(!timestamp(checkedAt)||!timestamp(c.validUntil)||checked>now||expires<=now||expires-checked>MAX_EVIDENCE_AGE)return false;
 }else if(!calendarDay(checkedAt)||Date.parse(checkedAt)>now)return false;
 const checkedDay=new Date(checkedAt).toISOString().slice(0,10);
 if(!calendarDay(c.soldOn)||c.soldOn>checkedDay)return false;
 if(!Object.entries(SOURCE_URLS).every(([key,pattern])=>typeof c[key]==='string'&&c[key].length<=500&&pattern.test(c[key])))return false;
 if(c.reference!==undefined&&!validReference(c.reference,now))return false;
 return c.gradingUrl.endsWith('/psa-'+(c.gradingTier??'Value').toLowerCase()+'/')&&c.rawUrl!==c.saleUrl.split('?')[0];
}
const EXT_KEYS=['kind','currency','market','grading','liquidity'];
const RATE_TEXT=/^\d{1,6}\.\d{1,6}$/;
function validFx(fx){
 if(!exactKeys(fx,['source','sourceUrl','usdSourceUrl','observedOn','gradingMinor','gradingCurrency','pairs']))return false;
 if(typeof fx.source!=='string'||!fx.source.trim()||fx.source.length>160||DENIED.test(fx.source)||fx.gradingCurrency!=='GBP')return false;
 if(!Number.isSafeInteger(fx.gradingMinor)||fx.gradingMinor<1||fx.gradingMinor>100_000_000)return false;
 if(!calendarDay(fx.observedOn)||Date.parse(fx.observedOn)>Date.now())return false;
 for(const url of [fx.sourceUrl,fx.usdSourceUrl])if(typeof url!=='string'||url.length>500||!/^https:\/\/[A-Za-z0-9.-]+\/[^\s"<>]*$/.test(url)||DENIED.test(url))return false;
 if(!exactKeys(fx.pairs,['GBPUSD','GBPJPY','USDJPY']))return false;
 return Object.values(fx.pairs).every(rate=>typeof rate==='string'&&RATE_TEXT.test(rate)&&Number(rate)>0);
}
function minorUnit(currency){return currency==='JPY'?1:100;}
function rateParts(text){
 if(typeof text!=='string'||!RATE_TEXT.test(text))return null;
 const [whole,frac]=text.split('.');
 const scale=10**frac.length;
 const numer=Number(whole)*scale+Number(frac);
 return Number.isSafeInteger(numer)&&numer>0?{numer,scale}:null;
}
function convertMinor(amountMinor,from,to,pairs){
 if(!Number.isSafeInteger(amountMinor)||!pairs)return null;
 if(from===to)return amountMinor;
 const fromUnit=minorUnit(from),toUnit=minorUnit(to);
 const direct=rateParts(pairs[from+to]),inverse=rateParts(pairs[to+from]);
 const numer=direct?amountMinor*direct.numer*toUnit:inverse?amountMinor*inverse.scale*toUnit:null;
 const denom=direct?fromUnit*direct.scale:inverse?fromUnit*inverse.numer:null;
 if(numer===null||!Number.isSafeInteger(numer)||!Number.isSafeInteger(denom)||denom<=0)return null;
 return Math.round(numer/denom);
}
// PSA Value max insured value is $500: https://www.psacard.com/services/pricing (checked 5 Dec 2026).
const PSA_VALUE_MAX_USD=500;
const PSA_VALUE_FEE_MINOR=5000;
const PSA_STANDARD_FEE_MINOR=6500;
const CGC_FEE_MINOR=1500;
const RAW_MAX_AGE_DAYS=14;
function usdStringToMinor(text){
 if(typeof text!=='string'||!USD_TEXT.test(text))return null;
 const [whole,frac='00']=text.split('.');
 const cents=Number(whole)*100+Number((frac+'00').slice(0,2));
 return Number.isSafeInteger(cents)&&cents>0?cents:null;
}
function gbpStringToMinor(text){
 if(typeof text!=='string'||!GBP_TEXT.test(text))return null;
 const [whole,frac]=text.split('.');
 return Number(whole)*100+Number(frac);
}
function daysOld(day,now=Date.now()){
 if(!calendarDay(day))return Number.POSITIVE_INFINITY;
 return Math.floor((now-Date.parse(day+'T00:00:00Z'))/86400000);
}
function psaGradingMinor(psa10UsdMinor){
 if(!Number.isSafeInteger(psa10UsdMinor))return PSA_VALUE_FEE_MINOR;
 return psa10UsdMinor>PSA_VALUE_MAX_USD*100?PSA_STANDARD_FEE_MINOR:PSA_VALUE_FEE_MINOR;
}
function expectedValueMinor(pristineMinor,psa10Minor,rawMinor){
 const gem=Math.round(0.4*psa10Minor);
 return Math.round(0.45*pristineMinor+0.4*gem+0.15*rawMinor);
}
function expectedMarginMinor(pristineMinor,psa10Minor,rawMinor,feeMinor){
 return expectedValueMinor(pristineMinor,psa10Minor,rawMinor)-(rawMinor+feeMinor);
}
function rawObservedOn(c){
 if(!c)return null;
 const rawGuide=c.reference?.rawGuide;
 if(rawGuide)return rawGuide.observedOn||c.reference?.checkedAt||c.checkedAt||null;
 const marketRaw=c.market&&(c.market.rawAsk||c.market.rawGuide);
 if(marketRaw?.observedOn)return marketRaw.observedOn;
 return c.checkedAt||null;
}
function isFreshRaw(c,now=Date.now()){
 if(!c)return false;
 const rawGuide=c.reference?.rawGuide;
 if(c.language==='en'&&c.kind!=='watch'&&!rawGuide)return false;
 const rawDay=rawObservedOn(c);
 if(!rawDay)return false;
 return daysOld(rawDay,now)<=RAW_MAX_AGE_DAYS;
}
function isFreshEnglishRaw(c,now=Date.now()){return isFreshRaw(c,now);}
function isFreshShoppingTrip(trip,now=Date.now()){
 if(!trip||!calendarDay(trip.checkedAt))return false;
 return daysOld(trip.checkedAt,now)<=RAW_MAX_AGE_DAYS;
}
function scenarioFor(c,fx,now=Date.now()){
 if(!c||c.kind==='watch')return null;
 const ref=c.reference;
 let rawMinor=c.rawMinor,rawDate=c.checkedAt||null,rawSource='listing';
 if(c.language==='en'&&ref?.rawGuide){
  const rawDay=ref.rawGuide.observedOn||ref.checkedAt;
  const usd=usdStringToMinor(ref.rawGuide.usd);
  const converted=usd&&fx?convertMinor(usd,'USD','GBP',fx.pairs):null;
  if(converted===null||!rawDay)return null;
  rawMinor=converted;
  rawDate=rawDay;
  rawSource='tcgcsv';
 }
 const medianUsd=ref?.psa10?usdStringToMinor(ref.psa10.medianUsd):null;
 const psa10Usd=medianUsd??(fx?convertMinor(c.psa10Minor,'GBP','USD',fx.pairs):null);
 const feeMinor=psaGradingMinor(psa10Usd);
 const feeTier=feeMinor===PSA_STANDARD_FEE_MINOR?'Standard':'Value';
 let psa10Minor=c.psa10Minor,psa10Kind='sale',psa10Date=c.soldOn,psa10Sales=null;
 if(medianUsd&&fx){
  const converted=convertMinor(medianUsd,'USD','GBP',fx.pairs);
  if(converted!==null){
   psa10Minor=converted;
   psa10Kind='median';
   psa10Date=ref.psa10.lastSale;
   psa10Sales=ref.psa10.sales;
  }
 }
 const cgcMinor=ref?.cgcPristine10?.status==='ok'?gbpStringToMinor(ref.cgcPristine10.medianGbp):null;
 const hasCgc=cgcMinor!==null;
 const pristineMinor=hasCgc?cgcMinor:psa10Minor;
 return {rawMinor,rawDate,rawSource,psa10Minor,psa10Kind,psa10Date,psa10Sales,psa10Usd,feeMinor,feeTier,pristineMinor,usedPsaForTen:!hasCgc,hasCgc,bestCase:psa10Minor-rawMinor-feeMinor,expected:expectedMarginMinor(pristineMinor,psa10Minor,rawMinor,feeMinor)};
}
function marginNote(scene,yen){
 const ten=yen?'Best case assumes a PSA 10.':'Best case assumes a PSA 10.';
 const mix=' Expected margin uses a 45% Pristine / 40% Gem Mint / 15% raw mix, where Gem Mint is 40% of the PSA 10 price and a 9 is treated as raw.';
 const fallback=scene.usedPsaForTen?' Where no CGC Pristine 10 price is available, Expected margin uses the PSA 10 figure as the 10 outcome.':'';
 return ten+mix+fallback+' That mix is an assumption. Neither figure includes postage or selling fees.';
}
const DENIED=/(pokeinvest|pokemonpricetracker|pokemon price tracker|pokemon-price-tracker)/i;
const HTTPS_URL=/^https:\/\/[A-Za-z0-9.-]+\/[^\s"<>]*$/;
const PSA_URL=/^https:\/\/www\.psacard\.com\/[A-Za-z0-9/_.?=&%-]+$/;
const MARKET_KEYS=['rawGuide','rawAsk','psa10Guide','psa10Median30d'];
const GRADING_KEYS=['gemRatePct','psa10Pop','totalGraded'];
const LIQUIDITY_KEYS=['rawSold30d','psa10Sold30d'];
function sourceAllowed(s){return typeof s==='string'&&!DENIED.test(s);}
function sourceText(s){return sourceAllowed(s)&&s.trim().length>=1&&s.trim().length<=160;}
function positiveMinor(n){return Number.isSafeInteger(n)&&n>=1&&n<=999999999;}
function wholeDigits(n,max){return Number.isSafeInteger(n)&&n>=0&&String(n).length<=max;}
function allowedKeys(x,keys){return object(x)&&Object.keys(x).every(k=>keys.includes(k));}
function evidenceOk(v,block,checkedDay){
 if(!object(v))return false;
 if(block==='market'){
  if(!exactKeys(v,['amountMinor','currency','type','source','sourceUrl','observedOn','confidence']))return false;
  if(!positiveMinor(v.amountMinor)||!['GBP','USD','JPY'].includes(v.currency)||!['guide','ask','bid','sale','median'].includes(v.type)||!['high','medium','low'].includes(v.confidence))return false;
 }else if(block==='grading'){
  if(!exactKeys(v,['value','source','sourceUrl','observedOn']))return false;
  if(typeof v.value!=='number'||!Number.isFinite(v.value)||v.value<0||typeof v.sourceUrl!=='string'||!PSA_URL.test(v.sourceUrl))return false;
 }else if(block==='liquidity'){
  if(!exactKeys(v,['value','source','observedOn','floor']))return false;
  if(!wholeDigits(v.value,7)||typeof v.floor!=='boolean')return false;
 }else return false;
 if(!sourceText(v.source))return false;
 if(Object.hasOwn(v,'sourceUrl')&&(typeof v.sourceUrl!=='string'||v.sourceUrl.length>500||!HTTPS_URL.test(v.sourceUrl)||!sourceAllowed(v.sourceUrl)))return false;
 return calendarDay(v.observedOn)&&v.observedOn<=checkedDay;
}
function blocksOk(d,checkedDay){
 if(Object.hasOwn(d,'market')){
  const market=d.market;
  if(!object(market)||!Object.keys(market).length||!allowedKeys(market,MARKET_KEYS))return false;
  for(const value of Object.values(market)) if(!evidenceOk(value,'market',checkedDay))return false;
 }
 if(Object.hasOwn(d,'grading')){
  const grading=d.grading;
  if(!object(grading)||!allowedKeys(grading,GRADING_KEYS))return false;
  for(const [key,value] of Object.entries(grading)){
   if(value===null)continue;
   if(!evidenceOk(value,'grading',checkedDay))return false;
   if(key==='gemRatePct'&&value.value>100)return false;
   if((key==='psa10Pop'||key==='totalGraded')&&!wholeDigits(value.value,9))return false;
  }
 }
 if(Object.hasOwn(d,'liquidity')){
  const liquidity=d.liquidity;
  if(!object(liquidity)||!allowedKeys(liquidity,LIQUIDITY_KEYS))return false;
  for(const value of Object.values(liquidity)){
   if(value===null)continue;
   if(!evidenceOk(value,'liquidity',checkedDay))return false;
  }
 }
 return true;
}
function blockCheckedDay(c,reviewDay){
 const value=c.checkedAt===undefined?reviewDay:c.checkedAt;
 if(timestamp(value))return new Date(value).toISOString().slice(0,10);
 if(reviewDay!==null&&calendarDay(value))return value;
 return null;
}
function validUpside(c,reviewDay,now=Date.now()){
 if(!object(c)||!EXT_KEYS.some(k=>Object.hasOwn(c,k)))return validLegacyUpside(c,reviewDay,now);
 if(Object.hasOwn(c,'kind')&&typeof c.kind!=='string')return false;
 if(Object.hasOwn(c,'currency')&&c.currency!=null&&!['GBP','USD','JPY'].includes(c.currency))return false;
 const kind=typeof c.kind==='string'?c.kind:'upside';
 if(kind==='upside'){
  if((c.currency??'GBP')!=='GBP')return false;
  if(['market','grading','liquidity'].some(k=>Object.hasOwn(c,k))){
   const day=blockCheckedDay(c,reviewDay);
   if(!day||!blocksOk(c,day))return false;
  }
  const legacy={};
  for(const [key,value] of Object.entries(c)) if(!EXT_KEYS.includes(key))legacy[key]=value;
  return validLegacyUpside(legacy,reviewDay,now);
 }
 return kind==='watch'&&validWatch(c,reviewDay,now);
}
function validWatch(c,reviewDay,now){
 const live=reviewDay===null;
 const fields=['id','name','set','number','printing','language','image','imageSourceUrl','checkedAt','kind','market'];
 if(live)fields.push('validUntil');
 for(const key of ['currency','grading','liquidity']) if(Object.hasOwn(c,key))fields.push(key);
 if(!exactKeys(c,fields)||c.kind!=='watch'||!['en','ja'].includes(c.language)||typeof c.id!=='string'||!/^[a-z0-9-]{1,100}$/.test(c.id))return false;
 if(!['name','set','number','printing'].every(k=>typeof c[k]==='string'&&c[k].trim()&&c[k].length<=120))return false;
 if(typeof c.image!=='string'||!/^assets\/public-targets\/[a-z0-9_-]+\.(jpg|png|webp)$/.test(c.image))return false;
 if(c.currency!=null&&!['GBP','USD','JPY'].includes(c.currency))return false;
 if(typeof c.imageSourceUrl!=='string'||c.imageSourceUrl.length>500||!SOURCE_URLS.imageSourceUrl.test(c.imageSourceUrl))return false;
 let checkedDay;
 if(live){
  const checked=Date.parse(c.checkedAt),expires=Date.parse(c.validUntil);
  if(!timestamp(c.checkedAt)||!timestamp(c.validUntil)||checked>now||expires<=now||expires-checked>MAX_EVIDENCE_AGE)return false;
  checkedDay=new Date(c.checkedAt).toISOString().slice(0,10);
 }else if(!calendarDay(c.checkedAt)||Date.parse(c.checkedAt)>now)return false;
 else checkedDay=c.checkedAt;
 if(!blocksOk(c,checkedDay))return false;
 const market=c.market;
 return object(market)&&(Object.hasOwn(market,'rawGuide')||Object.hasOwn(market,'rawAsk'))&&(Object.hasOwn(market,'psa10Guide')||Object.hasOwn(market,'psa10Median30d'));
}
function publicCopy(value){return typeof value==='string'&&value.trim()&&value.length<=280&&!PRIVATE_COPY.test(value);}
function dayNotFuture(day,now){return calendarDay(day)&&Date.parse(day)<=now;}
function dayMonth(x){return new Date(x).toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'});}
function usdText(value){
 if(typeof value!=='string'||!USD_TEXT.test(value)||!(Number(value)>0))return null;
 const [whole,frac]=value.split('.');
 const grouped=Number(whole).toLocaleString('en-US');
 return frac?'$'+grouped+'.'+frac:'$'+grouped;
}
function gbpText(value){
 if(typeof value!=='string'||!GBP_TEXT.test(value)||!(Number(value)>0))return null;
 const [whole,frac]=value.split('.');
 return '£'+Number(whole).toLocaleString('en-GB')+'.'+frac;
}
function yenText(value){
 if(typeof value!=='string'||!YEN_TEXT.test(value)||!(Number(value)>0))return null;
 return '¥'+Number(value).toLocaleString('en-GB');
}
function saleCount(n){return validSales(n)?n+' sale'+(n===1?'':'s'):null;}
function validSales(n){return Number.isSafeInteger(n)&&n>=1&&n<=9999;}
function sourceLink(url,label){return `<a href="${esc(url)}">${esc(label)}</a>`;}
function validCourtyard(url){return typeof url==='string'&&url.length<=500&&COURTYARD_URL.test(url);}
function validGradeBlock(v,now,leavingRequired){
 if(!exactKeys(v,['status','medianUsd','medianGbp','sales','lastSale','leavingGbp','sourceUrl'])||!validCourtyard(v.sourceUrl))return false;
 if(v.status==='no_recent_verified_comp')return v.medianUsd===null&&v.medianGbp===null&&v.sales===null&&v.lastSale===null&&v.leavingGbp===null;
 if(v.status!=='ok'||!usdText(v.medianUsd)||!gbpText(v.medianGbp)||!validSales(v.sales)||!dayNotFuture(v.lastSale,now))return false;
 if(leavingRequired)return gbpText(v.leavingGbp)!==null;
 return v.leavingGbp===null||gbpText(v.leavingGbp)!==null;
}
function validPsaNow(v,now){
 return exactKeys(v,['medianUsd','sales','lastSale','sourceUrl'])&&usdText(v.medianUsd)&&validSales(v.sales)&&dayNotFuture(v.lastSale,now)&&validCourtyard(v.sourceUrl);
}
function validReference(r,now=Date.now()){
 if(!exactKeys(r,['checkedAt','psa10','cgcPristine10','rawGuide','note'])||!dayNotFuture(r.checkedAt,now))return false;
 if(r.note!==null&&!publicCopy(r.note))return false;
 if(!validPsaNow(r.psa10,now)||!validGradeBlock(r.cgcPristine10,now,true))return false;
 if(r.cgcPristine10.status==='ok'&&r.cgcPristine10.lastSale>r.checkedAt)return false;
 if(r.psa10.lastSale>r.checkedAt)return false;
 const raw=r.rawGuide;
 if(!object(raw)||!usdText(raw.usd)||typeof raw.sourceUrl!=='string'||raw.sourceUrl.length>500||!TCGCSV_URL.test(raw.sourceUrl))return false;
 if(!Object.keys(raw).every(key=>['usd','sourceUrl','observedOn'].includes(key))||!['usd','sourceUrl'].every(key=>Object.hasOwn(raw,key)))return false;
 if(Object.hasOwn(raw,'observedOn')&&!dayNotFuture(raw.observedOn,now))return false;
 return true;
}
function referenceBlock(c){
 const r=c.reference;
 if(!r)return '';
 const psa=`PSA 10 now: ${usdText(r.psa10.medianUsd)} median, ${saleCount(r.psa10.sales)} to ${date(r.psa10.lastSale)} (${sourceLink(r.psa10.sourceUrl,'Courtyard')})`;
 let cgc;
 if(r.cgcPristine10.status==='no_recent_verified_comp')cgc=`CGC Pristine 10: ${sourceLink(r.cgcPristine10.sourceUrl,'no recent verified comp')}`;
 else{
  const thin=r.cgcPristine10.sales<3?` thin: ${saleCount(r.cgcPristine10.sales)}.`:'';
  cgc=`CGC Pristine 10: ${usdText(r.cgcPristine10.medianUsd)} (≈${gbpText(r.cgcPristine10.medianGbp)}) median, ${saleCount(r.cgcPristine10.sales)} in 90 days, last ${date(r.cgcPristine10.lastSale)}.${thin} With £15 CGC grading, leaves ≈${gbpText(r.cgcPristine10.leavingGbp)} before postage and selling costs. ${sourceLink(r.cgcPristine10.sourceUrl,'Courtyard')}`;
 }
 const raw=`Raw guide today: ${usdText(r.rawGuide.usd)} (TCGplayer market via ${sourceLink(r.rawGuide.sourceUrl,'TCGCSV')}, ${dayMonth(r.rawGuide.observedOn||r.checkedAt)})`;
 const note=r.note?`<p>${esc(r.note)}</p>`:'';
 return `<div class="target-reference"><p>${psa}</p><p>${cgc}</p><p>${raw}</p>${note}</div>`;
}
function textRow(label,value,profit,extraClass){
 const cls=[profit?'target-profit':'',extraClass||''].filter(Boolean).join(' ');
 return `<div${cls?` class="${cls}"`:''}><dt>${label}</dt><dd>${value}</dd></div>`;
}
const JAPAN_PICKERS=[['original',"Alex's Picks",'The original ten, plus 22 added 19 Dec 2026 and 6 added 20 Dec 2026'],['added',"Oscar's Picks",'Added 10 Dec 2026']];
const JAPAN_PRISTINE_WINDOW_NOTE='CGC Pristine 10 and PSA 10 medians use completed sales in the 90 days to the check date.';
function validTripFx(fx,now){
 if(!exactKeys(fx,['source','sourceUrl','usdSourceUrl','observedOn','pairs']))return false;
 if(typeof fx.source!=='string'||!fx.source.trim()||fx.source.length>160||!dayNotFuture(fx.observedOn,now))return false;
 for(const url of [fx.sourceUrl,fx.usdSourceUrl])if(typeof url!=='string'||url.length>500||!/^https:\/\/[A-Za-z0-9.-]+\/[^\s"<>]*$/.test(url))return false;
 return exactKeys(fx.pairs,['GBPUSD','GBPJPY','USDJPY'])&&Object.values(fx.pairs).every(rate=>typeof rate==='string'&&RATE_TEXT.test(rate)&&Number(rate)>0);
}
const TRIP_RAW_URL=/^https:\/\/(?:yuyu-tei\.jp\/sell\/poc\/card\/[a-z0-9-]+\/[0-9]{4,8}|tcgcsv\.com\/tcgplayer\/3\/[0-9]{1,9}\/prices)$/;
function validTripRaw(r,now){
 if(r===null)return true;
 if(!exactKeys(r,['currency','amount','observedOn','source','sourceUrl','inStock'])||!['JPY','USD'].includes(r.currency))return false;
 if(r.currency==='JPY'?!yenText(r.amount):!/^\d{1,6}\.\d{2}$/.test(r.amount))return false;
 if(!dayNotFuture(r.observedOn,now)||!['Yuyu-tei','TCGplayer market via TCGCSV'].includes(r.source)||typeof r.sourceUrl!=='string'||!TRIP_RAW_URL.test(r.sourceUrl))return false;
 if(r.currency==='JPY'!==r.sourceUrl.startsWith('https://yuyu-tei.jp/'))return false;
 return r.inStock===null||typeof r.inStock==='boolean';
}
function validTripGrade(g,now,checkedAt){
 if(g===null)return true;
 return exactKeys(g,['medianUsd','sales','firstSale','lastSale','sourceUrl'])&&usdText(g.medianUsd)!==null&&validSales(g.sales)&&dayNotFuture(g.firstSale,now)&&dayNotFuture(g.lastSale,now)&&g.firstSale<=g.lastSale&&g.lastSale<=checkedAt&&validCourtyard(g.sourceUrl);
}
function validJapanCard(c,now,checkedAt){
 const fields=['id','name','number','series','printing','releaseYear','language','image','imageSourceUrl','officialCardUrl','enEquivalent','picker','kind','rawGuideJpy','benchmarkNote','raw','psa10','cgcPristine10'];
 if(!exactKeys(c,fields)||!['en','ja'].includes(c.language)||typeof c.id!=='string'||!/^japan-trip-[a-z0-9-]{1,80}$/.test(c.id))return false;
 if(!['name','number','series','printing'].every(k=>typeof c[k]==='string'&&c[k].trim()&&c[k].length<=120&&!PRIVATE_COPY.test(c[k])))return false;
 if(typeof c.releaseYear!=='string'||!/^\d{4}$/.test(c.releaseYear))return false;
 if(typeof c.image!=='string'||!/^assets\/public-targets\/japan-trip-[a-z0-9-]+\.webp$/.test(c.image))return false;
 if(typeof c.imageSourceUrl!=='string'||!SOURCE_URLS.imageSourceUrl.test(c.imageSourceUrl))return false;
 if(c.officialCardUrl===null?c.language!=='en':(typeof c.officialCardUrl!=='string'||!OFFICIAL_CARD_URL.test(c.officialCardUrl)))return false;
 if(c.enEquivalent!==null&&!(typeof c.enEquivalent==='string'&&/^English [A-Za-z0-9é.\x27\/ -]{3,70}$/.test(c.enEquivalent)))return false;
 if(!['original','added'].includes(c.picker))return false;
 if(c.picker==='original'){
  if(!['guide','stretch','watch'].includes(c.kind))return false;
  if(c.kind==='watch'?c.rawGuideJpy!==null:!yenText(c.rawGuideJpy))return false;
  if(c.kind==='guide'?c.benchmarkNote!==null:!publicCopy(c.benchmarkNote))return false;
 }else if(c.kind!=='shop'||c.rawGuideJpy!==null||c.benchmarkNote!==null)return false;
 return validTripRaw(c.raw,now)&&validTripGrade(c.psa10,now,checkedAt)&&validTripGrade(c.cgcPristine10,now,checkedAt);
}
function validJapanTrip(trip,now=Date.now()){
 if(!exactKeys(trip,['checkedAt','note','fx','cards'])||!dayNotFuture(trip.checkedAt,now)||!publicCopy(trip.note)||!validTripFx(trip.fx,now))return false;
 if(!Array.isArray(trip.cards)||trip.cards.length<1||trip.cards.length>80)return false;
 if(new Set(trip.cards.map(card=>card&&card.id)).size!==trip.cards.length)return false;
 return trip.cards.every(card=>validJapanCard(card,now,trip.checkedAt));
}
function tripRawFresh(c,now=Date.now()){return !!c.raw&&daysOld(c.raw.observedOn,now)<=RAW_MAX_AGE_DAYS;}
function tripMinor(text,currency){return currency==='JPY'?(yenText(text)?Number(text):null):usdStringToMinor(text);}
// Margin maths for one row. Alex's rows use his yen raw guide; Oscar's use the dated shop or market raw price.
function japanScenario(c,fx,now=Date.now()){
 if(!c||c.kind==='watch'||!tripRawFresh(c,now))return null;
 const pairs=fx&&fx.pairs;
 const rawJpy=c.picker==='original'?Number(c.rawGuideJpy):null;
 const raw=rawJpy!==null?convertMinor(rawJpy,'JPY','GBP',pairs):convertMinor(tripMinor(c.raw.amount,c.raw.currency),c.raw.currency,'GBP',pairs);
 const psa10=c.psa10?convertMinor(usdStringToMinor(c.psa10.medianUsd),'USD','GBP',pairs):null;
 if(raw===null||psa10===null)return null;
 const pristine=c.cgcPristine10?convertMinor(usdStringToMinor(c.cgcPristine10.medianUsd),'USD','GBP',pairs):null;
 const route=pristine!==null?'cgc':'psa';
 const fee=route==='cgc'?CGC_FEE_MINOR:psaGradingMinor(usdStringToMinor(c.psa10.medianUsd));
 const ten=pristine!==null?pristine:psa10;
 return {raw,pristine,psa10,ten,route,fee,best:ten-raw-fee,expected:expectedMarginMinor(ten,psa10,raw,fee)};
}
// One display format for every figure: the source currency, then pounds at the list's single dated rate.
function gbpOf(minor,from,fx){const v=convertMinor(minor,from,'GBP',fx&&fx.pairs);return v===null?null:money(v);}
function yenGbp(text,fx){const g=gbpOf(Number(text),'JPY',fx);return g?`${yenText(text)} \u00b7 ${g}`:yenText(text);}
function usdGbp(text,fx){const g=gbpOf(usdStringToMinor(text),'USD',fx);return g?`${usdText(text)} \u00b7 ${g}`:usdText(text);}
function fxLine(fx){const p=fx.pairs;return `Pound figures use one rate, \u00a31 = \u00a5${p.GBPJPY} = $${p.GBPUSD} ($1 = \u00a5${p.USDJPY}), the ${fx.source} of ${date(fx.observedOn)}.`;}
function tripRawText(c,fx){
 const r=c.raw;
 if(r.currency==='JPY')return yenGbp(r.amount,fx);
 return usdGbp(r.amount,fx);
}
function stockText(r){return r.inStock===true?'in stock':r.inStock===false?'sold out':'';}
function japanCard(c,fx,now=Date.now()){
 const art='Official Pokémon card artwork';
 const printing=`${c.series} · ${c.number} · ${c.printing} · ${c.releaseYear}`;
 const lang=c.language==='ja'?'JAPANESE':'ENGLISH';
 const fresh=tripRawFresh(c,now);
 const scene=japanScenario(c,fx,now);
 const pill=c.kind==='stretch'?'<span class="pill yellow">Stretch alert</span>':c.kind==='watch'?'<span class="pill">Watch only</span>':!scene?'<span class="pill">Not yet priced</span>':'';
 const rows=[];
 if(c.picker==='original'&&c.kind!=='watch')rows.push(textRow(c.kind==='stretch'?'Stretch alert':'Raw guide',yenGbp(c.rawGuideJpy,fx)));
 if(c.raw&&fresh)rows.push(textRow('Shop price',`${tripRawText(c,fx)} · ${dayMonth(c.raw.observedOn)}`));
 const gradeRows=()=>{
  if(c.cgcPristine10)rows.push(textRow('CGC Pristine 10',usdGbp(c.cgcPristine10.medianUsd,fx)));
  if(c.psa10)rows.push(textRow(c.cgcPristine10||c.kind==='watch'?'PSA 10':'PSA 10 (no Pristine sales)',usdGbp(c.psa10.medianUsd,fx)));
 };
 if(scene){
  gradeRows();
  rows.push(textRow(scene.route==='cgc'?'CGC grading':'PSA grading',money(scene.fee)));
  rows.push(textRow('Best case',money(scene.best),true));
  rows.push(textRow('Expected margin',money(scene.expected),false,'target-expected'));
 }else if(c.kind==='watch'){
  gradeRows();
 }else{
  gradeRows();
  rows.push(textRow('Best case','Not yet priced'));
  rows.push(textRow('Expected margin','Not yet priced',false,'target-expected'));
 }
 const bits=[];
 if(c.raw&&fresh)bits.push(`Raw checked ${date(c.raw.observedOn)} (${c.raw.source}${stockText(c.raw)?', '+stockText(c.raw):''}).`);
 else if(c.raw)bits.push(`Raw price from ${date(c.raw.observedOn)} is more than 14 days old, so it is hidden.`);
 else bits.push('No dated raw price yet.');
 if(c.picker==='original'&&c.kind!=='watch')bits.push('Margins use the raw guide, not the shop price.');
 if(c.enEquivalent)bits.push(`Japanese printing of the same art as ${esc(c.enEquivalent)}.`);
 if(c.cgcPristine10){const thin=c.cgcPristine10.sales<3?' Thin.':'';bits.push(`CGC Pristine 10 median ${usdText(c.cgcPristine10.medianUsd)} from ${saleCount(c.cgcPristine10.sales)}, ${dayMonth(c.cgcPristine10.firstSale)} to ${date(c.cgcPristine10.lastSale)}.${thin}`);}
 else bits.push('No CGC Pristine 10 sales in the last 90 days.');
 if(scene&&scene.route==='psa')bits.push('Best case and Expected margin use the PSA 10 price as the 10 outcome, with PSA grading.');
 if(!scene&&c.kind!=='watch')bits.push(c.psa10?'':'No graded sales found yet, so no margin is shown.');
 if(c.benchmarkNote)bits.push(esc(c.benchmarkNote));
 const psa=c.psa10?`PSA 10 now: ${usdText(c.psa10.medianUsd)} median, ${saleCount(c.psa10.sales)}, ${dayMonth(c.psa10.firstSale)} to ${date(c.psa10.lastSale)}.${c.psa10.sales<3?' Thin.':''}`:'PSA 10: no completed sales found.';
 const links=[];
 if(c.raw)links.push(`<li><a href="${esc(c.raw.sourceUrl)}">${esc(c.raw.source)}</a></li>`);
 const grades=[c.cgcPristine10&&['Courtyard CGC Pristine 10',c.cgcPristine10.sourceUrl],c.psa10&&['Courtyard PSA 10',c.psa10.sourceUrl]].filter(Boolean);
 if(grades.length&&grades[0][1]===grades.at(-1)[1]&&grades.length===2)links.push(`<li><a href="${esc(grades[0][1])}">Courtyard graded sales</a></li>`);else for(const [label,url] of grades)links.push(`<li><a href="${esc(url)}">${label}</a></li>`);
 links.push(`<li><a href="${esc(c.imageSourceUrl)}">${art}</a></li>`);
 if(c.officialCardUrl)links.push(`<li><a href="${esc(c.officialCardUrl)}">Official card page</a></li>`);
 return `<article class="public-target" id="pick-${esc(c.id)}" data-picker="${esc(c.picker)}">
  <button type="button" class="target-picture" data-target-art="${esc(c.id)}" aria-label="Enlarge ${esc(c.name)} card artwork"><img src="${esc(c.image)}" alt="${esc(c.name+' · '+c.series+' · '+c.number)}"><span>View artwork ↗</span></button>
  <div class="target-copy"><span class="kicker">${lang} · RESEARCH WATCH</span>${pill}<h3>${esc(c.name)}</h3><p class="target-printing">${esc(printing)}</p><p class="target-summary">Best case is the margin if this copy earns the 10 shown. Raw figures are guides, not offers. The grade and condition of any copy are unknown.</p><p class="target-date">${c.raw&&fresh?`Raw checked ${date(c.raw.observedOn)}`:'Raw not current'}</p></div>
  <div class="target-outcomes"><dl class="target-upside-figures">${rows.join('')}</dl><p class="target-context">${bits.filter(Boolean).join(' ')}</p><div class="target-reference"><p>${psa}</p></div><details><summary>Prices &amp; sources</summary><ul>${links.join('')}</ul></details></div>
 </article>`;
}
function japanTally(cards,fx,now=Date.now()){
 const scenes=cards.map(card=>({card,scene:japanScenario(card,fx,now)})).filter(x=>x.scene);
 const sum=k=>scenes.reduce((n,x)=>n+x.scene[k],0);
 const top=scenes.slice().sort((a,b)=>b.scene.expected-a.scene.expected)[0]||null;
 return {total:cards.length,priced:scenes.length,raw:sum('raw'),fee:sum('fee'),best:sum('best'),expected:sum('expected'),top:top&&{name:top.card.name,number:top.card.number,expected:top.scene.expected}};
}
function tallyStrip(label,t){
 if(!t.priced)return `<div class="japan-tally"><h3>${label}</h3><p>0 of ${t.total} rows priced.</p></div>`;
 return `<div class="japan-tally"><h3>${label}</h3><p class="japan-tally-count">${t.priced} of ${t.total} rows priced</p><dl><div><dt>Raw cost</dt><dd>${money(t.raw)}</dd></div><div><dt>Grading</dt><dd>${money(t.fee)}</dd></div><div class="target-profit"><dt>Best case</dt><dd>${money(t.best)}</dd></div><div class="target-expected"><dt>Expected margin</dt><dd>${money(t.expected)}</dd></div></dl><p class="japan-tally-top">Top pick on expected margin: <strong>${esc(t.top.name)} ${esc(t.top.number)}</strong> (${money(t.top.expected)})</p></div>`;
}
function japanBody(trip,fx=trip.fx,now=Date.now()){
 const groups=JAPAN_PICKERS.map(([id,label,sub])=>({id,label,sub,cards:trip.cards.filter(c=>c.picker===id)}));
 const tallies=groups.map(g=>japanTally(g.cards,fx,now));
 const lead=tallies[0].priced&&tallies[1].priced?(tallies[0].expected===tallies[1].expected?'Level on expected margin.':`${tallies[0].expected>tallies[1].expected?groups[0].label:groups[1].label} lead on total expected margin, by ${money(Math.abs(tallies[0].expected-tallies[1].expected))}.`):'';
 const strip=`<section class="japan-head-to-head" aria-labelledby="japan-h2h-title"><span class="kicker">HEAD TO HEAD</span><h2 id="japan-h2h-title">Alex vs Oscar</h2><p class="target-context japan-fx">${esc(fxLine(fx))}</p><div class="japan-tallies">${groups.map((g,i)=>tallyStrip(g.label,tallies[i])).join('<span class="japan-vs" aria-hidden="true">VS</span>')}</div><p class="target-context">${lead} Totals add only the rows with a current raw price and graded sales. Postage and selling fees are not included.</p></section>`;
 const sections=groups.map(g=>`<section class="japan-picks" id="japan-picks-${g.id}" aria-labelledby="japan-picks-${g.id}-title"><header><h2 id="japan-picks-${g.id}-title">${g.label}</h2><p>${esc(g.sub)} · ${g.cards.length} printings</p></header><div class="public-target-list">${g.cards.map(c=>japanCard(c,fx,now)).join('')}</div></section>`).join('');
 return strip+sections;
}
function japanSection(trip,fx=trip.fx,now=Date.now()){
 return `<section class="japan-trip" aria-labelledby="japan-trip-title"><h2 id="japan-trip-title">${esc(JAPAN_SHOPPING_TRIP_HEADING)}</h2><p class="target-reference" data-reference-checked="${esc(trip.checkedAt)}">${esc(trip.note)} ${esc(JAPAN_PRISTINE_WINDOW_NOTE)}</p>${japanBody(trip,fx,now)}</section>`;
}
function upsideCard(c,checkedAt,fx,now){
 const scene=scenarioFor(c,fx,now);
 if(!scene)return '';
 const cost=scene.rawMinor+scene.feeMinor;
 const tier=scene.feeTier;
 const artCredit=c.imageSourceUrl.startsWith('https://assets.tcgdex.net/')?'Card artwork via TCGdex':'Official Pokémon card artwork';
 const yen=c.language==='ja'&&fx;
 const psaLabel=scene.psa10Kind==='median'?`PSA 10 (${scene.psa10Sales}-sale median)`:'UK PSA 10 sale';
 const rawLabel=scene.rawSource==='tcgcsv'?'Raw (TCGCSV market)':'Raw delivered';
 const rows=[[rawLabel,scene.rawMinor],['PSA '+tier+' grading',scene.feeMinor],['Card + grading',cost],[psaLabel,scene.psa10Minor],['Best case',scene.bestCase],['Expected margin',scene.expected]];
 const postage=c.returnPostageFromMinor;
 const shown=minor=>yen?money(convertMinor(minor,'GBP','JPY',fx.pairs),'JPY'):money(minor);
 let postageNote='';
 if(postage>=scene.bestCase)postageNote=' The dealer’s minimum return postage of '+shown(postage)+' wipes out the best-case margin.';
 else if(scene.bestCase<=2*postage)postageNote=' After the dealer’s minimum '+shown(postage)+' return postage, '+shown(scene.bestCase-postage)+' remains in the best case before other costs.';
 const figure=(label,value,profit,extra)=>yen?figureRow(label,convertMinor(value,'GBP','JPY',fx.pairs),'JPY',profit,extra):`<div${profit?' class="target-profit"':extra?` class="${extra}"`:''}><dt>${label}</dt><dd>${money(value)}</dd></div>`;
 let figures=rows.map(([label,value])=>figure(label,value,label==='Best case',label==='Expected margin'?'target-expected':'')).join('');
 if(yen){
  figures+=figureRow('Best case (US$)',convertMinor(scene.bestCase,'GBP','USD',fx.pairs),'USD',true);
  figures+=figureRow('Expected margin (US$)',convertMinor(scene.expected,'GBP','USD',fx.pairs),'USD',false,'target-expected');
 }
 const conversion=yen?` Converted at £1 = ¥${fx.pairs.GBPJPY} and £1 = US$${fx.pairs.GBPUSD} (ECB, ${date(fx.observedOn)}).`:'';
 const rawDate=scene.rawDate?`Raw price ${date(scene.rawDate)}${scene.rawSource==='tcgcsv'?' (TCGCSV marketPrice)':''}. `:'';
 const saleNote=scene.psa10Kind==='median'?`Headline PSA 10 is the ${scene.psa10Sales}-sale median, last sale ${date(scene.psa10Date)}.`:`PSA 10 sale on ${date(c.soldOn)}, excluding the buyer fee.`;
 const gradingUrl=scene.feeTier==='Standard'?'https://thesubcenter.co.uk/product/psa-standard/':'https://thesubcenter.co.uk/product/psa-value/';
 return `<article class="public-target" id="pick-${esc(c.id)}">
  <button type="button" class="target-picture" data-target-art="${esc(c.id)}" aria-label="Enlarge ${esc(c.name)} card artwork"><img src="${esc(c.image)}" alt="${esc(c.name+' · '+c.set+' · '+c.number)}"><span>View artwork ↗</span></button>
  <div class="target-copy"><span class="kicker">GRADING SCENARIO · ${c.language==='ja'?'JAPANESE':'ENGLISH'}</span><h3>${esc(c.name)}</h3><p class="target-printing">${esc(c.set+' · '+c.number+' · '+c.printing)}</p><p class="target-summary">Best case is the margin if this card earns PSA 10. The seller lists the card as Raw. Its grade and the condition of the copy are unknown.</p><p class="target-date">${rawDate}Entry and grading checked ${date(checkedAt)}</p></div>
  <div class="target-outcomes"><dl class="target-upside-figures">${figures}</dl><p class="target-context">${saleNote} ${marginNote(scene)}${postageNote}${conversion}</p>${referenceBlock(c)}<details><summary>Prices &amp; sources</summary><ul><li><a href="${esc(c.rawUrl)}">Raw listing</a></li><li><a href="${esc(gradingUrl)}">PSA ${tier} fee and return postage</a></li><li><a href="${esc(c.saleUrl)}">UK PSA 10 sold listing</a></li><li><a href="${esc(c.imageSourceUrl)}">${artCredit}</a></li></ul></details></div>
 </article>`;
}
function marketFigure(market,keys,currency){
 if(!object(market))return null;
 return keys.map(key=>market[key]).find(value=>object(value)&&value.currency===currency)||null;
}
function figureRow(label,amountMinor,currency,profit,extraClass){
 const shown=amountMinor===null?'—':money(amountMinor,currency);
 const cls=[profit?'target-profit':'',extraClass||''].filter(Boolean).join(' ');
 return `<div${cls?` class="${cls}"`:''}><dt>${label}</dt><dd>${shown}</dd></div>`;
}
function watchMaths(c,fx){
 const yen=c.language==='ja';
 const display=yen?'JPY':'USD';
 const rawFigure=marketFigure(c.market,yen?['rawAsk']:['rawAsk','rawGuide'],display);
 const sale=marketFigure(c.market,['psa10Median30d','psa10Guide'],'USD');
 const raw=rawFigure?rawFigure.amountMinor:null;
 const feeMinor=psaGradingMinor(sale?sale.amountMinor:null);
 const feeTier=feeMinor===PSA_STANDARD_FEE_MINOR?'Standard':'Value';
 const grading=fx?convertMinor(feeMinor,'GBP',display,fx.pairs):null;
 const psa=sale&&fx?convertMinor(sale.amountMinor,'USD',display,fx.pairs):null;
 const card=raw===null||grading===null?null:raw+grading;
 const profit=card===null||psa===null?null:psa-card;
 const expected=(raw===null||psa===null||grading===null)?null:expectedMarginMinor(psa,psa,raw,grading);
 return {display,raw,grading,card,psa,profit,expected,feeTier,usdProfit:yen&&profit!==null&&fx?convertMinor(profit,'JPY','USD',fx.pairs):null,usdExpected:yen&&expected!==null&&fx?convertMinor(expected,'JPY','USD',fx.pairs):null};
}
function conversionNote(fx,language){
 const day=date(fx.observedOn);
 if(language==='ja')return `Converted at £1 = ¥${fx.pairs.GBPJPY} and US$1 = ¥${fx.pairs.USDJPY} (ECB, ${day}).`;
 return `Converted at £1 = US$${fx.pairs.GBPUSD} (ECB, ${day}).`;
}
function watchCard(c,checkedAt,fx){
 const artCredit=c.imageSourceUrl.startsWith('https://assets.tcgdex.net/')?'Card artwork via TCGdex':'Official Pokémon card artwork';
 const yen=c.language==='ja';
 const sums=watchMaths(c,fx);
 const rows=[
  figureRow('Raw delivered',sums.raw,sums.display),
  figureRow('PSA '+sums.feeTier+' grading',sums.grading,sums.display),
  figureRow('Card + grading',sums.card,sums.display),
  figureRow(yen?'PSA 10 sale (converted)':'PSA 10 sale',sums.psa,sums.display),
  figureRow('Best case',sums.profit,sums.display,true),
  figureRow('Expected margin',sums.expected,sums.display,false,'target-expected')
 ];
 if(yen){
  rows.push(figureRow('Best case (US$)',sums.usdProfit,'USD',true));
  rows.push(figureRow('Expected margin (US$)',sums.usdExpected,'USD',false,'target-expected'));
 }
 const note=fx?` ${conversionNote(fx,c.language)}`:'';
 return `<article class="public-target" id="pick-${esc(c.id)}">
  <button type="button" class="target-picture" data-target-art="${esc(c.id)}" aria-label="Enlarge ${esc(c.name)} card artwork"><img src="${esc(c.image)}" alt="${esc(c.name+' · '+c.set+' · '+c.number)}"><span>View artwork ↗</span></button>
  <div class="target-copy"><span class="kicker">WATCH · ${yen?'JAPANESE':'ENGLISH'}</span><h3>${esc(c.name)}</h3><p class="target-printing">${esc(c.set+' · '+c.number+' · '+c.printing)}</p><p class="target-summary">Best case is the margin if this card earns PSA 10. The seller lists the card as Raw. Its grade and the condition of the copy are unknown.</p><p class="target-date">Entry and grading checked ${date(checkedAt)}</p></div>
  <div class="target-outcomes"><dl class="target-upside-figures">${rows.join('')}</dl><p class="target-context">Best case assumes a PSA 10. Expected margin uses a 45% Pristine / 40% Gem Mint / 15% raw mix, where Gem Mint is 40% of the PSA 10 price and a 9 is treated as raw. Where no CGC Pristine 10 price is available, Expected margin uses the PSA 10 figure as the 10 outcome. That mix is an assumption. Neither figure includes postage or selling fees.${note}</p><details><summary>Prices &amp; sources</summary><ul><li><a href="${esc(c.imageSourceUrl)}">${artCredit}</a></li></ul></details></div>
 </article>`;
}
function validateFeed(data,language,now=Date.now()){
 if(!['en','ja'].includes(language)||!exactKeys(data,['schemaVersion','generatedAt','refreshAfterSeconds','cards'])||data.schemaVersion!==2||data.refreshAfterSeconds!==REFRESH_SECONDS||!timestamp(data.generatedAt)||Date.parse(data.generatedAt)>now+30000||now-Date.parse(data.generatedAt)>=REFRESH_SECONDS*1000||!Array.isArray(data.cards)||data.cards.length>500)throw Error('Unavailable public edition');
 const ids=new Set(),printings=new Set();
 for(const c of data.cards){
  if(!validUpside(c,null,now)||c.language!==language||ids.has(c.id))throw Error('Invalid public card');
  const issue=printingKey(c);
  if(printings.has(issue))throw Error('Duplicate public printing');
  ids.add(c.id);
  printings.add(issue);
 }
 return data.cards;
}
let cleanup=()=>{};
function unmount(){cleanup();cleanup=()=>{};}
function mount(language){
 unmount();const host=document.querySelector('[data-public-target-list]'),status=document.querySelector('[data-public-target-status]');if(!host||!status)return;
 let active=true,busy=false,timer,expiryTimer,controller,config,items=[],returnFocus;
 const dialog=document.createElement('dialog');dialog.className='target-art-dialog';dialog.setAttribute('aria-label','Card artwork');dialog.innerHTML='<button type="button" aria-label="Close card artwork">Close ×</button><img alt="">';document.body.append(dialog);
 const close=()=>dialog.close();dialog.querySelector('button').onclick=close;dialog.addEventListener('close',()=>{document.documentElement.classList.remove('target-art-open');returnFocus?.focus();});
 function click(e){const b=e.target.closest('[data-target-art]');if(b){const c=items.find(x=>x.id===b.dataset.targetArt);if(!c)return;returnFocus=b;const img=dialog.querySelector('img');img.src=c.image;img.alt=c.name+' · '+(c.set||c.series)+' · '+c.number;dialog.showModal();document.documentElement.classList.add('target-art-open');return;}if(e.target.closest('[data-target-retry]'))refresh();}
 host.addEventListener('click',click);
 function pictureErrors(){
  host.querySelectorAll('img').forEach(img=>img.addEventListener('error',()=>{
   if(img.classList.contains('ebay-logo'))return;
   const button=img.closest('button');
   if(!button)return;
   button.disabled=true;
   button.innerHTML='<span>Picture temporarily unavailable</span>';
  },{once:true}));
 }
 function earlierExamples(current=[]){
  const ids=new Set(current.map(c=>c.id)),printings=new Set(current.map(printingKey));
  return config?.review?.psaUpside?.filter(c=>c.language===language&&!ids.has(c.id)&&!printings.has(printingKey(c))&&isFreshRaw(c))??[];
 }
 function targetBuy(c){
  const api=globalThis.BTCommerce;
  if(!api?.ebayCardBlock||!globalThis.BT_COMMERCE)return '';
  return api.ebayCardBlock({name:c.name,number:c.number,set:c.set,language:c.language==='ja'?'Japanese':'English'},globalThis.BT_COMMERCE,{placement:c.language==='ja'?'uvjp':'uv',variant:'shop'});
 }
 function tagCites(html,placement){
  const api=globalThis.BTCommerce;
  if(!api?.citeHref||!globalThis.BT_COMMERCE)return html;
  return html.replace(/<a href="(https:\/\/[^"]*ebay\.[^"]*)">([^<]*)<\/a>/g,(full,href,text)=>{
   const url=href.replace(/&amp;/g,'&').replace(/&quot;/g,'"');
   const next=api.citeHref(url,globalThis.BT_COMMERCE,placement);
   if(!next||next===url)return full;
   return `<a href="${esc(next)}" rel="sponsored nofollow noopener">${text}</a> <span class="ebay-cite">Affiliate link</span>`;
  });
 }
 function renderCard(c,checkedAt){
  const html=c.kind==='watch'?watchCard(c,checkedAt,config.fx):upsideCard(c,checkedAt,config.fx);
  const cited=tagCites(html,c.language==='ja'?'uvjp-cite':'uv-cite');
  const buy=targetBuy(c);
  return buy?cited.replace('</h3>', '</h3>'+buy):cited;
 }
 function earlierCards(examples){
  return examples.map(c=>renderCard(c,c.checkedAt??config.review.checkedAt)).join('');
 }
 function datedReview(message='',retry=false){
  clearTimeout(expiryTimer);
  const review=config?.review;
  const examples=earlierExamples();
  const retryButton=retry?'<button type="button" class="btn red" data-target-retry>Try again</button>':'';
  items=examples;
  if(!examples.length){
   status.textContent='No current reviewed picks';
   host.innerHTML=`<div class="opportunity-empty"><h3>No current reviewed picks</h3><p>${esc(message||'The next reviewed cards will appear here.')}</p>${retryButton}</div>`;
   pictureErrors();
   return;
  }
  status.textContent=`${examples.length} grading scenario${examples.length===1?'':'s'}`;
  const findings=review.findings?.[language]??[];
  const notice=message?`<div class="opportunity-empty"><p>${esc(message)}</p>${retryButton}</div>`:'';
  host.innerHTML=notice+earlierCards(examples)+
   `<details class="target-review-history"><summary>Earlier downside review · ${date(review.checkedAt)}</summary><p>${review.listingsChecked[language]} listings checked. None passed the PSA 9 cost recovery and other checks.</p><ul>${findings.map(line=>`<li>${esc(line)}</li>`).join('')}</ul></details>`;
  pictureErrors();
 }
 function later(delay=REFRESH_SECONDS*1000){clearTimeout(timer);timer=setTimeout(refresh,delay);}
 async function json(url){const res=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store',redirect:'error',signal:controller.signal});if(!res.ok)throw Error('Unavailable');const text=await res.text();if(text.length>2_000_000)throw Error('Oversized response');return JSON.parse(text);}
 async function refresh(){
  if(!active||busy)return;busy=true;clearTimeout(timer);controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),12000);
  try{
   if(!config)config=validateConfig(await json('public-targets-config.json'));
   if(!active)return;
   if(language==='shop'){
    const trip=config.japanShoppingTrip;
    items=isFreshShoppingTrip(trip)?(trip?.cards||[]):[];
    status.textContent=items.length?`${items.length} printings · Alex vs Oscar`:'No current list';
    host.innerHTML=items.length?japanBody(trip):'<div class="opportunity-empty"><h3>No current list</h3><p>The next reviewed printings will appear here.</p></div>';
    pictureErrors();
    return;
   }
   if(!config.enabled){
    datedReview();
    return;
   }
   if(!items.length)datedReview('Checking the current shortlist.');
   const url=new URL(config.endpoint);
   url.searchParams.set('language',language);
   const data=await json(url.href),cards=validateFeed(data,language);
   if(!active)return;
   if(cards.length){
    const examples=earlierExamples(cards);
    items=[...cards,...examples];
    status.textContent=`${cards.length} current reviewed card${cards.length===1?'':'s'}`;
    const earlier=examples.length?'<header><h3>Earlier PSA 10 scenarios</h3><p class="target-context">Raw and grading prices were checked on the dates shown.</p></header>'+earlierCards(examples):'';
    host.innerHTML=cards.map(c=>renderCard(c,c.checkedAt)).join('')+earlier;
    pictureErrors();
    const expires=Math.min(Date.parse(data.generatedAt)+REFRESH_SECONDS*1000,...cards.map(c=>Date.parse(c.validUntil)));
    clearTimeout(expiryTimer);
    expiryTimer=setTimeout(()=>{
     datedReview('The current shortlist is being rechecked.');
     refresh();
    },expires-Date.now());
   }else datedReview('There are no current reviewed picks in this language.');
   later();
  }catch{if(active){datedReview('The current shortlist is temporarily unavailable.',true);later(60000);}}
  finally{clearTimeout(timeout);busy=false;}
 }
 const visible=()=>{if(document.visibilityState==='visible')refresh();};document.addEventListener('visibilitychange',visible);
 cleanup=()=>{active=false;controller?.abort();clearTimeout(timer);clearTimeout(expiryTimer);host.removeEventListener('click',click);document.removeEventListener('visibilitychange',visible);dialog.remove();document.documentElement.classList.remove('target-art-open');};
 refresh();
}
 return {validateConfig,validateFeed,upsideCard,watchCard,referenceBlock,japanSection,japanBody,japanTally,japanScenario,scenarioFor,isFreshRaw,isFreshEnglishRaw,isFreshShoppingTrip,expectedMarginMinor,psaGradingMinor,convertMinor,PSA_VALUE_MAX_USD,JAPAN_SHOPPING_TRIP_HEADING,mount,unmount};
});
