(()=>{
'use strict';
const root=document.getElementById('modern-preview'),data=window.BT_TOP50,M=window.BTMarket;
if(!data){root.querySelector('main').innerHTML='<section class="section"><h1>The Raw research archive could not load.</h1><p>Please reload or return to <a href="index.html">the Card Desk</a>.</p></section>';return;}
const curated=data.release.publicRole==='curated-raw-collection';
const era=c=>c.era==='classic'||c.era==='modern'?c.era:(c.releaseDate&&c.releaseDate<'2011-04-01'?'classic':'modern');
const viewLabel=curated?'BLUECHIP':location.pathname.endsWith('/bluechip-raw-archive.html')?'RAW RESEARCH ARCHIVE':'BLUECHIP / RAW RESEARCH';
const cards=data.cards,grades=['Raw','PSA 9','PSA 10'],$=s=>root.querySelector(s),$$=s=>[...root.querySelectorAll(s)];
function indexBuy(c){const api=window.BTCommerce;if(!api?.ebayCardBlock||!window.BT_COMMERCE)return '';return api.ebayCardBlock({name:c.name,number:c.number,set:c.set},window.BT_COMMERCE,{placement:'index',variant:'shop'});}
const state={grade:'Raw',period:'All',cohort:curated?'current':'history',view:'gallery',query:'',set:'all',era:'all',sort:'rank'};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=(n,currency='USD',precise=false)=>M.positive(n)?new Intl.NumberFormat('en-US',{style:'currency',currency,maximumFractionDigits:precise?2:0}).format(n):'—';
const pct=n=>n==null?'—':(n>=0?'+':'−')+Math.abs(n).toFixed(2)+'%';
const date=d=>d?new Date(d+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}):'Unavailable';
// The original selection is frozen; newer guide dates do not rerun the selection proof.
const selectionDate=data.release.rankingSourceDate||data.release.selectionDate||'2026-11-02';
const backupRaw=c=>String(c.quotes?.Raw?.provider||'').startsWith('Reviewed from recent sold listings');
const staleRaw=c=>Boolean(c.rawRefresh&&c.rawRefresh.status!=='current');
const noCurrent=c=>M.noCurrentPrice(data,c);
const priceText=(c,precise)=>noCurrent(c)?'No current price':money(c.quotes.Raw?.price,'USD',precise);
const rawStatus=c=>{
 if(noCurrent(c))return 'No current price. The last accepted guide is more than 30 days before this release and is not shown.';
 return staleRaw(c)?`${c.rawRefresh.lastValidDate||c.quotes.Raw?.date?'Last valid '+date(c.rawRefresh.lastValidDate||c.quotes.Raw?.date):'No valid guide'} · ${c.rawRefresh.status==='held'?'held':'missing'} in ${date(c.rawRefresh.sourceDate)} source`:'';
};
const rawNotice=c=>noCurrent(c)?'<p class="data-note"><b>No current price.</b> The last accepted guide is more than 30 days older than this release, so the number is not shown and the card is left out of the index average.</p>':staleRaw(c)?`<p class="data-note"><b>${esc(rawStatus(c))}.</b> ${c.quotes.Raw?.price?'The retained guide keeps its original date; it is not a fresh quote.':'No prior usable guide is available.'} This source date remains a gap in the chart.</p>`:backupRaw(c)?`<p class="data-note"><b>Reviewed from recent sold listings (${esc(date(c.quotes.Raw.reviewedAt||c.quotes.Raw.date))}).</b> TCGplayer has no usable market guide for this printing. This figure is our own review: ${esc(c.quotes.Raw.basis||'median of recent dated completed sales')}. It is not a TCGplayer guide.</p>`:'';
const sourceLink=d=>data.history.sourceReceipts?.[d]||
 (d&&d<=(data.release.archiveThrough||data.release.selectionDate||'2026-11-02')
  ?data.history.archivePattern.replace('{date}',d):curated?'bluechip-collection-sources.json':'top50-sources.json');
const byId=id=>cards.find(c=>c.id===Number(id));
const image=(c,large=false,eager=false)=>c.imageExactPrinting===true?`<img src="${esc(large?c.imageLarge:c.image)}" alt="${esc(c.imageAlt||c.name+' · '+c.set+' · '+c.number+' · catalogue reference scan')}" width="245" height="342" loading="${eager||large?'eager':'lazy'}" decoding="async">`:`<span class="exact-art-pending" role="img" aria-label="Exact ${esc(c.printing)} picture withheld">Exact-printing picture pending<small>${esc(c.printing)} · ${esc(c.number)}</small></span>`;
const press=(selector,key,value)=>$$(selector).forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[key]===value)));
const histories=Object.fromEntries(cards.map(c=>[c.id,M.historyFor(data,{...c,releaseDate:c.releaseDate||''})]));
const cohorts={history:M.cohort(data,'history'),current:M.cohort(data,'current')};
const series=()=>cohorts[state.cohort];
const selectedPoints=()=>M.windowed(series().points,state.period);
function bounds(points){const valid=points.filter(p=>M.positive(p.value));return {valid,first:valid[0],last:valid.at(-1)};}
function cardWindow(c){const points=M.windowed(histories[c.id],state.period);return {...bounds(points),points};}
function imageFallback(scope=root){scope.querySelectorAll('img').forEach(img=>{if(img.dataset.wired)return;img.dataset.wired='yes';img.addEventListener('error',()=>{img.hidden=true;const s=document.createElement('span');s.className='image-failed';s.textContent='Reference image unavailable';img.after(s);});});}
let dialogChart=null;
function fitDialogChart(){const holder=$('.individual-history'),svg=holder?.querySelector('svg');if(!$('#card-dialog').open||!svg||!dialogChart||holder.clientWidth===0)return;svg.outerHTML=chartSVG(dialogChart.points,{width:Math.max(200,holder.clientWidth),height:200,currency:true,label:dialogChart.label});}
function chartSVG(points,{width=740,height=280,small=false,currency=false,label='Historical USD guide'}={}){
 const {valid}=bounds(points);if(!valid.length)return `<div class="chart-unavailable">No USD observations for this period.</div>`;
 const left=small?2:58,right=width-(small?2:24),top=small?3:22,bottom=height-(small?3:38);
 const stamps=points.map(p=>Date.parse(p.date+'T00:00:00Z')),start=stamps[0],end=stamps.at(-1);
 const vals=valid.map(p=>p.value),lo=Math.min(...vals),hi=Math.max(...vals),pad=Math.max((hi-lo)*.12,hi*.015,1);
 const min=Math.max(0,lo-pad),max=hi+pad;
 const x=p=>left+(Date.parse(p.date+'T00:00:00Z')-start)/Math.max(1,end-start)*(right-left),y=v=>bottom-(v-min)/(max-min)*(bottom-top);
 const grid=small?'':[0,1,2,3].map(i=>{const v=min+(max-min)*i/3,yy=y(v);return `<line x1="${left}" x2="${right}" y1="${yy}" y2="${yy}" class="chart-grid"/><text x="${left-9}" y="${yy+4}" text-anchor="end">${currency?money(v):v.toFixed(0)}</text>`;}).join('');
 const path=M.paths(points,x,y);
 const dots=valid.length===1||!small?valid.filter((p,i)=>valid.length===1||!M.positive(points[points.indexOf(p)-1]?.value)||!M.positive(points[points.indexOf(p)+1]?.value)).map(p=>`<circle cx="${x(p)}" cy="${y(p.value)}" r="${small?2:3}" fill="#df242b"/>`).join(''):'';
 return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(label)}. ${valid.length} observed dates; gaps remain unconnected.">${grid}<path d="${path}" stroke="#df242b" stroke-width="${small?2:2.6}" fill="none" stroke-linejoin="round"/>${dots}${small?'':`<text x="${left}" y="${height-10}">${date(points[0].date)}</text><text x="${right}" y="${height-10}" text-anchor="end">${date(points.at(-1).date)}</text>`}</svg>`;
}
function inspect(i){const p=selectedPoints()[i];$('#chart-inspect').textContent=p?`${date(p.date)} · ${p.value==null?'Gap: '+p.count+'/'+series().ids.length+' priced':p.value.toFixed(2)+' index points'}`:'No supported dates';}
function renderChart(){
 const s=series(),points=selectedPoints(),b=bounds(points),raw=state.grade==='Raw';
 press('[data-grade]','grade',state.grade);press('[data-period]','period',state.period);press('[data-cohort]','cohort',state.cohort);
 $('#chart').innerHTML=raw?chartSVG(points,{width:Math.max(220,$('#chart').clientWidth),height:Math.max(180,$('#chart').clientHeight),label:`Retrospective Raw USD history for ${s.ids.length} cards`}):'<div class="chart-unavailable"><b>This Raw archive does not chart graded prices.</b><span>PSA 10 reference prices are shown on the modern index where a reviewed figure is available. PSA 9 is not shown.</span><a href="#graded-status">See price coverage &amp; sources →</a></div>';
 $('#series-label').textContent=raw?(state.cohort==='current'?'50-CARD BASKET / BASE 100':(curated?'5-CARD 2024 HISTORY / BASE 100':`RAW USD · ${s.ids.length} CARDS`)):state.grade+' / NOT CONNECTED';
 const completeToday=raw&&b.last&&b.last.date===(data.release.sourceDate||'');
 $('#index-level').textContent=raw&&b.last?b.last.value.toFixed(2):'—';
 $('#index-return').textContent=raw&&b.first&&b.last&&b.first.date!==b.last.date?pct(M.observedChange(b.first,b.last)):(raw&&b.last?'One complete date':'—');
 $('#period-description').textContent=raw&&b.last?(state.cohort==='current'?`50-card Raw basket · latest complete date ${date(b.last.date)}${completeToday?'':' (source date is not a complete day)'}`:`${date(b.first.date)} → ${date(b.last.date)} · chart dates, not trade dates`):'No complete date in this view';
 $('#cohort-description').textContent=curated&&state.cohort==='current'?`All 50 selected printings. A day enters the index only when every card with a current guide is priced that day. Latest complete date: ${b.last?date(b.last.date):'none yet'}. The 5-card 2024 history is a separate optional view.`:(curated?'Optional 5-card view: printings with a real guide on every sampled date since 8 February 2024. This is not the 50-card BlueChip Index. The gallery has all 50 cards and their own histories.':state.cohort==='history'?`${s.ids.length} cards with history from February 2024. All 50 cards and their individual histories are below. Retrospective view.`:`All ${cards.length} cards, with a shared history from ${date(s.baseDate)}. A return needs two complete dates. Retrospective view.`);
 $('#metric-high').textContent=raw&&b.valid.length?Math.max(...b.valid.map(p=>p.value)).toFixed(2):'—';$('#metric-days').textContent=raw?`${b.valid.length} / ${points.length}`:'—';$('#metric-members').textContent=raw?`${s.ids.length} / 50`:'—';
 $('.periods').hidden=!raw;$('.cohort-controls').hidden=!raw;$('.scrubber-label').hidden=!raw;$('#chart-scrub').hidden=!raw||!points.length;
 $('#chart-scrub').max=Math.max(0,points.length-1);$('#chart-scrub').value=Math.max(0,points.length-1);inspect(points.length-1);
}
function searchTerm(s){return s.toLowerCase().trim().replace(/first\s+edition/g,'1st edition').replace(/gold\s*star/g,'star');}
function filtered(){
 const terms=searchTerm(state.query).split(/\s+/);
 const list=cards.filter(c=>{
  if((state.set!=='all'&&c.set!==state.set)||(state.era!=='all'&&era(c)!==state.era))return false;
  const label=searchTerm(`${c.name} ${c.set} ${c.number} ${c.printing}`);
  return terms.every(term=>label.includes(term));
 });
 if(state.sort==='name')list.sort((a,b)=>a.name.localeCompare(b.name)||a.rank-b.rank);
 if(state.sort==='raw'){
  const current=c=>staleRaw(c)?0:c.quotes.Raw?.price||0;
  list.sort((a,b)=>current(b)-current(a)||a.rank-b.rank);
 }
 return list;
}
function renderCards(){
 const list=filtered();
 press('[data-view]','view',state.view);
 $('#card-gallery').hidden=state.view!=='gallery';
 $('#card-table').hidden=state.view!=='table';
 $('#card-count').textContent=`${list.length} of ${cards.length} selected printings · selection ${date(selectionDate)} · latest source ${date(data.release.sourceDate)}`;
 if(state.view==='gallery')$('#card-gallery').innerHTML=list.map(c=>{
  const h=cardWindow(c),q=c.quotes.Raw;
  const marker=curated?c.year+' / '+era(c).toUpperCase():'#'+String(c.rank).padStart(2,'0')+' / '+viewLabel;
  const action=curated?'Open '+c.name+' '+c.number+' '+c.printing:'Open original Raw selection '+c.rank+': '+c.name+' '+c.printing;
  const guide=noCurrent(c)?'Raw · USD':curated&&staleRaw(c)&&q?.price?'Last Raw guide · USD':'Raw · USD';
  const pending=curated?'':'<div><span>PSA 9</span><b>Not shown</b></div><div><span>PSA 10</span><b>Where reviewed</b></div>';
  return `<article class="catalog-card">
   <button type="button" class="catalog-art" data-card="${c.id}" aria-label="${esc(action)}"><span class="catalog-rank">${marker}</span>${image(c)}<span class="catalog-flag">ENGLISH</span></button>
   <div class="catalog-body"><h3>${esc(c.name)}</h3><p class="catalog-meta">${esc(c.set)} · ${esc(c.number)}</p>${indexBuy(c)}
   <span class="printing-label">${esc(c.printing)}</span><p class="reference-note">${esc(c.imageNote)}</p>
   <div class="price-triplet"><div class="selected"><span>${guide}</span><b>${priceText(c,curated)}</b></div>${pending}</div>
   <div class="card-spark">${chartSVG(h.points,{width:280,height:60,small:true,label:c.name+' '+c.printing+' Raw USD history'})}</div>
   <div class="top50-history-stats"><div><small>Guide change</small><b>${pct(M.observedChange(h.first,h.last))}</b></div><div><small>First in this view</small><b>${h.first?money(h.first.value):'—'}</b></div></div>
   <p class="spark-caption">${h.first?`${date(h.first.date)} → ${date(h.last.date)} · ${h.valid.length} observed dates`:'No price observations in this period'}</p>
   <div class="catalog-footer"><span>${noCurrent(c)?'No current price':staleRaw(c)?esc(rawStatus(c)):M.positive(q?.price)?(backupRaw(c)?'Reviewed from recent sold listings · ':'USD guide · ')+date(backupRaw(c)?(q.reviewedAt||q.date):q.date):'Current guide unavailable'}</span><button type="button" data-card="${c.id}">Card &amp; sources ↗</button></div></div>
  </article>`;
 }).join('')||'<div class="empty-state"><h3>No matching cards.</h3><button type="button" id="reset-filters" class="button secondary">Clear filters</button></div>';
 else $('#card-table').innerHTML=`<table class="card-data-table"><thead><tr><th>${curated?'Exact card':'Rank / exact card'}</th><th>Printing</th><th>Raw USD</th>${curated?'':'<th>PSA 9</th><th>PSA 10</th>'}<th>Observed change</th><th>Observed period</th></tr></thead><tbody>${list.map(c=>{
  const h=cardWindow(c);
  return `<tr><td><button type="button" class="table-card" data-card="${c.id}">${image(c)}<span><b>${curated?'':'#'+c.rank+' · '}${esc(c.name)}</b><small>${esc(c.set)} · ${esc(c.number)}</small></span></button></td><td>${esc(c.printing)}</td><td><b>${priceText(c,true)}</b><small class="currency-note">${noCurrent(c)?'No current price':esc(rawStatus(c)||(backupRaw(c)?'Reviewed from recent sold listings · ':'')+date(backupRaw(c)?(c.quotes.Raw.reviewedAt||c.quotes.Raw.date):c.quotes.Raw?.date))}</small></td>${curated?'':'<td>Pending</td><td>Pending</td>'}<td>${pct(M.observedChange(h.first,h.last))}</td><td>${h.first?date(h.first.date)+' → '+date(h.last.date):'Unavailable'}</td></tr>`;
 }).join('')||`<tr><td colspan="${curated?5:7}">No matching cards.</td></tr>`}</tbody></table>`;
 imageFallback(state.view==='gallery'?$('#card-gallery'):$('#card-table'));
}
function activateCardTab(t,focus=false){$$('[data-card-tab]').forEach(b=>{const on=b.dataset.cardTab===t;b.setAttribute('aria-selected',String(on));b.tabIndex=on?0:-1;if(on&&focus)b.focus();});['overview','evidence','method'].forEach(x=>$('#card-'+x).hidden=x!==t);if(t==='overview')fitDialogChart();}
function heldSummary(c){const groups={};for(const x of data.history.exclusions.filter(x=>x.cardId===c.id))(groups[x.reason]||=[]).push(x);return Object.entries(groups).map(([reason,rows])=>`<article class="source-item"><strong>${rows.length} held observation${rows.length===1?'':'s'} · ${date(rows[0].date)}${rows.length>1?' → '+date(rows.at(-1).date):''}</strong><p>${esc(reason)}</p><p>Reported value${new Set(rows.map(x=>x.reportedValue)).size>1?'s':''}: ${[...new Set(rows.map(x=>x.reportedValue))].map(v=>money(v,'USD',true)).join(', ')}. Original amounts and archive links appear in the table below.</p></article>`).join('');}
function showCard(id){
 const c=byId(id);if(!c)return;const q=c.quotes.Raw||{},h=histories[c.id],b=bounds(h),archive=sourceLink;
 $('#dialog-content').innerHTML=`<div class="dialog-layout"><div class="dialog-image">${c.imageExactPrinting===true?`<button class="artwork-open" type="button" aria-label="Enlarge ${esc(c.name)} artwork">${image(c,true)}<span>View full artwork ↗</span></button>`:image(c,true)}<p class="reference-note">${esc(c.imageNote)}</p><small>Catalogue artwork · ${esc(c.imageProvider)}</small><a href="${esc(c.imageSource)}" target="_blank" rel="noopener noreferrer">Artwork source ↗</a></div><div class="dialog-main"><span class="eyebrow">${viewLabel} / ${curated?c.year:'RANK '+c.rank} / ENGLISH</span><h2 id="dialog-title">${esc(c.name)}</h2><p class="dialog-meta">${esc(c.set)} · ${esc(c.number)}${c.rarity?' · '+esc(c.rarity):''}</p>${indexBuy(c)}<span class="printing-label">${esc(c.printing)}</span><div class="dialog-tabs" role="tablist" aria-label="Card research">${['overview','evidence','method'].map((t,i)=>`<button type="button" role="tab" id="tab-${t}" data-card-tab="${t}" aria-selected="${i===0}" tabindex="${i===0?0:-1}" aria-controls="card-${t}">${t==='method'?'Card details':t[0].toUpperCase()+t.slice(1)}</button>`).join('')}</div><section id="card-overview" role="tabpanel" aria-labelledby="tab-overview">${rawNotice(c)}<span class="kicker">DATED RAW GUIDE / ${M.positive(q.price)?date(q.date):'CURRENT GUIDE UNAVAILABLE'} / USD</span><div class="three-bars">${(curated?['Raw']:grades).map(g=>`<div class="scenario-row"><span>${g}</span><div class="scenario-track ${g==='Raw'?'':'pending'}"><span style="width:${g==='Raw'&&M.positive(q.price)&&!noCurrent(c)?100:0}%"></span></div><b>${g==='Raw'?(noCurrent(c)?'No current price':money(q.price)):'Pending'}</b></div>`).join('')}</div><p class="scenario-note">${curated?'The Raw guide combines conditions.':'Raw guide combines conditions. PSA values are pending; the three outcomes stay separate.'}</p>${c.historyNote?`<p class="data-note">${esc(c.historyNote)}</p>`:''}<div class="individual-history"><h3>Raw USD history · ${esc(c.printing)}</h3>${chartSVG(h,{width:650,height:145,currency:true,label:c.name+' '+c.printing+' archived Raw USD guides'})}</div><div class="dialog-history-stats"><div><span>First observed</span><b>${b.first?money(b.first.value):'—'}</b></div><div><span>Observed change</span><b>${pct(M.observedChange(b.first,b.last))}</b></div><div><span>Priced dates</span><b>${b.valid.length} / ${h.length}</b></div></div><p class="scenario-note">${b.first?date(b.first.date)+' → '+date(b.last.date):'No usable observations'}. Monthly sampling in 2024–25; daily in 2026. January 2024 unavailable. Missing and held sampled prices break the line.</p><div class="direct-source-links">${q.source?`<a href="${esc(q.source)}" target="_blank" rel="noopener noreferrer">Card price source ↗</a> · `:''}<a href="${archive(q.date||data.release.sourceDate)}" target="_blank" rel="noopener noreferrer">Dated source receipt ↗</a></div></section><section id="card-evidence" role="tabpanel" aria-labelledby="tab-evidence" hidden><article class="source-item"><strong>${money(q.price,'USD',true)} · Raw · ${esc(c.printing)}</strong><p>${M.positive(q.price)?'TCGplayer marketPrice via TCGCSV · '+date(q.date):'No usable current guide in the latest source. Older observations remain in the history'}. Product ${c.productId}; exact printing ${esc(c.printing)}. This is a combined-condition guide, not a checked individual sale.</p></article>${heldSummary(c)}${c.historyCaveat?`<article class="source-item"><strong>Source-guide change retained</strong><p>${esc(c.historyCaveat)}</p></article>`:''}<div class="history-table" tabindex="0" role="region" aria-label="Historical prices; scroll for all observations"><table><caption>All sampled guide observations · newest first</caption><thead><tr><th>Date</th><th>USD guide</th><th>Source</th></tr></thead><tbody>${[...h].reverse().map(p=>`<tr><td>${date(p.date)}</td><td>${p.excludedReason?'Held '+money(p.reportedValue,'USD',true):money(p.value,'USD',true)+(p.value==null?' · gap':'')}</td><td><a href="${archive(p.date)}" target="_blank" rel="noopener noreferrer">Source ↗</a></td></tr>`).join('')}</tbody></table></div><p class="scenario-note">A repeated price is a repeated guide observation; it does not prove another sale. Source dates are linked alongside each observation.</p></section><section id="card-method" role="tabpanel" aria-labelledby="tab-method" hidden><h3>One printing. One price series.</h3><p class="top50-card-context">English · ${esc(c.set)} · ${esc(c.number)} · ${esc(c.printing)}. Product ID ${c.productId}; price series matched by product ID and printing together.</p><p class="top50-card-context">Earlier prices are a retrospective view of today’s selection, not a list chosen in 2024.</p><p class="top50-card-context">${esc(c.imageNote)} The catalogue picture is a reference, not evidence of a particular physical copy’s condition or authenticity.</p>${curated?'':'<p class="top50-card-context">PSA 10 is shown on the modern index where a reviewed last sale is available. PSA 9 is not shown. Sales volumes and population stay pending. No grading multiplier, estimated price or private collection record is used.</p>'}</section></div></div>`;
 dialogChart={points:h,label:c.name+' '+c.printing+' archived Raw USD guides'};imageFallback($('#dialog-content'));$('#card-dialog').showModal();fitDialogChart();
}
function renderStatic(){
 const sets=[...new Set(cards.map(c=>c.set))];
 $$('[data-brand]').forEach(i=>i.src=i.dataset.brand==='logo'?'assets/logo.png':'assets/family.png');
 $('#cards-source-date').textContent='Guides · '+date(data.release.sourceDate);
 if(curated){
  const coverage=data.release.coverage;
  $('#collection-coverage').textContent=coverage.priced+' current Raw guides · '+coverage.stale+' earlier guides';
 }
 $('#card-fan').innerHTML=(data.heroIds||cards.slice(0,6).map(c=>c.id)).map(id=>image(byId(id),false,true).replace('<img ','<img class="fan-card" ')).join('');
 $('#set-filter').innerHTML+=[...sets].sort().map(s=>`<option value="${esc(s)}">${esc(s)}</option>`).join('');
 const eraFilter=$('#era-filter');
 if(eraFilter){
  const count=kind=>cards.filter(c=>era(c)===kind).length;
  const classic=eraFilter.querySelector('option[value="classic"]');
  const modern=eraFilter.querySelector('option[value="modern"]');
  if(classic)classic.textContent='Classics · '+count('classic');
  if(modern)modern.textContent='Modern · '+count('modern');
 }
 $('#auction-highlights').innerHTML=data.auctions.map(a=>`<article class="auction-card"><span class="auction-year">${a.year}</span><span class="pill">${esc(a.category)}</span><h3>${esc(a.card)}</h3><p>${esc(a.grader)} ${esc(a.grade)} · ${date(a.saleDate)}</p><div class="auction-value">${money(a.reportedResult)}</div><p>Published auction result · USD<br>Includes buyer’s premium</p><p class="auction-context">${esc(a.collectorContext)}</p><a href="${esc(a.originalAuctionUrl)}" target="_blank" rel="noopener noreferrer">Inspect the original ${esc(a.auctionHouse)} lot ↗</a></article>`).join('');
}
root.addEventListener('click',e=>{
 if(e.target.closest('.shop-inline a'))return;
 const card=e.target.closest('[data-card]');if(card){showCard(card.dataset.card);return;}
 for(const key of ['grade','period','cohort']){const b=e.target.closest('[data-'+key+']');if(b){state[key]=b.dataset[key];renderChart();renderCards();return;}}
 const view=e.target.closest('[data-view]');if(view){state.view=view.dataset.view;renderCards();return;}
 const tab=e.target.closest('[data-card-tab]');if(tab){activateCardTab(tab.dataset.cardTab);return;}
 if(e.target.closest('.dialog-close')){e.target.closest('dialog').close();return;}
 if(e.target.closest('#reset-filters')){state.query='';state.set='all';state.era='all';if($('#era-filter'))$('#era-filter').value='all';$('#card-search').value='';$('#set-filter').value='all';renderCards();return;}
 const menu=e.target.closest('.mobile-menu');if(menu){const open=menu.getAttribute('aria-expanded')!=='true';menu.setAttribute('aria-expanded',String(open));$('#site-nav').classList.toggle('open',open);}
});
root.addEventListener('keydown',e=>{const tab=e.target.closest('[data-card-tab]');if(!tab||!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;const tabs=['overview','evidence','method'],i=tabs.indexOf(tab.dataset.cardTab),next=e.key==='Home'?0:e.key==='End'?2:(i+(e.key==='ArrowRight'?1:2))%3;e.preventDefault();activateCardTab(tabs[next],true);});
$('#era-filter')?.addEventListener('change',e=>{state.era=e.target.value;renderCards();});
$('#card-search').addEventListener('input',e=>{state.query=e.target.value;renderCards();});$('#set-filter').addEventListener('change',e=>{state.set=e.target.value;renderCards();});$('#card-sort').addEventListener('change',e=>{state.sort=e.target.value;renderCards();});$('#chart-scrub').addEventListener('input',e=>inspect(Number(e.target.value)));
let resizeTimer;window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{renderChart();fitDialogChart();},120);});
renderStatic();renderChart();renderCards();imageFallback();
})();
