# Whisky Ninja contributor guide

This repository is a Pelican/Voltaire whisky site. Its whisky pages are Markdown files in `Whisky/`; `pelicanconf.py` sets that directory as `PATH` and pages (not articles) are published from it. Treat every page as an editorial review with structured data, not as copied retailer copy.

## Before changing a whisky page

1. Read the existing page and [`FLAVOUR_VOCABULARY.md`](FLAVOUR_VOCABULARY.md).
2. Establish the product identity from authoritative sources. Prefer the producer/distillery for stable facts such as distillery, age statement, ABV, region, whisky type, and stated maturation. Record only claims the source supports.
3. Treat commercial data—retailer availability, price, stock, product images, and affiliate links—as volatile. Verify it from a current, relevant source immediately before writing it.
4. Preserve useful user edits and avoid unrelated formatting churn. During an existing-page review, fact-check claims, reconcile metadata and prose, normalise flavours, and remove stale placeholders.

Do not fill gaps with plausible-sounding marketing language or infer technical facts (especially casks, maturation, or age) from a similarly named bottle.

## Product matching and Adtraction links

Use the Adtraction programme catalogue for a retailer only after resolving the advertiser and market. Match an exact product using multiple identifiers whenever possible:

- EAN and retailer SKU are strongest;
- then exact product title, bottle size, ABV, age statement, and variant/pack format;
- a title match alone is insufficient where variants could exist.

Check availability and identity in the market/currency being linked. A normal retailer `productUrl` is **not** evidence that it is an affiliate link.

`Buy_url` may be written only when an approved Adtraction tracking/deep URL is available for the exact product, account, programme, and channel. For product feeds, use only real approved programme/channel/feed identifiers and retain a returned tracking URL exactly. An Adtraction website-generated tracking URL may also be used when its destination and product identifiers have been independently matched to the approved feed; retain it verbatim rather than deriving or rewriting it. Never construct a `track.adtraction.com` URL, guess IDs, substitute an ordinary `productUrl`, or put tokens, credentials, or secrets in the repository.

For the verified Master of Malt Lagavulin 16 example, the exact identifiers are retailer SKU `2444` and EAN `5000281005409`; the feed lookup uses programme ID `2039534576`, channel ID `2061609749`, and feed ID `3231`. The website-generated URL's `a=2039534582` is a tracking-link identifier and is not interchangeable with the programme ID. If checking this product again, query the approved feed with those programme/channel/feed IDs, match SKU and EAN plus title, age, ABV, and format, and use any returned `trackingURL` unchanged. If the feed does not return one, do not manufacture one; an independently verified Adtraction website-generated URL may be retained unchanged as in the Lagavulin page.

If an approved tracked URL cannot be obtained, omit `Buy_url` rather than adding a placeholder. `Buy_retailer` may remain only when the exact retailer/product relationship was verified, and page prose must not imply that an active purchase destination exists. The page template renders affiliate disclosure and a buy button only when `Buy_url` is present.

## Images and rights

An advertiser-feed image URL verifies that the asset is available from that feed; it does **not** grant permission to hotlink, cache, copy, or re-host it. Before adding `Image_url` or downloading an image, confirm the advertiser/contractual rights and permitted delivery method, including the advertiser's asset requirements. Keep accurate source/provenance in working research. Do not claim image approval merely because a URL was returned by a catalogue.

`templates/page.html` currently embeds `Image_url` directly in the page and social metadata, so this check is required before publication.

## Metadata and editorial conventions

Use the colon-delimited metadata block at the top of each page. Keep values internally consistent with the prose:

- `Discovery_tags` are broad, controlled discovery facets such as `smoky`, `coastal`, `sherried`, `fruity`, or `sweet`; separate them with semicolons. They are not granular tasting notes.
- Put granular, canonical notes in `Flavour_nose`, `Flavour_taste`, and `Flavour_finish`, separated by semicolons.
- Use exact canonical flavour terms from [`FLAVOUR_VOCABULARY.md`](FLAVOUR_VOCABULARY.md) in both metadata and `{tag}` targets. The vocabulary is controlled, but it is not immutable: if a recurring, independently useful flavour note does not fit an existing term, update `FLAVOUR_VOCABULARY.md` rather than coercing the note into a misleading canonical term. When adding, renaming, or removing a vocabulary term, update every affected whisky page's flavour metadata, prose links, and flavour profiles in the same change, and preserve aliases where they remain useful.
- On the first useful occurrence of a relevant term in each Nose, Taste, or Finish section, use `[canonical term]({tag}canonical term)`. The Flavour profile should link its principal canonical notes, but do not turn every repetition into a link.
- Maintain a clear distinction between verified factual description and subjective tasting language. Do not make unsupported superlative, scarcity, health, or availability claims.

`Whisky/Lagavulin 16 Year Old.md` is a useful current example of the structured flavour fields and canonical tag linking. Its Master of Malt product image originates from a verified feed record, but image display rights still require confirmation; it is not a blanket approved-image precedent. Likewise, it must have a `Buy_url` only if an Adtraction response explicitly supplies its tracking URL.

## Validation

After edits:

1. Review `git diff` and run `git diff --check`.
2. Build directly when available:
   ```sh
   .build-venv/bin/pelican -s pelicanconf.py -o output
   ```
3. Inspect the generated page (or local site) for metadata rendering, flavour/tag links, image behaviour, and buy-button/disclosure behaviour.

`inv build` can fail for unrelated Sass/npm network reasons, and the repository `venv` may be a broken direnv symlink environment; use the `.build-venv` command above as the preferred direct validation path.
