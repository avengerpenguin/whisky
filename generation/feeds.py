import os
from pathlib import Path

import requests

FEEDS = {
    "Hard to Find Whisky": "https://adtraction.com/productfeed.htm?type=feed&format=XML&encoding=UTF8&epi=0&zip=0&cdelim=tab&tdelim=singlequote&sd=0&sn=0&flat=0&apid=1822596253&asid=2141145750&gsh=1&pfid=1778&gt=0",
    "Master of Malt": "https://adtraction.com/productfeed.htm?type=feed&format=XML&encoding=UTF8&epi=0&zip=0&cdelim=tab&tdelim=singlequote&sd=0&sn=0&flat=0&apid=2039534576&asid=2141145750&gsh=1&pfid=3231&gt=0",
    "Loch Fyne Whiskies": "https://adtraction.com/productfeed.htm?type=feed&format=XML&encoding=UTF8&epi=0&zip=0&cdelim=tab&tdelim=singlequote&sd=0&sn=0&flat=0&apid=2039800124&asid=2141145750&gsh=1&pfid=3233&gt=0",
    "The Whisky Shop": "https://adtraction.com/productfeed.htm?type=feed&format=XML&encoding=UTF8&epi=0&zip=0&cdelim=tab&tdelim=singlequote&sd=0&sn=0&flat=0&apid=2039788600&asid=2141145750&gsh=1&pfid=3232&gt=0",
}


if __name__ == "__main__":
    for brand, feed_url in FEEDS.items():
        out_file = Path(__file__).parent.parent / "00-Feeds" / f"{brand}.xml"
        os.makedirs(out_file.parent, exist_ok=True)
        with open(out_file, "w") as f:
            f.write(requests.get(feed_url).text)
