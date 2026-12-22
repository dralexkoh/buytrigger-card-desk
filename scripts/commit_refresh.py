#!/usr/bin/env python3
"""Commit only the reviewed pipeline outputs; never stage unrelated work."""
from pathlib import Path
import argparse,json,subprocess


def git(*args,check=True):
    return subprocess.run(['git',*args],check=check,text=True,capture_output=True)


ALLOWED={'catalogue.js','market-history.js','market-release.json','market-sources.json',
         'top50-data.js','top50-release.json','top50-sources.json','refresh-status.json','data/market-cache/thirtieth-current.json',
         'bluechip-collection-data.js','bluechip-collection-sources.json','top50-feature.js',
         'data/psa10/cardz-approved.json','public-targets-config.json'}
# Per-index caches the publisher may commit. thirtieth-current.json stays on the
# explicit list above and is not accepted through this name check.
INDEX_CACHES={'tcg-modern','delta-reign','sv-151','prismatic-evolutions','paldean-fates','crown-zenith','fusion-strike','surging-sparks','destined-rivals','ascended-heroes','pitch-black','mega-evolution','chaos-rising','phantasmal-flames','perfect-order','paldea-evolved','obsidian-flames','twilight-masquerade','black-bolt','white-flare','evolving-skies','silver-tempest','lost-origin','scarlet-violet','paradox-rift','temporal-forces','shrouded-fable','stellar-crown','journey-together','brilliant-stars','astral-radiance','chilling-reign','battle-styles','celebrations'}
PRICE_SNAPSHOTS={
    'data/prices/thirtieth-anniversary.json','data/prices/tcg-modern.json',
    'data/prices/delta-reign.json','data/prices/sv-151.json','data/prices/prismatic-evolutions.json',
    'data/prices/paldean-fates.json','data/prices/crown-zenith.json','data/prices/fusion-strike.json',
    'data/prices/surging-sparks.json','data/prices/destined-rivals.json','data/prices/ascended-heroes.json','data/prices/pitch-black.json','data/prices/mega-evolution.json','data/prices/chaos-rising.json','data/prices/phantasmal-flames.json','data/prices/perfect-order.json','data/prices/paldea-evolved.json','data/prices/obsidian-flames.json','data/prices/twilight-masquerade.json','data/prices/black-bolt.json','data/prices/white-flare.json','data/prices/evolving-skies.json','data/prices/silver-tempest.json','data/prices/lost-origin.json','data/prices/scarlet-violet.json','data/prices/paradox-rift.json','data/prices/temporal-forces.json','data/prices/shrouded-fable.json','data/prices/stellar-crown.json','data/prices/journey-together.json','data/prices/brilliant-stars.json','data/prices/astral-radiance.json','data/prices/chilling-reign.json','data/prices/battle-styles.json','data/prices/celebrations.json'}


def promoted_path_allowed(name, allowed=ALLOWED, index_caches=INDEX_CACHES, price_snapshots=PRICE_SNAPSHOTS):
    p=Path(name)
    suffix='-current.json'
    index_name=p.name[:-len(suffix)] if p.name.endswith(suffix) else ''
    index_cache=len(p.parts)==3 and p.parts[:2]==('data','market-cache') and index_name in index_caches
    public_target=len(p.parts)==3 and p.parts[:2]==('assets','public-targets') and p.suffix=='.webp'
    return not (p.is_absolute() or '..' in p.parts or not (name in allowed or name in price_snapshots or index_cache or public_target or name.startswith('data/refresh/') and p.suffix=='.json'))


def reject_unexpected(paths):
    for name in paths:
        if not promoted_path_allowed(name):
            raise SystemExit('Unexpected pipeline commit path')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--receipt',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true',help='Validate promoted paths without committing or pushing')
    args=parser.parse_args()
    receipt=json.loads(args.receipt.read_text())
    paths=receipt['promotedPaths']
    reject_unexpected(paths)
    if args.dry_run:
        print('Dry run: promoted paths accepted. No commit and no push.')
        for name in paths:
            print(name)
        return
    git('fetch','origin','main')
    if git('rev-parse','HEAD').stdout!=git('rev-parse','origin/main').stdout:
        raise SystemExit('Remote main advanced; no data commit or deployment made. Rerun from current main.')
    if git('diff','--cached','--name-only').stdout.strip():
        raise SystemExit('Unexpected pre-staged files')
    git('add','--',*paths)
    if not git('diff','--cached','--name-only').stdout.strip():
        print('No public refresh changes to commit.')
    else:
        git('config','user.name','BuyTrigger Cards updater')
        git('config','user.email','41898282+github-actions[bot]@users.noreply.github.com')
        git('commit','-m','Update public Raw status and observations')
        git('push','origin','HEAD:main')
        print('Committed validated public refresh outputs.')


if __name__=='__main__':
    main()
