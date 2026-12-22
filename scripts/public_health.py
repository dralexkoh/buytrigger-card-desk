#!/usr/bin/env python3
"""Zero-token check of the public BuyTrigger.Cards pages.

The scheduled job fails, and GitHub then emails the owner, when the published
refresh is stale, a set cache is missing, mismatched or expired, or the
undervalued page's newest reference check is more than seven days old.
Public URLs only. No secrets and no authenticated APIs.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = 'https://buytrigger.cards'
CACHES = (
    'thirtieth',
    'tcg-modern',
    'crown-zenith',
    'delta-reign',
    'destined-rivals',
    'fusion-strike',
    'paldean-fates',
    'prismatic-evolutions',
    'surging-sparks',
    'sv-151',
    'paldea-evolved',
    'obsidian-flames',
    'twilight-masquerade',
    'black-bolt',
    'white-flare',
    'evolving-skies',
    'silver-tempest',
    'lost-origin',
    'scarlet-violet',
    'paradox-rift',
    'temporal-forces',
    'shrouded-fable',
    'stellar-crown',
    'journey-together',
    'brilliant-stars',
    'astral-radiance',
    'chilling-reign',
    'battle-styles',
    'celebrations',
)
CHECKED = re.compile(r'data-reference-checked="(\d{4}-\d{2}-\d{2})"')


def parse_time(value):
    if not isinstance(value, str) or not value:
        raise ValueError('missing timestamp')
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('timestamp needs a timezone')
    return parsed.astimezone(timezone.utc)


def check_status(status, now):
    errors = []
    if not isinstance(status, dict):
        return ['refresh-status.json is not an object']
    if status.get('lastError') is not None:
        errors.append(f"refresh-status lastError is {status.get('lastError')!r}")
    source = status.get('sourceDate')
    try:
        day = datetime.strptime(source, '%Y-%m-%d').date()
    except (TypeError, ValueError):
        errors.append('refresh-status sourceDate is missing')
        day = None
    yesterday = now.astimezone(timezone.utc).date() - timedelta(days=1)
    if day is not None and day < yesterday:
        errors.append(f'refresh-status sourceDate {source} is before {yesterday.isoformat()}')
    try:
        checked = parse_time(status.get('lastSuccessfulScheduledCheck'))
    except ValueError:
        errors.append('refresh-status lastSuccessfulScheduledCheck is missing')
    else:
        if now - checked > timedelta(hours=30):
            errors.append('lastSuccessfulScheduledCheck is more than 30 hours old')
    return errors


def check_cache(name, payload, status, now):
    if not isinstance(payload, dict):
        return [f'{name} cache is not an object']
    try:
        built = parse_time(payload.get('sourceBuildAt'))
        expires = parse_time(payload.get('expiresAt'))
        status_built = parse_time(status.get('sourceBuildAt'))
    except ValueError as exc:
        return [f'{name} cache timestamp: {exc}']
    errors = []
    source = payload.get('sourceDate')
    if built.date().isoformat() != source:
        errors.append(f'{name} sourceBuildAt does not match its sourceDate')
    if built != status_built or source != status.get('sourceDate'):
        errors.append(f'{name} sourceBuildAt does not match refresh-status')
    if expires <= now:
        errors.append(f'{name} expiresAt has expired')
    return errors


def check_undervalued(html, now):
    days = CHECKED.findall(html or '')
    if not days:
        return ['undervalued page has no reference checked date']
    newest = max(datetime.strptime(day, '%Y-%m-%d').date() for day in days)
    limit = now.astimezone(timezone.utc).date() - timedelta(days=7)
    if newest < limit:
        return [f'undervalued reference checked {newest.isoformat()} is more than 7 days old']
    return []


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'BuyTriggerPublicHealth/1.0'})
    with urllib.request.urlopen(request, timeout=20) as response:
        if response.status != 200:
            raise RuntimeError(f'{url} returned {response.status}')
        return response.read()


def main(base=BASE):
    now = datetime.now(timezone.utc)
    root = base.rstrip('/')
    try:
        status = json.loads(fetch(root + '/refresh-status.json'))
    except (OSError, urllib.error.URLError, json.JSONDecodeError, RuntimeError, ValueError) as exc:
        print(f'refresh-status.json failed: {exc}', file=sys.stderr)
        return 1
    errors = check_status(status, now)
    caches = {}
    for name in CACHES:
        url = f'{root}/data/market-cache/{name}-current.json'
        try:
            caches[name] = json.loads(fetch(url))
        except (OSError, urllib.error.URLError, json.JSONDecodeError, RuntimeError, ValueError) as exc:
            errors.append(f'{name} cache is not 200: {exc}')
    for name, payload in caches.items():
        errors.extend(check_cache(name, payload, status, now))
    try:
        html = fetch(root + '/undervalued.html').decode('utf-8', 'replace')
    except (OSError, urllib.error.URLError, RuntimeError, ValueError) as exc:
        errors.append(f'undervalued.html is not 200: {exc}')
        html = ''
    errors.extend(check_undervalued(html, now))
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print('Public health check passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
