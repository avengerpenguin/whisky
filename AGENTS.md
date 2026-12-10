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

Check availability and identity in the market/currency being linked. A normal retailer `productUrl` is **not** necessarily an affiliate tracking link.

For an exact matched product, `Buy_url` may use either a `productUrl` returned by an approved Adtraction product API or an approved Adtraction tracking/deep URL. Retain any returned URL verbatim. Never construct, transform, combine, or append parameters to URLs; never construct a `track.adtraction.com` URL, guess IDs, or put tokens, credentials, or secrets in the repository. Describe a link as tracking only when it is actually a returned or independently verified tracking/deep URL.

For the verified Master of Malt Lagavulin 16 example, the exact identifiers are retailer SKU `2444` and EAN `5000281005409`; the feed lookup uses programme ID `2039534576`, channel ID `2061609749`, and feed ID `3231`. The website-generated URL's `a=2039534582` is a tracking-link identifier and is not interchangeable with the programme ID. If checking this product again, query the approved feed with those programme/channel/feed IDs, match SKU and EAN plus title, age, ABV, and format, and use any returned `trackingURL` unchanged. If the feed does not return one, do not manufacture one; an independently verified Adtraction website-generated URL may be retained unchanged as in the Lagavulin page.

The site owner has confirmed that values returned by approved Adtraction product APIs may be used on this site. This approval covers returned product URLs as affiliate purchase destinations for the exact matched product, as well as returned product image URLs under the image policy below. Retain returned URLs exactly; do not construct, transform, or combine URL components.

If neither an approved API-returned `productUrl` nor a verified tracking/deep URL is available, omit `Buy_url` rather than adding a placeholder. `Buy_retailer` may remain only when the exact retailer/product relationship was verified, and page prose must not imply that an active purchase destination exists. The page template renders affiliate disclosure and a buy button only when `Buy_url` is present.

## Images and rights

The site owner has confirmed that assets returned by the approved Adtraction product APIs may be used on this site. A returned product `imageUrl` may therefore be used as `Image_url` via the template's direct embed, with its product-feed provenance retained in working research. Do not download, cache, re-host, alter, or use image assets from a source other than an approved Adtraction API without separate confirmation.

An image URL alone does not establish that a retailer `productUrl` is an affiliate tracking URL. A returned `productUrl` is nevertheless an approved purchase destination under the owner authorisation above; do not describe it as tracking unless it is one.

`templates/page.html` embeds `Image_url` directly in the page and social metadata.

## Metadata and editorial conventions

Use the colon-delimited metadata block at the top of each page. Keep values internally consistent with the prose:

- `Discovery_tags` are broad, controlled discovery facets such as `smoky`, `coastal`, `sherried`, `fruity`, or `sweet`; separate them with semicolons. They are not granular tasting notes.
- Put granular, canonical notes in `Flavour_nose`, `Flavour_taste`, and `Flavour_finish`, separated by semicolons. When reliable notes cannot be attributed to individual stages, use `Tasting_format: overview` and a `## Flavour profile` section instead; omit stage fields and headings rather than inventing them. Overview terms are not stage-indexed.
- Use exact canonical flavour terms from [`FLAVOUR_VOCABULARY.md`](FLAVOUR_VOCABULARY.md) in both metadata and `{tag}` targets. The vocabulary is controlled, but it is not immutable: if a recurring, independently useful flavour note does not fit an existing term, update `FLAVOUR_VOCABULARY.md` rather than coercing the note into a misleading canonical term. When adding, renaming, or removing a vocabulary term, update every affected whisky page's flavour metadata, prose links, and flavour profiles in the same change, and preserve aliases where they remain useful.
- On the first useful occurrence of a relevant term in each Nose, Taste, or Finish section, use `[canonical term]({tag}canonical term)`. The Flavour profile should link its principal canonical notes, but do not turn every repetition into a link. Tag landing pages are built from `Tags`, discovered `Discovery_tags` and the three `Flavour_*` fields, not from prose links. Leave undeclared or incidental terms as plain text rather than creating tags just to make links work.
- Maintain a clear distinction between verified factual description and subjective tasting language. Do not make unsupported superlative, scarcity, health, or availability claims.
- For sensory notes, compare producer notes where available with reputable specialist retailers and review sources—especially current Master of Malt notes when relevant—to form a richer, original composite rather than copying any one source. Treat producer sources as authoritative for technical facts; retailer tasting notes are not evidence for production claims. Include source-supported descriptors (or clearly editorial impressions) only, and apply controlled vocabulary terms only where they accurately represent those descriptors.

`Whisky/Lagavulin 16 Year Old.md` is a useful current example of the structured flavour fields and canonical tag linking. Its `Buy_url` is an approved, independently verified Adtraction website-generated tracking URL; retain it unchanged and do not derive a replacement. Current API-returned Master of Malt image and product URLs are separately authorised under the policy above.

## Validation

After every edit:

1. Review `git diff` and run `git diff --check`.
2. Run the editorial check with the project environment:
   ```sh
   .build-venv/bin/inv check
   ```
   This must pass before considering the edit complete. If the check and the editorial policy disagree, update the check and its tests in the same change; do not add unverified images, affiliate URLs, or placeholder purchase sections merely to satisfy it.
3. Build directly when available:
   ```sh
   .build-venv/bin/pelican -s pelicanconf.py -o output --delete-output-directory
   .build-venv/bin/inv links
   ```
   `inv links` must report no broken internal links.
4. Inspect the generated page (or local site) for metadata rendering, flavour/tag links, image behaviour, and buy-button/disclosure behaviour.

`inv build` can fail for unrelated Sass/npm network reasons, and the repository `venv` may be a broken direnv symlink environment; use the `.build-venv` commands above as the preferred direct validation path.
