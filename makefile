MASTER_OF_MALT_FEED := 'https://adtraction.com/productfeed.htm?type=feed&format=XML&encoding=UTF8&epi=0&zip=0&cdelim=tab&tdelim=singlequote&sd=0&flat=0&apid=2039534576&asid=2061609749&gsh=1&pfid=3231'
empty :=
space := $(empty) $(empty)
ALL := $(shell python3 -c 'from pathlib import Path; print(" ".join(str(Path("Whisky") / p.relative_to("Stubs")).replace(chr(32), chr(92) + chr(32)) for p in Path("Stubs").rglob("*.md")))')

.SECONDEXPANSION:
.PRECIOUS: Specs/%.json

.PHONY: stubs all
stubs:
	python3 -m generation.feed_stubs $(MASTER_OF_MALT_FEED)
all: $$(ALL)


Specs/%.json: $$(subst $$(space),\$$(space),Stubs/$$*.md) generation/make_spec.py generation/buy_urls.py FLAVOUR_VOCABULARY.md
	@mkdir -p "$$(dirname "$@")"
	python3 -m generation.make_spec < "$<" > "$@.tmp"
	mv "$@.tmp" "$@"

Whisky/%.md: $$(subst $$(space),\$$(space),Specs/$$*.json)
	@mkdir -p "$$(dirname "$@")"
	time python3 -m generation.generator < "$<" > "$@.tmp"
	@IFS= read -r status < "$@.tmp"; case "$$status" in \
	  NEEDS_REVIEW:*) printf '%s: %s\n' "$@" "$$status" >&2; rm "$@.tmp"; exit 1 ;; \
	esac
	mv "$@.tmp" "$@"
