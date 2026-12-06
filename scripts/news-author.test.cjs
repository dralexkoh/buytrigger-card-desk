const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const source=fs.readFileSync(path.join(__dirname,'../site.js'),'utf8');
const esc=source.match(/^const esc=.+;$/m)?.[0];
const render=source.match(/^function newsAuthor\(w\)\{.+\}$/m)?.[0];
assert.ok(esc&&render,'News byline renderer must remain testable');
const newsAuthor=vm.runInNewContext(esc+'\n'+render+'\nnewsAuthor');
test('recorded correspondent names use the owner-approved plain public byline',()=>{
 for(const name of ['Elliot Reed','Hana Mori','Theo Brooks','Zara Chen']){
  const html=newsAuthor({author:{type:'named_ai_correspondent',name}});
  assert.ok(html.includes(name));
  assert.doesNotMatch(html,/AI correspondent/);
 }
});
test('unsigned news does not acquire a fictional author and names remain escaped',()=>{
 assert.match(newsAuthor({}),/BuyTrigger\.Cards.*Newsroom/);
 assert.doesNotMatch(newsAuthor({}),/AI correspondent/);
 const html=newsAuthor({author:{type:'named_ai_correspondent',name:'<script>bad</script>'}});
 assert.doesNotMatch(html,/<script>/);
 assert.match(html,/&lt;script&gt;/);
});

const dateLabelLine=source.match(/^const dateLabel=.+;$/m)?.[0];
assert.ok(dateLabelLine,'Date label must stay available to list cards');
const wireRenderer=source.slice(source.indexOf('function wire(w)'),source.indexOf('function homeWire('));
const wire=vm.runInNewContext(esc+'\n'+dateLabelLine+'\n'+wireRenderer+'\nwire',{URL,E:{}});
const storyHelpers=source.slice(source.indexOf('function wirePhotos('),source.indexOf('function homeWire('));
const story=vm.runInNewContext(esc+'\n'+storyHelpers+'\n({wirePhotos,wirePlayer,wireSummary,newsParagraphs,newsMediaCredit,wireContext,newsVisual})',{URL,E:{}});

test('Newsroom list cards show a thumbnail, tag, date, headline, clamped dek and Read story link',()=>{
 const html=wire({
  id:'photo-brief',category:'Auctions',date:'2026-11-05',displayDate:'5 Nov',kind:'Auction',
  title:'Test <brief>',summary:'Reported by the original publisher.\n\nUsual note: leave this off the list.\n\nThe numbers\n\nhttps://x.com/someone/status/1',
  url:'https://publisher.example/lot',sourceLabel:'Publisher',
  ctaUrl:'https://catalogue.example/card',ctaLabel:'See the card',
  image:'assets/card.webp',imageAlt:'Exact auction card',imageCredit:'Photo: Original publisher.',
  imageSourceUrl:'https://publisher.example/photo',
  author:{type:'named_ai_correspondent',name:'Elliot Reed'},
  visualMark:'youtube-player',
 });
 assert.match(html,/href="news\/photo-brief\/"/);
 assert.match(html,/class="wire-category">Auctions/);
 assert.match(html,/datetime="2026-11-05">5 Nov/);
 assert.match(html,/Test &lt;brief&gt;/);
 assert.match(html,/class="wire-dek">Reported by the original publisher\./);
 assert.match(html,/class="wire-read" href="news\/photo-brief\/">Read story/);
 assert.match(html,/src="assets\/card\.webp"/);
 assert.match(html,/alt="Exact auction card"/);
 assert.equal((html.match(/<p /g)||[]).length,1);
 assert.doesNotMatch(html,/Usual note|The numbers|Source:|Image source|publisher\.example|catalogue\.example|See the card|Elliot Reed|Photo: Original publisher|youtube|twitter-tweet|x\.com|iframe/);
});

test('Newsroom list uses an explicit dek and otherwise the first non-note paragraph',()=>{
 const explicit=wire({id:'dek-brief',title:'Dek',date:'2026-11-05',displayDate:'5 Nov',category:'Culture',dek:'A <dek> line. https://x.com/a/status/1',summary:'Not this lead.'});
 assert.match(explicit,/class="wire-dek">A &lt;dek&gt; line\./);
 assert.doesNotMatch(explicit,/Not this lead|x\.com/);
 const fallback=wire({id:'note-brief',title:'Note',date:'2026-11-05',displayDate:'5 Nov',category:'Culture',summary:'The numbers\n\nActual lead sentence here.'});
 assert.match(fallback,/Actual lead sentence here\./);
 assert.doesNotMatch(fallback,/The numbers/);
});

test('full story keeps internal links, credits and a playable footage preview',()=>{
 const html=story.wireContext({ctaUrl:'#journal',ctaLabel:'More collecting stories'})+story.newsVisual({visual:'linked-video',image:'https://i.ytimg.com/vi/uIMCHihZxdw/mqdefault.jpg',imageAlt:'Surveillance preview',imageSourceUrl:'https://www.youtube.com/watch?v=uIMCHihZxdw'},true)+story.newsMediaCredit({visual:'linked-video',image:'https://i.ytimg.com/vi/uIMCHihZxdw/mqdefault.jpg',imageAlt:'Surveillance preview',imageSourceUrl:'https://www.youtube.com/watch?v=uIMCHihZxdw',imageCredit:'Surveillance footage.'});
 assert.match(html,/href="#journal"/);
 assert.equal((html.match(/href="https:\/\/www\.youtube\.com/g)||[]).length,1);
 assert.match(html,/aria-label="Watch footage"/);
 assert.match(html,/Surveillance footage\./);
 assert.doesNotMatch(story.wireContext({ctaUrl:'https://catalogue.example/card',ctaLabel:'See the card'}),/catalogue\.example|See the card/);
});

test('release roundups keep readable paragraphs and only embed the reviewed YouTube format',()=>{
 const brief={id:'launch',date:'2026-11-06',displayDate:'6 Nov',title:'The launch',summary:'First <scene>.\n\nSecond scene.',
  visual:'editorial-ink',visualMark:'youtube-player',image:'assets/hunt.webp',url:'https://www.youtube.com/watch?v=MF1-zIXcKIQ'};
 const html=story.wireSummary(brief)+story.wirePlayer(brief);
 assert.match(html,/<p>First &lt;scene&gt;\.<\/p><p>Second scene\.<\/p>/);
 assert.match(html,/src="https:\/\/www\.youtube\.com\/embed\/MF1-zIXcKIQ"/);
 assert.doesNotMatch(story.wirePlayer({...brief,url:'https://www.youtube.com.example/watch?v=MF1-zIXcKIQ'}),/<iframe/);
 assert.doesNotMatch(story.wirePlayer({...brief,visualMark:null}),/<iframe/);
 const list=wire(brief);
 assert.match(list,/class="wire-dek">First &lt;scene&gt;\./);
 assert.doesNotMatch(list,/Second scene|<iframe/);
});

test('photo stories render only scoped original X posts on the full story',()=>{
 const review=[
  {label:'Rainy queue',caption:'Best Buy <queue>',url:'https://x.com/Luckstruck9/status/2118696257661042759'},
  {label:'Wrong host',caption:'Reject',url:'https://x.com.example/account/status/2118696257661042759'}
 ];
 const photos=vm.runInNewContext(esc+'\n'+storyHelpers+'\nwirePhotos',{URL,E:{wirePhotoStories:{launch:review}}});
 const brief={id:'launch',date:'2026-11-06',displayDate:'6 Nov',summary:'The release day',title:'Launch',category:'Releases'};
 assert.match(photos(brief),/Release day in photos/);
 assert.match(photos(brief),/Best Buy &lt;queue&gt;/);
 assert.match(photos(brief),/data-dnt="true"/);
 assert.doesNotMatch(photos(brief),/Wrong host|x\.com\.example/);
 assert.doesNotMatch(photos({...brief,id:'other'}),/twitter-tweet/);
 assert.doesNotMatch(wire(brief),/twitter-tweet|x\.com|Release day in photos/);
});

test('every published brief stays a summary in the newsroom list',()=>{
 const editorial=fs.readFileSync(path.join(__dirname,'../editorial.js'),'utf8');
 const ctx={window:{}};
 vm.runInNewContext(editorial,ctx);
 for(const item of ctx.window.BT_EDITORIAL.wire){
  const html=wire(item);
  assert.equal((html.match(/<p /g)||[]).length<=1,true,item.id);
  assert.match(html,new RegExp('href="news/'+item.id+'/".*Read story|Read story'),item.id);
  assert.match(html,/Read story/,item.id);
  const visible=html.replace(/<[^>]+>/g,' ');
  assert.doesNotMatch(visible,/Usual note|The numbers|Amplification|https?:\/\/|(^|\s)x\.com\//,item.id);
 }
});
