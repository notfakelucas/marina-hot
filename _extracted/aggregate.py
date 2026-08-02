#!/usr/bin/env python3
"""Consolida todos os dumps do flow em arquivos finais."""
import json, os, glob, re

OUT = os.path.dirname(os.path.abspath(__file__))
FLOW = os.path.join(OUT, "flow_dumps")

files = sorted(
    glob.glob(os.path.join(FLOW, "*.json"))
)
print(f"Found {len(files)} flow dumps")

all_messages = []
all_inputs = []
all_media = set()
all_scripts = []
all_http = set()
all_pixels = set()
all_text = []  # human-readable transcript
seen_msg_ids = set()

def rich_to_text(content):
    if not isinstance(content, dict):
        return str(content)
    t = content.get("type")
    if t == "richText":
        parts = []
        def walk(node):
            if isinstance(node, list):
                for n in node:
                    walk(n)
                return
            if not isinstance(node, dict):
                return
            txt = node.get("text")
            if txt:
                parts.append(txt)
            ch = node.get("children")
            if ch:
                walk(ch)
        walk(content.get("richText", []))
        return "".join(parts)
    if "url" in content:
        return f"[MEDIA {t}] {content.get('url')}"
    if "code" in content:
        return f"[EMBED {t}] {content.get('url') or content.get('code')[:120]}"
    return json.dumps(content, ensure_ascii=False)[:200]

for fp in files:
    try:
        with open(fp) as f:
            d = json.load(f, strict=False)
    except Exception:
        continue
    for m in (d.get("messages") or []):
        mid = m.get("id")
        if mid in seen_msg_ids:
            continue
        seen_msg_ids.add(mid)
        all_messages.append(m)
        c = m.get("content")
        if isinstance(c, dict):
            for k in ("url", "image", "video", "audio"):
                v = c.get(k)
                if isinstance(v, str) and v.startswith("http"):
                    all_media.add(v)
        # human transcript line
        line = rich_to_text(c) if isinstance(c, dict) else str(c)
        all_text.append({"type": m.get("type"), "text": line, "id": mid, "from_file": os.path.basename(fp)})
    inp = d.get("input")
    if inp:
        all_inputs.append(inp)
    for act in (d.get("clientSideActions") or []):
        t = act.get("type")
        if t == "startPropsToInject":
            for pid in act.get("startPropsToInject", {}).get("pixelIds", []) or []:
                all_pixels.add(pid)
        elif t == "scriptToExecute":
            all_scripts.append(act.get("scriptToExecute", {}))
        elif t == "httpRequestToExecute":
            all_http.add(json.dumps(act.get("httpRequestToExecute", {})))
        elif t == "redirect":
            all_http.add(json.dumps({"type": "redirect", **act.get("redirect", {})}))

# de-dupe inputs by id
seen_input_ids = set()
unique_inputs = []
for i in all_inputs:
    iid = i.get("id")
    if iid in seen_input_ids:
        continue
    seen_input_ids.add(iid)
    unique_inputs.append(i)

with open(os.path.join(OUT, "all_messages.json"), "w") as f:
    json.dump(all_messages, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT, "all_inputs.json"), "w") as f:
    json.dump(unique_inputs, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT, "all_media.txt"), "w") as f:
    for u in sorted(all_media):
        f.write(u + "\n")
with open(os.path.join(OUT, "all_scripts.json"), "w") as f:
    json.dump(all_scripts, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT, "all_http_actions.json"), "w") as f:
    json.dump([json.loads(s) for s in all_http], f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT, "all_pixels.txt"), "w") as f:
    for p in sorted(all_pixels):
        f.write(p + "\n")
with open(os.path.join(OUT, "transcript.txt"), "w") as f:
    for t in all_text:
        line = t["text"].replace("\n", " ⏎ ")
        f.write(f"[{t['type']:5s}] {line}\n")

print(f"Unique messages: {len(all_messages)}")
print(f"Unique inputs:   {len(unique_inputs)}")
print(f"Media URLs:      {len(all_media)}")
print(f"Scripts:         {len(all_scripts)}")
print(f"HTTP actions:    {len(all_http)}")
print(f"Pixels:          {sorted(all_pixels)}")
