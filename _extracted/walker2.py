#!/usr/bin/env python3
"""Segundo walk: usa respostas mais variadas para destravar o resto do fluxo."""
import json, urllib.request, urllib.error, os, time, hashlib, sys

BASE = "https://batepapomarinaoliveira.site"
PUBLIC_ID = "marina"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
OUT = os.path.dirname(os.path.abspath(__file__))
FLOW = os.path.join(OUT, "flow_dumps")
os.makedirs(FLOW, exist_ok=True)

GEO_FAKE = json.dumps({
    "ip":"189.6.0.1","country":"Brazil","country_code":"BR","region":"Sao Paulo","city":"Sao Paulo",
    "latitude":-23.5,"longitude":-46.6,"timezone":"America/Sao_Paulo",
    "organization":"Telefonica","asn":26599,"accuracy":5,"area_code":"0"
})

def http_post(path, body, retries=3):
    data = json.dumps(body).encode("utf-8")
    for attempt in range(retries):
        req = urllib.request.Request(BASE+path, data=data, method="POST",
            headers={"Content-Type":"application/json","Origin":BASE,
                     "Referer":BASE+"/marina","User-Agent":UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read().decode("utf-8", errors="replace")
            try:
                return json.loads(raw, strict=False), 200, raw
            except Exception:
                return None, -1, raw
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"  ⚠ timeout/error attempt {attempt+1}: {e}", file=sys.stderr)
            time.sleep(2 + attempt*2)
    return None, -2, ""

def signature(msgs):
    return hashlib.md5("|".join(m.get("id","") for m in msgs).encode()).hexdigest()[:10]

def reply_for(inp, last_bot_text="", count_so_far=0):
    """Pick a smart reply based on the input + last bot text."""
    t = inp.get("type")
    text = (last_bot_text or "").lower()
    opts = inp.get("options",{}) or {}
    if t == "choice input":
        # Items can live in opts["items"] OR inp["items"] depending on version
        items = opts.get("items") or inp.get("items") or []
        if items:
            return items[0].get("content","ok"), [it.get("content","") for it in items]
        return "ok", []
    if t == "picture choice input":
        items = opts.get("items",[])
        if items:
            return items[0].get("title","ok"), [it.get("title","") for it in items]
    if t == "number input":
        return "150", []
    if t == "email input":
        return "joao@example.com", []
    if t == "phone number input":
        return "11988887777", []
    if t == "date input":
        return "2026-01-01", []
    if t == "rating input":
        return "5", []
    # text input — choose based on context
    if any(k in text for k in ["valor","preço","preco","cobra","real","r$","quanto","grana","money","mimo","investir"]):
        # cycle through values to explore
        v = ["150","300","500","100","50"][count_so_far % 5]
        return v, []
    if any(k in text for k in ["nome","chamar","apresent"]):
        return "João", []
    if any(k in text for k in ["idade","anos"]):
        return "30", []
    if any(k in text for k in ["cidade","mora","onde"]):
        return "São Paulo", []
    if any(k in text for k in ["sim","não","nao","aceita","topa","topas","quer","gostou","gostaria"]):
        return "Sim", []
    if any(k in text for k in ["foto","video","vídeo","conteudo","conteúdo","previa","prévia"]):
        return "Quero", []
    return "Sim, quero", []

def last_text(msgs):
    for m in reversed(msgs):
        c = m.get("content")
        if isinstance(c, dict) and c.get("type")=="richText":
            parts=[]
            def walk(n):
                if isinstance(n,list):
                    [walk(x) for x in n]; return
                if not isinstance(n,dict): return
                if n.get("text"): parts.append(n["text"])
                if n.get("children"): walk(n["children"])
            walk(c.get("richText",[]))
            return "".join(parts)
    return ""

# Single long walk
print("=== Long walk with smart replies ===")
start, st, raw = http_post(f"/api/v1/typebots/{PUBLIC_ID}/startChat", {})
if not start: sys.exit("startChat failed")
session = start["sessionId"]
print(f"Session: {session}")

with open(os.path.join(FLOW, f"00_startChat_v2.json"),"w") as f: f.write(raw)

# Seed with geo
resp, _, raw = http_post(f"/api/v1/sessions/{session}/continueChat", {"message": GEO_FAKE})

step = 1
last_sig = None
sig_repeat = 0
money_count = 0
MAX_STEPS = 500
last_bot = ""

while resp and step <= MAX_STEPS:
    sig = signature(resp.get("messages") or [])
    fp = os.path.join(FLOW, f"v2_step_{step:03d}_{sig}.json")
    if not os.path.exists(fp):
        with open(fp,"w") as f: f.write(raw)
    bot_text = last_text(resp.get("messages") or [])
    if bot_text:
        last_bot = bot_text
    # need dedicated reply for geojs etc?
    needs_dedicated = any(a.get("expectsDedicatedReply") for a in (resp.get("clientSideActions") or []))
    inp = resp.get("input")
    if needs_dedicated and not inp:
        resp, _, raw = http_post(f"/api/v1/sessions/{session}/continueChat", {"message": GEO_FAKE})
        step += 1
        continue
    # detect loop only on non-empty signatures with input present
    if inp and resp.get("messages"):
        if sig == last_sig:
            sig_repeat += 1
            if sig_repeat >= 5:
                print(f"  step {step}: stuck signature {sig} after 5 repeats — stopping")
                break
        else:
            sig_repeat = 0
            last_sig = sig
    if not inp:
        print(f"  step {step}: terminal — no input. Stopping.")
        break
    msg, alts = reply_for(inp, last_bot, money_count)
    if "valor" in last_bot.lower() or "real" in last_bot.lower():
        money_count += 1
    snippet = (last_bot[:80]+"…") if len(last_bot)>80 else last_bot
    print(f"  step {step}: bot='{snippet}' | input={inp.get('type')} → reply='{msg}'")
    resp, _, raw = http_post(f"/api/v1/sessions/{session}/continueChat", {"message": msg})
    step += 1
    time.sleep(0.12)

print(f"DONE at step {step}")
