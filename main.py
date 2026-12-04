# Bhati Investment backend: real data from Yahoo Finance + NSE + RSS, cached, served as JSON + the website.
import re, os, io, csv, json, time, threading, requests, feedparser, yfinance as yf
from datetime import datetime, timedelta, date, timezone
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()
CACHE = {}
IST = timezone(timedelta(hours=5, minutes=30))
UA = {"User-Agent": "Mozilla/5.0"}

def cached(key, ttl, fn):
    now = time.time(); hit = CACHE.get(key)
    if hit and now - hit[0] < ttl: return hit[1]
    try: val = fn()
    except Exception as e: return hit[1] if hit else {"error": str(e)}
    CACHE[key] = (now, val); return val

NSE_H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
         "Accept": "application/json, text/plain, */*", "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/"}
def nse(path, page=None):
    last = None
    for _ in range(3):
        try:
            s = requests.Session(); s.headers.update(NSE_H)
            s.get("https://www.nseindia.com", timeout=10)
            if page: s.get("https://www.nseindia.com/" + page, timeout=10)
            return s.get("https://www.nseindia.com/api/" + path, timeout=10).json()
        except Exception as e: last = e; time.sleep(1)
    raise last

def quotes(syms, full=False):
    df = yf.download(syms, period="1y" if full else "5d", progress=False, group_by="ticker", auto_adjust=False)
    out = {}
    for s in syms:
        try:
            d = df[s].dropna(subset=["Close"]); c = d["Close"]; last, prev = float(c.iloc[-1]), float(c.iloc[-2])
            r = {"v": last, "c": last - prev, "p": (last - prev) / prev * 100}
            if full: r["lo"], r["hi"] = float(d["Low"].min()), float(d["High"].max())
            out[s] = r
        except Exception: pass          # symbol not found -> skipped, never faked
    return out

# ---------------- Markets ----------------
INDICES = {"Nifty 50": "^NSEI", "Sensex": "^BSESN", "Bank Nifty": "^NSEBANK", "Nifty Midcap 100": "NIFTY_MIDCAP_100.NS|^CRSMID",
           "Nifty Smallcap 100": "^CNXSC|NIFTY_SMLCAP_100.NS", "Nifty Financial Services": "NIFTY_FIN_SERVICE.NS|^CNXFIN", "Nifty Midcap Select": "NIFTY_MID_SELECT.NS"}
OTHERS = {"India VIX": "^INDIAVIX", "USD/INR": "INR=X", "Brent crude": "BZ=F", "Gold": "GC=F"}
WORLD = {"DAX": ("^GDAXI", "Europe"), "Dow Jones": ("^DJI", "Americas"), "FTSE 100": ("^FTSE", "Europe"), "Hang Seng": ("^HSI", "Asia"),
         "Nasdaq Composite": ("^IXIC", "Americas"), "Nikkei 225": ("^N225", "Asia"), "S&P 500": ("^GSPC", "Americas"), "Shanghai Composite": ("000001.SS", "Asia")}
SECTORS = {"IT": "^CNXIT", "Auto": "^CNXAUTO", "Metals": "^CNXMETAL", "FMCG": "^CNXFMCG", "Pharma": "^CNXPHARMA", "Realty": "^CNXREALTY",
           "Energy": "^CNXENERGY", "Media": "^CNXMEDIA", "Bank": "^NSEBANK", "Financials": "^CNXFIN"}
FX = {"GBP/INR": "GBPINR=X", "EUR/INR": "EURINR=X", "AED/INR": "AEDINR=X", "JPY/INR": "JPYINR=X"}
N50 = {"Financial Services": "SHRIRAMFIN AXISBANK BAJAJFINSV KOTAKBANK JIOFIN BAJFINANCE BSE ICICIBANK HDFCBANK SBILIFE HDFCLIFE SBIN",
       "Healthcare": "APOLLOHOSP MAXHEALTH SUNPHARMA DRREDDY CIPLA", "Automobile and Auto Components": "BAJAJ-AUTO EICHERMOT MARUTI TMPV M&M",
       "Metals & Mining": "JSWSTEEL HINDALCO ADANIENT TATASTEEL", "Information Technology": "HCLTECH INFY TCS TECHM",
       "Fast Moving Consumer Goods": "TATACONSUM ITC HINDUNILVR NESTLEIND", "Oil Gas & Consumable Fuels": "RELIANCE ONGC COALINDIA",
       "Services": "ADANIPORTS INDIGO", "Consumer Durables": "TITAN ASIANPAINT", "Consumer Services": "ETERNAL TRENT",
       "Construction Materials": "GRASIM ULTRACEMCO", "Power": "POWERGRID NTPC", "Capital Goods": "BEL", "Telecommunication": "BHARTIARTL", "Construction": "LT"}
N50L = [(s, ind) for ind, v in N50.items() for s in v.split()]

def market():
    cand = {k: v.split("|") for k, v in INDICES.items()}
    ix = quotes([x for v in cand.values() for x in v], True)
    res = {k: next((x for x in v if x in ix), None) for k, v in cand.items()}
    nse_ix = {}
    try:                                           # NSE's own index list fills in the indices Yahoo does not have
        nse_ix = {d["index"].upper(): d for d in nse("allIndices")["data"]}
    except Exception: pass
    alts = {"Nifty Midcap 100": ["NIFTY MIDCAP 100"], "Nifty Smallcap 100": ["NIFTY SMLCAP 100", "NIFTY SMALLCAP 100"],
            "Nifty Financial Services": ["NIFTY FIN SERVICE", "NIFTY FINANCIAL SERVICES"], "Nifty Midcap Select": ["NIFTY MIDCAP SELECT"]}
    num = lambda v: float(str(v).replace(",", ""))
    indices = {}
    for k in INDICES:
        if res.get(k): indices[k] = dict(ix[res[k]], sym=res[k])
        else:
            d = next((nse_ix[a] for a in alts.get(k, []) if a in nse_ix), None)
            if d: indices[k] = {"v": num(d["last"]), "c": num(d["variation"]), "p": num(d["percentChange"]), "lo": num(d["yearLow"]), "hi": num(d["yearHigh"]), "sym": ""}
    ot = quotes(list(OTHERS.values()) + [v[0] for v in WORLD.values()] + list(SECTORS.values()) + list(FX.values()))
    st = quotes([s + ".NS" for s, _ in N50L])
    heat = [[s, ind, st[s + ".NS"]["v"], st[s + ".NS"]["p"]] for s, ind in N50L if s + ".NS" in st]
    rows = sorted(([h[0], h[2], h[3]] for h in heat), key=lambda r: -r[2])
    return {"asOf": datetime.now(IST).strftime("%d %b %Y, %H:%M IST"),
            "indices": indices,
            "others": {k: ot[s] for k, s in OTHERS.items() if s in ot}, "fx": {k: ot[s] for k, s in FX.items() if s in ot},
            "world": [{"name": k, "region": r, **ot[s]} for k, (s, r) in WORLD.items() if s in ot],
            "sectors": sorted(([k, ot[s]["p"]] for k, s in SECTORS.items() if s in ot), key=lambda r: -r[1]),
            "heat": heat, "gainers": rows[:10], "losers": rows[::-1][:10],
            "breadth": {"up": sum(1 for h in heat if h[3] > 0), "down": sum(1 for h in heat if h[3] < 0), "total": len(heat)}}

# ---------------- Stock / index detail ----------------
RANGES = {"1D": ("1d", "5m"), "1W": ("5d", "30m"), "1M": ("1mo", "1d"), "6M": ("6mo", "1d"), "1Y": ("1y", "1d"), "5Y": ("5y", "1wk")}
def stock(sym, rng):
    t = yf.Ticker(sym); p, i = RANGES.get(rng, RANGES["1Y"])
    h = t.history(period=p, interval=i, auto_adjust=False).dropna(subset=["Close"]); d = t.history(period="1y", auto_adjust=False).dropna(subset=["Close"])
    fmt = "%H:%M" if rng == "1D" else "%d %b %H:%M" if rng == "1W" else "%d %b %Y"
    L = d.iloc[-1]; prev = float(d["Close"].iloc[-2]); H, Lo, C = float(L["High"]), float(L["Low"]), float(L["Close"])
    P = (H + Lo + C) / 3; BC = (H + Lo) / 2; TC = 2 * P - BC
    ago = lambda n: float(d["Close"].iloc[-1 - n]) if len(d) > n else None
    chg = lambda n: round((C / ago(n) - 1) * 100, 2) if ago(n) else None
    closes = d["Close"].tolist()
    tl = d.tail(11); tc = tl["Close"].tolist()
    past = [{"date": ix.strftime("%d %b %Y"), "o": float(r["Open"]), "h": float(r["High"]), "l": float(r["Low"]), "c": float(r["Close"]),
             "ch": round((tc[n] / tc[n - 1] - 1) * 100, 2)} for n, (ix, r) in enumerate(tl.iterrows()) if n > 0][::-1]
    try:                                          # live price and previous close straight from Yahoo's quote (more exact than the daily bar)
        fi = t.fast_info; lp, pcl = fi["last_price"], fi["previous_close"]
        if lp and pcl: C, prev = float(lp), float(pcl)
    except Exception: pass
    return {"symbol": sym, "price": C, "chg": C - prev, "pct": (C - prev) / prev * 100, "prev": prev, "open": float(L["Open"]), "high": H, "low": Lo,
            "w52": [float(d["Low"].min()), float(d["High"].max())], "vol": float(L.get("Volume", 0) or 0), "avgvol": float(d["Volume"].mean() or 0),
            "r1w": chg(5), "r1m": chg(21), "r1y": round((C / closes[0] - 1) * 100, 2),
            "pivots": {"R3": H + 2 * (P - Lo), "R2": P + (H - Lo), "R1": 2 * P - Lo, "CPR top": max(TC, BC), "Pivot": P, "CPR bottom": min(TC, BC),
                       "S1": 2 * P - H, "S2": P - (H - Lo), "S3": Lo - 2 * (H - P)}, "pivotDate": d.index[-1].strftime("%A %d %B"), "past": past,
            "closes": [round(float(x), 2) for x in h["Close"]], "times": [x.strftime(fmt) for x in h.index]}

INFO = ["shortName", "sector", "industry", "marketCap", "trailingPE", "forwardPE", "priceToBook", "trailingEps", "bookValue", "dividendRate",
        "returnOnEquity", "returnOnAssets", "debtToEquity", "currentRatio", "profitMargins", "operatingMargins", "revenueGrowth", "earningsGrowth",
        "beta", "volume", "averageVolume", "fullTimeEmployees", "city", "website", "longBusinessSummary"]
def table(df, keys):
    if df is None or df.empty: return None
    cols = list(df.columns)[:5]
    def v(k, c):
        x = df.loc[k, c]
        if x != x: return None
        return round(float(x), 2) if "EPS" in k else round(float(x) / 1e7, 1)      # Rupees -> Crore
    return {"cols": [c.strftime("%b %Y") for c in cols], "rows": [[k, [v(k, c) for c in cols]] for k in keys if k in df.index]}
def fundamentals(sym):
    t = yf.Ticker(sym); PL = ["Total Revenue", "Cost Of Revenue", "Gross Profit", "Operating Expense", "Operating Income", "EBITDA", "Interest Expense", "Pretax Income", "Tax Provision", "Net Income", "Net Income Common Stockholders", "Basic EPS", "Diluted EPS"]
    return {"info": {k: (t.info or {}).get(k) for k in INFO}, "pl": table(t.financials, PL), "qpl": table(t.quarterly_financials, PL),
            "bs": table(t.balance_sheet, ["Total Assets", "Current Assets", "Cash And Cash Equivalents", "Inventory", "Net PPE", "Total Liabilities Net Minority Interest", "Current Liabilities", "Long Term Debt", "Total Debt", "Stockholders Equity", "Retained Earnings", "Working Capital"]),
            "cf": table(t.cashflow, ["Operating Cash Flow", "Investing Cash Flow", "Financing Cash Flow", "Capital Expenditure", "Free Cash Flow", "Cash Dividends Paid"])}

# ---------------- IPOs ----------------
def iso(x):
    for f in ("%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y", "%d %b %Y"):
        try: return datetime.strptime(str(x).strip(), f).date()
        except Exception: pass
def addwd(d, n):                               # add working days (weekends skipped; exchange holidays ignored)
    while n > 0:
        d += timedelta(days=1); n -= d.weekday() < 5
    return d
def pnum(x):
    n = [float(v) for v in re.findall(r"\d+\.?\d*", str(x).replace(",", ""))]
    return max(n) if n else None
def norm(d, status):
    g = lambda *k: next((d[x] for x in k if d.get(x) not in (None, "")), "")
    o, c = iso(g("issueStartDate")), iso(g("issueEndDate")); lst = iso(g("listingDate")); ser = str(g("series")).upper()
    out = {"symbol": g("symbol"), "name": g("companyName", "symbol"), "series": ser, "sme": ser in ("SM", "ST") or "SME" in ser, "status": status,
           "price": g("issuePrice", "priceBand"), "sub": g("noOfTime", "totalSubscription"), "lot": g("lotSize", "minOrderQuantity"), "open": o, "close": c}
    out["allot"], out["refund"] = (addwd(c, 1), addwd(c, 2)) if c else (None, None)      # SEBI T+3: allotment T+1, refund T+2, listing T+3
    out["listing"] = lst or (addwd(c, 3) if c else None)
    for k in ("open", "close", "allot", "refund", "listing"): out[k] = out[k].isoformat() if out[k] else ""
    return out
def ipos():
    out = {}
    for d in nse("ipo-current-issue"): n = norm(d, ""); out[n["symbol"]] = n
    for cat in ("ipo", "sme"):
        r = nse("all-upcoming-issues?category=" + cat)
        for d in (r if isinstance(r, list) else r.get("data", [])): n = norm(d, ""); out.setdefault(n["symbol"], n)
    if SB and SK:                                # IPOs added by the admin override NSE data for the same symbol
        try:
            for x in sbget("manual_ipos?select=*"):
                key = x.get("symbol") or x["name"]
                if x.get("hidden"): out.pop(key, None); continue
                ld = iso(x.get("listing_date"))
                if ld and ld < date.today(): out.pop(key, None); continue                # already listed: shows under listing performance
                out[key] = norm({"symbol": x.get("symbol") or "", "companyName": x["name"], "series": x.get("series") or "EQ", "issuePrice": x.get("price") or "",
                    "lotSize": x.get("lot") or "", "issueStartDate": x.get("open_date") or "", "issueEndDate": x.get("close_date") or "", "listingDate": x.get("listing_date") or ""}, "")
        except Exception: pass
    t = date.today().isoformat()
    for n in out.values():
        n["status"] = "Upcoming" if not n["open"] or n["open"] > t else "Open" if n["close"] >= t else "Closed"
    return list(out.values())
def past_ipos(days):
    raw = []
    for path in ("public-past-issues", "ipo-past-issues"):
        try:
            r = nse(path); raw = r if isinstance(r, list) else r.get("data", [])
            if raw: break
        except Exception: pass
    today, rows, hide, man = date.today(), [], set(), {}
    for d in raw:
        ld = iso(d.get("listingDate"))
        if not ld or ld > today or ld < today - timedelta(days=days): continue
        n = norm(d, "Listed"); n["listing"] = ld.isoformat(); n["issue"] = pnum(n["price"]); rows.append(n)
    if SB and SK:                                  # admin: add / edit / hide listings by hand (these win over automatic data)
        try:
            for x in sbget("manual_ipos?select=*"):
                key = x.get("symbol") or x["name"]
                if x.get("hidden"): hide.add(key); continue
                ld = iso(x.get("listing_date"))
                if not ld or ld > today or ld < today - timedelta(days=days): continue
                n = norm({"symbol": x.get("symbol") or "", "companyName": x["name"], "series": x.get("series") or "EQ", "issuePrice": x.get("price") or "",
                          "issueStartDate": x.get("open_date") or "", "issueEndDate": x.get("close_date") or ""}, "Listed")
                n["listing"] = ld.isoformat(); n["issue"] = x.get("issue_price") or pnum(n["price"])
                man[key] = {"lp": x.get("listing_open"), "lc": x.get("listing_close"), "now": x.get("latest_price")}
                rows = [r for r in rows if (r["symbol"] or r["name"]) != key]; rows.append(n)
        except Exception: pass
    rows = [r for r in rows if (r["symbol"] or r["name"]) not in hide]
    if not rows and not raw: raise ValueError("NSE past issues not available")
    tk = [r["symbol"] + ".NS" for r in rows if r["symbol"]]
    if tk:
        df = yf.download(tk, start=min(r["listing"] for r in rows), progress=False, group_by="ticker", auto_adjust=False)
        for r in rows:
            try:
                h = df[r["symbol"] + ".NS"].dropna(subset=["Close"]); h = h[h.index.strftime("%Y-%m-%d") >= r["listing"]]
                r["lp"], r["lc"], r["now"] = float(h["Open"].iloc[0]), float(h["Close"].iloc[0]), float(h["Close"].iloc[-1])
            except Exception: pass
    for r in rows:
        o = man.get(r["symbol"] or r["name"], {})
        for k in ("lp", "lc", "now"):
            if o.get(k) is not None: r[k] = float(o[k])
        if r.get("issue"):
            r["gp"], r["gc"], r["gn"] = [round((r[k] / r["issue"] - 1) * 100, 1) if r.get(k) is not None else None for k in ("lp", "lc", "now")]
    return sorted(rows, key=lambda r: r["listing"], reverse=True)

NEWS_FEEDS = {"stocks": [("Economic Times", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"), ("Moneycontrol", "https://www.moneycontrol.com/rss/marketreports.xml")],
              "commodities": [("Moneycontrol", "https://www.moneycontrol.com/rss/commodities.xml")]}
NEWS_Q = {"stocks": ['Sensex OR Nifty OR "Indian stock market" OR "share market" when:1d', 'IPO OR FII OR "Dalal Street" India stocks when:1d'],
          "commodities": ['MCX OR "commodity market" India gold silver crude when:2d']}
KEYW = re.compile(r"sensex|nifty|stock|share|market|ipo|fii|dii|rupee|bse|nse|sebi|mcx|gold|silver|crude|commodit|brent|copper|natural gas", re.I)
def news(kind="stocks"):
    out, seen = [], set()
    def add(src, e):
        t = e.title.strip()
        if t.lower() in seen or not KEYW.search(t): return
        seen.add(t.lower())
        out.append({"title": t, "link": e.link, "src": src, "time": e.get("published", ""), "ts": time.mktime(e.published_parsed) if e.get("published_parsed") else 0})
    for src, url in NEWS_FEEDS.get(kind, []):
        try:
            for e in feedparser.parse(url).entries[:15]: add(src, e)
        except Exception: pass
    for q in NEWS_Q.get(kind, []):
        try:
            f = feedparser.parse("https://news.google.com/rss/search?q=%s&hl=en-IN&gl=IN&ceid=IN:en" % requests.utils.quote(q))
            for e in f.entries[:15]: add(e.get("source", {}).get("title", "Google News"), e)
        except Exception: pass
    out.sort(key=lambda x: -x["ts"]); return out[:12]
def stock_news(q):
    f = feedparser.parse("https://news.google.com/rss/search?q=%s&hl=en-IN&gl=IN&ceid=IN:en" % requests.utils.quote(q + " share"))
    return [{"title": e.title, "link": e.link, "src": e.get("source", {}).get("title", ""), "time": e.get("published", "")} for e in f.entries[:6]]
def search(q):
    r = requests.get("https://query2.finance.yahoo.com/v1/finance/search", params={"q": q, "quotesCount": 12, "newsCount": 0}, headers=UA, timeout=10).json()
    return [{"symbol": x["symbol"], "name": x.get("longname") or x.get("shortname", ""), "exch": x.get("exchDisp", "")}
            for x in r.get("quotes", []) if x.get("exchange") in ("NSI", "BSE") and x.get("quoteType") == "EQUITY"]
AMFI = "https://www.amfiindia.com/spages/NAVAll.txt"
def amfi():                                        # AMFI's official daily NAV file: every scheme with its category and fund house
    out, cat, house = [], "", ""
    for ln in requests.get(AMFI, headers=UA, timeout=40).text.splitlines():
        ln = ln.strip()
        if not ln: continue
        if ";" in ln:
            p = ln.split(";")
            if len(p) >= 6 and p[0].strip().isdigit():
                try: out.append({"code": int(p[0]), "name": p[3].strip(), "nav": float(p[4]), "date": p[5].strip(), "cat": cat, "house": house})
                except Exception: pass
        elif ln.lower().startswith("open ended") and "(" in ln: cat = ln[ln.index("(") + 1: ln.rindex(")")].strip()
        elif ln.lower().startswith(("close ended", "interval")): cat = ""
        else: house = ln
    return out
def is_dg(n):
    n = n.lower(); return "direct" in n and "growth" in n and not any(w in n for w in ("idcw", "dividend", "bonus", "payout", "reinvest"))
def mf_returns(data):
    pts = [(datetime.strptime(x["date"], "%d-%m-%Y"), float(x["nav"])) for x in data if x.get("nav") not in (None, "", "N.A.")]       # newest first
    now, nav = pts[0]; at = lambda d: next((p for p in pts if p[0] <= now - timedelta(days=d)), None)
    r = {}
    for k, d in (("r1m", 30), ("r3m", 91), ("r6m", 182), ("r1y", 365)):
        o = at(d); r[k] = round((nav / o[1] - 1) * 100, 1) if o else None
    for k, y in (("r3y", 3), ("r5y", 5)):
        o = at(365 * y); r[k] = round(((nav / o[1]) ** (1 / y) - 1) * 100, 1) if o else None
    return r, pts
def mf_category(cat, q=""):
    items = [s for s in cached("amfi", 21600, amfi) if s["cat"] == cat and is_dg(s["name"]) and q.lower() in s["name"].lower()][:100]
    def one(s):
        try:
            r, pts = mf_returns(requests.get("https://api.mfapi.in/mf/%s" % s["code"], timeout=20).json()["data"])
            if (datetime.now() - pts[0][0]).days > 10: return None
            return dict(s, **r)
        except Exception: return None
    with ThreadPoolExecutor(12) as ex: out = [x for x in ex.map(one, items) if x]
    return sorted(out, key=lambda x: (x["r3y"] is None, -(x["r3y"] or 0), -(x["r1y"] or 0)))
def mf_fund(code):
    j = requests.get("https://api.mfapi.in/mf/%s" % code, timeout=25).json(); r, pts = mf_returns(j["data"]); now, nav = pts[0]
    def sip(y):                                    # Rs 10,000 a month for the last y years, valued at today's NAV
        units = 0.0
        for i in range(12 * y):
            o = next((p for p in pts if p[0] <= now - timedelta(days=round(30.4375 * i))), None)
            if not o: return None
            units += 10000 / o[1]
        return {"inv": 10000 * 12 * y, "val": round(units * nav)}
    asc = pts[::-1]; step = max(1, len(asc) // 300)
    return {"meta": j.get("meta", {}), "nav": nav, "date": now.strftime("%d-%m-%Y"), "ret": r, "sip": {str(y): sip(y) for y in (1, 3, 5)},
            "first": asc[0][0].strftime("%d-%m-%Y"), "series": [[p[0].strftime("%Y-%m-%d"), p[1]] for p in asc[::step]] + [[asc[-1][0].strftime("%Y-%m-%d"), asc[-1][1]]]}
MF_PRI = ["Large Cap", "Mid Cap", "Small Cap", "Flexi Cap", "ELSS", "Index", "Large & Mid", "Multi Cap", "Focused", "Value", "Aggressive Hybrid", "Balanced Advantage", "Liquid", "Short Duration"]
def mf_cats():
    c = {}
    for s in cached("amfi", 21600, amfi):
        if s["cat"] and is_dg(s["name"]): c[s["cat"]] = c.get(s["cat"], 0) + 1
    pri = lambda k: next((i for i, w in enumerate(MF_PRI) if w.lower() in k.lower()), 99)
    return [{"cat": k, "n": v} for k, v in sorted(c.items(), key=lambda kv: (pri(kv[0]), kv[0])) if v >= 3]

# ---------------- API routes ----------------
@app.get("/api/market")
def a(): return cached("m", 300, market)
@app.get("/api/stock")
def b(symbol: str, range: str = "1Y"): return cached("s%s%s" % (symbol, range), 300, lambda: stock(symbol, range))
@app.get("/api/fundamentals")
def c(symbol: str): return cached("fd" + symbol, 21600, lambda: fundamentals(symbol))
@app.get("/api/ipos")
def d(): return cached("i", 900, ipos)
@app.get("/api/ipo-past")
def e(days: int = 42): return cached("ip%d" % days, 21600, lambda: past_ipos(days))
@app.get("/api/ipo-sub")
def f(symbol: str, series: str = "EQ"):
    def go():
        r = nse("ipo-active-category?symbol=" + symbol)
        return r if isinstance(r, list) else r.get("dataList", r.get("data", []))
    return cached("sub" + symbol, 300, go)
@app.get("/api/news")
def g(kind: str = "stocks"): return cached("n" + kind, 600, lambda: news(kind))
@app.get("/api/stock-news")
def h(q: str): return cached("sn" + q, 1800, lambda: stock_news(q))
@app.get("/api/fii")
def i(): return cached("f", 1800, fii_now)
@app.get("/api/search")
def j(q: str): return cached("q" + q.lower(), 3600, lambda: search(q))
@app.get("/api/quotes")
def k(symbols: str):
    s = [x for x in symbols.split(",") if x][:30]; return cached("qs" + symbols, 120, lambda: quotes(s))
@app.get("/api/holidays")
def l(): return cached("h", 86400, lambda: nse("holiday-master?type=trading").get("CM", []))
CTYPES = (("dividend", "Dividend"), ("bonus", "Bonus"), ("split", "Split"), ("sub-division", "Split"), ("sub division", "Split"), ("rights", "Rights"),
          ("buy back", "Buyback"), ("buyback", "Buyback"), ("demerger", "Demerger"), ("merger", "Merger"), ("amalgamation", "Merger"))
def actions(symbol="", rng="upcoming"):
    path = "corporates-corporateActions?index=equities"; a = date.today(); b = a + timedelta(days=45)
    if rng == "past": a, b = a - timedelta(days=30), a
    raw, nse_err = [], None
    try:
        if symbol: raw = nse(path + "&symbol=" + requests.utils.quote(symbol), page="companies-listing/corporate-filings-actions")
        else: raw = nse(path + "&from_date=%s&to_date=%s" % (a.strftime("%d-%m-%Y"), b.strftime("%d-%m-%Y")), page="companies-listing/corporate-filings-actions")
    except Exception as e: nse_err = e
    out, seen = [], set()
    def add(sym, comp, sub, ex, rec):
        typ = next((v for k, v in CTYPES if k in sub.lower()), "Other")
        if (sym, ex, typ) in seen: return
        seen.add((sym, ex, typ)); out.append({"symbol": sym, "company": comp, "subject": sub, "ex": ex, "rec": rec, "type": typ})
    for x in raw if isinstance(raw, list) else []:
        ex, rec = iso(x.get("exDate")), iso(x.get("recDate"))
        add(x.get("symbol", ""), x.get("comp", ""), (x.get("subject") or "").strip(), ex.isoformat() if ex else "", rec.isoformat() if rec else "")
    if SB and SK:                                  # rows the admin uploaded from NSE's CSV
        try:
            q = "corp_actions?select=*&limit=2000" + ("&symbol=eq." + requests.utils.quote(symbol) if symbol else "&ex_date=gte.%s&ex_date=lte.%s" % (a, b))
            for x in sbget(q): add(x["symbol"], x.get("company") or "", x["purpose"], x.get("ex_date") or "", x.get("record_date") or "")
        except Exception: pass
    if not out and nse_err: raise nse_err
    out.sort(key=(lambda r: r["ex"] or "0000"), reverse=True) if symbol else out.sort(key=lambda r: r["ex"] or "9999", reverse=(rng == "past"))
    return out

@app.get("/api/results")
def m(): return cached("r", 3600, lambda: [x for x in nse("event-calendar") if "result" in str(x.get("purpose", "")).lower()])
@app.get("/api/actions")
def n(symbol: str = "", range: str = "upcoming"): return cached("a%s%s" % (symbol, range), 3600, lambda: actions(symbol, range))
@app.get("/api/mf-cats")
def mf_cats_route(): return cached("mfc", 21600, mf_cats)
@app.get("/api/mf")
def mf_route(cat: str, q: str = ""): return cached("mf%s|%s" % (cat, q), 43200, lambda: mf_category(cat, q))
@app.get("/api/mf-search")
def mf_search(q: str):
    toks = q.lower().split(); return [s for s in cached("amfi", 21600, amfi) if is_dg(s["name"]) and all(t in s["name"].lower() for t in toks)][:15] if toks else []
@app.get("/api/mf-fund")
def mf_fund_route(code: int): return cached("mff%d" % code, 21600, lambda: mf_fund(code))


# ---------------- Option chain (NSE) ----------------
OPT_IDX = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"}
def lot_size(sym):
    try:
        t = requests.get("https://nsearchives.nseindia.com/content/fo/fo_mktlots.csv", headers=UA, timeout=10).text
        for row in csv.reader(io.StringIO(t)):
            if len(row) > 2 and row[1].strip().upper() == sym.upper():
                for v in row[2:]:
                    if v.strip().isdigit(): return int(v)
    except Exception: pass
    return None
def _chain_rows(data, rows, default_exp=None):
    for x in data:
        ce, pe = x.get("CE") or {}, x.get("PE") or {}
        rows.setdefault(x.get("expiryDate") or x.get("expiryDates") or default_exp, []).append([x["strikePrice"], ce.get("lastPrice"), ce.get("openInterest"), ce.get("changeinOpenInterest"),
            ce.get("impliedVolatility"), pe.get("lastPrice"), pe.get("openInterest"), pe.get("changeinOpenInterest"), pe.get("impliedVolatility")])
def option_chain(sym):
    idx = sym in OPT_IDX; q = requests.utils.quote(sym); rows, exp, und, ts = {}, [], None, None
    try:
        r = nse("%s?symbol=%s" % ("option-chain-indices" if idx else "option-chain-equities", q), page="option-chain")
        rec = r["records"]; exp, und, ts = rec["expiryDates"], rec["underlyingValue"], rec.get("timestamp"); _chain_rows(rec["data"], rows)
        if not rows: raise ValueError("empty")
    except Exception:                                      # NSE's newer endpoints: expiry list, then one call per expiry
        rows = {}; exp = nse("option-chain-contract-info?symbol=" + q, page="option-chain")["expiryDates"][:3]
        for e in exp:
            rec = nse("option-chain-v3?type=%s&symbol=%s&expiry=%s" % ("Indices" if idx else "Equity", q, e), page="option-chain")["records"]
            und, ts = rec.get("underlyingValue", und), rec.get("timestamp", ts); _chain_rows(rec["data"], rows, e)
    if not rows: raise ValueError("option chain empty")
    for k in rows: rows[k].sort(key=lambda z: z[0])
    exp = [e for e in exp if e in rows] or list(rows); near = rows[exp[0]]
    pcr = round(sum(z[6] or 0 for z in near) / max(1, sum(z[2] or 0 for z in near)), 2)       # put OI / call OI, nearest expiry
    return {"symbol": sym, "underlying": und, "time": ts, "expiries": exp, "rows": rows, "pcr": pcr, "pcrExpiry": exp[0], "lot": lot_size(sym)}

# ---------------- FII/DII history (saved daily into Supabase) ----------------
SB, SK = os.environ.get("SUPABASE_URL", "").strip().rstrip("/"), os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
SBH = {"apikey": SK, "Content-Type": "application/json"}
if SK and not SK.startswith("sb_"): SBH["Authorization"] = "Bearer " + SK      # legacy JWT keys need Bearer; new sb_secret_ keys must not
def fii_now():
    r = nse("fiidiiTradeReact"); num = lambda v: float(str(v).replace(",", ""))
    if SB and SK and isinstance(r, list):
        try:
            rows = [{"date": iso(x["date"]).isoformat(), "category": x["category"], "buy": num(x["buyValue"]), "sell": num(x["sellValue"]), "net": num(x["netValue"])} for x in r]
            requests.post(SB + "/rest/v1/fii_dii?on_conflict=date,category", headers=dict(SBH, Prefer="resolution=merge-duplicates"), json=rows, timeout=10).raise_for_status()
        except Exception: pass
    return r
def sbget(path):
    r = requests.get(SB + "/rest/v1/" + path, headers=SBH, timeout=10); r.raise_for_status(); return r.json()
def fii_history():
    if not (SB and SK): raise ValueError("SUPABASE_URL / SUPABASE_SERVICE_KEY set nahi hai")
    r = requests.get(SB + "/rest/v1/fii_dii?select=*&order=date.desc&limit=400", headers=SBH, timeout=10); r.raise_for_status(); return r.json()

# ---------------- RBI policy rates ----------------
def rbi():
    if SB and SK:                                   # admin-entered rates win
        try:
            v = sbget("settings?key=eq.rbi&select=value")
            if v: return v[0]["value"]
        except Exception: pass
    if os.path.exists("data/rbi.json"): return json.load(open("data/rbi.json"))      # manual file wins (update after each RBI policy)
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", requests.get("https://www.rbi.org.in/", headers=UA, timeout=15).text))
    pats = {"Repo rate": (r"Policy Repo Rate[^0-9]{0,40}(\d+\.?\d*)", 2, 10), "SDF rate": (r"Standing Deposit Facility[^0-9]{0,40}(\d+\.?\d*)", 2, 10),
            "MSF rate": (r"Marginal Standing Facility[^0-9]{0,40}(\d+\.?\d*)", 2, 10), "Bank rate": (r"Bank Rate[^0-9]{0,40}(\d+\.?\d*)", 2, 10),
            "CRR": (r"\bCRR\b[^0-9]{0,40}(\d+\.?\d*)", 1, 10), "SLR": (r"\bSLR\b[^0-9]{0,40}(\d+\.?\d*)", 10, 30)}
    out = []
    for k, (p, lo, hi) in pats.items():
        m = re.search(p, txt)
        if m and lo <= float(m.group(1)) <= hi: out.append([k, m.group(1) + "%"])
    if len(out) < 4: raise ValueError("RBI page se rates nahi mile")
    return {"policy": out, "asOn": "rbi.org.in"}

# ---------------- Research calls (brokerage headlines) ----------------
from concurrent.futures import ThreadPoolExecutor
BROKERS = ["Motilal Oswal", "Jefferies", "Nomura", "JM Financial", "Axis Securities", "ICICI Securities", "Kotak Securities", "Kotak Institutional Equities", "HDFC Securities",
           "CLSA", "Goldman Sachs", "Morgan Stanley", "Emkay", "Citi", "UBS", "Macquarie", "Bernstein", "Prabhudas Lilladher", "Anand Rathi", "Sharekhan", "Nuvama",
           "BNP Paribas", "HSBC", "Elara", "Systematix", "Choice Broking", "Geojit", "SBI Securities", "Ventura"]
NAMES = {"RELIANCE": "Reliance", "TCS": "TCS|Tata Consultancy", "HDFCBANK": "HDFC Bank", "ICICIBANK": "ICICI Bank", "INFY": "Infosys", "BHARTIARTL": "Bharti Airtel", "SBIN": "SBI|State Bank of India",
         "ITC": "ITC", "LT": "Larsen|L&T", "HINDUNILVR": "Hindustan Unilever|HUL", "KOTAKBANK": "Kotak Mahindra Bank|Kotak Bank", "AXISBANK": "Axis Bank", "BAJFINANCE": "Bajaj Finance",
         "MARUTI": "Maruti", "SUNPHARMA": "Sun Pharma", "HCLTECH": "HCL Tech|HCLTech", "M&M": "Mahindra & Mahindra|M&M", "NTPC": "NTPC", "TITAN": "Titan", "ULTRACEMCO": "UltraTech",
         "ONGC": "ONGC", "ADANIENT": "Adani Enterprises", "ADANIPORTS": "Adani Ports", "POWERGRID": "Power Grid", "TMPV": "Tata Motors", "JSWSTEEL": "JSW Steel", "COALINDIA": "Coal India",
         "BAJAJFINSV": "Bajaj Finserv", "NESTLEIND": "Nestle", "TATASTEEL": "Tata Steel", "ASIANPAINT": "Asian Paints", "TECHM": "Tech Mahindra", "HDFCLIFE": "HDFC Life", "SBILIFE": "SBI Life",
         "GRASIM": "Grasim", "HINDALCO": "Hindalco", "CIPLA": "Cipla", "DRREDDY": "Dr Reddy", "EICHERMOT": "Eicher", "TRENT": "Trent", "BEL": "Bharat Electronics", "SHRIRAMFIN": "Shriram Finance",
         "APOLLOHOSP": "Apollo Hospitals", "TATACONSUM": "Tata Consumer", "BAJAJ-AUTO": "Bajaj Auto", "JIOFIN": "Jio Financial", "ETERNAL": "Eternal|Zomato", "INDIGO": "IndiGo|InterGlobe",
         "MAXHEALTH": "Max Healthcare"}
NRE = {k: re.compile(r"\b(?:%s)\b" % v, re.I) for k, v in NAMES.items()}
RRE = re.compile(r"\b(buy|sell|hold|neutral|overweight|underweight|outperform|underperform|accumulate|reduce|add)\b", re.I)
TRE = re.compile(r"(?:target(?: price)?|TP)[^0-9]{0,25}?(?:Rs\.?|INR|\u20b9)?\s*(\d[\d,]*(?:\.\d+)?)", re.I)
RMAP = {"buy": "Buy", "accumulate": "Buy", "add": "Buy", "outperform": "Buy", "overweight": "Buy", "sell": "Sell", "reduce": "Sell", "underperform": "Sell", "underweight": "Sell", "hold": "Hold", "neutral": "Hold"}
def _f(x):
    try: return float(str(x).replace(",", ""))
    except Exception: return None
def research():
    def one(b):
        f = feedparser.parse("https://news.google.com/rss/search?q=%s&hl=en-IN&gl=IN&ceid=IN:en" % requests.utils.quote('"%s" "target price" when:14d' % b))
        return [(b, e) for e in f.entries[:25]]
    with ThreadPoolExecutor(8) as ex: batches = list(ex.map(one, BROKERS))
    seen, calls = set(), []
    for b, e in [x for bt in batches for x in bt]:
        t = e.title; broker = next((k for k in BROKERS if k.lower() in t.lower()), None)
        if not broker: continue
        rest = re.sub(re.escape(broker), " ", t, flags=re.I)
        syms = [k for k, rx in NRE.items() if rx.search(rest)]; rt = {RMAP[m.lower()] for m in RRE.findall(rest)}
        if len(syms) != 1 or len(rt) != 1 or (syms[0], broker) in seen: continue            # only unambiguous headlines
        seen.add((syms[0], broker)); m = TRE.search(rest); tg = _f(m.group(1)) if m else None
        calls.append({"symbol": syms[0], "broker": broker, "rating": rt.pop(), "target": tg, "title": t, "link": e.link, "src": e.get("source", {}).get("title", ""),
                      "time": time.strftime("%Y-%m-%d", e.published_parsed) if e.get("published_parsed") else ""})
    px = quotes(list({c["symbol"] + ".NS" for c in calls})) if calls else {}
    for c in calls:
        p = px.get(c["symbol"] + ".NS"); c["price"] = p["v"] if p else None
        c["upside"] = round((c["target"] / c["price"] - 1) * 100, 1) if c["target"] and c["price"] and 0.3 < c["target"] / c["price"] < 3 else None
        if c["upside"] is None: c["target"] = None
    return sorted(calls, key=lambda c: c["time"], reverse=True)[:40]

@app.get("/api/option-chain")
def p(symbol: str = "NIFTY"): return cached("oc" + symbol, 60, lambda: option_chain(symbol.upper()))
@app.get("/api/fno-stocks")
def q(): return cached("fno", 86400, lambda: nse("master-quote"))
@app.get("/api/fii-history")
def r(): return cached("fh", 900, fii_history)
@app.get("/api/rbi")
def s_(): return cached("rbi", 21600, rbi)
@app.get("/api/research")
def t_(): return cached("res", 3600, research)
@app.get("/api/cron")
def cron():       # ping this every 5 min (UptimeRobot): keeps Render awake and saves FII/DII once each evening
    now = datetime.now(IST); today = now.date().isoformat()
    if now.weekday() < 5 and now.hour >= 17 and CACHE.get("fii_saved") != today:
        try: fii_now(); CACHE["fii_saved"] = today; return {"saved": today}
        except Exception as ex: return {"error": str(ex)[:100]}
    return {"ok": True}

@app.get("/api/refresh")
def refresh(key: str = ""):       # admin dashboard "Clear cache" button; needs ADMIN_KEY env var on Render
    if not os.environ.get("ADMIN_KEY") or key != os.environ["ADMIN_KEY"]: return {"error": "not allowed"}
    CACHE.clear(); return {"ok": True}

def _ix_report():
    m = market()["indices"]; miss = [k for k in INDICES if k not in m]
    return "%d/%d%s" % (len(m), len(INDICES), " missing: " + ", ".join(miss) if miss else "")

def nse_csv(url): return list(csv.DictReader(io.StringIO(requests.get(url, headers=NSE_H, timeout=20).text)))
def universe():
    u = {}
    try:
        for r in nse_csv("https://nsearchives.nseindia.com/content/indices/ind_nifty500list.csv"):
            u[r["Symbol"].strip()] = {"name": r["Company Name"].strip(), "ind": r["Industry"].strip(), "n500": True}
    except Exception: pass
    n50 = {s for s, _ in N50L}
    for s, ind in N50L: u.setdefault(s, {"name": s, "ind": ind, "n500": False})
    for s in u: u[s]["n50"] = s in n50
    try:
        for row in csv.reader(io.StringIO(requests.get("https://nsearchives.nseindia.com/content/fo/fo_mktlots.csv", headers=UA, timeout=20).text)):
            s = row[1].strip() if len(row) > 1 else ""
            if s and s.upper() != "SYMBOL" and s not in OPT_IDX and s != "NIFTYNXT50": u.setdefault(s, {"name": s, "ind": "", "n500": False, "n50": False})["fno"] = True
    except Exception: pass
    return u
def build_screener():
    uni = universe(); syms = list(uni); rows = []
    for i in range(0, len(syms), 100):
        chunk = [s + ".NS" for s in syms[i:i + 100]]
        try: df = yf.download(chunk, period="1y", progress=False, group_by="ticker", auto_adjust=False, threads=True)
        except Exception: continue
        for t in chunk:
            try:
                d = df[t].dropna(subset=["Close"])
                if len(d) < 30: continue
                s = t[:-3]; L = d.iloc[-1]; pri = d.iloc[:-1]; prev, price, vol = float(d["Close"].iloc[-2]), float(L["Close"]), float(L["Volume"] or 0)
                avg = float(pri["Volume"].tail(20).mean() or 0)
                rows.append(dict(uni[s], symbol=s, price=price, chg=(price / prev - 1) * 100, high=float(L["High"]), low=float(L["Low"]), vol=vol, val=price * vol / 1e7,
                    ph=float(pri["High"].max()), phd=pri["High"].idxmax().strftime("%Y-%m-%d"), pl=float(pri["Low"].min()), pld=pri["Low"].idxmin().strftime("%Y-%m-%d"),
                    avg=avg, mult=vol / avg if avg else None, y1=(price / float(d["Close"].iloc[0]) - 1) * 100 if len(d) > 200 else None))
            except Exception: pass
    return {"asOf": datetime.now(IST).strftime("%d-%b-%Y %H:%M IST"), "rows": rows}
SCR = {"data": None, "busy": False, "err": ""}
def scr_refresh():
    if SCR["busy"]: return
    SCR["busy"] = True
    try: SCR["data"] = build_screener()
    except Exception as e: SCR["err"] = str(e)
    finally: SCR["busy"] = False
def scr_loop():
    while True:
        scr_refresh(); time.sleep(900)
@app.on_event("startup")
def _startup(): threading.Thread(target=scr_loop, daemon=True).start()
@app.get("/api/screener")
def screener_route(kind: str = "gainers", universe: str = "NIFTY 500"):
    if not SCR["data"]:
        if not SCR["busy"]: threading.Thread(target=scr_refresh, daemon=True).start()
        return {"building": True, "err": SCR["err"]}
    ok = {"NIFTY 500": lambda r: r.get("n500"), "NIFTY 50": lambda r: r.get("n50"), "SECURITIES IN F&O": lambda r: r.get("fno")}.get(universe, lambda r: True)
    rows = [r for r in SCR["data"]["rows"] if ok(r)]
    if kind == "high": rows = [r for r in rows if r["high"] >= r["ph"]]
    if kind == "low": rows = [r for r in rows if r["low"] <= r["pl"]]
    if kind == "volume": rows = [r for r in rows if r["mult"] and r["mult"] >= 1.5 and r["vol"] > 50000]
    key, rev = {"low": ("chg", False), "losers": ("chg", False), "active": ("val", True), "volume": ("mult", True)}.get(kind, ("chg", True))
    rows.sort(key=lambda r: r[key] or 0, reverse=rev)
    return {"asOf": SCR["data"]["asOf"], "rows": rows if kind in ("high", "low") else rows[:50 if kind == "volume" else 30]}
def _scr_report():
    if not SCR["data"]: raise ValueError("abhi ban raha hai (1-2 minute lagte hai). " + SCR["err"])
    return "%d stocks, %s" % (len(SCR["data"]["rows"]), SCR["data"]["asOf"])

@app.get("/api/health")
def health():     # open /api/health to see which data source works and which fails
    tests = {"market": _ix_report, "stock": lambda: bool(stock("RELIANCE.NS", "1D")["closes"]),
             "fundamentals": lambda: bool(fundamentals("RELIANCE.NS")["pl"]), "ipos": lambda: len(ipos()), "ipo_past": lambda: len(past_ipos(60)),
             "fii": lambda: len(nse("fiidiiTradeReact")), "corporate_actions": lambda: len(actions("RELIANCE")), "holidays": lambda: len(nse("holiday-master?type=trading").get("CM", [])),
             "news": lambda: len(news()), "mutual_funds": lambda: len(amfi()), "option_chain": lambda: option_chain("NIFTY")["pcr"], "screener": _scr_report, "rbi": lambda: len(rbi()["policy"]), "research": lambda: len(research()), "fii_history": lambda: len(fii_history())}
    out = {}
    for name, fn in tests.items():
        try: out[name] = "OK (%s)" % fn()
        except Exception as ex: out[name] = "FAIL: " + str(ex)[:150]
    return out

app.mount("/", StaticFiles(directory="static", html=True))
