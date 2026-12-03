"""Fetch the demographic and income context the country comparison uses (compare.py) from the World Bank.

    cd migration && python3 context_fetch.py          # writes country_context.csv here (needs the internet)

One row per country and year, 1960 to the latest year the World Development Indicators have:
share of people 65 and over, share of children under 15, fertility rate, old-age and youth dependency
ratios, GDP per person at purchasing power parity (constant 2021 international dollars, from 1990)
and in constant 2015 US dollars (from 1960, to compare stages reached before 1990). The build reads
the saved file and makes no network calls, so run this only to refresh the numbers. Taiwan is not in the
World Bank tables; its row stays empty and the page says so.
"""
import csv
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ISO = {
    "brunei": "BRN", "cambodia": "KHM", "indonesia": "IDN", "laos": "LAO", "malaysia": "MYS", "myanmar": "MMR",
    "philippines": "PHL", "thailand": "THA", "timor_leste": "TLS", "vietnam": "VNM", "afghanistan": "AFG",
    "bangladesh": "BGD", "bhutan": "BTN", "india": "IND", "iran": "IRN", "maldives": "MDV", "nepal": "NPL",
    "pakistan": "PAK", "sri_lanka": "LKA", "china": "CHN", "japan": "JPN", "mongolia": "MNG", "south_korea": "KOR",
    "fiji": "FJI", "kiribati": "KIR", "marshall_islands": "MHL", "nauru": "NRU", "palau": "PLW",
    "papua_new_guinea": "PNG", "samoa": "WSM", "solomon_islands": "SLB", "tonga": "TON", "tuvalu": "TUV",
    "vanuatu": "VUT", "estonia": "EST", "kazakhstan": "KAZ", "poland": "POL", "serbia": "SRB", "uzbekistan": "UZB",
    "egypt": "EGY", "morocco": "MAR", "saudi_arabia": "SAU", "uae": "ARE", "ethiopia": "ETH", "ghana": "GHA",
    "kenya": "KEN", "nigeria": "NGA", "rwanda": "RWA", "brazil": "BRA", "colombia": "COL", "jamaica": "JAM",
    "peru": "PER", "uruguay": "URY",
}
IND = {
    "SP.POP.65UP.TO.ZS": "pop65",      # population 65 and over, % of total
    "SP.POP.0014.TO.ZS": "pop014",     # population 0-14, % of total
    "SP.DYN.TFRT.IN": "tfr",           # births per woman
    "SP.POP.DPND.OL": "dep_old",       # people 65+ per 100 of working age
    "SP.POP.DPND.YG": "dep_young",     # people under 15 per 100 of working age
    "NY.GDP.PCAP.PP.KD": "gdp_ppp",    # GDP per person, PPP, constant 2021 international $ (from 1990)
    "NY.GDP.PCAP.KD": "gdp_usd",       # GDP per person, constant 2015 US$ (from 1960, for stages before 1990)
}


def fetch(code):
    url = ("https://api.worldbank.org/v2/country/%s/indicator/%s?format=json&date=1960:2025&per_page=20000"
           % (";".join(ISO.values()), code))
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)[1] or []


def main():
    slug = {v: k for k, v in ISO.items()}
    vals = {}
    for code, col in IND.items():
        for x in fetch(code):
            if x["value"] is not None and x["countryiso3code"] in slug:
                vals.setdefault((slug[x["countryiso3code"]], int(x["date"])), {})[col] = round(x["value"], 3)
    path = os.path.join(HERE, "country_context.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["slug", "year"] + list(IND.values()))
        for (s, y) in sorted(vals):
            w.writerow([s, y] + [vals[(s, y)].get(c, "") for c in IND.values()])
    print("wrote %s: %d country-years" % (path, len(vals)))


if __name__ == "__main__":
    main()
