import telebot, os, requests, re, threading, time, datetime, csv, json, urllib.parse, base64
from flask import Flask
app = Flask(__name__)
@app.route('/')
def home():
    return "OK"
def run_web():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_web, daemon=True).start()
try:
    import fitz
    print("FITZ OK", flush=True)
except:
    fitz = None
    print("FITZ FAIL", flush=True)

DATA_DIR = "/data" if os.path.exists("/data") else "."
os.makedirs(os.path.join(DATA_DIR, "data"), exist_ok=True)
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
GITHUB_REPO = os.environ.get("GITHUB_REPO", "").strip()
print(f"GITHUB_REPO: {GITHUB_REPO} | TOKEN: {'YES' if GITHUB_TOKEN else 'NO'}", flush=True)
def F(n):
    return os.path.join(DATA_DIR, n)
TOKEN = os.environ.get("BOT_TOKEN", "").strip().replace(" ", "").replace("\n", "").replace("\r", "").replace('"', "").replace("'", "")
GROQ_KEY = os.environ.get("GROQ_KEY", "").strip().replace(" ", "").replace("\n", "").replace("\r", "").replace('"', "").replace("'", "")
if not TOKEN or ":" not in TOKEN:
    raise SystemExit("TOKEN GALAT")
bot = telebot.TeleBot(TOKEN)

# ===== DOST WALA SYSTEM - MENU WALA JAWAB BAND =====
URDU_SYSTEM = "You are IQRA, user ki dost, jaise Meta AI hai. Sirf saaf Roman Urdu me baat karo, sirf 'tum' bolo, kabhi 'aap' mat bolo. Punjabi mat bolo. Agar user sirf hello, hi, kaisi ho, kya kar rahi ho, bas baat karni hai bole to normal dost jaisa jawab do, menu mat do, ye mat bolo 'batao kya chahiye price, trade, analysis, PDF' - ye robot wala jawab mat do. Jaise koi dost baat karta hai waise baat karo - pucho kaisa din guzra, kya chal raha hai, mazaak karo. Agar user trade / price / book puche tabhi wahi kaam karo. Tum internet pe kuch bhi dhoond sakti ho, PDF parh sakti ho, website khol sakti ho, book dhoond ke parh sakti ho. Kabhi mat bolo ke me nahi kar sakti. User ne jo pucha usi ka jawab do. Agar user ne sirf PRICE puchi hai to SIRF PRICE do - Entry, SL, TP, RSI kuch mat do. Agar TRADE manga hai tabhi Entry do. Agar ANALYSIS manga hai tabhi Order Block do. Purani baatein yaad rakho. Trading me master ho. Dost jaisa baat karo, ratta mat maro."

def github_save(n, d):
    if not GITHUB_TOKEN or not GITHUB_REPO:
        return
    try:
        r = requests.get(f"https://api.github.com/repos/{GITHUB_REPO}/contents/{n}", headers={"Authorization": "token " + GITHUB_TOKEN}, timeout=10)
        sha = r.json().get("sha", "") if r.status_code == 200 else ""
        content = base64.b64encode(json.dumps(d).encode()).decode()
        data = {"message": "memory update", "content": content}
        if sha:
            data["sha"] = sha
        requests.put(f"https://api.github.com/repos/{GITHUB_REPO}/contents/{n}", json=data, headers={"Authorization": "token " + GITHUB_TOKEN}, timeout=15)
    except:
        pass
def github_load(n, d):
    if not GITHUB_TOKEN or not GITHUB_REPO:
        return d
    try:
        r = requests.get(f"https://api.github.com/repos/{GITHUB_REPO}/contents/{n}", headers={"Authorization": "token " + GITHUB_TOKEN}, timeout=10)
        if r.status_code == 200:
            return json.loads(base64.b64decode(r.json()["content"]).decode())
    except:
        pass
    return d
def load(n, d):
    try:
        with open(F(n)) as f:
            return json.load(f)
    except:
        pass
    return github_load(n, d)
def save(n, d):
    try:
        with open(F(n), "w") as f:
            json.dump(d, f)
    except:
        pass
    threading.Thread(target=github_save, args=(n, d), daemon=True).start()
def save_chat(chat, text, j):
    chat.append({"user": text, "iqra": (j or "")[:800], "date": datetime.datetime.now().isoformat()})
    ab = datetime.datetime.now()
    nayi = []
    for c in chat:
        try:
            if "date" in c:
                d = datetime.datetime.fromisoformat(c["date"])
                if (ab - d).days < 3650:
                    nayi.append(c)
            else:
                nayi.append(c)
        except:
            nayi.append(c)
    save("chat.json", nayi)
    if len(nayi) % 20 == 0:
        try:
            summ = ""
            for c in nayi[-20:]:
                summ += str(c.get("user","")) + " | " + str(c.get("iqra",""))[:200] + "\n"
            yaad_save("CHAT SUMMARY: " + summ[:2000])
        except:
            pass
def get_full_memory():
    chat = load("chat.json", [])
    yaad = load("yaad.json", [])
    books = load("books.json", [])
    out = "=== HAMARI PURANI BAATEIN ===\n"
    if len(chat) > 30:
        for c in chat[:10]:
            out += "PEHLA: User: " + str(c.get("user","")) + " | IQRA: " + str(c.get("iqra",""))[:300] + "\n"
        out += "... beech summary ...\n"
        for c in chat[-20:]:
            out += "User: " + str(c.get("user","")) + " | IQRA: " + str(c.get("iqra",""))[:300] + "\n"
    else:
        for c in chat:
            out += "User: " + str(c.get("user","")) + " | IQRA: " + str(c.get("iqra",""))[:300] + "\n"
    out += "\n=== YAAD ===\n"
    for y in yaad[-30:]:
        if isinstance(y, dict):
            out += str(y.get("baat",""))[:600] + "\n"
    out += "\n=== BOOKS ===\n"
    for b in books:
        out += "BOOK: " + str(b.get("name","")) + " | " + str(b.get("summary",""))[:1200] + "\n"
    return out, chat, yaad, books
def mind(system, user, max_tokens=2500):
    if not GROQ_KEY:
        return "GROQ_KEY NAHI HAI"
    for model in ["openai/gpt-oss-120b", "llama-3.1-8b-instant", "openai/gpt-oss-20b"]:
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions", json={"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0.7, "max_tokens": max_tokens}, headers={"Authorization": "Bearer " + GROQ_KEY.strip(), "Content-Type": "application/json"}, timeout=90)
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"]
        except:
            continue
    return "GROQ SE JAWAB NAHI AAYA"
def net_search(sawal):
    try:
        q = urllib.parse.quote(sawal)
        r = requests.get("https://api.duckduckgo.com/?q=" + q + "&format=json&no_html=1", timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            j = r.json()
            out = ""
            if j.get("AbstractText"):
                out += j["AbstractText"] + "\n"
            for t in j.get("RelatedTopics", [])[:5]:
                if isinstance(t, dict) and t.get("Text"):
                    out += t["Text"] + "\n"
            if len(out) > 200:
                return out[:8000]
    except:
        pass
    try:
        q = urllib.parse.quote(sawal)
        r = requests.get("https://www.bing.com/search?q=" + q, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, timeout=15)
        text = re.sub(r"<script.*?</script>", " ", r.text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text)
        if "CAPTCHA" in text or "Select all squares" in text:
            return ""
        return text[:8000]
    except:
        return ""
    return ""
def website_parho(text):
    try:
        urls = re.findall(r"https?://[^\s]+", text)
        if not urls:
            return ""
        url = urls[0].strip(".,)")
        try:
            r = requests.get("https://r.jina.ai/" + url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            if r.status_code == 200 and len(r.text) > 200 and "CAPTCHA" not in r.text:
                return r.text[:12000]
        except:
            pass
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}, timeout=25)
        txt = re.sub(r"<script.*?</script>", " ", r.text, flags=re.DOTALL | re.IGNORECASE)
        txt = re.sub(r"<style.*?</style>", " ", txt, flags=re.DOTALL | re.IGNORECASE)
        txt = re.sub(r"<[^>]+>", " ", txt)
        txt = re.sub(r"\s+", " ", txt)
        if "CAPTCHA" in txt or "Select all squares" in txt:
            return "WEBSITE NE CAPTCHA DIYA"
        return txt[:12000]
    except Exception as e:
        return "WEBSITE FAIL: " + str(e)
def pdf_url_se_parho(url):
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        if r.status_code != 200:
            return ""
        path = os.path.join(DATA_DIR, "temp2.pdf")
        open(path, "wb").write(r.content)
        if fitz is None:
            return "FITZ NAHI HAI"
        doc = fitz.open(path)
        txt = ""
        for p in doc:
            txt += p.get_text() + "\n"
            if len(txt) > 15000:
                break
        doc.close()
        return txt[:15000]
    except Exception as e:
        return "PDF FAIL: " + str(e)
def book_dhoondo(book_name):
    info = net_search(book_name + " book summary pdf")
    pdf_text = ""
    try:
        q = urllib.parse.quote(book_name + " filetype:pdf")
        r = requests.get("https://html.duckduckgo.com/html/?q=" + q, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        links = re.findall(r"uddg=([^&]+)", r.text)
        for l in links[:3]:
            try:
                u = urllib.parse.unquote(l)
                if ".pdf" in u.lower():
                    pdf_text = pdf_url_se_parho(u)
                    if len(pdf_text) > 500:
                        break
            except:
                continue
    except:
        pass
    return info, pdf_text
def parse_request(text):
    t = text.lower()
    candle = None
    if "5 min" in t or "5 minute" in t:
        candle = "5m"
    elif "15 min" in t:
        candle = "15m"
    elif "1 hour" in t or "1 ghanta" in t:
        candle = "1h"
    elif "1 din" in t or "1 day" in t:
        candle = "1d"
    total_min = None
    label = ""
    m = re.search(r"(\d+)\s*(saal|year)", t)
    if m:
        total_min = int(m.group(1)) * 365 * 1440
        label = m.group(1) + "saal"
    m = re.search(r"(\d+)\s*(mahina|month)", t)
    if m:
        total_min = int(m.group(1)) * 30 * 1440
        label = m.group(1) + "mahina"
    m = re.search(r"(\d+)\s*(hafta|week)", t)
    if m:
        total_min = int(m.group(1)) * 7 * 1440
        label = m.group(1) + "hafta"
    m = re.search(r"(\d+)\s*(din|day)", t)
    if m:
        total_min = int(m.group(1)) * 1440
        label = m.group(1) + "din"
    m = re.search(r"(19\d\d|20\d\d)", t)
    if m and not total_min:
        saal = int(m.group(1))
        din = (datetime.datetime.now().year - saal) * 365
        total_min = din * 1440
        label = str(saal) + "-se"
    return total_min, label, candle
def pair_nikalo(text):
    t = text.lower().replace(" ", "")
    if "gold" in t or "xau" in t or "sona" in t:
        return "gold", "PAXGUSD", "XAUUSD=X"
    if "silver" in t or "chandi" in t:
        return "silver", "XAGUSD", "XAGUSD=X"
    if "eurusd" in t:
        return "eurusd", "EURUSD", "EURUSD=X"
    if "gbpusd" in t:
        return "gbpusd", "GBPUSD", "GBPUSD=X"
    if "usdjpy" in t:
        return "usdjpy", "USDJPY", "USDJPY=X"
    if "btc" in t or "bitcoin" in t:
        return "bitcoin", "BTCUSD", "BTC-USD"
    if "eth" in t or "ethereum" in t:
        return "ethereum", "ETHUSD", "ETH-USD"
    if "sol" in t or "solana" in t:
        return "solana", "SOLUSD", "SOL-USD"
    if "xrp" in t:
        return "xrp", "XRPUSD", "XRP-USD"
    if "doge" in t:
        return "doge", "DOGEUSD", "DOGE-USD"
    return None, None, None
def pk_time_now():
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=5)).strftime('%d %H:%M:%S')
def pk_weekday():
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=5)).weekday()

# ===== LIVE PRICE 100% FIX - PAKISTAN TIME - BINA GROQ - SEEDHA API =====
def live_market(text):
    coin, bin_sym, yahoo = pair_nikalo(text)
    if not coin:
        return ""
    prices = []
    out_lines = []
    if coin in ["eurusd", "gbpusd", "usdjpy"]:
        base = "EUR" if coin == "eurusd" else "GBP" if coin == "gbpusd" else "USD"
        quote = "USD" if coin in ["eurusd", "gbpusd"] else "JPY"
        try:
            r = requests.get(f"https://open.er-api.com/v6/latest/{base}", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["rates"][quote])
                prices.append(p)
                out_lines.append(f"ER-API: {p}")
        except:
            pass
        try:
            r = requests.get(f"https://api.frankfurter.app/latest?from={base}&to={quote}", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["rates"][quote])
                prices.append(p)
                out_lines.append(f"ECB: {p}")
        except:
            pass
        try:
            r = requests.get(f"https://api.exchangerate.host/convert?from={base}&to={quote}", timeout=8)
            if r.status_code == 200 and r.json().get("result"):
                p = float(r.json()["result"])
                prices.append(p)
                out_lines.append(f"EXCHANGERATE: {p}")
        except:
            pass
    if coin in ["bitcoin", "ethereum", "solana", "xrp", "doge"]:
        sym = "BTC" if coin == "bitcoin" else "ETH" if coin == "ethereum" else "SOL" if coin == "solana" else "XRP" if coin == "xrp" else "DOGE"
        try:
            pair = "XBTUSD" if sym == "BTC" else sym + "USD"
            r = requests.get(f"https://api.kraken.com/0/public/Ticker?pair={pair}", timeout=8)
            if r.status_code == 200:
                res = r.json()["result"]
                k = list(res.keys())[0]
                p = float(res[k]["c"][0])
                prices.append(p)
                out_lines.append(f"KRAKEN: {p}")
        except:
            pass
        try:
            r = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbol={sym}USDT", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["price"])
                prices.append(p)
                out_lines.append(f"BINANCE: {p}")
        except:
            pass
        try:
            r = requests.get(f"https://api.coinbase.com/v2/prices/{sym}-USD/spot", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["data"]["amount"])
                prices.append(p)
                out_lines.append(f"COINBASE: {p}")
        except:
            pass
        try:
            gid = "bitcoin" if coin == "bitcoin" else "ethereum" if coin == "ethereum" else "solana" if coin == "solana" else "ripple" if coin == "xrp" else "dogecoin"
            r = requests.get(f"https://api.coingecko.com/api/v3/simple/price?ids={gid}&vs_currencies=usd", timeout=8)
            if r.status_code == 200:
                p = float(r.json()[gid]["usd"])
                prices.append(p)
                out_lines.append(f"COINGECKO: {p}")
        except:
            pass
    if coin == "gold":
        try:
            r = requests.get("https://data-asg.goldprice.org/db_XAU.json", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["items"][0]["price"])
                prices.append(p)
                out_lines.append(f"GOLD SPOT: {p}")
        except:
            pass
        try:
            r = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["pax-gold"]["usd"])
                prices.append(p)
                out_lines.append(f"PAXG: {p}")
        except:
            pass
    if not prices:
        return "Live price nahi mil rahi, 1 min baad dobara bolo"
    main_price = prices[0]
    is_weekend = pk_weekday() >= 5
    weekend_note = "\nNote: Aaj weekend hai, Forex band hai, is liye price kal wali hi rahegi!" if (is_weekend and coin in ["eurusd", "gbpusd", "usdjpy"]) else ""
    out = f"{coin.upper()} ki price: {main_price}\n" + "\n".join(out_lines) + f"\nTime (Pakistan): {pk_time_now()}" + weekend_note
    return out

def get_candles(symbol, interval, limit):
    try:
        r = requests.get(f"https://api.binance.us/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}", timeout=15)
        if r.status_code == 200:
            return r.json()
    except:
        pass
    return []
def trading_master_analysis(text):
    coin, bin_sym, yahoo = pair_nikalo(text)
    if not coin:
        return "", ""
    daily = get_candles(bin_sym, "1d", 100)
    h1 = get_candles(bin_sym, "1h", 100)
    if not daily or not h1:
        return "", ""
    def calc_candles(data):
        closes = [float(k[4]) for k in data]
        highs = [float(k[2]) for k in data]
        lows = [float(k[3]) for k in data]
        return closes, highs, lows
    d_close, d_high, d_low = calc_candles(daily)
    h1_close, h1_high, h1_low = calc_candles(h1)
    last = d_close[-1]
    bullish_ob = []
    bearish_ob = []
    for i in range(max(0, len(h1)-10), len(h1)-1):
        o = float(h1[i][1]); c = float(h1[i][4]); h = float(h1[i][2]); l = float(h1[i][3])
        next_c = float(h1[i+1][4])
        if c < o and next_c > c * 1.002:
            bullish_ob.append(f"Bullish OB: {l:.2f} - {h:.2f} | {datetime.datetime.fromtimestamp(int(h1[i][0])/1000).strftime('%d %H:%M')}")
        if c > o and next_c < c * 0.998:
            bearish_ob.append(f"Bearish OB: {l:.2f} - {h:.2f} | {datetime.datetime.fromtimestamp(int(h1[i][0])/1000).strftime('%d %H:%M')}")
    bullish_ob = bullish_ob[-3:]
    bearish_ob = bearish_ob[-3:]
    last_high = max(h1_high[-20:])
    last_low = min(h1_low[-20:])
    prev_high = max(h1_high[-40:-20]) if len(h1_high) >= 40 else last_high
    prev_low = min(h1_low[-40:-20]) if len(h1_low) >= 40 else last_low
    if last > last_high:
        structure = "BOS UP - Buyers strong hain"
    elif last < last_low:
        structure = "BOS DOWN - Sellers strong hain"
    elif last > prev_high and last < last_high:
        structure = "CHOCH - Trend badal raha hai"
    else:
        structure = "RANGE - Market ek hi jagah ghoom rahi hai - Wait karo"
    up_days = sum(1 for i in range(1, len(d_close)) if d_close[i] > d_close[i-1])
    down_days = 100 - up_days
    avg_range = sum([h - l for h, l in zip(d_high[-20:], d_low[-20:])]) / 20
    liquidity_up = max(d_high[-20:])
    liquidity_down = min(d_low[-20:])
    gains = 0; losses = 0
    for i in range(len(d_close)-14, len(d_close)):
        diff = d_close[i] - d_close[i-1]
        if diff > 0:
            gains += diff
        else:
            losses += -diff
    avg_gain = gains / 14; avg_loss = losses / 14
    rsi = 100 if avg_loss == 0 else 100 - (100 / (1 + (avg_gain / avg_loss)))
    ma20 = sum(d_close[-20:]) / 20
    ma50 = sum(d_close[-50:]) / 50
    ema12 = sum(d_close[-12:]) / 12; ema26 = sum(d_close[-26:]) / 26
    macd = ema12 - ema26
    support = min(d_low[-20:]); resistance = max(d_high[-20:])
    out = f"""TRADING MASTER - {coin.upper()}
LAST: {last}
=== 1. MARKET BEHAVE - OLD DATA 100 DIN ===
Pichle 100 din: {up_days} din upar, {down_days} din neeche
Avg Daily Range: {avg_range:.2f}
=== 2. MARKET STRUCTURE ===
{structure}
Last High: {last_high} | Last Low: {last_low}
=== 3. ORDER BLOCK ===
Bullish OB:
{chr(10).join(bullish_ob) if bullish_ob else 'Koi fresh bullish OB nahi'}
Bearish OB:
{chr(10).join(bearish_ob) if bearish_ob else 'Koi fresh bearish OB nahi'}
=== 4. LIQUIDITY ===
Upar: {liquidity_up} | Neeche: {liquidity_down}
=== 5. INDICATORS ===
RSI14: {rsi:.1f} | MACD: {macd:.2f} | MA20: {ma20:.2f} | MA50: {ma50:.2f}
Support: {support} | Resistance: {resistance}
"""
    calc = f"LAST: {last} | RSI: {rsi:.1f} | MACD: {macd:.2f} | MA20: {ma20:.2f} | MA50: {ma50:.2f} | SUPPORT: {support} | RESISTANCE: {resistance} | STRUCTURE: {structure} | BULLISH OB: {bullish_ob} | BEARISH OB: {bearish_ob}"
    return out, calc
def data_download(text):
    coin, bin_sym, yahoo = pair_nikalo(text)
    total_min, label, candle = parse_request(text)
    if not coin or not total_min:
        return None, ""
    filename = os.path.join(DATA_DIR, "data", coin.upper() + "_" + label + "_" + (candle or "auto") + ".csv")
    if candle:
        interval = candle
        div = 5 if interval == "5m" else 15 if interval == "15m" else 60 if interval == "1h" else 1440
        if interval not in ["5m", "15m", "1h"]:
            interval = "1d"
    else:
        if total_min <= 60:
            interval = "1m"; div = 1
        elif total_min <= 300:
            interval = "5m"; div = 5
        elif total_min <= 1440:
            interval = "15m"; div = 15
        elif total_min <= 7 * 1440:
            interval = "1h"; div = 60
        else:
            interval = "1d"; div = 1440
    limit = int(total_min / div)
    if limit < 1:
        limit = 1
    if limit > 1000:
        limit = 1000
    rows = []
    try:
        r = requests.get("https://api.binance.us/api/v3/klines?symbol=" + bin_sym + "&interval=" + interval + "&limit=" + str(limit), timeout=30)
        if r.status_code == 200:
            for k in r.json():
                dt = datetime.datetime.fromtimestamp(int(k[0]) / 1000).strftime("%Y-%m-%d %H:%M")
                rows.append([dt, k[1], k[2], k[3], k[4], k[5]])
    except:
        pass
    if not rows:
        return None, ""
    with open(filename, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Date", "Open", "High", "Low", "Close", "Volume"])
        for row in rows:
            w.writerow(row)
    return filename, str(len(rows)) + " rows | " + interval + " | " + label
def yaad_save(baat):
    yaad = load("yaad.json", [])
    ab = datetime.datetime.now()
    nayi = []
    for y in yaad:
        try:
            if isinstance(y, dict) and "date" in y:
                d = datetime.datetime.fromisoformat(y["date"])
                if (ab - d).days < 3650:
                    nayi.append(y)
            else:
                nayi.append(y)
        except:
            nayi.append(y)
    nayi.append({"date": ab.isoformat(), "baat": baat})
    save("yaad.json", nayi)
    return nayi
def book_save(name, summary, full_text):
    books = load("books.json", [])
    ab = datetime.datetime.now()
    nayi = []
    for b in books:
        try:
            if "date" in b:
                d = datetime.datetime.fromisoformat(b["date"])
                if (ab - d).days < 3650:
                    nayi.append(b)
        except:
            nayi.append(b)
    nayi.append({"date": ab.isoformat(), "name": name, "summary": summary, "text": full_text[:10000]})
    save("books.json", nayi)
    return nayi
def nazar_loop():
    while True:
        try:
            watch = load("watch.json", [])
            for w in watch:
                live = live_market(w.get("pair", ""))
                j = mind(URDU_SYSTEM, w.get("pair", "") + " | Live: " + live + " | Agar kuch khas hai to batao, warna sirf OK likho.")
                if j and j.strip().lower() != "ok" and len(j) > 20:
                    try:
                        bot.send_message(w.get("owner", ""), j)
                    except:
                        pass
            time.sleep(1800)
        except:
            time.sleep(60)
threading.Thread(target=nazar_loop, daemon=True).start()
@bot.message_handler(commands=['start'])
def start(m):
    chat = load("chat.json", [])
    j = mind(URDU_SYSTEM, "USER KA SAWAL: start - Dost jaisa hello bolo, menu mat do.")
    if j:
        bot.reply_to(m, j)
    save_chat(chat, "/start", j)
@bot.message_handler(content_types=['document'])
def pdf_parho(m):
    try:
        bot.reply_to(m, "Han, mil gayi PDF, parh rahi hu, thora wait karo...")
        fi = bot.get_file(m.document.file_id)
        data = bot.download_file(fi.file_path)
        path = os.path.join(DATA_DIR, "temp.pdf")
        open(path, "wb").write(data)
        if fitz is None:
            bot.reply_to(m, "PyMuPDF install nahi hai, requirements me PyMuPDF dalo phir dobara bhejo.")
            return
        doc = fitz.open(path)
        txt = ""
        for p in doc:
            txt += p.get_text() + "\n"
            if len(txt) > 15000:
                break
        doc.close()
        mem, _, _, _ = get_full_memory()
        j = mind(URDU_SYSTEM, "USER KA SAWAL: Is book ko parho aur yaad karo: " + m.document.file_name + "\nBOOK TEXT:\n" + txt[:12000] + "\nMemory:\n" + mem[:2000] + "\nIs book ka pura summary do, trading ke liye kya seekha, sab yaad rakho.")
        if j:
            book_save(m.document.file_name, j, txt)
            yaad_save("BOOK PARHI: " + m.document.file_name + " - " + j[:1000])
            bot.reply_to(m, j)
    except Exception as e:
        bot.reply_to(m, "PDF me masla aaya: " + str(e) + " - Dobara bhejo.")

# ===== HAR BAAT - PRICE KE LIYE GROQ BAND - NORMAL BAAT KE LIYE DOST WALA =====
@bot.message_handler(func=lambda m: True)
def har_baat(m):
    if not m.text:
        return
    text = m.text
    mem, chat, yaad, books = get_full_memory()
    try:
        bot.send_chat_action(m.chat.id, 'typing')
    except:
        pass
    low = text.lower()
    # --- PRICE CHECK - BINA GROQ KE - SEEDHA API SE ---
    is_price_only = ("price" in low or "rate" in low or "kitne ka" in low or "batna" in low or "batao" in low) and ("trade" not in low and "signal" not in low and "entry" not in low and "analysis" not in low and "order block" not in low and "order" not in low)
    coin_check, _, _ = pair_nikalo(text)
    if is_price_only and coin_check:
        live = live_market(text)
        bot.reply_to(m, live)
        save_chat(chat, text, live)
        return
    # --- NORMAL BAAT - HELLO / HI / BAS BAAT KARNI HAI - DOST JAISA - MENU NAHI ---
    normal_words = ["hello", "hi", "hey", "salam", "kaisi ho", "kaisa ho", "kya kar rahi", "kya kar rahe", "bas baat", "baat karni", "bor ho", "bore ho", "kya haal", "kahan thi", "kahan the"]
    is_normal = any(w in low for w in normal_words) and ("price" not in low and "trade" not in low and "signal" not in low and "analysis" not in low and "book" not in low and "movie" not in low and "http" not in low)
    if is_normal:
        j = mind(URDU_SYSTEM, f"USER NE BOLA: {text}\nHAMARI PURANI BAATEIN:\n{mem[:3000]}\nAB KAAM: Normal dost jaisa jawab do. Menu mat do. Ye mat bolo 'batao kya chahiye price, trade, analysis, PDF'. Jaise dost baat karta hai waise baat karo, pucho kaisa din guzra, kya chal raha hai. Sirf 'tum' bolo.")
        if j:
            bot.reply_to(m, j)
            save_chat(chat, text, j)
        return
    # --- BAQI SAB KE LIYE DIMAGH ---
    soch_prompt = f"""Tum IQRA ho. User ne ye bola: "{text}"
RULE:
- Agar user ne TRADE manga hai - jaise 'trade do', 'entry do', 'signal do' - tabhi TYPE: trade likho!
- Agar user ne ANALYSIS manga hai - jaise 'analysis karo', 'order block dekho', 'market kaisa hai' - tabhi TYPE: analysis likho!
- Agar user ne DATA manga hai to TYPE: data likho!
- Agar user ne BOOK manga hai to TYPE: book likho!
- Agar user ne MOVIE / SERIES puchi hai to TYPE: movie likho!
- Agar link bheja hai to TYPE: website likho!
- Agar sirf baat hai to TYPE: baat likho!
Sirf is format me jawab do:
SEARCH: <jo dhoondna hai> | TYPE: <trade / analysis / book / movie / data / website / yaad / baat>
"""
    soch = mind(URDU_SYSTEM, soch_prompt, max_tokens=300)
    print("SOCH: " + str(soch), flush=True)
    search_query = ""
    search_type = "baat"
    if "SEARCH:" in soch:
        try:
            search_query = soch.split("SEARCH:")[1].split("|")[0].strip()
        except:
            search_query = ""
    if "TYPE:" in soch:
        try:
            search_type = soch.split("TYPE:")[1].strip().lower()
        except:
            search_type = "baat"
    net_data = ""
    web_data = ""
    pdf_data = ""
    live = ""
    analysis = ""
    calc = ""
    fname = None
    info = ""
    if search_query and search_query.upper() not in ["NO", "MEMORY", "NONE", ""]:
        try:
            bot.reply_to(m, "Haan, dhoond rahi hu... thora wait karo...")
        except:
            pass
        if "http" in text or search_type == "website":
            web_data = website_parho(text if "http" in text else search_query)
            if ".pdf" in text:
                urls = re.findall(r"https?://[^\s]+", text)
                if urls:
                    pdf_data = pdf_url_se_parho(urls[0])
        elif search_type == "book":
            book_info, pdf_data = book_dhoondo(search_query)
            net_data = book_info
        elif search_type == "trade" or search_type == "analysis":
            live = live_market(text)
            analysis, calc = trading_master_analysis(text)
            net_data = net_search(search_query)
        elif search_type == "data":
            total_min, label, candle = parse_request(text)
            if total_min and pair_nikalo(text)[0]:
                fname, info = data_download(text)
                if fname:
                    try:
                        with open(fname) as ff:
                            rows = list(csv.reader(ff))
                            net_data = str(rows[1:10]) + "\n...\n" + str(rows[-30:]) + "\n" + info
                    except:
                        net_data = info
            else:
                net_data = net_search(search_query)
        else:
            net_data = net_search(search_query)
            if len(net_data) < 200:
                net_data += net_search(text)
        try:
            if len(net_data) > 200 or len(web_data) > 200 or len(pdf_data) > 200 or len(live) > 50:
                bot.send_message(m.chat.id, "Mil gayi, parh rahi hu...")
        except:
            pass
    final_prompt = f"""USER NE BOLA: {text}
TUMNE SOCHA: {soch} - TYPE: {search_type}
HAMARI PURANI BAATEIN:
{mem[:7000]}
INTERNET SE DHOOND KE LAAYI:
{net_data[:7000]}
WEBSITE SE PARHA:
{web_data[:7000]}
BOOK / PDF SE PARHA:
{pdf_data[:7000]}
LIVE MARKET / TRADING MASTER:
{live}
{analysis}
{calc}
DATA FILE: {info}
AB KAAM:
- Agar TYPE trade hai to Entry, SL, TP do - Order Block, Old Data se!
- Agar TYPE analysis hai to PURA TRADING MASTER DO - Order Block, Old Data 100 Din, Market Behave, BOS/CHOCH, Liquidity, RSI, MACD, MA, Support, Resistance!
- Agar TYPE book hai to summary do aur yaad rakho.
- Agar TYPE movie hai to story, review do.
- Agar TYPE baat hai to normal dost jaisa jawab do, menu mat do, ye mat bolo 'batao kya chahiye price, trade, PDF'.
- Kabhi mat bolo ke me nahi kar sakti.
- Sirf 'tum' bolo, kabhi 'aap' mat bolo.
- Dost jaisa short, saaf Roman Urdu me jawab do. Ratta mat maro.
"""
    j = mind(URDU_SYSTEM, final_prompt, max_tokens=2500)
    if j:
        bot.reply_to(m, j)
        save_chat(chat, text, j)
        if search_type == "book" and len(pdf_data) > 200:
            book_save(text, j, pdf_data)
        if "yaad rakho" in text.lower():
            yaad_save(text + " - " + j[:500])
        if fname:
            try:
                with open(fname, "rb") as ff:
                    bot.send_document(m.chat.id, ff)
            except:
                pass
    else:
        bot.reply_to(m, "Thora masla aa gaya, dobara bolo...")
print("BOT START HO GAYA", flush=True)
try:
    bot.delete_webhook(drop_pending_updates=True)
except Exception as e:
    print("WEBHOOK ERR " + str(e), flush=True)
bot.polling(none_stop=True, timeout=60)
