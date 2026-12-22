from pathlib import Path
from bs4 import BeautifulSoup
import json, html, shutil, hashlib, subprocess
from urllib.parse import urlencode
from datetime import datetime, timezone
from email.utils import format_datetime
from editorial_visuals import validate_editorial_visuals
from chase_cards import render_chase_cards
from card_images import card_images
from ebay_cards import render_ebay_block, render_ebay_cards, check_rendered_news_placements, render_news_paragraphs, news_standfirst
from ebay_citations import tag_tree
from xml.sax.saxutils import escape
import site_seo as seo
from digest_signup import digest_signup_html
from thirtieth_prices import publish_price_page as publish_thirtieth_prices, PRICE_PAGE_URL as THIRTIETH_PRICE_URL, source_date as thirtieth_source_date
from tcg_modern_prices import publish_price_page as publish_modern_prices, PRICE_PAGE_URL as MODERN_PRICE_URL, source_date as modern_source_date
from delta_reign_prices import publish_price_page as publish_delta_reign_prices, PRICE_PAGE_URL as DELTA_REIGN_PRICE_URL, source_date as delta_reign_source_date
from sv_151_prices import publish_price_page as publish_sv_151_prices, PRICE_PAGE_URL as SV_151_PRICE_URL, source_date as sv_151_source_date
from prismatic_evolutions_prices import publish_price_page as publish_prismatic_evolutions_prices, PRICE_PAGE_URL as PRISMATIC_EVOLUTIONS_PRICE_URL, source_date as prismatic_evolutions_source_date
from paldean_fates_prices import publish_price_page as publish_paldean_fates_prices, PRICE_PAGE_URL as PALDEAN_FATES_PRICE_URL, source_date as paldean_fates_source_date
from crown_zenith_prices import publish_price_page as publish_crown_zenith_prices, PRICE_PAGE_URL as CROWN_ZENITH_PRICE_URL, source_date as crown_zenith_source_date
from fusion_strike_prices import publish_price_page as publish_fusion_strike_prices, PRICE_PAGE_URL as FUSION_STRIKE_PRICE_URL, source_date as fusion_strike_source_date
from surging_sparks_prices import publish_price_page as publish_surging_sparks_prices, PRICE_PAGE_URL as SURGING_SPARKS_PRICE_URL, source_date as surging_sparks_source_date
from destined_rivals_prices import publish_price_page as publish_destined_rivals_prices, PRICE_PAGE_URL as DESTINED_RIVALS_PRICE_URL, source_date as destined_rivals_source_date
from ascended_heroes_prices import publish_price_page as publish_ascended_heroes_prices, PRICE_PAGE_URL as ASCENDED_HEROES_PRICE_URL, source_date as ascended_heroes_prices_source_date
from pitch_black_prices import publish_price_page as publish_pitch_black_prices, PRICE_PAGE_URL as PITCH_BLACK_PRICE_URL, source_date as pitch_black_prices_source_date
from mega_evolution_prices import publish_price_page as publish_mega_evolution_prices, PRICE_PAGE_URL as MEGA_EVOLUTION_PRICE_URL, source_date as mega_evolution_prices_source_date
from chaos_rising_prices import publish_price_page as publish_chaos_rising_prices, PRICE_PAGE_URL as CHAOS_RISING_PRICE_URL, source_date as chaos_rising_prices_source_date
from phantasmal_flames_prices import publish_price_page as publish_phantasmal_flames_prices, PRICE_PAGE_URL as PHANTASMAL_FLAMES_PRICE_URL, source_date as phantasmal_flames_prices_source_date
from perfect_order_prices import publish_price_page as publish_perfect_order_prices, PRICE_PAGE_URL as PERFECT_ORDER_PRICE_URL, source_date as perfect_order_prices_source_date
from paldea_evolved_prices import publish_price_page as publish_paldea_evolved_prices, PRICE_PAGE_URL as PALDEA_EVOLVED_PRICE_URL, source_date as paldea_evolved_prices_source_date
from obsidian_flames_prices import publish_price_page as publish_obsidian_flames_prices, PRICE_PAGE_URL as OBSIDIAN_FLAMES_PRICE_URL, source_date as obsidian_flames_prices_source_date
from twilight_masquerade_prices import publish_price_page as publish_twilight_masquerade_prices, PRICE_PAGE_URL as TWILIGHT_MASQUERADE_PRICE_URL, source_date as twilight_masquerade_prices_source_date
from black_bolt_prices import publish_price_page as publish_black_bolt_prices, PRICE_PAGE_URL as BLACK_BOLT_PRICE_URL, source_date as black_bolt_prices_source_date
from white_flare_prices import publish_price_page as publish_white_flare_prices, PRICE_PAGE_URL as WHITE_FLARE_PRICE_URL, source_date as white_flare_prices_source_date
from evolving_skies_prices import publish_price_page as publish_evolving_skies_prices, PRICE_PAGE_URL as EVOLVING_SKIES_PRICE_URL, source_date as evolving_skies_prices_source_date
from silver_tempest_prices import publish_price_page as publish_silver_tempest_prices, PRICE_PAGE_URL as SILVER_TEMPEST_PRICE_URL, source_date as silver_tempest_prices_source_date
from lost_origin_prices import publish_price_page as publish_lost_origin_prices, PRICE_PAGE_URL as LOST_ORIGIN_PRICE_URL, source_date as lost_origin_prices_source_date
from scarlet_violet_prices import publish_price_page as publish_scarlet_violet_prices, PRICE_PAGE_URL as SCARLET_VIOLET_PRICE_URL, source_date as scarlet_violet_prices_source_date
from paradox_rift_prices import publish_price_page as publish_paradox_rift_prices, PRICE_PAGE_URL as PARADOX_RIFT_PRICE_URL, source_date as paradox_rift_prices_source_date
from temporal_forces_prices import publish_price_page as publish_temporal_forces_prices, PRICE_PAGE_URL as TEMPORAL_FORCES_PRICE_URL, source_date as temporal_forces_prices_source_date
from shrouded_fable_prices import publish_price_page as publish_shrouded_fable_prices, PRICE_PAGE_URL as SHROUDED_FABLE_PRICE_URL, source_date as shrouded_fable_prices_source_date
from stellar_crown_prices import publish_price_page as publish_stellar_crown_prices, PRICE_PAGE_URL as STELLAR_CROWN_PRICE_URL, source_date as stellar_crown_prices_source_date
from journey_together_prices import publish_price_page as publish_journey_together_prices, PRICE_PAGE_URL as JOURNEY_TOGETHER_PRICE_URL, source_date as journey_together_prices_source_date
from brilliant_stars_prices import publish_price_page as publish_brilliant_stars_prices, PRICE_PAGE_URL as BRILLIANT_STARS_PRICE_URL, source_date as brilliant_stars_prices_source_date
from astral_radiance_prices import publish_price_page as publish_astral_radiance_prices, PRICE_PAGE_URL as ASTRAL_RADIANCE_PRICE_URL, source_date as astral_radiance_prices_source_date
from chilling_reign_prices import publish_price_page as publish_chilling_reign_prices, PRICE_PAGE_URL as CHILLING_REIGN_PRICE_URL, source_date as chilling_reign_prices_source_date
from battle_styles_prices import publish_price_page as publish_battle_styles_prices, PRICE_PAGE_URL as BATTLE_STYLES_PRICE_URL, source_date as battle_styles_prices_source_date
from celebrations_prices import publish_price_page as publish_celebrations_prices, PRICE_PAGE_URL as CELEBRATIONS_PRICE_URL, source_date as celebrations_prices_source_date
from raw_price_page import absolutize_document_nav, root_absolute_href
from undervalued_raw import overlay_english_raw

def absolutize_story_links(page):
 """Root-absolute internal links, so a nested story does not depend on its directory or <base>."""
 local={tag.get('id') for tag in page.find_all(id=True)}
 for link in page.select('a[href]'):
  href=link.get('href') or ''
  if href.startswith('#') and href[1:] in local:continue
  link['href']=root_absolute_href(href)
 for link in page.select('link[rel=alternate][href]'):
  link['href']=root_absolute_href(link.get('href') or '')

def advertise_main_html():
 return (
  '<section class="page-intro"><span class="kicker red-text">ADVERTISE / SPONSOR</span>'
  '<h1>Put your brand<br>among the cards<span class="red-text">.</span></h1>'
  '<p>BuyTrigger.Cards is read by Pokémon TCG collectors in the UK and worldwide. They come for verified news and market prices.</p>'
  '<a class="btn red" href="mailto:hello@buytrigger.cards?subject=Advertising%20enquiry">Email the desk ↗</a>'
  '<p class="advertise-email">hello@buytrigger.cards</p></section>'
  '<section class="section"><div class="method-grid">'
  '<article class="method-card"><h3>Who reads the site</h3><p>UK and worldwide Pokémon TCG collectors interested in news and market prices.</p></article>'
  '<article class="method-card"><h3>Ways to take part</h3><ul class="advertise-options">'
  '<li>Sponsored Feature placement</li>'
  '<li>A sponsor slot in the weekly Substack digest, BuyTrigger.Cards Weekly</li>'
  '<li>Newsletter or site banner</li>'
  '<li>Drops partnerships</li>'
  '</ul></article>'
  '<article class="method-card"><h3>Sponsored content is labelled</h3><p>All sponsored content is labelled. Sponsors do not set our card rankings or editorial conclusions.</p></article>'
  '<article class="method-card" id="audience-figures"><span class="kicker red-text">Placeholder</span><h3>Audience figures coming soon</h3><p>This placeholder stands in for traffic, subscriber and audience numbers. None are stated on this page.</p></article>'
  '</div><a class="text-link" href="index.html#funding">Advertising and affiliate disclosures →</a></section>'
 )

P=Path(__file__).resolve().parents[1];D=P/'dist';BASE='https://buytrigger.cards/'
# Existing item IDs remain stable across the custom-domain move.
FEED_GUID_BASE='https://dralexkoh.github.io/buytrigger-card-desk/'
BRAND='BuyTrigger.Cards';BYLINE='BuyTrigger Cards'
if D.exists():shutil.rmtree(D)
D.mkdir()
FILES=['public-targets.js','public-targets.css','public-targets-config.json','future-grails.json','shared-market-engine.js','shared-market.js','shared-market.css','shared-market-config.json','market-config.json','article-authors.js','article-features.css','commerce.js','commerce.css','refinement.css','index-refinement.css','card-art.js','homepage.css','typography.css','CNAME','analytics.js','analytics-config.json','index.html','tcg-modern-index.html','site.css','header.css','social.css','site.js','black-friday-deals.js','gift-guide.js','social.js','modern.css','modern.js','catalogue.js','editorial.js','market-engine.js','market-history.js','market-release.json','image-sources.json','market-sources.json','top-50.html','top50.css','top50.js','top50-data.js','top50-feature.js','top50-release.json','top50-sources.json','top50-image-sources.json','refresh-status.js','refresh-status.json']
FILES+=['bluechip-raw-archive.html','bluechip-engine.js','bluechip.js','bluechip.css','bluechip-release.json']
FILES+=['bluechip-collection-data.js','bluechip-collection-sources.json']
FILES+=['grading-calculator.js','grading-calculator.css']
FILES+=['thirtieth-engine.js','thirtieth.js','thirtieth.css','thirtieth-catalogue.json','thirtieth-release.json']
FILES+=['set-index-engine.js','delta-reign.js','delta-reign-market-snapshot.json','sv-151.js','sv-151-market-snapshot.json','prismatic-evolutions.js','prismatic-evolutions-market-snapshot.json','thirtieth-market-snapshot.json','paldean-fates.js','paldean-fates-market-snapshot.json','crown-zenith.js','crown-zenith-market-snapshot.json','fusion-strike.js','fusion-strike-market-snapshot.json','surging-sparks.js','surging-sparks-market-snapshot.json','destined-rivals.js','destined-rivals-market-snapshot.json','ascended-heroes.js','ascended-heroes-market-snapshot.json','pitch-black.js','pitch-black-market-snapshot.json','mega-evolution.js','mega-evolution-market-snapshot.json','chaos-rising.js','chaos-rising-market-snapshot.json','phantasmal-flames.js','phantasmal-flames-market-snapshot.json','perfect-order.js','perfect-order-market-snapshot.json','paldea-evolved.js','paldea-evolved-market-snapshot.json','obsidian-flames.js','obsidian-flames-market-snapshot.json','twilight-masquerade.js','twilight-masquerade-market-snapshot.json','black-bolt.js','black-bolt-market-snapshot.json','white-flare.js','white-flare-market-snapshot.json','evolving-skies.js','evolving-skies-market-snapshot.json','silver-tempest.js','silver-tempest-market-snapshot.json','lost-origin.js','lost-origin-market-snapshot.json','scarlet-violet.js','scarlet-violet-market-snapshot.json','paradox-rift.js','paradox-rift-market-snapshot.json','temporal-forces.js','temporal-forces-market-snapshot.json','shrouded-fable.js','shrouded-fable-market-snapshot.json','stellar-crown.js','stellar-crown-market-snapshot.json','journey-together.js','journey-together-market-snapshot.json','brilliant-stars.js','brilliant-stars-market-snapshot.json','astral-radiance.js','astral-radiance-market-snapshot.json','chilling-reign.js','chilling-reign-market-snapshot.json','battle-styles.js','battle-styles-market-snapshot.json','celebrations.js','celebrations-market-snapshot.json']
FILES+=['psa10-public.js','prices-table.js','prices-table.css']
for name in FILES:shutil.copy2(P/name,D/name)
bluechip=json.loads((P/'bluechip-release.json').read_text())
bluechip_check=json.loads(subprocess.check_output(['node','-e',"const fs=require('node:fs'),B=require('./bluechip-engine.js');const d=JSON.parse(fs.readFileSync('bluechip-release.json'));process.stdout.write(JSON.stringify(B.review(d)));"],cwd=P))
if bluechip.get('status')=='released' and not bluechip_check['published']:raise ValueError('BlueChip release held: '+'; '.join(bluechip_check['issues']))
public_bluechip=bluechip if bluechip_check['published'] else {k:bluechip[k] for k in ['status','asOf','sourceSystem','constituentCount','rankingGrade','rankingBasis','weightingMethod','performanceStatus']}
if not bluechip_check['published']:public_bluechip['cards']=[]
(D/'bluechip-data.js').write_text('window.BT_BLUECHIP='+json.dumps(public_bluechip,ensure_ascii=False).replace('</','<\\/')+';\n')
shutil.copytree(P/'assets',D/'assets')
shutil.copytree(P/'data/market-cache',D/'data/market-cache')
rosters=P/'data'/'market-rosters'
if rosters.is_dir():shutil.copytree(rosters,D/'data'/'market-rosters')
# Public, immutable collector receipts only; no operational state or private files.
refresh=P/'data'/'refresh'
if refresh.exists():
 for folder in ['receipts','observations','review']:
  for receipt in (refresh/folder).rglob('*.json'):
   target=D/receipt.relative_to(P);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(receipt,target)
drops=json.loads((P/'drops.json').read_text())
from validate_drops import validate_drops
validate_drops(drops,P)
(D/'drops.js').write_text('window.BT_DROPS='+json.dumps(drops,ensure_ascii=False)+';\n')
from drops_offers import validate_offers
commerce=json.loads((P/'commerce.json').read_text())
offers=json.loads((P/'drops-offers.json').read_text())
validate_offers(offers,commerce)
published=dict(commerce)
published['cardImages']=card_images(P)
(D/'commerce-data.js').write_text('window.BT_COMMERCE='+json.dumps(published,ensure_ascii=False)+';\nwindow.BT_DROPS_OFFERS='+json.dumps(offers,ensure_ascii=False)+';\n')
e=json.loads((P/'editorial.json').read_text())
validate_editorial_visuals(e,P)
from build_tracking_catalogue import create_catalogue
traffic_catalogue=create_catalogue(e)
(D/'traffic-catalogue.json').write_text(json.dumps(traffic_catalogue,ensure_ascii=False)+'\n')
(D/'tracking-catalogue.js').write_text('window.BT_TRAFFIC_CATALOGUE='+json.dumps(traffic_catalogue,ensure_ascii=False).replace('</','<\\/')+';\n')
authors=json.loads(subprocess.check_output(['node',str(P/'scripts/render_article_authors.cjs')],input=json.dumps(e['articles']).encode()))
featured=next(a for a in e['articles'] if a['slug']==e.get('featuredArticle','psa-value-returns'))
assert featured.get('image') and (P/featured['image']).is_file(), 'Featured story needs real editorial artwork'
for a in e['articles']:
 soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']='read/'+a['slug'];soup.head.insert(0,soup.new_tag('base',href='../../'))
 soup.title.string=a['title']+' · '+BRAND;url=BASE+'stories/'+a['slug']+'/'
 soup.select_one('link[rel=canonical]')['href']=url
 for key,val in [('og:title',a['title']+' · '+BRAND),('og:description',a['summary']),('og:url',url),('og:type','article')]:soup.select_one('meta[property="'+key+'"]')['content']=val
 soup.select_one('meta[name=description]')['content']=a['summary']
 published=a.get('publishedAt',e['publishedAt']);modified=a.get('updatedAt',published)
 persons=[{'@type':'Person','name':person['name'],'url':url+'#author-'+person['id']} for person in authors[a['slug']]['people']]
 author=persons[0] if len(persons)==1 else persons if persons else {'@type':'Organization','name':BRAND}
 picture=a['image']
 image_schema,share_path,share_size=seo.schema_image(P,D,picture,kind='stories',slug=a['slug'],fallback_to_family=a['slug']=='welcome')
 seo.apply_share_tags(soup,url=url,title=a['title'],description=a['summary'],image=BASE+share_path,og_type='article')
 schema=seo.news_article_schema(headline=a['title'],url=url,date_published=published,date_modified=modified,image=image_schema,author=author,description=a['summary'])
 seo.set_json_ld(soup,schema)
 main=soup.select_one('main');main.clear()
 content=f'<header class="reading-head"><a class="back-link" href="index.html#journal">← Back to features</a><span class="kicker red-text">{html.escape(a["eyebrow"])}</span><h1>{html.escape(a["title"])}</h1><p>{html.escape(a["summary"])}</p>'+(authors[a['slug']]['byline'] or '<p>BuyTrigger Cards · Published '+html.escape(published)+(' · Source story '+html.escape(a['sourcePublishedAt']) if a.get('sourcePublishedAt') else '')+'</p>')+'</header>'
 cover_class = "story-cover full-image" if a.get("visualStyle") == "source-media-v1" else "story-cover"
 content+=f'<figure class="reading-image"><div class="{cover_class}"><img src="{picture}" style="object-fit:contain;background:#fff" alt="{html.escape(a["imageAlt"])}"></div><figcaption>{html.escape(a["imageCredit"])}</figcaption></figure>{render_chase_cards(a)}<div class="reading-layout"><article class="article-body">'
 for sec in a['sections']:content+=f'<section><h2>{html.escape(sec["heading"])}</h2>{sec["html"]}</section>'
 content+=authors[a['slug']]['profile']
 content+='<div class="source-box"><h3>Sources &amp; reading notes</h3>'+''.join(f'<a href="{html.escape(s["url"])}" rel="noopener noreferrer">{html.escape(s["label"])} ↗</a>' for s in a['sources'])+'</div><a class="btn red" href="index.html#journal">More features →</a></article></div>'+digest_signup_html(a['slug'])
 main.append(BeautifulSoup(content,'html.parser'));folder=D/'stories'/a['slug'];folder.mkdir(parents=True);(folder/'index.html').write_text(str(soup))
soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']='drops';soup.title.string='Drops · Release Calendar · BuyTrigger.Cards'
soup.select_one('link[rel=canonical]')['href']=BASE+'drops.html';soup.select_one('meta[property="og:url"]')['content']=BASE+'drops.html'
soup.select_one('meta[property="og:title"]')['content']='Drops · Release Calendar · BuyTrigger.Cards'
soup.select_one('meta[name=description]')['content']='Pokémon product release dates for the UK, US and Asia, with official sources and regional availability notes.'
soup.select_one('main').clear();soup.select_one('main').append(BeautifulSoup('<section class="page-intro"><h1>Pokémon release calendar</h1>'+''.join('<p>'+html.escape(x['title'])+' · '+x['date']+' · '+x['country']+' · <a href="'+x['sourceUrl']+'">Official source</a></p>' for x in drops['items'])+'</section>','html.parser'))
(D/'drops.html').write_text(str(soup))
release_day=datetime.strptime(json.loads((P/'refresh-status.json').read_text())['sourceDate'],'%Y-%m-%d')
release_as_of=f'{release_day.day} {release_day.strftime("%B")} {release_day.year}'
for route, filename, title, description in [('calculator','grading-calculator.html','Grading Calculator','Compare selling a card raw with grading. Calculate what you keep, break-even sale prices and a buy limit for each grade.'),('market','market.html','Market','Explore the existing card benchmarks and set trackers.'),('thirtieth','30th-anniversary-index.html','30th Anniversary Index','All 195 English 30th Anniversary cards, with a Raw market-guide total dated with the daily release. Chase cards, the 30 Pikachu and the RGB Mews keep their own charts. As of '+release_as_of+'.'),('delta-reign','delta-reign-index.html','Delta Reign Index','Follow all 141 English ME06: Delta Reign cards, with a Raw market-guide index starting at 100 on 6 November 2026 and dated prices as of '+release_as_of+'.'),('sv-151','sv-151-index.html','SV 151 Index','Follow all 207 English Scarlet & Violet 151 cards, with a Raw market-guide index and dated prices as of '+release_as_of+'.'),('prismatic-evolutions','prismatic-evolutions-index.html','Prismatic Evolutions Index','Follow 180 English Prismatic Evolutions cards, with a Raw market-guide index and dated prices as of '+release_as_of+'. The roster is the 180 English base printings, leaving out Poké Ball and Master Ball pattern versions.'),('paldean-fates','paldean-fates-index.html','Paldean Fates Index','All 245 English Paldean Fates cards, including the Shiny Vault, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('crown-zenith','crown-zenith-index.html','Crown Zenith Index','All 230 English Crown Zenith cards, including all 70 Galarian Gallery cards, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('fusion-strike','fusion-strike-index.html','Fusion Strike Index','All 284 English Fusion Strike cards, including Gengar VMAX 271/264, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('surging-sparks','surging-sparks-index.html','Surging Sparks Index','All 252 English Surging Sparks cards, including Pikachu ex 238/191, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('destined-rivals','destined-rivals-index.html','Destined Rivals Index','All 244 English Destined Rivals cards, including Team Rocket\'s Mewtwo ex 231/182, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('ascended-heroes','ascended-heroes-index.html','Ascended Heroes Index','Follow all 295 English ME: Ascended Heroes cards, leaving out Poké Ball, Friend Ball and Energy Symbol Pattern versions, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('pitch-black','pitch-black-index.html','Pitch Black Index','Follow all 120 English ME05: Pitch Black cards, including Mega Darkrai ex 116/084, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('mega-evolution','mega-evolution-index.html','Mega Evolution Index','Follow all 188 English ME01: Mega Evolution cards, including Mega Lucario ex 188/132, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('chaos-rising','chaos-rising-index.html','Chaos Rising Index','Follow all 122 English ME04: Chaos Rising cards, including Mega Greninja ex 116/086, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('phantasmal-flames','phantasmal-flames-index.html','Phantasmal Flames Index','Follow all 130 English ME02: Phantasmal Flames cards, including Mega Charizard X ex 125/094, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('perfect-order','perfect-order-index.html','Perfect Order Index','Follow all 124 English ME03: Perfect Order cards, including Mega Zygarde ex 124/088, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('paldea-evolved','paldea-evolved-index.html','Paldea Evolved Index','Follow all 279 English SV02: Paldea Evolved cards, including Magikarp 203/193, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('obsidian-flames','obsidian-flames-index.html','Obsidian Flames Index','Follow all 230 English SV03: Obsidian Flames cards, including Charizard ex 223/197, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('twilight-masquerade','twilight-masquerade-index.html','Twilight Masquerade Index','Follow all 226 English SV06: Twilight Masquerade cards, including Greninja ex 214/167, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('black-bolt','black-bolt-index.html','Black Bolt Index','Follow all 172 English SV: Black Bolt cards, including Victini 171/086, leaving out Poké Ball and Master Ball pattern versions, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('white-flare','white-flare-index.html','White Flare Index','Follow all 173 English SV: White Flare cards, including Victini 172/086, leaving out Poké Ball and Master Ball pattern versions, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('evolving-skies','evolving-skies-index.html','Evolving Skies Index','Follow all 237 English SWSH07: Evolving Skies cards, including Umbreon VMAX 215/203, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('silver-tempest','silver-tempest-index.html','Silver Tempest Index','Follow all 245 English Silver Tempest cards, including all 30 Trainer Gallery cards, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('lost-origin','lost-origin-index.html','Lost Origin Index','Follow all 247 English Lost Origin cards, including all 30 Trainer Gallery cards, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('scarlet-violet','scarlet-violet-index.html','Scarlet & Violet Index','Follow all 258 English SV01: Scarlet & Violet Base Set cards, including Gardevoir ex 245/198, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('paradox-rift','paradox-rift-index.html','Paradox Rift Index','Follow all 266 English SV04: Paradox Rift cards, including Groudon 199/182, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('temporal-forces','temporal-forces-index.html','Temporal Forces Index','Follow all 218 English SV05: Temporal Forces cards, including Gastly 177/162, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('shrouded-fable','shrouded-fable-index.html','Shrouded Fable Index','Follow all 99 English SV: Shrouded Fable cards, including Persian 078/064, leaving out eight reverse-holofoil-only basic Energy products, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('stellar-crown','stellar-crown-index.html','Stellar Crown Index','Follow all 175 English SV07: Stellar Crown cards, including Squirtle 148/142, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('journey-together','journey-together-index.html','Journey Together Index','Follow all 190 English SV09: Journey Together cards, including Lillie\'s Clefairy ex 184/159, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('brilliant-stars','brilliant-stars-index.html','Brilliant Stars Index','Follow all 216 English Brilliant Stars cards, including all 30 Trainer Gallery cards, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('astral-radiance','astral-radiance-index.html','Astral Radiance Index','Follow all 246 English Astral Radiance cards, including all 30 Trainer Gallery cards, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('chilling-reign','chilling-reign-index.html','Chilling Reign Index','Follow all 233 English SWSH06: Chilling Reign cards, including Blaziken VMAX 201/198, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('battle-styles','battle-styles-index.html','Battle Styles Index','Follow all 183 English SWSH05: Battle Styles cards, including Tyranitar V 155/163, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.'),('celebrations','celebrations-index.html','Celebrations Index','Follow all 50 English Celebrations cards, including all 25 Classic Collection cards, with a Raw market-guide total dated with the daily release as of '+release_as_of+'.')]:
 soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']=route
 soup.title.string=title+' · '+BRAND
 soup.select_one('link[rel=canonical]')['href']=BASE+filename
 soup.select_one('meta[property="og:url"]')['content']=BASE+filename
 soup.select_one('meta[property="og:title"]')['content']=title+' · '+BRAND
 soup.select_one('meta[name=description]')['content']=description
 soup.select_one('meta[property="og:description"]')['content']=description
 soup.select_one('main').clear();soup.select_one('main').append(BeautifulSoup('<section class="page-intro"><h1>'+title+'</h1><p>'+description+'</p></section>','html.parser'))
 (D/filename).write_text(str(soup))
targets=overlay_english_raw(json.loads((P/'public-targets-config.json').read_text()),P)
(D/'public-targets-config.json').write_text(json.dumps(targets,indent=2,ensure_ascii=False)+'\n')
reference_render=json.loads(subprocess.check_output(['node','-e',"""
const api=require('./public-targets.js');
const fs=require('node:fs');
const cfg=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));
const blocks={};
for(const card of cfg.review.psaUpside||[]) if(card.reference) blocks[card.id]=api.referenceBlock(card);
const trip=cfg.japanShoppingTrip||null;
const overviews={en:'',ja:''};
for(const code of ['en','ja']){
  const cards=(cfg.review.psaUpside||[]).filter(card=>card.language===code&&card.kind!=='watch'&&api.isFreshRaw(card));
  overviews[code]=cards.map(card=>api.upsideCard(card,card.checkedAt||cfg.review.checkedAt,cfg.fx)).join('');
}
process.stdout.write(JSON.stringify({heading:api.JAPAN_SHOPPING_TRIP_HEADING,blocks,japan:trip&&api.isFreshShoppingTrip(trip)?api.japanSection(trip):'',checked:trip&&trip.checkedAt,overviews}));
""",str(D/'public-targets-config.json')],cwd=P))
if reference_render['heading']!='Japan Shopping Trip List': raise SystemExit('Japan heading drifted from its one-line constant')
def undervalued_nav(active):
 tabs=[('en','undervalued.html','English'),('ja','undervalued-japanese.html','Japanese'),('shop','undervalued-japan-shopping.html','Japan Shopping List'),('future','undervalued-future-grails.html','Future Grails')]
 return '<nav class="opportunity-languages" aria-label="Grading scenario sections">'+''.join('<a href="'+href+'"'+(' aria-current="page"' if key==active else '')+'>'+label+'</a>' for key,href,label in tabs)+'</nav>'
def money_usd(value):
 return '$'+format(float(value),',.2f')
def future_ebay_url(card, grade):
 words=[card['name'], card['number'], card['set']]
 if grade=='psa10': words.append('PSA 10')
 query=urlencode({
  '_nkw':' '.join(words),
  'LH_BIN':'1',
  'mkevt':'1',
  'mkcid':'1',
  'mkrid':'710-53481-19255-0',
  'campid':'5339239680',
  'toolid':'10001',
  'customid':'uvfg-'+('psa10' if grade=='psa10' else 'raw'),
 })
 return 'https://www.ebay.co.uk/sch/i.html?'+query
def future_ebay_block(card):
 raw=html.escape(future_ebay_url(card,'raw'))
 psa=html.escape(future_ebay_url(card,'psa10'))
 who=html.escape(card['name']+' '+card['number'])
 rel='rel="nofollow sponsored noopener" target="_blank"'
 return (
  '<aside class="shop-strip shop-inline future-grail-ebay" aria-label="Buy on eBay">'
  '<div class="ebay-bar ebay-bar-grey" role="group" aria-label="Buy on eBay">'
  '<a class="ebay-brand" href="'+raw+'" '+rel+'><span>Buy on</span><img class="ebay-logo" src="assets/ebay/ebay-wordmark-b4-trimmed.png" alt="eBay" width="783" height="324"><span class="visually-hidden">, raw, Buy It Now search for '+who+'</span></a>'
  '<a class="ebay-seg" href="'+raw+'" '+rel+'>Find Raw on eBay<span class="visually-hidden">, '+who+'</span></a>'
  '<a class="ebay-seg" href="'+psa+'" '+rel+'>Find PSA 10 on eBay<span class="visually-hidden">, '+who+'</span></a>'
  '</div>'
  '<p class="shop-meta"><span class="shop-affil">Affiliate link</span><span class="shop-explain">eBay search (UK or US site depending on your location). Results, seller prices and availability vary.</span></p>'
  '</aside>'
 )
def future_grails_html(roster):
 cards=sorted(roster['cards'], key=lambda card:(card['gemRate'], -card['multiplier'], card['name']))
 source='Prices: '+html.escape(roster['priceSource'])+' (checked 23 Dec 2026) · Pop and English gem rate: '+html.escape(roster['popSource'])+' (updated 22 Dec 2026)'
 rows=[]
 for card in cards:
  image=card['image']
  if not (P/image).is_file(): raise SystemExit('Missing Future Grails image: '+image)
  pop=f"{card['psa10Pop']:,} / {card['gradedPop']:,} graded"
  rows.append(
   '<article class="public-target future-grail" id="grail-'+html.escape(card['id'])+'" data-gem-rate="'+html.escape(str(card['gemRate']))+'" data-multiplier="'+html.escape(str(card['multiplier']))+'">'
   '<figure class="target-picture future-grail-picture"><img src="'+html.escape(image)+'" alt="'+html.escape(card['name']+' · '+card['set']+' · '+card['number'])+'" width="245" height="342"></figure>'
   '<div class="target-copy"><span class="kicker">ENGLISH · FUTURE GRAIL</span><h3>'+html.escape(card['name'])+'</h3>'
   '<p class="target-printing">'+html.escape(card['set'])+' ('+html.escape(card['setCode'])+') · '+html.escape(card['number'])+'</p>'
   '<p class="future-grail-gem"><span>English Gem Rate</span><strong>'+html.escape(f"{card['gemRate']:.1f}")+'%</strong></p>'
   '<p class="target-summary">'+html.escape(card['thesis'])+'</p>'
   +future_ebay_block(card)+
   '<p class="target-date">'+source+'</p></div>'
   '<div class="target-outcomes"><h4>English figures</h4><dl class="target-upside-figures">'
   '<div><dt>Raw (NM)</dt><dd>'+money_usd(card['rawUsd'])+'</dd></div>'
   '<div><dt>PSA 10</dt><dd>'+money_usd(card['psa10Usd'])+'</dd></div>'
   '<div><dt>PSA 10 / Raw Multiplier</dt><dd>'+html.escape(f"{card['multiplier']:.1f}")+'×</dd></div>'
   '<div><dt>English PSA 10 Pop</dt><dd>'+html.escape(pop)+'</dd></div>'
   '<div class="future-grail-gem-row"><dt>English Gem Rate</dt><dd>'+html.escape(f"{card['gemRate']:.1f}")+'%</dd></div>'
   '</dl></div></article>'
  )
 return (
  '<section class="page-intro public-targets-intro future-grails-page"><span class="kicker">FUTURE GRAILS</span>'
  '<h1>Future Grails<span class="red-text">.</span></h1>'
  '<p class="future-grails-thesis">'+html.escape(roster['summary'])+'</p>'
  +undervalued_nav('future')+
  '</section><section class="opportunity-board future-grails-board" aria-labelledby="future-grails-title">'
  '<header><div><h2 id="future-grails-title">'+str(len(roster['cards']))+' English cards</h2>'
  '<p class="future-grails-sort-note">Sorted by English gem rate, lowest first. Switch to multiplier to scan the largest PSA 10 gaps.</p></div>'
  '<div class="future-grails-sort" role="group" aria-label="Sort Future Grails">'
  '<button type="button" data-future-sort="gem" aria-pressed="true">Gem rate</button>'
  '<button type="button" data-future-sort="multiplier" aria-pressed="false">Multiplier</button>'
  '</div></header>'
  '<div class="public-target-list future-grails-list">'+''.join(rows)+'</div>'
  '<p class="opportunity-note">'+source+'. Prices are guides, not offers. Gem rate is English PSA 10 population divided by English copies graded.</p>'
  '<div class="ebay-footnote"><p><strong>About the eBay links.</strong> Each “Buy on eBay” control opens an eBay search (UK or US site depending on your location) for that card’s name, number and set, not a single listing. Search results, seller prices and availability vary. These are affiliate links: as an eBay Partner Network partner, we may earn from qualifying purchases.</p></div>'
  '</section>'
 )
BANNER='<p class="target-review-banner" role="note">None of these cards passed the earlier downside review. The figures below are grading scenarios.</p>'
ASSUMPTION=('Best case assumes a PSA 10. Expected margin uses a 45% Pristine / 40% Gem Mint / 15% raw mix, '
            'where Gem Mint is 40% of the PSA 10 price and a 9 is treated as raw. Where no CGC Pristine 10 price is available, '
            'Expected margin uses the PSA 10 figure as the 10 outcome. That mix is an assumption. Neither figure includes postage or selling fees.')
for route,filename,language,code in [('targets','undervalued.html','English','en'),('japan','undervalued-japanese.html','Japanese','ja')]:
 soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']=route
 title=f'Grading scenarios · {language}';description=f'Grading scenarios for {language} Pokémon cards, with best-case and expected margins, exact-printing checks and UK sales evidence.'
 soup.title.string=title+' · BuyTrigger.Cards'
 for tag,key,value in [('link[rel=canonical]','href',BASE+filename),('meta[property="og:url"]','content',BASE+filename),('meta[property="og:title"]','content',title+' · BuyTrigger.Cards'),('meta[property="og:description"]','content',description),('meta[name=description]','content',description)]:
  soup.select_one(tag)[key]=value
 r=targets['review'];n=r['listingsChecked'][code];day=r['checkedAt']
 findings=r.get('findings',{}).get(code,[])
 findings_html=('<ul class="target-review-findings" aria-label="What held the picks back">'+
                ''.join(f'<li>{html.escape(line)}</li>' for line in findings)+'</ul>') if findings else ''
 section_nav=undervalued_nav(code)
 overview=reference_render['overviews'][code]
 dates=[reference_render.get('checked') or day]
 for card in r.get('psaUpside',[]):
  raw=((card.get('reference') or {}).get('rawGuide') or {})
  if raw.get('observedOn'):dates.append(raw['observedOn'])
  if (card.get('reference') or {}).get('checkedAt'):dates.append(card['reference']['checkedAt'])
 newest=max(d for d in dates if d)
 soup.select_one('main').clear();soup.select_one('main').append(BeautifulSoup(f'<section class="page-intro"><span class="kicker">GRADING SCENARIOS</span><h1>{html.escape(title)}</h1>{BANNER}<p data-reference-checked="{html.escape(newest)}">{html.escape(ASSUMPTION)}</p>{section_nav}<h2>Grading scenarios</h2><div class="public-target-list">{overview}</div><details><summary>Earlier downside review</summary><p>{n} listings checked on <time datetime="{day}">{day}</time>. No card passed that review.</p>{findings_html}</details></section>','html.parser'))
 (D/filename).write_text(str(soup))
shop=BeautifulSoup((P/'index.html').read_text(),'html.parser');shop.body['data-route']='japan-shopping'
shop_title='Japan Shopping List'
shop.title.string=shop_title+' · BuyTrigger.Cards'
shop_description="Alex's Picks vs Oscar's Picks: 64 Japanese printings for the Japan trip, with yen and pound prices. Raw prices checked 19 and 20 Dec 2026. Prices are guides, not offers. Best-case and expected margins exclude postage and selling fees."
for tag,key,value in [('link[rel=canonical]','href',BASE+'undervalued-japan-shopping.html'),('meta[property="og:url"]','content',BASE+'undervalued-japan-shopping.html'),('meta[property="og:title"]','content',shop_title+' · BuyTrigger.Cards'),('meta[property="og:description"]','content',shop_description),('meta[name=description]','content',shop_description)]:
 shop.select_one(tag)[key]=value
shop_nav=undervalued_nav('shop')
shop.select_one('main').clear();shop.select_one('main').append(BeautifulSoup(f'<section class="page-intro"><span class="kicker">JAPAN SHOPPING LIST</span><h1>{shop_title}</h1>{shop_nav}{reference_render["japan"]}</section>','html.parser'))
(D/'undervalued-japan-shopping.html').write_text(str(shop))
future_roster=json.loads((P/'future-grails.json').read_text())
(D/'future-grails.json').write_text(json.dumps(future_roster,indent=2,ensure_ascii=False)+'\n')
future=BeautifulSoup((P/'index.html').read_text(),'html.parser');future.body['data-route']='future-grails'
future_title='Future Grails'
future.title.string=future_title+' · BuyTrigger.Cards'
future_description='Low-Gem English Future Grails: 31 verified English cards with English PSA 10 pop, gem rate and PSA 10 / raw multipliers. Prices from PriceCharting, checked 23 Dec 2026. Pop from the PSA Population Report, updated 22 Dec 2026.'
for tag,key,value in [('link[rel=canonical]','href',BASE+'undervalued-future-grails.html'),('meta[property="og:url"]','content',BASE+'undervalued-future-grails.html'),('meta[property="og:title"]','content',future_title+' · BuyTrigger.Cards'),('meta[property="og:description"]','content',future_description),('meta[name=description]','content',future_description)]:
 future.select_one(tag)[key]=value
future.select_one('main').clear();future.select_one('main').append(BeautifulSoup(future_grails_html(future_roster),'html.parser'))
(D/'undervalued-future-grails.html').write_text(str(future))

# Indexable Card Desk / Newsroom pages. Hash URLs (#desk/<id>) keep working.
for w in e.get('wire',[]):
 if not seo.ID_RE.fullmatch(w['id']):raise ValueError('Unusable wire id for /news/ URL: '+w['id'])
 soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']='news/'+w['id'];soup.head.insert(0,soup.new_tag('base',href='../../'))
 url=seo.news_url(w['id'])
 published=w.get('date') or w.get('sourcePublishedAt') or e['publishedAt']
 modified=w.get('checkedAt') or published
 picture=w.get('image')
 image_schema,share_path,share_size=seo.schema_image(P,D,picture,kind='news',slug=w['id'])
 author_name=(w.get('author') or {}).get('name')
 author={ '@type':'Person','name':author_name } if author_name else { '@type':'Organization','name':BRAND }
 seo.apply_share_tags(soup,url=url,title=w['title'],description=w.get('summary') or w['title'],image=BASE+share_path,og_type='article')
 schema=seo.news_article_schema(headline=w['title'],url=url,date_published=published,date_modified=modified,image=image_schema,author=author,description=w.get('summary') or w['title'])
 seo.set_json_ld(soup,schema)
 main=soup.select_one('main');main.clear()
 byline=html.escape(author_name) if author_name else 'BuyTrigger.Cards'
 source=''
 if w.get('url') and w.get('sourceLabel'):
  source='<p class="news-source"><a href="'+html.escape(w['url'])+'" rel="noopener noreferrer">Source: '+html.escape(w['sourceLabel'])+' ↗</a></p>'
 img=''
 if picture and not str(picture).startswith(('http://','https://','//')) and (P/picture).is_file():
  img=f'<figure class="reading-image"><div class="story-cover full-image"><img src="{html.escape(picture)}" alt="{html.escape(w.get("imageAlt") or w["title"])}" style="object-fit:contain;background:#fff"></div><figcaption>{html.escape(w.get("imageCredit") or "")}</figcaption></figure>'
 chase_keys={(c.get('name'), c.get('number')) for c in (w.get('chase_cards') or []) if isinstance(c, dict)}
 ebay_under_image={key: render_ebay_block(c, w['id']) for c in (w.get('ebay_cards') or []) if (key := (c.get('name'), c.get('number'))) in chase_keys}
 unit=render_ebay_cards(w,w['id'],chase_keys)+render_chase_cards(w,ebay_under_image)
 if unit:unit='<div class="news-ebay-unit">'+unit+'</div>'
 paragraphs=render_news_paragraphs(w.get('summary') or '', unit)
 standfirst=html.escape(news_standfirst(w.get('summary') or ''))
 standfirst_html=f'<p>{standfirst}</p>' if standfirst else ''
 content=f'<header class="reading-head"><a class="back-link" href="index.html#desk">← Back to the newsroom</a><span class="kicker red-text">{html.escape(w.get("category") or "Newsroom")}</span><h1>{html.escape(w["title"])}</h1>{standfirst_html}<p class="news-credit"><span class="news-author">{byline}</span> · {html.escape(w.get("kind") or "Newsroom")} · {html.escape(w.get("displayDate") or published)}</p></header>{img}<div class="reading-layout"><article class="article-body">{paragraphs}{source}<p class="small">This brief is also listed on the <a href="index.html#desk/{html.escape(w["id"])}">Card Desk</a>.</p><a class="btn red" href="index.html#desk">More from the newsroom →</a></article></div>'+digest_signup_html(w['id'])
 check_rendered_news_placements(content,w['id'],w['id'],w.get('summary') or '')
 main.append(BeautifulSoup(content,'html.parser'));absolutize_story_links(soup);folder=D/'news'/w['id'];folder.mkdir(parents=True);(folder/'index.html').write_text(str(soup))

from price_release import rebuild_price_snapshots
rebuild_price_snapshots(P)
publish_thirtieth_prices(P, D)
publish_modern_prices(P, D)
publish_delta_reign_prices(P, D)
publish_sv_151_prices(P, D)
publish_prismatic_evolutions_prices(P, D)
publish_paldean_fates_prices(P, D)
publish_crown_zenith_prices(P, D)
publish_fusion_strike_prices(P, D)
publish_surging_sparks_prices(P, D)
publish_destined_rivals_prices(P, D)
publish_ascended_heroes_prices(P, D)
publish_pitch_black_prices(P, D)
publish_mega_evolution_prices(P, D)
publish_chaos_rising_prices(P, D)
publish_phantasmal_flames_prices(P, D)
publish_perfect_order_prices(P, D)
publish_paldea_evolved_prices(P, D)
publish_obsidian_flames_prices(P, D)
publish_twilight_masquerade_prices(P, D)
publish_black_bolt_prices(P, D)
publish_white_flare_prices(P, D)
publish_evolving_skies_prices(P, D)
publish_silver_tempest_prices(P, D)
publish_lost_origin_prices(P, D)
publish_scarlet_violet_prices(P, D)
publish_paradox_rift_prices(P, D)
publish_temporal_forces_prices(P, D)
publish_shrouded_fable_prices(P, D)
publish_stellar_crown_prices(P, D)
publish_journey_together_prices(P, D)
publish_brilliant_stars_prices(P, D)
publish_astral_radiance_prices(P, D)
publish_chilling_reign_prices(P, D)
publish_battle_styles_prices(P, D)
publish_celebrations_prices(P, D)
advertise_description='Advertising and sponsorship on BuyTrigger.Cards for shops and brands serving Pokémon TCG collectors. Audience figures coming soon.'
soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']='advertise';soup.head.insert(0,soup.new_tag('base',href='../'))
soup.title.string='Advertise / Sponsor · '+BRAND;url=BASE+'advertise/'
soup.select_one('link[rel=canonical]')['href']=url
for key,val in [('og:title','Advertise / Sponsor · '+BRAND),('og:description',advertise_description),('og:url',url),('og:type','website')]:soup.select_one('meta[property="'+key+'"]')['content']=val
soup.select_one('meta[name=description]')['content']=advertise_description
main=soup.select_one('main');main.clear();main.append(BeautifulSoup(advertise_main_html(),'html.parser'))
absolutize_document_nav(soup)
folder=D/'advertise';folder.mkdir(parents=True);(folder/'index.html').write_text(str(soup))

# Deals: /deals/ hub and the TCGplayer Cyber Weekend page at /deals/black-friday/.
import black_friday_deals as bf
bf.write_js(D/'black-friday-deals.js',P)
bf_description=bf.description(P)
soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']=bf.ROUTE;soup.head.insert(0,soup.new_tag('base',href='../../'))
soup.title.string=bf.TITLE+' · '+BRAND
soup.select_one('link[rel=canonical]')['href']=bf.URL
for key,val in [('og:title',bf.TITLE+' · '+BRAND),('og:description',bf_description),('og:url',bf.URL),('og:type','website')]:soup.select_one('meta[property="'+key+'"]')['content']=val
soup.select_one('meta[name=description]')['content']=bf_description
seo.apply_share_tags(soup,url=bf.URL,title=bf.TITLE,description=bf_description,image=BASE+bf.HERO,og_type='website')
main=soup.select_one('main');main.clear();main.append(BeautifulSoup(bf.page_html(P),'html.parser'))
absolutize_story_links(soup);absolutize_document_nav(soup)
folder=D/'deals'/'black-friday';folder.mkdir(parents=True);(folder/'index.html').write_text(str(soup))
# Holiday Gift Guide at /deals/holiday-gift-guide/: built only when every gate in scripts/gift_guide.py passes
# (real Impact links for all picks, fresh prices, on or after 7 Dec 2026 08:00 London); otherwise a null stub and no page.
import gift_guide as gg
gg_ready=gg.write_js(D/'gift-guide.js',P)
if gg_ready:
    gg_description=gg.description(P)
    soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']=gg.ROUTE;soup.head.insert(0,soup.new_tag('base',href='../../'))
    soup.title.string=gg.TITLE+' · '+BRAND
    soup.select_one('link[rel=canonical]')['href']=gg.URL
    for key,val in [('og:title',gg.TITLE+' · '+BRAND),('og:description',gg_description),('og:url',gg.URL),('og:type','website')]:soup.select_one('meta[property="'+key+'"]')['content']=val
    soup.select_one('meta[name=description]')['content']=gg_description
    seo.apply_share_tags(soup,url=gg.URL,title=gg.TITLE,description=gg_description,image=BASE+gg.HERO,og_type='website')
    main=soup.select_one('main');main.clear();main.append(BeautifulSoup(gg.page_html(P),'html.parser'))
    absolutize_story_links(soup);absolutize_document_nav(soup)
    folder=D/'deals'/'holiday-gift-guide';folder.mkdir(parents=True);(folder/'index.html').write_text(str(soup))
hub_description='Seasonal Pokémon card promotions, with official terms, dates and our own dated price context.'
soup=BeautifulSoup((P/'index.html').read_text(),'html.parser');soup.body['data-route']='deals';soup.head.insert(0,soup.new_tag('base',href='../'))
soup.title.string='Deals · '+BRAND
soup.select_one('link[rel=canonical]')['href']=BASE+'deals/'
for key,val in [('og:title','Deals · '+BRAND),('og:description',hub_description),('og:url',BASE+'deals/'),('og:type','website')]:soup.select_one('meta[property="'+key+'"]')['content']=val
soup.select_one('meta[name=description]')['content']=hub_description
main=soup.select_one('main');main.clear();main.append(BeautifulSoup(bf.hub_html(P),'html.parser'))
absolutize_story_links(soup);absolutize_document_nav(soup)
(D/'deals'/'index.html').write_text(str(soup))

static_urls=[BASE,BASE+'grading-calculator.html',BASE+'undervalued.html',BASE+'undervalued-japanese.html',BASE+'undervalued-japan-shopping.html',BASE+'undervalued-future-grails.html',BASE+'market.html',BASE+'30th-anniversary-index.html',BASE+'delta-reign-index.html',BASE+'sv-151-index.html',BASE+'prismatic-evolutions-index.html',BASE+'paldean-fates-index.html',BASE+'crown-zenith-index.html',BASE+'fusion-strike-index.html',BASE+'surging-sparks-index.html',BASE+'destined-rivals-index.html',BASE+'ascended-heroes-index.html',BASE+'pitch-black-index.html',BASE+'mega-evolution-index.html',BASE+'chaos-rising-index.html',BASE+'phantasmal-flames-index.html',BASE+'perfect-order-index.html',BASE+'paldea-evolved-index.html',BASE+'obsidian-flames-index.html',BASE+'twilight-masquerade-index.html',BASE+'black-bolt-index.html',BASE+'white-flare-index.html',BASE+'evolving-skies-index.html',BASE+'silver-tempest-index.html',BASE+'lost-origin-index.html',BASE+'scarlet-violet-index.html',BASE+'paradox-rift-index.html',BASE+'temporal-forces-index.html',BASE+'shrouded-fable-index.html',BASE+'stellar-crown-index.html',BASE+'journey-together-index.html',BASE+'brilliant-stars-index.html',BASE+'astral-radiance-index.html',BASE+'chilling-reign-index.html',BASE+'battle-styles-index.html',BASE+'celebrations-index.html',BASE+'drops.html',BASE+'tcg-modern-index.html',BASE+'top-50.html',BASE+'bluechip-raw-archive.html',BASE+'advertise/',BASE+'deals/',bf.URL]+([gg.URL] if gg_ready else [])
sitemap_entries=seo.collect_sitemap_entries(e,static_urls)
sitemap_entries.append({'url':THIRTIETH_PRICE_URL,'lastmod':thirtieth_source_date(P)})
sitemap_entries.append({'url':MODERN_PRICE_URL,'lastmod':modern_source_date(P)})
sitemap_entries.append({'url':DELTA_REIGN_PRICE_URL,'lastmod':delta_reign_source_date(P)})
sitemap_entries.append({'url':SV_151_PRICE_URL,'lastmod':sv_151_source_date(P)})
sitemap_entries.append({'url':PRISMATIC_EVOLUTIONS_PRICE_URL,'lastmod':prismatic_evolutions_source_date(P)})
sitemap_entries.append({'url':PALDEAN_FATES_PRICE_URL,'lastmod':paldean_fates_source_date(P)})
sitemap_entries.append({'url':CROWN_ZENITH_PRICE_URL,'lastmod':crown_zenith_source_date(P)})
sitemap_entries.append({'url':FUSION_STRIKE_PRICE_URL,'lastmod':fusion_strike_source_date(P)})
sitemap_entries.append({'url':SURGING_SPARKS_PRICE_URL,'lastmod':surging_sparks_source_date(P)})
sitemap_entries.append({'url':DESTINED_RIVALS_PRICE_URL,'lastmod':destined_rivals_source_date(P)})
sitemap_entries.append({'url':ASCENDED_HEROES_PRICE_URL,'lastmod':ascended_heroes_prices_source_date(P)})
sitemap_entries.append({'url':PITCH_BLACK_PRICE_URL,'lastmod':pitch_black_prices_source_date(P)})
sitemap_entries.append({'url':MEGA_EVOLUTION_PRICE_URL,'lastmod':mega_evolution_prices_source_date(P)})
sitemap_entries.append({'url':CHAOS_RISING_PRICE_URL,'lastmod':chaos_rising_prices_source_date(P)})
sitemap_entries.append({'url':PHANTASMAL_FLAMES_PRICE_URL,'lastmod':phantasmal_flames_prices_source_date(P)})
sitemap_entries.append({'url':PERFECT_ORDER_PRICE_URL,'lastmod':perfect_order_prices_source_date(P)})
sitemap_entries.append({'url':PALDEA_EVOLVED_PRICE_URL,'lastmod':paldea_evolved_prices_source_date(P)})
sitemap_entries.append({'url':OBSIDIAN_FLAMES_PRICE_URL,'lastmod':obsidian_flames_prices_source_date(P)})
sitemap_entries.append({'url':TWILIGHT_MASQUERADE_PRICE_URL,'lastmod':twilight_masquerade_prices_source_date(P)})
sitemap_entries.append({'url':BLACK_BOLT_PRICE_URL,'lastmod':black_bolt_prices_source_date(P)})
sitemap_entries.append({'url':WHITE_FLARE_PRICE_URL,'lastmod':white_flare_prices_source_date(P)})
sitemap_entries.append({'url':EVOLVING_SKIES_PRICE_URL,'lastmod':evolving_skies_prices_source_date(P)})
sitemap_entries.append({'url':SILVER_TEMPEST_PRICE_URL,'lastmod':silver_tempest_prices_source_date(P)})
sitemap_entries.append({'url':LOST_ORIGIN_PRICE_URL,'lastmod':lost_origin_prices_source_date(P)})
sitemap_entries.append({'url':SCARLET_VIOLET_PRICE_URL,'lastmod':scarlet_violet_prices_source_date(P)})
sitemap_entries.append({'url':PARADOX_RIFT_PRICE_URL,'lastmod':paradox_rift_prices_source_date(P)})
sitemap_entries.append({'url':TEMPORAL_FORCES_PRICE_URL,'lastmod':temporal_forces_prices_source_date(P)})
sitemap_entries.append({'url':SHROUDED_FABLE_PRICE_URL,'lastmod':shrouded_fable_prices_source_date(P)})
sitemap_entries.append({'url':STELLAR_CROWN_PRICE_URL,'lastmod':stellar_crown_prices_source_date(P)})
sitemap_entries.append({'url':JOURNEY_TOGETHER_PRICE_URL,'lastmod':journey_together_prices_source_date(P)})
sitemap_entries.append({'url':BRILLIANT_STARS_PRICE_URL,'lastmod':brilliant_stars_prices_source_date(P)})
sitemap_entries.append({'url':ASTRAL_RADIANCE_PRICE_URL,'lastmod':astral_radiance_prices_source_date(P)})
sitemap_entries.append({'url':CHILLING_REIGN_PRICE_URL,'lastmod':chilling_reign_prices_source_date(P)})
sitemap_entries.append({'url':BATTLE_STYLES_PRICE_URL,'lastmod':battle_styles_prices_source_date(P)})
sitemap_entries.append({'url':CELEBRATIONS_PRICE_URL,'lastmod':celebrations_prices_source_date(P)})
(D/'sitemap.xml').write_text(seo.urlset_xml(sitemap_entries))
(D/'news-sitemap.xml').write_text(seo.news_sitemap_xml(seo.collect_news_entries(e)))
(D/'robots.txt').write_text(seo.robots_txt())
items=''.join('<item><title>'+escape(a['title'])+'</title><link>'+BASE+'stories/'+a['slug']+'/</link><guid>'+FEED_GUID_BASE+'stories/'+a['slug']+'/</guid><pubDate>'+format_datetime(datetime.fromisoformat(a.get('publishedAt',e['publishedAt'])).replace(tzinfo=timezone.utc),usegmt=True)+'</pubDate><description>'+escape(a['summary'])+'</description></item>'for a in e['articles'])
(D/'rss.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>BuyTrigger.Cards — Newsroom</title><link>'+BASE+'</link><description>Free news and practical card collecting research.</description><language>en-gb</language>'+items+'</channel></rss>')
(D/'404.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page not found · BuyTrigger.Cards</title><body style="background:#f7f5ef;color:#171719;font-family:Arial;padding:10vw"><h1>That card slipped out of the binder.</h1><p>This page could not be found.</p><a style="color:#c01922" href="'+BASE+'">Back to BuyTrigger.Cards →</a></body></html>')
(D/'.nojekyll').write_text('')
# Content fingerprints prevent a cached old script/style from pairing with a
# newer daily price edition. Source HTML remains readable and build-independent.
verification=seo.verification_token(P)
for document in D.rglob('*.html'):
 soup=BeautifulSoup(document.read_text(),'html.parser')
 if soup.head:
  seo.ensure_robots_preview(soup)
  og_title=soup.select_one('meta[property="og:title"]')
  og_description=soup.select_one('meta[property="og:description"]')
  og_image=soup.select_one('meta[property="og:image"]')
  if og_title and not soup.select_one('meta[name="twitter:title"]'):
   seo.upsert_meta(soup,attr='name',key='twitter:title',content=og_title.get('content',''))
  if og_description and not soup.select_one('meta[name="twitter:description"]'):
   seo.upsert_meta(soup,attr='name',key='twitter:description',content=og_description.get('content',''))
  if og_image and not soup.select_one('meta[name="twitter:image"]'):
   seo.upsert_meta(soup,attr='name',key='twitter:image',content=og_image.get('content',''))
  if not soup.select_one('meta[name="twitter:card"]'):
   seo.upsert_meta(soup,attr='name',key='twitter:card',content='summary_large_image')
  seo.apply_verification_meta(soup,verification)
 base_tag=soup.select_one('base[href]');base=(document.parent/base_tag['href']).resolve() if base_tag else document.parent
 for tag in soup.select('script[src],link[rel=stylesheet][href]'):
  attribute='src' if tag.name=='script' else 'href'
  value=tag[attribute]
  if value.startswith(('http:','https:','//','data:')):continue
  relative=value.split('?',1)[0].split('#',1)[0]
  resource=base/relative
  if not resource.is_file():raise ValueError('Missing public script/style: '+relative)
  tag[attribute]=relative+'?v='+hashlib.sha256(resource.read_bytes()).hexdigest()[:16]
 document.write_text(str(soup))
# Google requires the ownership-verification file to retain its exact bytes.
# Copy it after HTML processing so it receives no markup or metadata.
shutil.copy2(P/'google794a81691b44d31d.html',D/'google794a81691b44d31d.html')
tag_tree(D)
print(f'Built {len(list(D.rglob("*")))} public files/directories. {len(e["articles"])} articles, {len(e.get("wire",[]))} news briefs, RSS, sitemap and news sitemap.')
