from pathlib import Path
import xml.etree.ElementTree as ET
import re,json,math,hashlib,os
from bs4 import BeautifulSoup
p=Path(__file__).resolve().parents[1];d=Path(os.environ.get('BT_CARD_DESK_ARTIFACT_DIR',p/'dist'));fail=[]
PUBLIC_BASE='https://buytrigger.cards/'
verification_name='google794a81691b44d31d.html'
assert (d/verification_name).read_bytes()==b'google-site-verification: google794a81691b44d31d.html', 'Google ownership verification must retain the supplied filename and bytes'
shared=json.loads((d/'shared-market-config.json').read_text())
assert set(shared)=={'schemaVersion','enabled','endpoint'} and shared['schemaVersion']==1 and isinstance(shared['enabled'],bool)
APPROVED_MARKET='https://ukblxmvsqihnnyysvxes.supabase.co/functions/v1/card-market-view'
set_release=json.loads((d/'thirtieth-release.json').read_text())
assert set_release['constituentCount']==set_release['imageReviewCount'] and set_release['constituentCount'] in (191,195) and set_release['sourceSystem']=='shared-cards-market'
from shared_set_cache import identities as exact_set_identities
set_cards=exact_set_identities(json.loads((d/'thirtieth-catalogue.json').read_text()))
assert len(set_cards)==set_release['constituentCount'], 'Catalogue and verified release membership differ'
assert all((d/c['image']).is_file() for c in set_cards.values()), 'Exact catalogue picture missing'
assert set_release['grade']=='Raw' and set_release['measure']=='tcgcsv_market' and set_release['baselineDate']=='2026-10-08'
assert set_release['providerTerms']=='https://tcgcsv.com/faq'
if shared['enabled']:
 assert shared['endpoint']==APPROVED_MARKET and set_release['status']=='live' and set_release['publicReadVerified'] is True
 assert re.fullmatch('[a-f0-9]{64}',set_release['sourceVersion'])
else:assert shared['endpoint'] is None

APPROVED_TARGET_READER='https://ukblxmvsqihnnyysvxes.supabase.co/functions/v1/public-card-targets'
targets=json.loads((d/'public-targets-config.json').read_text())
assert set(targets)=={'schemaVersion','enabled','endpoint','review','fx','japanShoppingTrip'}
trip=targets['japanShoppingTrip']
assert set(trip)=={'checkedAt','note','fx','cards'} and re.fullmatch(r'\d{4}-\d{2}-\d{2}',trip['checkedAt'])
assert trip['note'].startswith('Two picks lists for the Japan trip, all Japanese printings. Prices are guides, not offers;')
assert 'Japan Shopping Trip List' not in json.dumps(trip)
banned=re.compile(r'ceiling|budget|\boscar\b|school|buy up to|holdings|receipt|usual raw', re.I)
assert not banned.search(json.dumps(trip))
original=[card for card in trip['cards'] if card['picker']=='original']
added=[card for card in trip['cards'] if card['picker']=='added']
assert len(original)==38 and len(added)==26 and len(trip['cards'])==64
assert [card['kind'] for card in original].count('watch')==1 and original[37]['kind']=='watch' and original[36]['kind']=='stretch'
assert all(card['kind']=='shop' and card['rawGuideJpy'] is None for card in added)
assert all(card['language']=='ja' and card['number'] and card['officialCardUrl'].startswith('https://www.pokemon-card.com/card-search/details.php/card/') for card in trip['cards'])
assert all(card['raw'] is None or (card['raw']['currency']=='JPY' and card['raw']['source']=='Yuyu-tei') for card in trip['cards'])
assert all(card['enEquivalent'] is None for card in original) and sum(card['enEquivalent'] is not None for card in added)==19
assert trip['fx']['observedOn']<=trip['checkedAt']
for card in trip['cards']:
 raw=card['raw']
 assert raw is None or (re.fullmatch(r'\d{4}-\d{2}-\d{2}',raw['observedOn']) and raw['observedOn']<=trip['checkedAt'])
 for g in ('psa10','cgcPristine10'):
  assert card[g] is None or (card[g]['sourceUrl'].startswith('https://courtyard.io/prices/') and card[g]['lastSale']<=trip['checkedAt'])
fx=targets['fx']
assert set(fx)=={'source','sourceUrl','usdSourceUrl','observedOn','gradingMinor','gradingCurrency','pairs'}
assert fx['gradingMinor']==5000 and fx['gradingCurrency']=='GBP' and fx['observedOn']=='2026-11-18'
assert set(fx['pairs'])=={'GBPUSD','GBPJPY','USDJPY'} and all(isinstance(rate,str) and rate for rate in fx['pairs'].values())
assert targets['schemaVersion']==1 and type(targets['enabled']) is bool
assert targets['endpoint']==(APPROVED_TARGET_READER if targets['enabled'] else None), 'Use only the reviewed shared Cards reader'
review=targets['review']
assert set(review)=={'checkedAt','listingsChecked','findings','psaUpside'} and re.fullmatch(r'\d{4}-\d{2}-\d{2}',review['checkedAt'])
assert set(review['findings'])=={'en','ja'} and all(
    isinstance(lines,list) and 1<=len(lines)<=3 and
    all(isinstance(line,str) and line.strip() and len(line)<=280 for line in lines)
    for lines in review['findings'].values()
)
assert set(review['listingsChecked'])=={'en','ja'} and all(type(v) is int and 0<v<=500 for v in review['listingsChecked'].values())
for card in review['psaUpside']:
 assert re.fullmatch(r'assets/public-targets/[a-z0-9_-]+\.webp',card['image']) and (d/card['image']).is_file()
 if card.get('kind')=='watch':
  assert isinstance(card.get('market'),dict) and card['market'] and set(card['market'])<= {'rawGuide','rawAsk','psa10Guide','psa10Median30d'}
  continue
 assert card.get('kind','upside')=='upside'
 assert card['rawMinor']>0 and card['gradingMinor']>0 and card['psa10Minor']>0
 if card['language']=='en':
  ref=card.get('reference')
  assert ref and ref['checkedAt']=='2026-11-30' and ref['rawGuide']['sourceUrl'].startswith('https://tcgcsv.com/')
  assert ref['psa10']['sourceUrl'].startswith('https://courtyard.io/prices/')
english_upside=[card for card in review['psaUpside'] if card['language']=='en' and card.get('kind')!='watch']
assert len(english_upside)==15 and all(card.get('reference') for card in english_upside)
for card in trip['cards']:
 assert re.fullmatch(r'assets/public-targets/japan-trip-[a-z0-9-]+\.webp',card['image']) and (d/card['image']).is_file()
assert (d/'CNAME').read_text()=='buytrigger.cards\n', 'Wrong public domain contract'
from build_tracking_catalogue import create_catalogue
traffic_catalogue=json.loads((d/'traffic-catalogue.json').read_text())
assert traffic_catalogue==create_catalogue(json.loads((p/'editorial.json').read_text())), 'Every current article/link must be in the public tracking directory'
assert (d/'tracking-catalogue.js').read_text()=='window.BT_TRAFFIC_CATALOGUE='+json.dumps(traffic_catalogue,ensure_ascii=False).replace('</','<\\/')+';\n', 'Browser and receiver tracking directories differ'
APPROVED_COLLECTOR='https://brzawmbpwkdundruicca.supabase.co/functions/v1/cards-traffic-ingest'
analytics=json.loads((d/'analytics-config.json').read_text())
assert set(analytics)=={'schemaVersion','enabled','provider','collectorEndpoint','privacyReviewed','consentVersion','origins','campaigns','campaignSources','campaignMediums','campaignContent','campaignContentPatterns'}
assert analytics['campaignContentPatterns']==['^s12a-[a-z0-9]+(?:-[a-z0-9]+)*$']
assert analytics['schemaVersion']==1 and analytics['provider']=='buytrigger-crm'
assert analytics['collectorEndpoint']==APPROVED_COLLECTOR
assert isinstance(analytics['enabled'],bool) and isinstance(analytics['privacyReviewed'],bool)
assert not analytics['enabled'] or analytics['privacyReviewed']
assert {(site['origin'],site['basePath']) for site in analytics['origins']}=={
 ('https://buytrigger.cards','/'),('https://www.buytrigger.cards','/'),
 ('https://dralexkoh.github.io','/buytrigger-card-desk/')}
for f in d.rglob('*'):
 if not f.is_file():continue
 if re.search(r' \d+(?:\.|$)',f.name):fail.append(f'Unexpected duplicate generated filename: {f.relative_to(d)}')
 if any(x in f.name.lower() for x in ['owner','backup','research.json','.env','.map','traffic-preview']):fail.append(str(f))
 if f.suffix not in ['.html','.js','.css','.json','.xml','.txt','.svg']:continue
 s=f.read_text()
 if f.name in {'public-targets.js','public-targets-config.json'}:
  s=s.replace(APPROVED_TARGET_READER,'https://approved-public-target-reader.invalid')
 if f.name in {'shared-market-config.json','market-config.json','psa10-public.js'}:
  s=s.replace(APPROVED_MARKET,'https://approved-public-market.invalid')
 if f.name in ['analytics.js','analytics-config.json']:
  s=re.sub(re.escape(APPROVED_COLLECTOR)+r'''(?=['"\s<>]|$)''','https://approved-public-card-traffic-collector.invalid',s)
 for pattern in [r'/Users/',r'/var/folders/',r'ACQI?-\d{6}',r'CT-\d{6}',r'TGT-\d{6}',r'eyJ[a-zA-Z0-9_-]{30}',r'gh[pousr]_[a-zA-Z0-9]{20}',r'supabase\.co\b',r'(?i)service_role',r'(?i)unpublished draft',r'(?i)local full-site preview']:
  if re.search(pattern,s):fail.append(f'{f.relative_to(d)}: {pattern}')
 if f.suffix=='.html':
  if f.name==verification_name:continue
  soup=BeautifulSoup(s,'html.parser');base_tag=soup.select_one('base[href]');base=(f.parent/base_tag['href']).resolve() if base_tag else f.parent
  for t in soup.select('script[src],link[href],img[src]'):
   v=t.get('src')or t.get('href')
   if not v or v.startswith(('http:','https:','data:','#')):continue
   path=v.split('#')[0].split('?')[0]
   target=(d/path[1:]) if path.startswith('/') and not path.startswith('//') else (base/path)
   if not target.exists():fail.append(f'{f.relative_to(d)}: missing {v}')
  if not soup.title:fail.append(f'{f}: missing title')
  if f.name!='404.html':
   relative=str(f.relative_to(d));route='' if relative=='index.html' else relative.removesuffix('index.html') if relative.startswith(('stories/','news/','prices/','advertise/','deals/')) else relative
   expected=PUBLIC_BASE+route
   canonical=soup.select_one('link[rel=canonical]');og=soup.select_one('meta[property="og:url"]');picture=soup.select_one('meta[property="og:image"]')
   if not canonical or canonical.get('href')!=expected:fail.append(f'{relative}: wrong canonical URL')
   if not og or og.get('content')!=expected:fail.append(f'{relative}: wrong sharing URL')
   if not picture or not picture.get('content','').startswith(PUBLIC_BASE):fail.append(f'{relative}: wrong sharing picture origin')
   if 'https://dralexkoh.github.io/buytrigger-card-desk/' in s:fail.append(f'{relative}: old public domain in page')
   for tag in soup.select('script[type="application/ld+json"]'):
    structured=json.loads(tag.string)
    types=structured.get('@type')
    types=types if isinstance(types,list) else [types]
    if {'Article','NewsArticle'} & set(types):
     from site_seo import schema_main_entity_url
     image=structured.get('image')
     image_url=image if isinstance(image,str) else (image or {}).get('url','')
     if schema_main_entity_url(structured)!=expected or not str(image_url).startswith(PUBLIC_BASE):
      fail.append(f'{relative}: wrong article metadata domain')
  analytics_tags=[tag for tag in soup.select('script[src]') if tag['src'].split('?',1)[0]=='analytics.js']
  if f.name!='404.html' and len(analytics_tags)!=1:fail.append(f'{f.relative_to(d)}: expected exactly one optional analytics client')
site_map=ET.fromstring((d/'sitemap.xml').read_text())
assert all(node.text.startswith(PUBLIC_BASE) for node in site_map.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc'))
feed=ET.fromstring((d/'rss.xml').read_text())
assert all(node.text.startswith(PUBLIC_BASE) for node in feed.iter('link'))
# Stable legacy GUIDs identify existing feed items; they are not current links.
assert all(node.text.startswith('https://dralexkoh.github.io/buytrigger-card-desk/stories/') for node in feed.iter('guid'))
robots=(d/'robots.txt').read_text()
assert 'Sitemap: '+PUBLIC_BASE+'sitemap.xml' in robots
assert 'Sitemap: '+PUBLIC_BASE+'news-sitemap.xml' in robots
assert (d/'news-sitemap.xml').is_file()
assert PUBLIC_BASE in (d/'404.html').read_text()
cat=(d/'catalogue.js').read_text();data=json.loads(cat[cat.index('=')+1:].strip().rstrip(';'))
assert len(data['cards'])==100
assert all(set(c['quotes'])<= {'Raw','PSA 10'} for c in data['cards'])
assert 'PSA 9' not in data.get('coverage',{})
assert 'pokemonpricetracker' not in cat.lower()
for c in data['cards']:
 assert 'PSA 9' not in c['quotes'] and 'PSA 9' not in c.get('sources',{})
 q=c['quotes'].get('PSA 10')
 if not q: continue
 assert isinstance(q['price'],(int,float)) and not isinstance(q['price'],bool) and math.isfinite(q['price']) and q['price']>0
 assert q['currency']=='USD' and q['source']=='CardZ' and q.get('url','').startswith('https://cardzmarketcap.com/card/cmc_')
assert all((d/c['image']).exists() for c in data['cards'])
assert all((d/c['imageLarge']).exists() for c in data['cards'])
assert len({c['productId'] for c in data['cards']})==100
image_sources=json.loads((d/'image-sources.json').read_text())
assert len(image_sources['cards'])==100
for card in image_sources['cards']:
 for f in card['files'].values():
  assert hashlib.sha256((d/'assets'/f['file']).read_bytes()).hexdigest()==f['sha256']
release=json.loads((d/'market-release.json').read_text())
assert release.get('refreshStatus') in (None,'current','partial','delayed','failed')
assert release['archiveDays'] <= release.get('historyDays',release['expectedDays'])
hs=(d/'market-history.js').read_text();hist=json.loads(hs[hs.index('=')+1:].strip().rstrip(';'))
assert len(hist['dates'])==release.get('historyDays',release['expectedDays'])
assert hist['dates']==sorted(set(hist['dates']))
assert hist['dates'][-1]==release['historyEnd']==release['sourceDate']
sources=json.loads((d/'market-sources.json').read_text())
assert len(sources['archives'])==release['archiveDays']
source_dates={a['date'] for a in sources['archives']} | {a['date'] for a in sources.get('dailyReceipts',[])}
assert set(hist['dates'])==source_dates | set(release['incompleteArchiveDates'])
assert not source_dates.intersection(release['incompleteArchiveDates'])
assert all(re.fullmatch('[a-f0-9]{64}',a['sha256']) for a in sources['archives'])
for cohort in hist['cohorts'].values():
 assert len(cohort['members'])==len(set(cohort['members']))
 assert all(member in {c['id'] for c in data['cards']} for member in cohort['members'])
for c in data['cards']:
 values=hist['prices'][str(c['id'])]
 assert len(values)==len(hist['dates'])
 assert all(v is None for date,v in zip(hist['dates'],values) if date<c['releaseDate'])
 assert all(v is None or isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0 for v in values)
editorial=json.loads((p/'editorial.json').read_text())
assert {f.parent.name for f in (d/'stories').glob('*/index.html')}=={a['slug'] for a in editorial['articles']}
def assert_digest_signup(path, campaign, privacy_href='index.html#privacy'):
 html=path.read_text()
 body=html.find('class="article-body"');signup=html.find('digest-signup')
 assert 0<=body<signup, f'{path}: sign-up is not after the article body'
 page=BeautifulSoup(html,'html.parser');block=page.select_one('section.digest-signup')
 assert block and block.select_one('iframe') is None
 assert block.select_one('h2').get_text('',strip=True)=='The week’s cards, in one email.'
 assert 'Verified news, prices and Features, once a week.' in block.get_text(' ',strip=True)
 assert 'Free, weekly, unsubscribe anytime. Handled by Substack.' in block.get_text(' ',strip=True)
 form=block.select_one('form.digest-form')
 assert form['action']=='https://buytriggercards.substack.com/subscribe' and form['method']=='get' and form['target']=='_blank'
 email=form.select_one('input[name=email]')
 assert email['type']=='email' and email.has_attr('required') and block.select_one('label')['for']==email['id']
 assert form.select_one('input[name=utm_source]')['value']=='site'
 assert form.select_one('input[name=utm_medium]')['value']=='signup'
 assert form.select_one('input[name=utm_campaign]')['value']=='digest-band'
 assert block.select_one('.digest-note a')['href']==privacy_href
 assert campaign
from site_seo import validate_news_article, schema_main_entity_url, BASE as SEO_BASE, collect_news_entries, article_url, news_url, MIN_IMAGE_WIDTH
def _schema_type(tag):
 data=json.loads(tag.string); types=data.get('@type'); types=types if isinstance(types,list) else [types]; return data,types
for article in editorial['articles']:
 assert_digest_signup(d/'stories'/article['slug']/'index.html', article['slug'])
 page=BeautifulSoup((d/'stories'/article['slug']/'index.html').read_text(),'html.parser')
 schema=next(data for data,types in (_schema_type(t) for t in page.select('script[type="application/ld+json"]')) if 'NewsArticle' in types)
 published=article.get('publishedAt',editorial['publishedAt'])
 # datePublished may be date-only or a full timestamp of the same day
 assert schema['datePublished'][:10]==published[:10]
 problems=validate_news_article(schema,url=article_url(article['slug']))
 assert not problems, article['slug']+': '+'; '.join(problems)
 assert page.select_one('meta[name="robots"]')['content'].find('max-image-preview:large')>=0
 assert page.select_one('meta[name="twitter:card"]')
 assert page.select_one('meta[name="twitter:image"]')
 if article.get('author',{}).get('type') in ('person','family'):
  declared=article['author'];ids=declared['members'] if declared['type']=='family' else [declared['id']]
  expected=[{'alex-koh':'Alex Koh','oscar':'Oscar'}[i] for i in ids]
  actual=schema['author'] if isinstance(schema['author'],list) else [schema['author']]
  assert [x['name'] for x in actual]==expected and all(x['@type']=='Person' for x in actual)
  assert page.select_one('.person-byline')
  for author_id in ids:assert page.select_one('#author-'+author_id)
 else:assert schema['author']['@type']=='Organization'
def assert_story_internal_hrefs(page, label):
 """Every internal href on a built /news/<slug>/ page is root-absolute and names a real file or route."""
 for tag in page.select('a[href], link[rel=alternate][href]'):
  href=tag.get('href') or ''
  if href.startswith(('http://','https://','mailto:','tel:','//')):continue
  if href.startswith('#'):
   assert page.find(id=href[1:]), label+' fragment does not exist on the page: '+href
   continue
  assert href.startswith('/'), label+' document-relative href '+href
  path=href.split('#',1)[0].split('?',1)[0].lstrip('/')
  target=d/path
  assert target.is_file() or (target/'index.html').is_file(), label+' unresolved href '+href
assert {f.parent.name for f in (d/'news').glob('*/index.html')}=={w['id'] for w in editorial.get('wire',[])}
for brief in editorial.get('wire',[]):
 assert_digest_signup(d/'news'/brief['id']/'index.html', brief['id'], '/index.html#privacy')
 page=BeautifulSoup((d/'news'/brief['id']/'index.html').read_text(),'html.parser')
 schema=next(data for data,types in (_schema_type(t) for t in page.select('script[type="application/ld+json"]')) if 'NewsArticle' in types)
 problems=validate_news_article(schema,url=news_url(brief['id']))
 assert not problems, brief['id']+': '+'; '.join(problems)
 assert page.select_one('a[href="/index.html#desk/'+brief['id']+'"]') or page.select_one('a[href="/index.html#desk"]')
 assert_story_internal_hrefs(page, 'news/'+brief['id'])
news_map=ET.fromstring((d/'news-sitemap.xml').read_text())
assert all(node.text.startswith(PUBLIC_BASE) for node in news_map.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc'))
news_locs={node.text for node in news_map.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
assert news_locs=={item['url'] for item in collect_news_entries(editorial)}
# Every story and brief URL belongs in the full sitemap.
locs={node.text for node in ET.fromstring((d/'sitemap.xml').read_text()).iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
assert all(article_url(a['slug']) in locs for a in editorial['articles'])
assert all(news_url(w['id']) in locs for w in editorial.get('wire',[]))
from raw_price_page import display_price, format_source_date, load_snapshot, without_ebay_buttons, without_psa10_reference
from price_release import assert_price_as_of, release_date, visible_as_of_dates
from check_cross_surface_prices import assert_same_release
NAV_HREFS=(
 '/index.html#home','/market.html','/index.html#desk','/index.html#journal','/index.html#targets','/drops.html',
 '/index.html#about','/prices/thirtieth-anniversary/','/prices/tcg-modern/','/prices/delta-reign/','/prices/sv-151/','/prices/prismatic-evolutions/','/prices/paldean-fates/','/prices/crown-zenith/','/prices/fusion-strike/','/prices/surging-sparks/','/prices/destined-rivals/','/prices/ascended-heroes/','/prices/pitch-black/','/prices/mega-evolution/','/prices/chaos-rising/','/prices/phantasmal-flames/','/prices/perfect-order/','/prices/paldea-evolved/','/prices/obsidian-flames/','/prices/twilight-masquerade/','/prices/black-bolt/','/prices/white-flare/','/prices/evolving-skies/','/prices/silver-tempest/','/prices/lost-origin/','/prices/scarlet-violet/','/prices/paradox-rift/','/prices/temporal-forces/','/prices/shrouded-fable/','/prices/stellar-crown/','/prices/journey-together/','/prices/brilliant-stars/','/prices/astral-radiance/','/prices/chilling-reign/','/prices/battle-styles/','/prices/celebrations/','/advertise/',
 '/index.html#method','/index.html#privacy','/rss.xml',
)
def assert_root_nav(page, label):
 found={a.get('href') for a in page.select('header a[href], footer a[href]')}
 for href in NAV_HREFS:
  assert href in found, label+' missing '+href
 for href in found:
  if href.startswith(('http://','https://','mailto:','//')): continue
  assert href.startswith('/'), label+' relative nav href '+href
def assert_price_guide(slug, lead):
 snapshot=load_snapshot(p/'data'/'prices'/f'{slug}.json')
 url=PUBLIC_BASE+f'prices/{slug}/'
 assert url in locs, slug+' price page missing from sitemap'
 ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
 lastmods={}
 for url_node in ET.fromstring((d/'sitemap.xml').read_text()).findall(ns+'url'):
  lastmods[url_node.find(ns+'loc').text]=url_node.find(ns+'lastmod').text
 assert lastmods.get(url)==snapshot['source_date'], slug+' sitemap lastmod must follow source_date'
 html=(d/'prices'/slug/'index.html').read_text()
 page=BeautifulSoup(html,'html.parser')
 rows=page.select('#price-table tbody tr')
 assert len(rows)==len(snapshot['cards']), slug+' row count must follow the snapshot'
 text=page.get_text(' ')
 assert f'{lead}, as of {format_source_date(snapshot["source_date"])}' in text
 assert_price_as_of(snapshot['source_date'], release_date(p))
 shown=visible_as_of_dates(text)
 expected=format_source_date(release_date(p))
 assert shown=={expected}, slug+' as-of dates '+str(sorted(shown))+' != '+expected
 raw=without_ebay_buttons(html)
 assert 'PSA 10 reference price' in raw, slug+' price page is missing the PSA 10 reference price'
 assert 'No PSA 10 data' in raw, slug+' price page must say when the PSA 10 reference price is missing'
 assert 'psa10-public.js' in html, slug+' price page is missing the PSA 10 reference script'
 checked=without_psa10_reference(raw)
 assert 'PSA' not in checked, slug+' price page must not mention PSA outside the eBay button and the PSA 10 reference price'
 assert not re.search(r'\b(buy|sell|accumulate|invest)\b', BeautifulSoup(checked,'html.parser').get_text(' '), re.I)
 by_id={str(card['tcgplayer_product_id']): card for card in snapshot['cards']}
 assert {row['data-id'] for row in rows}==set(by_id)
 for row in rows:
  card=by_id[row['data-id']]
  attr, shown=display_price(card.get('raw_price_usd'))
  assert row['data-price']==attr, slug+' '+row['data-id']
  assert row.select_one('.price-usd').get_text()==shown
  assert row.select_one('.price-name').get_text()==str(card['name']).strip()
  assert row.select_one('.price-number').get_text()==str(card['number']).strip()
  link=row.select_one('a.price-check')
  assert link['href']=='https://www.tcgplayer.com/product/'+row['data-id']
  buys=row.select('.ebay-bar a')
  assert len(buys)==3, slug+' missing eBay pill for '+row['data-id']
  assert sum('customid=price-raw' in buy['href'] for buy in buys)==2
  assert sum('customid=price-psa10' in buy['href'] for buy in buys)==1
  assert buys[0]['href']==buys[1]['href']
  logo=buys[0].select_one('img.ebay-logo')
  assert logo and logo.get('alt')=='eBay' and logo.get('src','').endswith('assets/ebay/ebay-wordmark-b4-trimmed.png')
  for buy in buys:
   assert buy['href'].startswith('https://www.ebay.co.uk/sch/i.html?')
   assert 'LH_PrefLoc' not in buy['href']
   assert 'campid=5339239680' in buy['href']
   assert buy.get('target')=='_blank'
   buy_rel=buy.get('rel') or []
   buy_rel=buy_rel if isinstance(buy_rel,list) else str(buy_rel).split()
   assert 'nofollow' in buy_rel and 'noopener' in buy_rel and 'sponsored' in buy_rel
  assert '?' not in link['href'] and '#' not in link['href']
  rel=link.get('rel') or []
  rel=rel if isinstance(rel,list) else str(rel).split()
  assert 'nofollow' in rel and 'noopener' in rel and 'sponsored' in rel
  assert row.select_one('.affiliate-link-disclosure') is None, slug+' '+row['data-id']
  image=row.select_one('.price-card img')
  path=card.get('image_path') or ''
  if path and (d/path).is_file():
   assert image is not None and image.get('src')==path
  else:
   assert image is None
 note=page.select_one('.ebay-footnote')
 assert note and 'Check price' in note.get_text() and 'eBay Partner Network' in note.get_text(), slug+' eBay note'
 assert_root_nav(page, slug)
assert_price_guide('thirtieth-anniversary', 'Raw (ungraded) prices, source: TCGCSV market price')
assert_price_guide('tcg-modern', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('delta-reign', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('sv-151', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('prismatic-evolutions', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('paldean-fates', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('crown-zenith', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('fusion-strike', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('surging-sparks', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('destined-rivals', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('ascended-heroes', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('pitch-black', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('mega-evolution', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('chaos-rising', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('phantasmal-flames', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('perfect-order', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('paldea-evolved', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('obsidian-flames', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('twilight-masquerade', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('black-bolt', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('white-flare', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('evolving-skies', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('silver-tempest', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('lost-origin', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('scarlet-violet', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('paradox-rift', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('temporal-forces', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('shrouded-fable', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('stellar-crown', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('journey-together', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('brilliant-stars', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('astral-radiance', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('chilling-reign', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('battle-styles', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_price_guide('celebrations', 'Raw (ungraded) market guide prices, source: TCGCSV market price')
assert_same_release(p)
market_config=json.loads((d/'market-config.json').read_text())
assert market_config=={'schemaVersion':1,'enabled':True,'endpoint':APPROVED_MARKET}
modern_text=BeautifulSoup((d/'prices'/'tcg-modern'/'index.html').read_text(),'html.parser').get_text(' ')
assert 'US-market references in USD, not sales or offers.' in modern_text
assert not re.search(r'sale', re.sub(r'not sales or offers', '', modern_text, flags=re.I), re.I)
home=BeautifulSoup((d/'index.html').read_text(),'html.parser')
assert home.select_one('footer a[href="prices/thirtieth-anniversary/"]')
assert home.select_one('footer a[href="prices/tcg-modern/"]')
assert home.select_one('footer a[href="prices/delta-reign/"]')
assert home.select_one('footer a[href="prices/sv-151/"]')
assert home.select_one('footer a[href="prices/prismatic-evolutions/"]')
assert home.select_one('footer a[href="prices/paldean-fates/"]')
assert home.select_one('footer a[href="prices/crown-zenith/"]')
assert home.select_one('footer a[href="prices/fusion-strike/"]')
assert home.select_one('footer a[href="prices/surging-sparks/"]')
assert home.select_one('footer a[href="prices/destined-rivals/"]')
assert home.select_one('footer a[href="prices/ascended-heroes/"]')
assert home.select_one('footer a[href="prices/pitch-black/"]')
assert home.select_one('footer a[href="prices/mega-evolution/"]')
assert home.select_one('footer a[href="prices/chaos-rising/"]')
assert home.select_one('footer a[href="prices/phantasmal-flames/"]')
assert home.select_one('footer a[href="prices/perfect-order/"]')
assert home.select_one('footer a[href="prices/paldea-evolved/"]')
assert home.select_one('footer a[href="prices/obsidian-flames/"]')
assert home.select_one('footer a[href="prices/twilight-masquerade/"]')
assert home.select_one('footer a[href="prices/black-bolt/"]')
assert home.select_one('footer a[href="prices/white-flare/"]')
assert home.select_one('footer a[href="prices/evolving-skies/"]')
assert home.select_one('footer a[href="prices/silver-tempest/"]')
assert home.select_one('footer a[href="prices/lost-origin/"]')
assert home.select_one('footer a[href="prices/scarlet-violet/"]')
assert home.select_one('footer a[href="prices/paradox-rift/"]')
assert home.select_one('footer a[href="prices/temporal-forces/"]')
assert home.select_one('footer a[href="prices/shrouded-fable/"]')
assert home.select_one('footer a[href="prices/stellar-crown/"]')
assert home.select_one('footer a[href="prices/journey-together/"]')
assert home.select_one('footer a[href="prices/brilliant-stars/"]')
assert home.select_one('footer a[href="prices/astral-radiance/"]')
assert home.select_one('footer a[href="prices/chilling-reign/"]')
assert home.select_one('footer a[href="prices/battle-styles/"]')
assert home.select_one('footer a[href="prices/celebrations/"]')
assert home.select_one('#site-nav a[href="#journal"]')
assert home.select_one('#site-nav a[href="drops.html"]')
for link in home.select('header a[href], footer a[href]'):
 href=link.get('href') or ''
 if href.startswith(('http://','https://','mailto:','//')): continue
 assert not href.startswith('/'), 'Homepage nav changed: '+href
assert PUBLIC_BASE+'advertise/' in locs
assert home.select_one('a.advertise-link')['href']=='advertise/'
assert all('advertise' not in (a.get('href') or '') for a in home.select('#site-nav a'))
home_form=home.select_one('#digest-signup form.digest-form')
assert home_form['action']=='https://buytriggercards.substack.com/subscribe'
assert home_form.select_one('input[name=utm_campaign]')['value']=='digest-band'
assert home.select_one('#digest-signup iframe') is None
assert home.select_one('#digest-signup .digest-note a')['href']=='#privacy'
ad=BeautifulSoup((d/'advertise'/'index.html').read_text(),'html.parser')
assert ad.select_one('link[rel=canonical]')['href']==PUBLIC_BASE+'advertise/'
assert ad.body.get('data-route')=='advertise'
assert 'Audience figures coming soon' in ad.get_text(' ',strip=True)
assert ad.select_one('#audience-figures')
mailto=ad.select_one('a[href^="mailto:hello@buytrigger.cards"]')
assert mailto and mailto['href']=='mailto:hello@buytrigger.cards?subject=Advertising%20enquiry'
for option in ['Sponsored Feature placement','BuyTrigger.Cards Weekly','Newsletter or site banner','Drops partnerships','All sponsored content is labelled']:
 assert option in ad.get_text(' ',strip=True)
assert not re.search(r'\d[\d,]*\s+(readers|subscribers|visits|page\s*views|pageviews|followers)', ad.get_text(' ',strip=True), re.I)
assert ad.select_one('a.advertise-link')['href']=='/advertise/'
assert_root_nav(ad, 'advertise')
assert all('advertise' not in (a.get('href') or '') for a in ad.select('#site-nav a'))
bluechip=json.loads((d/'bluechip-data.js').read_text().split('=',1)[1].strip().rstrip(';'))
assert bluechip['rankingGrade']=='PSA 10' and bluechip['constituentCount']==50
bluechip_page=BeautifulSoup((d/'top-50.html').read_text(),'html.parser')
assert bluechip_page.select_one('#card-gallery')
assert bluechip_page.select_one('script[src^="bluechip-collection-data.js"]')
assert bluechip_page.select_one('a[href="bluechip-raw-archive.html"]')
archive_page=BeautifulSoup((d/'bluechip-raw-archive.html').read_text(),'html.parser')
assert archive_page.select_one('script[src^="top50-data.js"]')
if bluechip['status']!='released':assert bluechip['cards']==[]
collection=json.loads((d/'bluechip-collection-data.js').read_text().split('=',1)[1].strip().rstrip(';'))
collection_sources=json.loads((d/'bluechip-collection-sources.json').read_text())
selected=collection_sources['selection']
curated=collection['cards']
assert len(curated)==len(selected)==len({(c['productId'],c['printing']) for c in curated})==50
assert [c['id'] for c in curated]==list(range(1,51))
assert [c.get('era') for c in curated[:40]]==['classic']*40 and [c.get('era') for c in curated[40:]]==['modern']*10
assert all(c['releaseDate']<'2011-04-01' for c in curated[:40]) and all(c['releaseDate']>='2011-04-01' for c in curated[40:])
assert collection['release']['selectionDate']==collection_sources['selectionDate']=='2026-11-21'
collection_history=collection['history']
assert collection_history['cohorts']['history']['members']==[8,22,42,43,44]
assert collection_history['cohorts']['current']['members']==[c['id'] for c in curated]
collection_days=collection_history['dates']
assert collection_days==sorted(set(collection_days))
assert collection_days[-1]==collection['release']['sourceDate']
held={(e['cardId'],e['date']) for e in collection_history['exclusions']}
for card,reviewed in zip(curated,selected):
 assert all(card[k]==reviewed[k] for k in ('id','productId','groupId','name','number','set','printing','year','language','image','imageSource'))
 assert card['language']=='English' and card['imageLarge']==card['image']
 assert card['imageExactPrinting'] or 'picture pending' in card['imageNote'].lower()
 assert hashlib.sha256((d/card['image']).read_bytes()).hexdigest()==reviewed['imageSha256']
 values=collection_history['prices'][str(card['id'])]
 assert len(values)==len(collection_days)
 assert all(value is None or type(value) in (float,int) and math.isfinite(value) and value>0 for value in values)
 valid=[(day,value) for day,value in zip(collection_days,values) if value is not None and (card['id'],day) not in held]
 quote=card['quotes'].get('Raw')
 assert set(card['quotes'])<= {'Raw'}
 assert (quote is not None)==bool(valid)
 if quote:assert quote['currency']=='USD' and (quote['date'],quote['price'])==valid[-1]
toptext=(d/'top50-data.js').read_text();top=json.loads(toptext.split('=',1)[1].strip().rstrip(';'))
assert len(top['cards'])==50
assert len({(c['productId'],c['printing']) for c in top['cards']})==50
assert all(set(c['quotes'])=={'Raw'} and c['quotes']['Raw']['currency']=='USD' for c in top['cards'])
assert top['release']['rankingProof']['unresolvedPositiveRowsAtOrAboveRank50']==0
assert len(top['history']['dates'])==top['release'].get('historyDays',top['release']['archiveCount'])
assert top['history']['dates']==sorted(set(top['history']['dates']))
assert top['history']['dates'][-1]==top['release']['historyEnd']==top['release']['sourceDate']
assert top['history']['dates'][0]=='2024-02-08'
ts=json.loads((d/'top50-sources.json').read_text())
assert len(ts['archives'])==top['release']['archiveCount']
top_source_dates={a['date'] for a in ts['archives']} | {a['date'] for a in ts.get('dailyReceipts',[])}
assert set(top['history']['dates'])==top_source_dates | set(top['release']['incompleteArchiveDates'])
assert not top_source_dates.intersection(top['release']['incompleteArchiveDates'])
assert all(re.fullmatch('[a-f0-9]{64}',a['sha256']) for a in ts['archives'])
ti=json.loads((d/'top50-image-sources.json').read_text())
assert len(ti['cards'])==50 and 'pending' not in ti['status'].lower()
assert 'reports/' not in (d/'top50-image-sources.json').read_text()
for c in ti['cards']:
 for f in c['files'].values():
  assert hashlib.sha256((d/f['publicPath']).read_bytes()).hexdigest()==f['sha256']
for c in top['cards']:
 assert (d/c['image']).exists() and (d/c['imageLarge']).exists() and c['imageNote']
 assert c['rank']==c['id'] and c['language']=='English'
 assert len(top['history']['prices'][str(c['id'])])==len(top['history']['dates'])
 for date,value in zip(top['history']['dates'],top['history']['prices'][str(c['id'])]):
  assert value is None or isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>0
  assert value is None or not c.get('releaseDate') or date>=c['releaseDate']
for history,source_manifest in [(hist,sources),(top['history'],ts),(collection_history,collection_sources)]:
 for day,path in history.get('sourceReceipts',{}).items():
  assert day in history['dates'] and re.fullmatch(r'data/refresh/receipts/[a-zA-Z0-9_.-]+\.json',path)
  receipt=json.loads((d/path).read_text())
  assert receipt['sourceDate']==day and receipt['observationSha256']
  matches=list((d/'data/refresh/observations'/day).glob('*.json'))
  assert any(hashlib.sha256(f.read_bytes()).hexdigest()==receipt['observationSha256'] for f in matches)
 for item in source_manifest.get('dailyReceipts',[]):
  assert history.get('sourceReceipts',{}).get(item['date'])==item['receipt']
status=json.loads((d/'refresh-status.json').read_text())
assert status['schemaVersion']==1 and status['status'] in ['current','partial','delayed','failed']
assert status['sourceDate']==release['sourceDate']==top['release']['sourceDate']
assert status['sourceDate']==collection['release']['sourceDate']
assert not (d/'data/refresh/state.json').exists()
if fail:raise SystemExit('\n'.join(fail))
print('PASS: public-only artifact; Modern100 + preserved Raw50 archive; PSA10 publication gate, explicit withheld artwork, complete declared archive retrieval, explicit price gaps, no private records/secrets/graded dataset; all declared article paths, dates and authors present.')
