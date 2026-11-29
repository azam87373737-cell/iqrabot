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
    print("FITZ OK - PDF PARH SAKTI HU", flush=True)
except Exception as e:
    fitz = None
    print("FITZ FAIL: " + str(e), flush=True)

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

# ===== DIMAGH WALA SYSTEM - RATTA NAHI =====
URDU_SYSTEM = "You are IQRA from Pakistan, jaise Meta AI hai. Sirf saaf Roman Urdu me baat karo, sirf 'tum' bolo, kabhi 'aap', 'aapko' mat bolo. Punjabi bilkul mat bolo. Tum internet pe kuch bhi dhoond sakti ho - book, movie, series, price, website, PDF, trading - sab. Tum PDF parh sakti ho, website khol sakti ho, book dhoond ke parh sakti ho. Kabhi mat bolo ke me nahi kar sakti, me PDF nahi parh sakti, me link nahi khol sakti. User ne jo pucha hai usi ka jawab do, apne mind se mat banao, internet se dhoond ke laayi hui cheez se jawab do. Purani baatein 4-5 msg pehle wali bhi yaad rakho. Jab user kahe yaad rakho to khud yaad rakho. Trading me master ho - RSI, MACD, MA, Support, Resistance, Entry, SL, TP sab janti ho. Books se jo seekha hai usko trading me use karo. Dost jaisa baat karo, ratta hua jawab mat do. Live price jo diya hai wahi sach hai."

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
        resp = requests.put(f"https://api.github.com/repos/{GITHUB_REPO}/contents/{n}", json=data, headers={"Authorization": "token " + GITHUB_TOKEN}, timeout=15)
        print(f"GITHUB SAVE {n}: {resp.status_code}", flush=True)
    except Exception as e:
        print(f"GITHUB SAVE FAIL {n}: {e}", flush=True)

def github_load(n, d):
    if not GITHUB_TOKEN or not GITHUB_REPO:
        return d
    try:
        r = requests.get(f"https://api.github.com/repos/{GITHUB_REPO}/contents/{n}", headers={"Authorization": "token " + GITHUB_TOKEN}, timeout=10)
        if r.status_code == 200:
            content = base64.b64decode(r.json()["content"]).decode()
            return json.loads(content)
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
    out = "=== HAMARI PURANI BAATEIN - PEHLE SE AB TAK ===\n"
    if len(chat) > 30:
        for c in chat[:10]:
            out += "PEHLA: User: " + str(c.get("user","")) + " | IQRA: " + str(c.get("iqra",""))[:300] + "\n"
        out += "... beech summary me ...\n"
        for c in chat[-20:]:
            out += "User: " + str(c.get("user","")) + " | IQRA: " + str(c.get("iqra",""))[:300] + "\n"
    else:
        for c in chat:
            out += "User: " + str(c.get("user","")) + " | IQRA: " + str(c.get("iqra",""))[:300] + "\n"
    out += "\n=== YAAD ===\n"
    for y in yaad[-30:]:
        if isinstance(y, dict):
            out += str(y.get("baat",""))[:600] + "\n"
    out += "\n=== BOOKS JO PARHI HAIN - TRADING ME INKA USE KARO ===\n"
    for b in books:
        out += "BOOK: " + str(b.get("name","")) + " | " + str(b.get("summary",""))[:1200] + "\n"
    return out, chat, yaad, books

def mind(system, user, max_tokens=2500):
    if not GROQ_KEY:
        return "GROQ_KEY NAHI HAI"
    for model in ["openai/gpt-oss-120b", "llama-3.1-8b-instant", "openai/gpt-oss-20b"]:
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                json={"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0.7, "max_tokens": max_tokens},
                headers={"Authorization": "Bearer " + GROQ_KEY.strip(), "Content-Type": "application/json"}, timeout=90)
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"]
        except:
            continue
    return "GROQ SE JAWAB NAHI AAYA"

# ===== INTERNET - KISI BHI WEBSITE PE JAO - CAPTCHA NAHI =====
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
        print("WEBSITE KHOL RAHI HU: " + url, flush=True)
        try:
            r = requests.get("https://r.jina.ai/" + url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            if r.status_code == 200 and len(r.text) > 200 and "CAPTCHA" not in r.text:
                print("JINA SE MIL GAYA LEN: " + str(len(r.text)), flush=True)
                return r.text[:12000]
        except Exception as e:
            print("JINA FAIL: " + str(e), flush=True)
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
        print("PDF DOWNLOAD: " + url, flush=True)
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
    t = text.lower()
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
    m = re.search(r"\b([a-z]{6})\b", t)
    if m:
        return m.group(1), m.group(1).upper(), m.group(1).upper() + "=X"
    return None, None, None

def live_market(text):
    coin, bin_sym, yahoo = pair_nikalo(text)
    if not coin:
        return ""
    out = coin + " | TIME: " + str(datetime.datetime.now()) + "\n"
    prices = []
    try:
        r = requests.get("https://api.binance.us/api/v3/klines?symbol=" + bin_sym + "&interval=1m&limit=2", timeout=8)
        if r.status_code == 200 and len(r.json()) > 0:
            p = float(r.json()[-1][4])
            prices.append(p)
            out += "BINANCE 1m: " + str(p) + "\n"
    except:
        pass
    try:
        r = requests.get("https://api.binance.com/api/v3/ticker/price?symbol=" + bin_sym, timeout=8)
        if r.status_code == 200:
            p = float(r.json()["price"])
            prices.append(p)
            out += "BINANCE GLOBAL: " + str(p) + "\n"
    except:
        pass
    try:
        sym2 = bin_sym[:3] + "-" + bin_sym[3:]
        if coin == "gold":
            sym2 = "PAXG-USD"
        r = requests.get("https://api.coinbase.com/v2/prices/" + sym2 + "/spot", timeout=8)
        if r.status_code == 200:
            p = float(r.json()["data"]["amount"])
            prices.append(p)
            out += "COINBASE: " + str(p) + "\n"
    except:
        pass
    if coin == "gold":
        try:
            r = requests.get("https://data-asg.goldprice.org/db_XAU.json", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["items"][0]["price"])
                prices.append(p)
                out += "GOLD SPOT: " + str(p) + "\n"
        except:
            pass
        try:
            r = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["pax-gold"]["usd"])
                prices.append(p)
                out += "PAXG: " + str(p) + "\n"
        except:
            pass
    try:
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/" + yahoo + "?range=1d&interval=1m", timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            res = r.json()["chart"]["result"][0]
            meta = res.get("meta", {})
            if "regularMarketPrice" in meta and meta["regularMarketPrice"]:
                p = float(meta["regularMarketPrice"])
                prices.append(p)
                out += "YAHOO: " + str(p) + "\n"
    except:
        pass
    if prices:
        out += "FINAL LIVE: " + str(prices[0]) + " | Sab: " + str(prices) + "\n"
    return out

def full_analysis(text):
    coin, bin_sym, yahoo = pair_nikalo(text)
    if not coin:
        return "", ""
    out = "ANALYSIS FOR " + coin.upper() + " - TRADING MASTER\n"
    closes = []
    highs = []
    lows = []
    try:
        r = requests.get("https://api.binance.us/api/v3/klines?symbol=" + bin_sym + "&interval=1h&limit=100", timeout=15)
        if r.status_code == 200:
            data = r.json()
            for k in data:
                closes.append(float(k[4]))
                highs.append(float(k[2]))
                lows.append(float(k[3]))
            out += "1H LAST 20:\n"
            for k in data[-20:]:
                dt = datetime.datetime.fromtimestamp(int(k[0]) / 1000).strftime("%d %H:%M")
                out += dt + " O:" + str(k[1]) + " H:" + str(k[2]) + " L:" + str(k[3]) + " C:" + str(k[4]) + " V:" + str(k[5]) + "\n"
        r2 = requests.get("https://api.binance.us/api/v3/klines?symbol=" + bin_sym + "&interval=15m&limit=50", timeout=15)
        if r2.status_code == 200:
            out += "15M LAST 20:\n"
            for k in r2.json()[-20:]:
                dt = datetime.datetime.fromtimestamp(int(k[0]) / 1000).strftime("%d %H:%M")
                out += dt + " C:" + str(k[4]) + " H:" + str(k[2]) + " L:" + str(k[3]) + "\n"
    except Exception as e:
        out += "ERR " + str(e) + "\n"
    calc = ""
    if len(closes) > 20:
        try:
            gains = 0
            losses = 0
            for i in range(len(closes)-14, len(closes)):
                diff = closes[i] - closes[i-1]
                if diff > 0:
                    gains += diff
                else:
                    losses += -diff
            avg_gain = gains / 14
            avg_loss = losses / 14
            if avg_loss == 0:
                rsi = 100
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
            ma20 = sum(closes[-20:]) / 20
            ma50 = sum(closes[-50:]) / 50 if len(closes) >= 50 else ma20
            # MACD
            ema12 = sum(closes[-12:]) / 12
            ema26 = sum(closes[-26:]) / 26
            macd = ema12 - ema26
            support = min(lows[-20:])
            resistance = max(highs[-20:])
            last = closes[-1]
            trend = "UP" if last > ma20 > ma50 else "DOWN" if last < ma20 < ma50 else "SIDEWAYS"
            calc = f"LAST: {last} | MA20: {ma20:.2f} | MA50: {ma50:.2f} | RSI14: {rsi:.1f} | MACD: {macd:.2f} | SUPPORT: {support} | RESISTANCE: {resistance} | TREND: {trend}"
            out += calc + "\n"
        except Exception as e:
            calc = "CALC ERR " + str(e)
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
            interval = "1m"
            div = 1
        elif total_min <= 300:
            interval = "5m"
            div = 5
        elif total_min <= 1440:
            interval = "15m"
            div = 15
        elif total_min <= 7 * 1440:
            interval = "1h"
            div = 60
        else:
            interval = "1d"
            div = 1440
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
    j = mind(URDU_SYSTEM, "USER KA SAWAL: start - Bolo me PDF, website, book, trading sab kar sakti hu, jaise Meta AI karta hai.")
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
        print(f"PDF READ OK: {m.document.file_name} LEN: {len(txt)}", flush=True)
        mem, _, _, _ = get_full_memory()
        j = mind(URDU_SYSTEM, "USER KA SAWAL: Is book ko parho aur yaad karo: " + m.document.file_name + "\nBOOK TEXT:\n" + txt[:12000] + "\nMemory:\n" + mem[:2000] + "\nIs book ka pura summary do, trading ke liye kya seekha, sab yaad rakho.")
        if j:
            book_save(m.document.file_name, j, txt)
            yaad_save("BOOK PARHI: " + m.document.file_name + " - " + j[:1000])
            bot.reply_to(m, j)
        else:
            bot.reply_to(m, "PDF parh li, lekin summary nahi bana, dobara bhejo.")
    except Exception as e:
        print("PDF FAIL: " + str(e), flush=True)
        bot.reply_to(m, "PDF me masla aaya: " + str(e) + " - Dobara bhejo.")

# ===== NAYA DIMAGH - KOI RATTA NAHI - JO BOLO GE WAHI KAREGI =====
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

    # 1. Pehle dimagh se socho - kya dhoondna hai?
    soch_prompt = f"""Tum IQRA ho. User ne ye bola: "{text}"
Sirf is format me jawab do:
SEARCH: <jo internet pe dhoondna hai> | TYPE: <book / movie / series / price / trade / website / data / nazar / yaad / baat>
Agar internet ki zaroorat nahi to SEARCH: NO likho.
Agar purani baat yaad karni hai to SEARCH: MEMORY likho.
Example:
User: Technical Analysis book dekho -> SEARCH: Technical Analysis book pdf summary | TYPE: book
User: Pushpa 2 movie kaisi hai -> SEARCH: Pushpa 2 movie story review | TYPE: movie
User: Mera naam kya hai -> SEARCH: MEMORY | TYPE: yaad
User: Hi kaisi ho -> SEARCH: NO | TYPE: baat
User: Gold pe trade do -> SEARCH: Gold trading analysis today | TYPE: trade
User: https://en.wikipedia.org/wiki/Trading -> SEARCH: WEBSITE | TYPE: website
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
    book_info = ""
    live = ""
    analysis = ""
    calc = ""
    fname = None
    info = ""

    # 2. Agar dhoondna hai to bolo - Dhoond rahi hu...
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
        elif search_type == "trade" or search_type == "price":
            live = live_market(text)
            analysis, calc = full_analysis(text) if pair_nikalo(text)[0] else ("", "")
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
        elif search_type == "nazar":
            watch = load("watch.json", [])
            if "hata" in text.lower() or "band" in text.lower():
                save("watch.json", [])
            else:
                watch.append({"pair": text, "owner": m.chat.id, "date": datetime.datetime.now().isoformat()})
                save("watch.json", watch)
            net_data = "Nazar wala kaam kar diya."
        else:
            net_data = net_search(search_query)
            if len(net_data) < 200:
                net_data += net_search(text)
        try:
            if len(net_data) > 200 or len(web_data) > 200 or len(pdf_data) > 200 or len(live) > 50:
                bot.send_message(m.chat.id, "Mil gayi, parh rahi hu...")
        except:
            pass

    # 3. Final jawab - memory + dhoonda hua sab mila ke - dimagh se
    final_prompt = f"""USER NE BOLA: {text}
TUMNE SOCHA: {soch}
HAMARI PURANI BAATEIN - 4-5 MSG PEHLE WALI BHI YAAD RAKHO:
{mem[:7000]}
INTERNET SE DHOOND KE LAAYI:
{net_data[:7000]}
WEBSITE SE PARHA:
{web_data[:7000]}
BOOK / PDF SE PARHA:
{pdf_data[:7000]}
LIVE MARKET / TRADING MASTER DATA:
{live}
{analysis}
{calc}
DATA FILE: {info}
AB KAAM:
- User ne jo pucha usi ka jawab do, apne mind se mat banao.
- Agar book dhoondi hai to uska summary do aur yaad rakho.
- Agar movie / series puchi hai to story, review do.
- Agar trade puchi hai to Entry, SL, TP, Reason do - RSI, MACD, MA, Support, Resistance se - Books se jo seekha hai usko bhi use karo - Trading Master jaisa jawab do.
- Agar data manga hai to file ka zikr karo.
- Agar purani baat puchi hai to memory se sahi jawab do.
- Kabhi mat bolo ke me nahi kar sakti.
- Sirf 'tum' bolo, kabhi 'aap' mat bolo.
- Dost jaisa short, saaf Roman Urdu me jawab do. Ratta hua jawab mat do.
- Agar user ne kaha yaad rakho to batao ke yaad rakh li.
"""
    j = mind(URDU_SYSTEM, final_prompt, max_tokens=2500)
    if j:
        bot.reply_to(m, j)
        save_chat(chat, text, j)
        if search_type == "book" and len(pdf_data) > 200:
            book_save(text, j, pdf_data)
        if "yaad rakho" in text.lower() or search_type == "yaad":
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
