"""Fetch the demographic and income context the country comparison uses (compare.py) from the World Bank.

    cd migration && python3 context_fetch.py          # writes country_context.csv here (needs the internet)

One row per country and year, 1960 to the latest year the World Development Indicators have:
share of people 65 and over, share of children under 15, fertility rate, old-age and youth dependency
ratios, GDP per person at purchasing power parity (constant 2021 international dollars, from 1990)
and in constant 2015 US dollars (from 1960, to compare stages reached before 1990). The build reads
the saved file and makes no network calls, so run this only to refresh the numbers. Series already in the file keep their saved values
(the case studies quote them); only missing series are fetched, unless --refresh is given. Taiwan is not in the
World Bank tables; its row stays empty and the page says so.
"""
import csv
import json
import os
import sys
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
    # exposure to the megatrend storms (8 Dec 2026: every storm read against how much the country faces it, as the
    # demographic themes are); not every country has every series
    "EN.CLC.MDAT.ZS": "climate_hit",   # people hit by droughts, floods, extreme temperatures, % (1990-2009 average)
    "EN.ATM.PM25.MC.M3": "pm25",       # PM2.5 air pollution, mean annual exposure, micrograms per cubic metre
    "EG.IMP.CONS.ZS": "energy_imp",    # net energy imports, % of energy use (negative for exporters)
    "NE.TRD.GNFS.ZS": "trade",         # trade, % of GDP
    "NV.MNF.TECH.ZS.UN": "hitech",     # medium and high-tech share of manufacturing value added, %
    "EN.MAM.THRD.NO": "mammals_thr",   # threatened mammal species, number
}


def fetch(code):
    url = ("https://api.worldbank.org/v2/country/%s/indicator/%s?format=json&date=1960:2025&per_page=20000"
           % (";".join(ISO.values()), code))
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)[1] or []


def main():
    # keep the values already saved for a series (case_studies.json quotes them); add series the file lacks
    path = os.path.join(HERE, "country_context.csv")
    old = {}
    if os.path.exists(path) and "--refresh" not in sys.argv:
        for r in csv.DictReader(open(path, encoding="utf-8")):
            old[(r["slug"], int(r["year"]))] = {k: r[k] for k in r if k not in ("slug", "year") and r[k] != ""}
    have = {k for v in old.values() for k in v}
    slug = {v: k for k, v in ISO.items()}
    vals = {}
    for key, v in old.items():
        vals.setdefault(key, {}).update(v)
    for code, col in IND.items():
        if col in have:
            continue
        for x in fetch(code):
            if x["value"] is not None and x["countryiso3code"] in slug:
                vals.setdefault((slug[x["countryiso3code"]], int(x["date"])), {})[col] = round(x["value"], 3)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["slug", "year"] + list(IND.values()))
        for (s, y) in sorted(vals):
            w.writerow([s, y] + [vals[(s, y)].get(c, "") for c in IND.values()])
    print("wrote %s: %d country-years" % (path, len(vals)))


if __name__ == "__main__":
    main()
