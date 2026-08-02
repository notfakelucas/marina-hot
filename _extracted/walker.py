#!/usr/bin/env python3
"""
Walker do Typebot público em https://batepapomarinaoliveira.site/marina
Explora o fluxo de conversa, captura todas as mensagens, mídias, scripts,
e segue todas as ramificações de botões.
"""
import json
import urllib.request
import urllib.error
import os
import time
import hashlib
from collections import deque

BASE = "https://batepapomarinaoliveira.site"
PUBLIC_ID = "marina"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FLOW_DIR = os.path.join(OUT_DIR, "flow_dumps")
os.makedirs(FLOW_DIR, exist_ok=True)

GEO_FAKE = json.dumps({
    "ip": "189.6.0.1", "country": "Brazil", "country_code": "BR",
    "region": "Sao Paulo", "city": "Sao Paulo",
    "latitude": -23.5, "longitude": -46.6, "timezone": "America/Sao_Paulo",
    "organization": "Telefonica", "organization_name": "TELEFONICA BRASIL S.A.",
    "asn": 26599, "accuracy": 5, "area_code": "0",
})

def http_post(path, body):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Origin": BASE,
            "Referer": BASE + "/marina",
            "User-Agent": UA,
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return None, e.code, e.read().decode("utf-8", errors="replace")
    try:
        return json.loads(raw, strict=False), 200, raw
    except Exception as e:
        return None, -1, raw

def start_chat():
    return http_post(f"/api/v1/typebots/{PUBLIC_ID}/startChat", {})

def continue_chat(session_id, message):
    return http_post(f"/api/v1/sessions/{session_id}/continueChat", {"message": message})

# Collected artifacts (shared across branches)
all_messages = []       # list of (path_signature, message)
all_media = set()       # urls
all_scripts = []        # full scripts
all_inputs = []         # input definitions seen
all_pixels = set()
all_http_actions = []
branch_log = []         # list of {path: [...], steps: [...]}

def signature(messages_block):
    """Stable hash over list of typebot message ids — used to detect loops/already-seen states."""
    ids = [m.get("id", "") for m in messages_block]
    return hashlib.md5(("|".join(ids)).encode()).hexdigest()[:10]

def pick_reply_for_input(inp):
    """Return list of (label, message_to_send) to try for this input."""
    t = inp.get("type")
    opts = inp.get("options", {}) or {}
    if t == "choice input":
        items = opts.get("items", [])
        return [(it.get("content", str(i)), it.get("content", str(i))) for i, it in enumerate(items)]
    if t == "text input":
        return [("<text:test>", "teste")]
    if t == "number input":
        return [("<num:1>", "1")]
    if t == "email input":
        return [("<email>", "teste@example.com")]
    if t == "phone number input":
        return [("<phone>", "11999999999")]
    if t == "url input":
        return [("<url>", "https://example.com")]
    if t == "date input":
        return [("<date>", "2026-01-01")]
    if t == "rating input":
        # rating uses 1..max
        return [("<rate:5>", "5")]
    if t == "picture choice input":
        items = opts.get("items", [])
        return [(it.get("title", str(i)), it.get("title", str(i))) for i, it in enumerate(items)]
    # fallback: try plain text
    return [("<fallback>", "ok")]

def absorb_response(resp, path):
    """Pull out all media/scripts/pixels from a continueChat response."""
    if not resp:
        return
    for m in resp.get("messages", []) or []:
        all_messages.append((path[:], m))
        c = m.get("content")
        if isinstance(c, dict):
            for k in ("url", "image", "video", "audio"):
                v = c.get(k)
                if isinstance(v, str) and v.startswith("http"):
                    all_media.add(v)
            # embed/iframe
            if "url" in c and isinstance(c["url"], str) and c["url"].startswith("http"):
                all_media.add(c["url"])
    for act in resp.get("clientSideActions", []) or []:
        t = act.get("type")
        if t == "startPropsToInject":
            for pid in act.get("startPropsToInject", {}).get("pixelIds", []) or []:
                all_pixels.add(pid)
        elif t == "scriptToExecute":
            all_scripts.append(act.get("scriptToExecute", {}))
        elif t == "httpRequestToExecute":
            all_http_actions.append(act.get("httpRequestToExecute", {}))
        elif t == "redirect":
            all_http_actions.append({"type": "redirect", **act.get("redirect", {})})
        elif t == "wait":
            pass
    inp = resp.get("input")
    if inp:
        all_inputs.append({"path": path[:], "input": inp})

# Walker BFS over branches
MAX_STEPS_PER_BRANCH = 300
MAX_BRANCHES = 80

# A "branch" = list of (input-label) choices made. We seed with [] (linear from start).
queue = deque([[]])
seen_branches = set()

while queue and len(branch_log) < MAX_BRANCHES:
    branch_path = queue.popleft()
    key = "/".join(branch_path)
    if key in seen_branches:
        continue
    seen_branches.add(key)

    print(f"\n=== BRANCH {len(branch_log)+1}: {branch_path or ['<root>']} ===")
    start_resp, status, raw = start_chat()
    if not start_resp:
        print(f"  start failed: {status}")
        continue
    session = start_resp["sessionId"]
    # save raw start (only once)
    if not os.path.exists(os.path.join(FLOW_DIR, "00_startChat.json")):
        with open(os.path.join(FLOW_DIR, "00_startChat.json"), "w") as f:
            f.write(raw)
    absorb_response(start_resp, ["__start__"])

    # First continue: feed the geo response (geojs)
    resp, status, raw = continue_chat(session, GEO_FAKE)
    step = 1
    while resp and step <= MAX_STEPS_PER_BRANCH:
        absorb_response(resp, branch_path + [f"step{step}"])
        # save each unique step raw once
        sig = signature(resp.get("messages") or [])
        fpath = os.path.join(FLOW_DIR, f"branch_{len(branch_log):02d}_step_{step:02d}_{sig}.json")
        if not os.path.exists(fpath):
            with open(fpath, "w") as f:
                f.write(raw)
        inp = resp.get("input")
        # if there are clientSideActions with expectsDedicatedReply, we must reply with empty/data first
        needs_dedicated = any(a.get("expectsDedicatedReply") for a in (resp.get("clientSideActions") or []))
        if needs_dedicated and not inp:
            # send geo or empty payload again
            resp, status, raw = continue_chat(session, GEO_FAKE)
            step += 1
            continue
        if not inp:
            print(f"  step {step}: terminal (no input)")
            break
        replies = pick_reply_for_input(inp)
        # If branching: enqueue alternates; pick first to continue this branch
        my_index = len(branch_path) - len([p for p in branch_path if p.startswith("__")])
        # Determine which choice this branch should take at this depth
        depth_marker = f"d{step}"
        if len(replies) > 1:
            for i, (label, msg) in enumerate(replies):
                if i == 0:
                    chosen_label, chosen_msg = label, msg
                else:
                    new_branch = branch_path + [f"{depth_marker}:{label}"]
                    queue.append(new_branch)
        else:
            chosen_label, chosen_msg = replies[0]
        # If branch_path tells us a specific choice for THIS depth, honor it
        for hop in branch_path:
            if hop.startswith(f"{depth_marker}:"):
                want = hop.split(":", 1)[1]
                for label, msg in replies:
                    if label == want:
                        chosen_label, chosen_msg = label, msg
                        break
        print(f"  step {step}: input={inp.get('type')} -> reply='{chosen_label}' ({len(replies)} options)")
        resp, status, raw = continue_chat(session, chosen_msg)
        step += 1
        time.sleep(0.15)
    branch_log.append({"path": branch_path, "session": session, "steps": step - 1})

# Persist aggregates
with open(os.path.join(OUT_DIR, "all_messages.json"), "w") as f:
    json.dump([{"path": p, "message": m} for p, m in all_messages], f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT_DIR, "all_media.txt"), "w") as f:
    for u in sorted(all_media):
        f.write(u + "\n")
with open(os.path.join(OUT_DIR, "all_scripts.json"), "w") as f:
    json.dump(all_scripts, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT_DIR, "all_inputs.json"), "w") as f:
    json.dump(all_inputs, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT_DIR, "all_pixels.txt"), "w") as f:
    for p in sorted(all_pixels):
        f.write(p + "\n")
with open(os.path.join(OUT_DIR, "all_http_actions.json"), "w") as f:
    json.dump(all_http_actions, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT_DIR, "branch_log.json"), "w") as f:
    json.dump(branch_log, f, indent=2, ensure_ascii=False)

print(f"\n--- DONE ---")
print(f"Branches: {len(branch_log)}")
print(f"Messages collected: {len(all_messages)}")
print(f"Media URLs: {len(all_media)}")
print(f"Scripts: {len(all_scripts)}")
print(f"Inputs seen: {len(all_inputs)}")
print(f"Pixels: {sorted(all_pixels)}")
print(f"HTTP actions: {len(all_http_actions)}")
