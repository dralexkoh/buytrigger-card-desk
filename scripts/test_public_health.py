"""The public health check fails closed without tokens or private endpoints."""
from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import public_health as health

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[1]


def status(**overrides):
    base = {
        'sourceDate': '2026-11-29',
        'sourceBuildAt': '2026-11-29T20:06:01Z',
        'lastError': None,
        'lastSuccessfulScheduledCheck': '2026-11-30T02:43:19Z',
    }
    base.update(overrides)
    return base


def cache(**overrides):
    base = {
        'sourceDate': '2026-11-29',
        'sourceBuildAt': '2026-11-29T20:06:01+00:00',
        'expiresAt': '2026-12-01T20:06:01+00:00',
    }
    base.update(overrides)
    return base


class PublicHealth(unittest.TestCase):
    def test_a_current_public_release_passes(self):
        errors = health.check_status(status(), NOW)
        errors += health.check_cache('tcg-modern', cache(), status(), NOW)
        errors += health.check_undervalued('<p data-reference-checked="2026-11-30">checked</p>', NOW)
        self.assertEqual(errors, [])

    def test_stale_refresh_error_and_old_schedule_fail(self):
        self.assertTrue(health.check_status(status(sourceDate='2026-11-27'), NOW))
        self.assertTrue(health.check_status(status(lastError='source failed'), NOW))
        old = (NOW - timedelta(hours=31)).strftime('%Y-%m-%dT%H:%M:%SZ')
        self.assertTrue(health.check_status(status(lastSuccessfulScheduledCheck=old), NOW))

    def test_cache_mismatch_expiry_and_old_reference_date_fail(self):
        self.assertTrue(health.check_cache('delta-reign', cache(sourceBuildAt='2026-11-28T20:06:01Z'), status(), NOW))
        self.assertTrue(health.check_cache('sv-151', cache(expiresAt='2026-11-30T11:00:00Z'), status(), NOW))
        self.assertTrue(health.check_undervalued('<p data-reference-checked="2026-11-20">old</p>', NOW))
        self.assertTrue(health.check_undervalued('<p>UK asks checked 2026-11-06</p>', NOW))

    def test_workflow_is_scheduled_read_only_and_has_no_secrets(self):
        source = (ROOT / 'scripts/public_health.py').read_text()
        self.assertNotIn('Authorization', source)
        self.assertNotIn('supabase', source.lower())
        self.assertEqual(health.CACHES, (
            'thirtieth', 'tcg-modern', 'crown-zenith', 'delta-reign', 'destined-rivals',
            'fusion-strike', 'paldean-fates', 'prismatic-evolutions', 'surging-sparks', 'sv-151',
            'paldea-evolved', 'obsidian-flames', 'twilight-masquerade', 'black-bolt', 'white-flare',
            'evolving-skies', 'silver-tempest', 'lost-origin',
            'scarlet-violet', 'paradox-rift', 'temporal-forces', 'shrouded-fable',
            'stellar-crown', 'journey-together',
            'brilliant-stars', 'astral-radiance', 'chilling-reign',
            'battle-styles', 'celebrations',
        ))
        # The daily publisher tests a copy of the site that omits .github.
        workflow = ROOT / '.github/workflows/health.yml'
        if not workflow.is_file():
            return
        text = workflow.read_text()
        self.assertIn("cron: '20 15 * * *'", text)
        self.assertIn('workflow_dispatch', text)
        self.assertIn('contents: read', text)
        self.assertNotIn('secrets.', text)
        self.assertNotRegex(text, r'(?i)token|password|api_key')


if __name__ == '__main__':
    unittest.main()
