#!/usr/bin/env python3
"""Server admin for the 7Dee bot account, from the command line (Claude runs this).
Needs env DISCORD_BOT_TOKEN. Guild id: env GUILD_ID or auto (the bot's only server).
Examples:
  discord_admin.py channels
  discord_admin.py roles
  discord_admin.py send <channel_id|name> "text"            (add --file path.gif to attach)
  discord_admin.py mkchannel <name> [--category <name>] [--topic "..."] [--voice]
  discord_admin.py rename-channel <channel_id|name> <new_name>
  discord_admin.py topic <channel_id|name> "new topic"
  discord_admin.py mkcategory <name>
  discord_admin.py mkrole <name> [--color FF0000] [--hoist]
  discord_admin.py server-name "name" | server-icon path.png | server-banner path.png
  discord_admin.py pin <channel_id|name> <message_id>
  discord_admin.py delete-channel <channel_id|name> --yes      (destructive, needs --yes)
"""
import os, sys, json, base64, mimetypes, uuid, urllib.request, urllib.error
API = "https://discord.com/api/v10"
TOKEN = os.environ.get("DISCORD_BOT_TOKEN") or os.environ.get("DISCORD_TOKEN")
if not TOKEN: sys.exit("set DISCORD_BOT_TOKEN")
H = {"Authorization": f"Bot {TOKEN}", "User-Agent": "DiscordBot (7dee-admin, 1.0)"}

def call(method, path, body=None, files=None):
    h = dict(H); data = None
    if files:
        b = uuid.uuid4().hex; parts = []
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json\r\n\r\n{json.dumps(body or {})}\r\n'.encode())
        for i, p in enumerate(files):
            ct = mimetypes.guess_type(p)[0] or "application/octet-stream"
            parts.append(f'--{b}\r\nContent-Disposition: form-data; name="files[{i}]"; filename="{os.path.basename(p)}"\r\nContent-Type: {ct}\r\n\r\n'.encode() + open(p, "rb").read() + b"\r\n")
        parts.append(f"--{b}--\r\n".encode()); data = b"".join(parts); h["Content-Type"] = f"multipart/form-data; boundary={b}"
    elif body is not None:
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            t = r.read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"Discord error {e.code}: {e.read().decode()[:400]}")

def guild():
    g = os.environ.get("GUILD_ID")
    if g: return g
    gs = call("GET", "/users/@me/guilds")
    if len(gs) != 1: sys.exit("set GUILD_ID, bot is in: " + ", ".join(f"{x['name']}={x['id']}" for x in gs))
    return gs[0]["id"]

def chans(): return call("GET", f"/guilds/{guild()}/channels")
def find(x):
    if x.isdigit(): return x
    m = [c for c in chans() if c["name"] == x.lower().strip("#")]
    if not m: sys.exit(f"no channel named {x}")
    return m[0]["id"]
def img(path):
    return f"data:{mimetypes.guess_type(path)[0] or 'image/png'};base64," + base64.b64encode(open(path, "rb").read()).decode()
def opt(args, flag, default=None):
    return args[args.index(flag) + 1] if flag in args else default

def main(a):
    if not a: print(__doc__); return
    c, r = a[0], a[1:]; G = guild()
    if c == "channels":
        for x in sorted(chans(), key=lambda x: (x.get("parent_id") or x["id"], x["position"])): print(x["id"], x["type"], x["name"])
    elif c == "roles":
        for x in call("GET", f"/guilds/{G}/roles"): print(x["id"], x["name"])
    elif c == "send":
        f = opt(r, "--file"); print(call("POST", f"/channels/{find(r[0])}/messages", {"content": r[1]} if len(r) > 1 and r[1] != "--file" else {}, [f] if f else None).get("id"))
    elif c == "mkchannel":
        body = {"name": r[0], "type": 2 if "--voice" in r else 0}
        if opt(r, "--topic"): body["topic"] = opt(r, "--topic")
        if opt(r, "--category"): body["parent_id"] = find(opt(r, "--category"))
        print(call("POST", f"/guilds/{G}/channels", body)["id"])
    elif c == "mkcategory": print(call("POST", f"/guilds/{G}/channels", {"name": r[0], "type": 4})["id"])
    elif c == "rename-channel": call("PATCH", f"/channels/{find(r[0])}", {"name": r[1]}); print("ok")
    elif c == "topic": call("PATCH", f"/channels/{find(r[0])}", {"topic": r[1]}); print("ok")
    elif c == "mkrole":
        body = {"name": r[0], "hoist": "--hoist" in r}
        if opt(r, "--color"): body["color"] = int(opt(r, "--color"), 16)
        print(call("POST", f"/guilds/{G}/roles", body)["id"])
    elif c == "server-name": call("PATCH", f"/guilds/{G}", {"name": r[0]}); print("ok")
    elif c == "server-icon": call("PATCH", f"/guilds/{G}", {"icon": img(r[0])}); print("ok")
    elif c == "server-banner": call("PATCH", f"/guilds/{G}", {"banner": img(r[0])}); print("ok (needs boost level 2)")
    elif c == "pin": call("PUT", f"/channels/{find(r[0])}/pins/{r[1]}"); print("ok")
    elif c == "delete-channel":
        if "--yes" not in r: sys.exit("destructive: add --yes")
        call("DELETE", f"/channels/{find(r[0])}"); print("deleted")
    else: print(__doc__)
main(sys.argv[1:])
