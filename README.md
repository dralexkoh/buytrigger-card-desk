# BuyTrigger.Cards — Card Desk by Alex & Oscar

V1.9.0 · Market directory and held 30th tracker · 4 November 2026. Free card news, collecting guides, TCG Modern Index and Top 50 Raw editions.

Website: https://buytrigger.cards/

This repository contains the public static website only. Personal holdings, costs, photographs, owner analytics and authentication data are excluded.

## Shared market connection

Market now links the existing benchmarks and a 30th Anniversary tracker. Raw, PSA 9 and PSA 10 have separate card views; archived reporting periods remain separate from daily observations. The public consumer is disabled while source eligibility and the shared database release are completed. The 30th set aggregate is in preparation. Existing public Raw editions continue unchanged.

## Current scope

- Ten source-linked illustrated articles, six short news updates, direct story pages and RSS.
- 100 exact English issues and actual catalogue artwork: 96 from TCGdex and four from Limitless, with per-image provenance.
- Daily TCGplayer Raw guides via TCGCSV from 1 January through 2 November 2026. Current references: 99 USD guides and one separate EUR reference; currencies are not mixed. Missing observations remain null. The isolated Mew Blue $5 observation on 7 October is preserved in the source data but excluded from charts and returns with a visible receipt.
- Fixed retrospective USD cohorts: 82 complete-history issues and 99 current priced issues, (the latest 99 have only one common date, so no return), with distinct frozen IDs, equal starting weights and no silent component removal. No private legacy index is imported.
- PSA 10 reference prices are shown on the modern index where a reviewed figure is available. PSA 9 is not shown. Population and transaction-level data remain pending. The daily refresh workflow is configured; the first successful scheduled check is pending. The visible source date, check time and update receipt show what actually ran.
- Top 50: 50 English exact printings ranked by positive Raw USD market guide on 2 November 2026, older cards included. All 45,649 category-3 source rows screened; no unresolved eligible higher-priced rows. Unpriced issues remain unranked; this is not a world-value or liquidity leaderboard.
- Top 50 real pictures: 32 matching-printing scans and 18 clearly captioned reference scans. No altered stamps or generated card art. 46 TCGdex, three Limitless and one Catch’em/TCGplayer catalogue source.
- Top 50 history: 330 source dates, 8 February 2024 through 2 November 2026. First archive plus calendar month ends in 2024–25; daily in 2026. January 2024 is unavailable. 13,208 usable guide observations; 113 suspected observations held with originals preserved. The fixed long-history comparison uses 14 complete-history printings; all 50 have only one common priced date and no full-50 return. Both current selection and completeness filtering create hindsight bias.
- Three independently source-linked historic Heritage auction highlights, separate from the Raw ranking and charts. No current-record claim.
- Three-outcome grading calculator, all 50 gallery/table views, exact-printing search, individual history/evidence tabs and three-outcome bars.
- No membership. Labelled eBay affiliate placements are active on Drops; verified product offers have a maximum fifteen-minute availability window. Amazon affiliate placements remain disabled. Optional first-party statistics start only after Allow statistics. Aggregate Cards reports are private in the existing BuyTrigger CRM and separate from stock traffic and personal holdings. Revenue integrations follow separately.

## Credits and reuse

Original brand illustrations and editorial graphics belong to this project. Card and product names identify the subject of independent research and do not imply endorsement. Original Pokémon press assets are included only in the free editorial edition under the press-site media guidelines. They remain their respective rights holders’ property; no blanket reuse licence is granted. Reassess the press-asset scope before monetization.

TCGdex database licensing and exact image provenance are included in `assets/TCGDEX-LICENSE.txt` and `image-sources.json`; underlying Pokémon artwork remains its owners’ property. Modern daily archive hashes are in `market-sources.json`; Top 50 selection, archive dates, holds and hashes are in `top50-sources.json`. Top 50 image provenance and visible printing limits are in `top50-image-sources.json`. The Catch’em thumbnail is a distinct catalogue source, not covered by TCGdex database licensing.

Sources: https://tcgcsv.com/faq and https://press.pokemon.com/en/Assets-Use-Terms . Exact article references appear on each story. Copyright and other rights are reserved where applicable.

## Corrections

Use this repository’s Issues page for public editorial corrections. Do not submit personal or collection information.

## Daily Raw maintenance

GitHub Actions checks the source build at 21:17, 23:17 and 07:17 UTC. A repeated build requires only the source marker request. New validated observations extend the existing histories and retain their receipts. A missing quote or unusual daily move keeps the prior dated quote and leaves a chart gap for review. A source failure preserves the last accepted data and publishes a failure notice when validation succeeds.

The fixed November selection is repriced; the updater does not re-rank the whole market or silently change basket membership. The single EUR reference is dated separately and is not refreshed by this USD feed. PSA data remains pending. Schedule execution may be delayed by GitHub; the status band distinguishes configuration from a successful automatic run.

To validate and build the public artifact:

```sh
python3 -m pip install -r requirements.txt
npm test
npm run typecheck
npm run build
npm run check:artifact
```

To run one isolated collection and validation pass, supply output paths outside this repository:

```sh
python3 scripts/run_daily_pipeline.py --dist-out /tmp/buytrigger-public --receipt /tmp/buytrigger-refresh.json --cache-dir /tmp/buytrigger-feed-cache --run-kind manual
```

Only `dist/` is published. Build sources, tests and operational refresh state remain outside the Pages artifact. The frozen test fixture contains already-public price payloads. The workflow commits only validated price/history/status paths, checks the remote head before saving and verifies deployed file hashes.

## Public domain

The primary address is `https://buytrigger.cards/`. Porkbun remains the DNS provider. GitHub Pages settings own the custom-domain and HTTPS configuration; the artifact’s `CNAME` file records the expected domain but does not configure a custom Actions deployment. `www.buytrigger.cards` and the former GitHub Pages address should redirect to the primary address. Keep paths, query parameters and fragment links intact when verifying the redirects.

Analytics accepts only the apex, `www` and the original GitHub project path. The collector must allow those exact origins before cutover. Consent remains local to each browser origin; no prior preference is copied across domains. RSS item links use the new domain while existing item GUIDs stay unchanged for subscriber continuity.


## Verified Drops and affiliate links

`commerce.json` holds public programme identifiers and activation flags. `drops-offers.json` is the allowlisted public offer payload. The private scout publishes only that payload through the guarded Drops publisher; discovery trails and account receipts remain outside this repository. Browser expiry removes an offer’s purchase link even when the next scout or deployment fails. General eBay search advertisements are labelled separately and never claim stock, a discount or an exact-card match. No third-party ad script, image, pixel or new analytics event is loaded. Sponsored modules use original text and no Pokémon press assets. Existing editorial source links are not rewritten.

The initial eBay commercial placement is limited to Drops. Its two former press-product pictures use the existing house text-graphic treatment instead. The eBay homepage module stays off (`placements.home` is false). A separate TCGplayer affiliate banner can appear at the bottom of the homepage, under the About block and above the footer, when `tcgplayerImpactUrl` in `commerce.json` is an https Impact tracking link. Leave that value empty and the banner is not rendered. There is no TCGplayer logo file in this repo, so the banner uses a generic shopping-bag icon beside a small TCGplayer label. Set `TCGPLAYER_LOGO` in `commerce.js` to an image path to swap in the official asset.

## Buy on eBay card button

Price rows and card-database set lists use one light-grey pill: Buy on, then the official eBay wordmark, then RAW and PSA 10. The wordmark and RAW open the raw eBay search (UK or US site depending on your location). PSA 10 opens the graded search. On a phone the pill is one full-width bar, with the wordmark on the left and RAW / PSA 10 on the right. The red Check price link stays under the pill on price pages. One note under the table says where the links go, that results and prices vary, that buytrigger.cards may earn from qualifying purchases as an eBay Partner Network partner, and that Check price is a separate affiliate link.

The opened card, a story or Feature block, the TCG Modern and grail indexes, and Undervalued cards use a compact Buy on eBay control: the card name, number and set, the wordmark pill with RAW and PSA 10, an Affiliate link label, and one short line that results and prices vary. It is not a full-width banner. Price-table rows keep their existing pills. Japanese Undervalued searches add the word Japanese.

The wordmark is `assets/ebay/ebay-wordmark-b4-trimmed.png`, the official single-color file, trimmed of empty margin only. Use that file as it is. Do not recolour it, stretch it, or add a shadow or filter. The campaign id is read from `commerce.json`. Clicks are counted with these ids, each with `-raw` and `-psa10`:

- `price-*` on price-guide rows
- `db-*` on card-database set lists and opened records
- `story-<slug>-*` on a news brief or Feature. A news brief uses `story-` plus the first 45 characters of its id, with a trailing hyphen trimmed. A Feature uses `story-` plus its full slug
- `index-*` on TCG Modern and BlueChip price-index cards
- `uv-*` on the UK Undervalued list
- `uvjp-*` on the Japanese Undervalued list. The search also includes the word Japanese
- `uv-cite` and `uvjp-cite` on Undervalued listing and sold-listing citations
- `story-<slug>-cite` on a news or Feature item or sold-listing citation, using the same slug rule as `story-<slug>-*`

A visit with `utm_content` of `deal`, `news`, `feature` or `reply` prefixes that id with `d_`, `n_`, `f_` or `r_` for the rest of the session. The finished id stays within 64 characters.

A card with no usable name, collector number or set is left without the pill. Drops listing links are unchanged.

To drop the shop box into a story or Feature, add this block in the story HTML. Do not invent a price, and do not paste a finished eBay URL. `commerce.js` builds the links when the page loads. The placement must be `story-` plus the story slug, letters, numbers and hyphens only, and the finished custom id must stay within 64 characters.

```html
<div data-ebay-card
  data-ebay-name="Mega Rayquaza ex"
  data-ebay-number="138/103"
  data-ebay-set="Delta Reign"
  data-ebay-placement="story-your-story-slug"></div>
```

`data-ebay-set` can include a catalogue code such as `ME06: Delta Reign`. The search uses the name after the code. The visible wordmark is the image, with alt text eBay, not typed multi-colour letters.


## V1.8.1 — approved Gengar / Vaporeon badge, 4 November 2026

Owner-approved father-and-son badge: BuyTrigger above, CARDS below, Gengar on the father’s card and Vaporeon on the son’s. Updated current website marks, favicon and three SVG explainer badge inserts. Versioned image URL avoids retaining the old logo in browser caches. Personal names removed from the paired masthead wordmark; family/about content and article authorship remain. Existing Features, price history, Drops and owner privacy boundaries preserved.


## V1.8.2 — masthead lettering and publication identity, 4 November 2026

Owner requests more character in the top BuyTrigger.Cards wordmark and public brand naming without the family signature. Masthead uses an outlined Lilita One wordmark with deliberate spacing and a slight forward lean, ink/red; bundled OFL notice. Body, article/index fonts and the approved Gengar/Vaporeon badge remain. Generic masthead/footer/meta/share/fallback publication signatures use BuyTrigger Cards. Family names remain in About content; explicitly credited article authors remain intact. No article evidence, index data, Drops or schedule change.


## Owner-selected serif masthead — 4 November 2026 / S68

Alex selects option 21: upright Georgia bold, ink BuyTrigger and red .Cards, matching the homepage headline treatment. The versioned SVG uses installed system fonts and embeds no font files. Existing responsive header sizing, Gengar/Vaporeon badge, avatars and all publication content remain unchanged. Generated article, Market and Drops pages inherit the updated masthead from the shared source. Earlier Lilita wordmark remains available for history.
