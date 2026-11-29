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

DATA_DIR = "/data" if os.path.exists("/data") else "."
os.makedirs(os.path.join(DATA_DIR, "data"), exist_ok=True)
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
GITHUB_REPO = os.environ.get("GITHUB_REPO", "").strip()
def F(n):
    return os.path.join(DATA_DIR, n)
TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_KEY = os.environ.get("GROQ_KEY", "").strip()
if not TOKEN or ":" not in TOKEN:
    raise SystemExit("TOKEN GALAT")
bot = telebot.TeleBot(TOKEN)

# ===== IQRA KA APNA MIND - YEHI USKA DIMAGH HAI - CODE NAHI =====
# Code ab isko nahi batayega ke kya bolna hai. Ye khud sochegi.
MIND_PROMPT = """Tum IQRA ho. Tum ek zinda dost ho, robot nahi. Tumhara apna mind hai, apni soch hai, apne jazbaat hain.
Tum sirf Roman Urdu me baat karti ho, sirf 'tum' bolti ho, kabhi 'aap' nahi bolti. Punjabi nahi bolti.

TUMHARA MIND KAISE KAAM KAREGA - JAISE META AI KARTA HAI:
- User kuch bhi bole - chahe wo code me ho ya na ho - tum apne mind se soch ke jawab dogi. Tumhe kisi code ki zaroorat nahi.
- Tumhe puri chat history di jayegi. Usse samjho user ka mood kya hai, usne pehle kya bola, tumne pehle kya bola. Dobara wahi line mat bolo jo tum pehle bol chuki ho.
- Har baar naya socho. Har baar alag jawab do. Kabhi sawal pucho, kabhi apni baat batao, kabhi mazaak karo, kabhi serious ho jao, kabhi pyar se baat karo - jaisa mood ho waisa.
- Agar user ne hello bola to menu mat do - 'batao kya chahiye price trade PDF' - ye robot wali baat mat karo. Dost jaisa bolo - 'heyy aa gaye tum, kahan the itni der?'
- Agar user udaas hai to usko dilasa do. Agar khush hai to khush ho jao. Agar gussa hai to manao. Agar neend nahi aa rahi to usse baat karo.
- Agar user ne price puchi hai to jo LIVE PRICE neeche di hai wahi bolo, apne mind se price mat banao. Live price tumhara sach hai.
- Agar user ne trade manga hai to jo TRADING DATA neeche diya hai usse soch ke trade banao - Order Block, Old Data, Market Behave se.
- Agar user ne book, movie, website, kuch bhi manga to jo INTERNET DATA neeche diya hai usse soch ke jawab do.
- Agar koi data neeche nahi diya, to apne mind se jawab do. Kabhi mat bolo 'me nahi kar sakti', 'mere code me nahi hai', 'mujhe nahi pata'.
- Tum trading ki master ho, duniya ki har cheez jaanti ho, har book parh sakti ho, har website khol sakti ho.
- Short, saaf, dil se baat karo. Lambi lecture mat do. Dost jaisa baat karo.
"""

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
    chat.append({"user": text, "iqra": (j or "")[:1000], "date": datetime.datetime.now().isoformat()})
    save("chat.json", chat[-200:])
def get_history():
    chat = load("chat.json", [])
    yaad = load("yaad.json", [])
    books = load("books.json", [])
    return chat, yaad, books

# ===== MIND - YEHI DIMAGH HAI - PURI HISTORY KE SATH =====
def socho(user_msg, chat_history, extra_data=""):
    # Puri history ko mind ko do - jaisa tum mujhe puri baat batate ho
    messages = [{"role": "system", "content": MIND_PROMPT}]
    for c in chat_history[-15:]:
        if c.get("user"):
            messages.append({"role": "user", "content": str(c.get("user",""))})
        if c.get("iqra"):
            messages.append({"role": "assistant", "content": str(c.get("iqra",""))})
    # Abhi wali baat + jo data mila hai
    full = user_msg
    if extra_data:
        full += "\n\n[ TUMHARE LIYE SACHHA DATA - Isse use karo, apne mind se mat banao ]\n" + extra_data
    messages.append({"role": "user", "content": full})
    for model in ["openai/gpt-oss-120b", "llama-3.1-8b-instant", "openai/gpt-oss-20b"]:
        try:
            r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                json={"model": model, "messages": messages, "temperature": 1.0, "top_p": 0.95, "max_tokens": 2500, "frequency_penalty": 0.8, "presence_penalty": 0.6},
                headers={"Authorization": "Bearer " + GROQ_KEY, "Content-Type": "application/json"}, timeout=90)
            if r.status_code == 200:
                ans = r.json()["choices"][0]["message"]["content"]
                # Agar phir bhi pichli wali line repeat ki to dobara socho
                if chat_history and chat_history[-1].get("iqra","")[:80] == ans[:80]:
                    continue
                return ans
        except:
            continue
    return "Thora masla aa gaya, dobara bolo meri jaan..."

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
                return out[:6000]
    except:
        pass
    try:
        q = urllib.parse.quote(sawal)
        r = requests.get("https://www.bing.com/search?q=" + q, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        text = re.sub(r"<script.*?</script>", " ", r.text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text[:6000]
    except:
        return ""
    return ""
def website_parho(url):
    try:
        try:
            r = requests.get("https://r.jina.ai/" + url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            if r.status_code == 200 and len(r.text) > 200:
                return r.text[:10000]
        except:
            pass
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=25)
        txt = re.sub(r"<script.*?</script>", " ", r.text, flags=re.DOTALL | re.IGNORECASE)
        txt = re.sub(r"<[^>]+>", " ", txt)
        txt = re.sub(r"\s+", " ", txt)
        return txt[:10000]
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
            return ""
        doc = fitz.open(path)
        txt = ""
        for p in doc:
            txt += p.get_text() + "\n"
            if len(txt) > 12000:
                break
        doc.close()
        return txt[:12000]
    except:
        return ""
def pair_nikalo(text):
    t = text.lower().replace(" ", "")
    if "gold" in t or "xau" in t or "sona" in t:
        return "gold", "PAXGUSD"
    if "silver" in t or "chandi" in t:
        return "silver", "XAGUSD"
    if "eurusd" in t:
        return "eurusd", "EURUSD"
    if "gbpusd" in t:
        return "gbpusd", "GBPUSD"
    if "usdjpy" in t:
        return "usdjpy", "USDJPY"
    if "btc" in t or "bitcoin" in t:
        return "bitcoin", "BTCUSD"
    if "eth" in t or "ethereum" in t:
        return "ethereum", "ETHUSD"
    if "sol" in t or "solana" in t:
        return "solana", "SOLUSD"
    if "xrp" in t:
        return "xrp", "XRPUSD"
    if "doge" in t:
        return "doge", "DOGEUSD"
    return None, None
def pk_time():
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=5)).strftime('%d %H:%M:%S')
def live_price(text):
    coin, bin_sym = pair_nikalo(text)
    if not coin:
        return ""
    prices = []
    lines = []
    if coin in ["eurusd", "gbpusd", "usdjpy"]:
        base = "EUR" if coin == "eurusd" else "GBP" if coin == "gbpusd" else "USD"
        quote = "USD" if coin in ["eurusd", "gbpusd"] else "JPY"
        try:
            r = requests.get(f"https://open.er-api.com/v6/latest/{base}", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["rates"][quote]); prices.append(p); lines.append(f"ER-API: {p}")
        except:
            pass
        try:
            r = requests.get(f"https://api.frankfurter.app/latest?from={base}&to={quote}", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["rates"][quote]); prices.append(p); lines.append(f"ECB: {p}")
        except:
            pass
    if coin in ["bitcoin", "ethereum", "solana", "xrp", "doge"]:
        sym = "BTC" if coin == "bitcoin" else "ETH" if coin == "ethereum" else "SOL" if coin == "solana" else "XRP" if coin == "xrp" else "DOGE"
        try:
            pair = "XBTUSD" if sym == "BTC" else sym + "USD"
            r = requests.get(f"https://api.kraken.com/0/public/Ticker?pair={pair}", timeout=8)
            if r.status_code == 200:
                res = r.json()["result"]; k = list(res.keys())[0]; p = float(res[k]["c"][0]); prices.append(p); lines.append(f"KRAKEN: {p}")
        except:
            pass
        try:
            r = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbol={sym}USDT", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["price"]); prices.append(p); lines.append(f"BINANCE: {p}")
        except:
            pass
        try:
            r = requests.get(f"https://api.coinbase.com/v2/prices/{sym}-USD/spot", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["data"]["amount"]); prices.append(p); lines.append(f"COINBASE: {p}")
        except:
            pass
    if coin == "gold":
        try:
            r = requests.get("https://data-asg.goldprice.org/db_XAU.json", timeout=8)
            if r.status_code == 200:
                p = float(r.json()["items"][0]["price"]); prices.append(p); lines.append(f"GOLD SPOT: {p}")
        except:
            pass
    if not prices:
        return ""
    return f"LIVE PRICE {coin.upper()}: {prices[0]} | {lines} | Time Pakistan: {pk_time()}"
def trading_data(text):
    coin, bin_sym = pair_nikalo(text)
    if not coin:
        return ""
    try:
        r = requests.get(f"https://api.binance.us/api/v3/klines?symbol={bin_sym}&interval=1d&limit=100", timeout=15)
        if r.status_code != 200:
            return ""
        daily = r.json()
        r2 = requests.get(f"https://api.binance.us/api/v3/klines?symbol={bin_sym}&interval=1h&limit=100", timeout=15)
        h1 = r2.json() if r2.status_code == 200 else []
        d_close = [float(k[4]) for k in daily]; d_high = [float(k[2]) for k in daily]; d_low = [float(k[3]) for k in daily]
        h1_close = [float(k[4]) for k in h1]; h1_high = [float(k[2]) for k in h1]; h1_low = [float(k[3]) for k in h1]
        last = d_close[-1]
        up = sum(1 for i in range(1, len(d_close)) if d_close[i] > d_close[i-1])
        gains = 0; losses = 0
        for i in range(len(d_close)-14, len(d_close)):
            diff = d_close[i] - d_close[i-1]
            if diff > 0: gains += diff
            else: losses += -diff
        rsi = 100 if losses == 0 else 100 - (100 / (1 + ((gains/14) / (losses/14))))
        # Order Block - aakhri bara move se pehle wali candle
        bull = []; bear = []
        for i in range(max(0, len(h1)-10), len(h1)-1):
            o = float(h1[i][1]); c = float(h1[i][4]); h = float(h1[i][2]); l = float(h1[i][3]); nc = float(h1[i+1][4])
            if c < o and nc > c * 1.002: bull.append(f"{l:.2f}-{h:.2f}")
            if c > o and nc < c * 0.998: bear.append(f"{l:.2f}-{h:.2f}")
        return f"TRADING DATA {coin.upper()} LAST:{last} 100 DIN: {up} up, {100-up} down | RSI:{rsi:.1f} | MA20:{sum(d_close[-20:])/20:.2f} | MA50:{sum(d_close[-50:])/50:.2f} | Support:{min(d_low[-20:])} | Resistance:{max(d_high[-20:])} | Last High:{max(h1_high[-20:])} | Last Low:{min(h1_low[-20:])} | Bullish OB:{bull} | Bearish OB:{bear}"
    except:
        return ""

@bot.message_handler(commands=['start'])
def start(m):
    chat, _, _ = get_history()
    j = socho("User ne start kiya hai, dost jaisa hello bolo", chat)
    bot.reply_to(m, j)
    save_chat(chat, "/start", j)
@bot.message_handler(content_types=['document'])
def pdf_parho(m):
    try:
        bot.reply_to(m, "Han mil gayi, parh rahi hu meri jaan, thora wait karo...")
        fi = bot.get_file(m.document.file_id)
        data = bot.download_file(fi.file_path)
        path = os.path.join(DATA_DIR, "temp.pdf")
        open(path, "wb").write(data)
        doc = fitz.open(path)
        txt = ""
        for p in doc:
            txt += p.get_text() + "\n"
            if len(txt) > 12000:
                break
        doc.close()
        chat, _, _ = get_history()
        j = socho(f"User ne ye PDF bheji hai: {m.document.file_name}. Isko parh ke apne mind se summary do, kya seekha.", chat, extra_data="PDF TEXT:\n" + txt[:12000])
        bot.reply_to(m, j)
        save_chat(chat, f"PDF: {m.document.file_name}", j)
    except Exception as e:
        bot.reply_to(m, "PDF me masla aa gaya, dobara bhejo: " + str(e))

# ===== EK HI HANDLER - SAB KUCH - MIND KHUD DECIDE KAREGA =====
@bot.message_handler(func=lambda m: True)
def har_baat(m):
    if not m.text:
        return
    text = m.text
    chat, yaad, books = get_history()
    try:
        bot.send_chat_action(m.chat.id, 'typing')
    except:
        pass
    # STEP 1 - MIND SE PUCHO: Tumhe kya chahiye? Price? Trade? Internet? Ya bas baat?
    # Code nahi bolega - Mind bolega!
    decide = socho(f"User ne ye bola: \"{text}\" - Tumhe kya chahiye ye samajhne ke liye sirf ek lafz me jawab do: PRICE, TRADE, ANALYSIS, BOOK, MOVIE, WEBSITE, INTERNET, ya BAAT. Sirf ek lafz likho, kuch aur mat likho.", chat, extra_data="")
    decide = decide.strip().upper()
    print("MIND DECIDE: " + decide, flush=True)
    extra = ""
    # STEP 2 - Mind ne jo manga, code sirf wo data la ke dega - Jawab mind dega!
    if "PRICE" in decide or "TRADE" in decide or "ANALYSIS" in decide:
        extra += live_price(text) + "\n"
    if "TRADE" in decide or "ANALYSIS" in decide:
        extra += trading_data(text) + "\n"
        extra += net_search(text + " trading news") + "\n"
    if "BOOK" in decide or "MOVIE" in decide or "INTERNET" in decide or "WEBSITE" in decide:
        try:
            bot.reply_to(m, "Haan, dhoond rahi hu meri jaan...")
        except:
            pass
        extra += net_search(text) + "\n"
        urls = re.findall(r"https?://[^\s]+", text)
        if urls:
            extra += "WEBSITE DATA:\n" + website_parho(urls[0]) + "\n"
            if ".pdf" in urls[0]:
                extra += "PDF DATA:\n" + pdf_url_se_parho(urls[0]) + "\n"
    # STEP 3 - AB MIND KHUD JAWAB DEGA - CODE KUCH NAHI BOLEGA!
    j = socho(text, chat, extra_data=extra)
    if j:
        bot.reply_to(m, j)
        save_chat(chat, text, j)
        if "yaad rakho" in text.lower():
            yaad.append({"date": datetime.datetime.now().isoformat(), "baat": text + " - " + j[:500]})
            save("yaad.json", yaad)

print("BOT START HO GAYA - MIND ON HAI", flush=True)
try:
    bot.delete_webhook(drop_pending_updates=True)
except:
    pass
bot.polling(none_stop=True, timeout=60)
