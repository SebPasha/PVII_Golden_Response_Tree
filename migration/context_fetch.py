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
import io
import zipfile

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
    # exposure to every storm and RHDR subpillar (8 Dec 2026, Sebastian: "I want all areas brought up to this
    # standard"): how much a country faces each problem, as the demographic series do for the demographic themes.
    # Not every country has every series.
    "EN.ATM.PM25.MC.M3": "pm25",       # PM2.5 air pollution, mean annual exposure, micrograms per cubic metre
    "EG.IMP.CONS.ZS": "energy_imp",    # net energy imports, % of energy use (negative for exporters)
    "NE.TRD.GNFS.ZS": "trade",         # trade, % of GDP
    "NV.MNF.TECH.ZS.UN": "hitech",     # medium and high-tech share of manufacturing value added, %
    "IT.NET.USER.ZS": "internet",      # people using the internet, % (the other reading of technological change)
    "SI.POV.DDAY": "pov3",             # poverty headcount at $3.00 a day (2021 PPP), % of population
    "HD.HCI.OVRL": "hci",              # Human Capital Index, 0-1
    "NY.ADJ.SVNG.GN.ZS": "adj_sav",    # adjusted net savings, % of GNI
    "EG.ELC.ACCS.RU.ZS": "elec_rural", # rural population with electricity, %
    "SL.EMP.VULN.ZS": "vuln_emp",      # vulnerable employment (own-account and family workers), % of employment
    "IQ.SPI.OVRL": "spi",              # Statistical Performance Indicators, overall score 0-100
    "GOV_WGI_RQ.EST": "wgi_rq",        # Worldwide Governance Indicators: Regulatory Quality, about -2.5 to 2.5
    "GOV_WGI_GE.EST": "wgi_ge",        # Government Effectiveness
    "GOV_WGI_VA.EST": "wgi_va",        # Voice and Accountability
    # the last two areas without a series until 9 Dec 2026 (Sebastian: every theme scored evenly)
    "TX.VAL.MANF.ZS.UN": "manf_exp",   # manufactures, % of merchandise exports (Export-led; low = commodity-dependent)
}
# series from other publishers, same layout (one value per country and year); the source id prefix tells step S
# and the page where a number comes from
OTHER = {
    "ndgain_vul": "ND-GAIN Country Index, vulnerability score 0-1 (University of Notre Dame), gain.nd.edu",
    "ihr": "WHO, International Health Regulations core capacity score (SPAR), indicator SDGIHR2021, ghoapi.azureedge.net",
    "rli": "Red List Index, SDG 15.5.1 (IUCN and BirdLife International via the UN SDG database), read from ourworldindata.org",
    "ldi": "V-Dem Liberal Democracy Index (V-Dem Institute, v16), read from ourworldindata.org",
    "polar": "V-Dem political polarisation, v2cacamps (higher is more polarised), read from ourworldindata.org",
    "popul": "V-Party populism index v2xpa_popul (V-Dem Institute, V-Party v2, elections to 2019), averaged over the parties "
             "weighted by their vote share at each national election; read from the vdemdata package on GitHub (needs pyreadr)",
}


def fetch(code):
    url = ("https://api.worldbank.org/v2/country/%s/indicator/%s?format=json&date=1960:2025&per_page=20000"
           % (";".join(ISO.values()), code))
    for attempt in range(4):              # the API is slow at times: retry before giving up
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return json.load(r)[1] or []
        except (TimeoutError, OSError):
            if attempt == 3:
                raise


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (policy research script)"})
    return urllib.request.urlopen(req, timeout=120).read()


def fetch_other(col):
    """(iso3, year, value) rows of a series from a publisher other than the World Bank."""
    if col == "ndgain_vul":
        z = zipfile.ZipFile(io.BytesIO(get("https://gain.nd.edu/assets/647440/ndgain_countryindex_2026.zip")))
        name = next(n for n in z.namelist() if n.endswith("vulnerability/vulnerability.csv"))
        for r in csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8")):
            for y, v in r.items():
                if y.isdigit() and v not in ("", "NA"):
                    yield r["ISO3"], int(y), float(v)
    elif col == "ihr":
        d = json.loads(get("https://ghoapi.azureedge.net/api/SDGIHR2021"))
        for x in d["value"]:
            if x.get("Dim1", "").endswith("_TOTL") and x.get("Dim2", "").endswith("_TOTL") and x["NumericValue"] is not None:
                yield x["SpatialDim"], int(x["TimeDim"]), x["NumericValue"]
    elif col == "popul":
        import pyreadr  # only for this series: V-Party ships as an R data file
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".RData") as f:
            f.write(get("https://raw.githubusercontent.com/vdeminstitute/vdemdata/master/data/vparty.RData"))
            f.flush()
            df = next(iter(pyreadr.read_r(f.name).values()))
        acc = {}
        for iso, y, vote, seat, pop in zip(df["country_text_id"], df["year"], df["v2pavote"], df["v2paseatshare"], df["v2xpa_popul"]):
            w = vote if vote == vote else seat          # vote share, else seat share where the vote is not known
            if pop == pop and w == w and w > 0:
                a = acc.setdefault((iso, int(y)), [0.0, 0.0])
                a[0] += w * pop
                a[1] += w
        for (iso, y), (num, den) in acc.items():
            yield iso, y, num / den
    else:
        g = {"rli": "red-list-index", "ldi": "liberal-democracy-index", "polar": "political-polarization-score"}[col]
        rows = csv.reader(io.StringIO(get("https://ourworldindata.org/grapher/%s.csv?v=1&csvType=full&useColumnShortNames=true" % g).decode("utf-8")))
        next(rows)
        for r in rows:
            if r[1] and r[3] != "":
                yield r[1], int(r[2]), float(r[3])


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
    for col in OTHER:
        if col in have:
            continue
        for iso, y, v in fetch_other(col):
            if iso in slug and y >= 1960:
                vals.setdefault((slug[iso], y), {})[col] = round(v, 4)
    cols = list(IND.values()) + list(OTHER)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["slug", "year"] + cols)
        for (s, y) in sorted(vals):
            if any(vals[(s, y)].get(c, "") != "" for c in cols):
                w.writerow([s, y] + [vals[(s, y)].get(c, "") for c in cols])
    print("wrote %s: %d country-years" % (path, len(vals)))


if __name__ == "__main__":
    main()
