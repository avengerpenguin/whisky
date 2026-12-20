empty :=
space := $(empty) $(empty)
#ALL := $(shell python3 -c 'from pathlib import Path; print(" ".join(str(Path("Whisky") / p.relative_to("Stubs")).replace(chr(32), chr(92) + chr(32)) for p in Path("Stubs").rglob("*.md")))')
PRODUCT_KEYS := $(sort $(patsubst 01-Products/%/,%,$(dir $(wildcard 01-Products/*/*/*.json))))
ALL := $(addprefix Whisky/reviews/,$(addsuffix .md,$(PRODUCT_KEYS)))
# Seconds to wait after each Tavily research call (make RESEARCH_SLEEP=0 to skip).
RESEARCH_SLEEP ?= 5

.SECONDEXPANSION:
# Research costs Tavily quota: never let make delete it as an intermediate.
.PRECIOUS: Specs/%.json 02-Research/%.md 03-Articles/%.md

#.PHONY: stubs all
#stubs:
#	python3 -m generation.feed_stubs $(MASTER_OF_MALT_FEED)
#all: $$(ALL)
#
#
#Specs/%.json: $$(subst $$(space),\$$(space),Stubs/$$*.md) generation/make_spec.py generation/buy_urls.py FLAVOUR_VOCABULARY.md
#	@mkdir -p "$$(dirname "$@")"
#	python3 -m generation.make_spec < "$<" > "$@.tmp"
#	mv "$@.tmp" "$@"
#
#Whisky/%.md: $$(subst $$(space),\$$(space),Specs/$$*.json)
#	@mkdir -p "$$(dirname "$@")"
#	time python3 -m generation.generator < "$<" > "$@.tmp"
#	@IFS= read -r status < "$@.tmp"; case "$$status" in \
#	  NEEDS_REVIEW:*) printf '%s: %s\n' "$@" "$$status" >&2; rm "$@.tmp"; exit 1 ;; \
#	esac
#	mv "$@.tmp" "$@"


.PHONY: feeds products all redirects

all: $(ALL)

feeds:
	rm -rf 00-Feeds
	python3 -m generation.feeds

products:
	rm -rf 01-Products 02-Research
	for feed_xml in 00-Feeds/*.xml; do \
		brand=$$(basename "$$feed_xml" .xml); \
		python3 -m generation.products "$$brand" < "$$feed_xml" || exit 1; \
	done


02-Research/%.md: $$(wildcard 01-Products/$$*/*.json)
	@mkdir -p "$(@D)"
	time python3 -m generation.research_group "01-Products/$*" >"$@.tmp" || { rm -f "$@.tmp"; exit 1; }
	mv "$@.tmp" "$@"
	sleep $(RESEARCH_SLEEP)


03-Articles/%.md: 02-Research/%.md generation/research.py FLAVOUR_VOCABULARY.md
	@mkdir -p "$(@D)"
	time python3 -m generation.research <"$<" >"$@.tmp" || { rm -f "$@.tmp"; exit 1; }
	mv "$@.tmp" "$@"

# Publishing deletes any older Whisky/ page for the same bottle and records its
# URLs in redirects.csv (see generation/publish.py).
Whisky/reviews/%.md: 03-Articles/%.md generation/publish.py
	@mkdir -p "$(@D)"
	time python3 -m generation.publish "$*" <"$<" >"$@.tmp" || { rm -f "$@.tmp"; exit 1; }
	mv "$@.tmp" "$@"

# One-off: record the URL change from filename slugs to Title slugs.
redirects:
	python3 -m generation.redirects seed
