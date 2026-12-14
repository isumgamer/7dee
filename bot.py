# 7Dee | Dreyy's Discord bot (Seven7 Underground)
# Runs 24/7 in the cloud.
#   CLAUDE: "claude <anything>"  -> Claude as a personal assistant (owner only)
#   SETUP:  "7d setup"           -> builds the Seven7 Underground channels + roles (owner only)
# Owner only: "claude reset"
import os, re, collections, discord, anthropic
from dotenv import load_dotenv

load_dotenv()
DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN = os.getenv("DISCORD_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)
MODEL = os.getenv("MODEL", "claude-sonnet-5-5")
API_KEY = os.environ.pop("ANTHROPIC_API_KEY", "").strip()  # popped so the Bearer client never sends it as x-api-key
ai = anthropic.AsyncAnthropic(api_key=API_KEY or None)

def read(name):
    p = os.path.join(DIR, name)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""

memory = collections.defaultdict(lambda: collections.deque(maxlen=16))
bot_msgs = {}  # bot message id -> mode

SETUP_CALL = re.compile(r"^\s*(yo\s+)?7\s?d(ee)?\b[\s,:]*", re.I)
CLAUDE_CALL = re.compile(r"^\s*(claude|!c)\b[\s,:]*", re.I)

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Game("Seven7 Underground"))
    print(f"7Dee online as {bot.user}", flush=True)

def is_owner(user):
    return OWNER_ID and user.id == OWNER_ID

async def send(msg, text, mode):
    text = text.strip() or "(nothing came back, run it again)"
    chunks = [text[i:i + 1900] for i in range(0, len(text), 1900)]
    for c in chunks:
        sent = await msg.reply(c, mention_author=False)
        bot_msgs[sent.id] = mode
    if len(bot_msgs) > 2000:
        for k in list(bot_msgs)[:1000]:
            bot_msgs.pop(k, None)

async def ask(mode, msg, text):
    global ai
    key_mem = (mode, msg.channel.id, msg.author.id)
    memory[key_mem].append({"role": "user", "content": text})
    system = read("CLAUDE_BRAIN.txt")
    async with msg.channel.typing():
        try:
            r = await ai.messages.create(model=MODEL, max_tokens=8000, output_config={"effort": "medium"},
                                         system=system, messages=list(memory[key_mem]))
            out = "".join(b.text for b in r.content if b.type == "text")
        except anthropic.AuthenticationError as first:
            try:  # some newer keys only work as a Bearer token
                alt = anthropic.AsyncAnthropic(auth_token=API_KEY)
                r = await alt.messages.create(model=MODEL, max_tokens=8000, output_config={"effort": "medium"},
                                              system=system, messages=list(memory[key_mem]))
                ai = alt
                out = "".join(b.text for b in r.content if b.type == "text")
            except Exception as e:
                print("AI error:", first, "| bearer:", e, flush=True)
                memory[key_mem].pop()
                await msg.reply(f"glitched: API key rejected both ways: {getattr(e, 'message', str(e))[:150]}", mention_author=False)
                return
        except Exception as e:
            print("AI error:", e, flush=True)
            memory[key_mem].pop()
            why = str(e).lower()
            if isinstance(e, anthropic.AuthenticationError) or not API_KEY:
                msg_txt = getattr(e, "message", str(e))[:180]
                note = "API key rejected: " + msg_txt
            elif "credit" in why or "billing" in why:
                note = "out of API credits (console.anthropic.com > Billing)"
            elif isinstance(e, anthropic.NotFoundError) or "model" in why:
                note = "model name not found (Railway > Variables > MODEL)"
            elif isinstance(e, anthropic.RateLimitError):
                note = "rate limited, wait a minute"
            else:
                note = type(e).__name__
            await msg.reply(f"glitched: {note}", mention_author=False)
            return
    memory[key_mem].append({"role": "assistant", "content": out})
    await send(msg, out, mode)

RULES_TEXT = """**SEVEN7 UNDERGROUND // WEEKLY BALLOT**
7 sins, 77 hearts broken.

**How it works**
Mon to Thu: drop ONE track in #submit-frequency (link or mp3 + title + producer).
Fri: the 7D Council picks the top tracks.
Sat to Sun: vote in #weekly-ballot.
Sun 8 PM: voting closes. Winner gets uploaded to the Seven7 Underground SoundCloud.

**Rules**
1. One submission a week. Mixed, decent quality.
2. Credit the producer. Beat must be yours or leased.
3. No self votes or alt accounts or you're out.
4. Winner agrees Seven7 Underground can post the song. You keep ownership."""

SINS = ["Wrath", "Envy", "Lust", "Greed", "Sloth", "Gluttony", "Pride"]

async def setup_server(msg):
    g = msg.guild
    if g is None:
        await msg.reply("run this in the server, not DMs"); return
    me = g.me
    if not (me.guild_permissions.manage_channels and me.guild_permissions.manage_roles):
        await msg.reply("I need Manage Channels + Manage Roles. Server Settings > Roles > 7Dee > turn both on, then run 7d setup again."); return
    made = []
    roles = {r.name: r for r in g.roles}
    async def role(name, color=None, hoist=False):
        if name in roles: return roles[name]
        r = await g.create_role(name=name, colour=discord.Colour(color) if color else discord.Colour.default(), hoist=hoist, mentionable=(name == "Frequency"), reason="Seven7 Underground setup")
        roles[name] = r; made.append(f"role {name}"); return r
    council = await role("7D Council", 0xB3121B, hoist=True)
    for s in SINS: await role(s, 0x777777)
    freq = await role("Frequency")
    try:
        owner = g.get_member(msg.author.id) or await g.fetch_member(msg.author.id)
        if council not in owner.roles: await owner.add_roles(council, reason="owner is council")
    except Exception as e:
        print("role add failed:", e, flush=True)

    cat = discord.utils.get(g.categories, name="SEVEN7 // BROADCAST")
    if cat is None:
        cat = await g.create_category("SEVEN7 // BROADCAST", reason="Seven7 Underground setup"); made.append("category")
    every = g.default_role
    read_only = {every: discord.PermissionOverwrite(send_messages=False, add_reactions=True),
                 council: discord.PermissionOverwrite(send_messages=True), me: discord.PermissionOverwrite(send_messages=True)}
    private = {every: discord.PermissionOverwrite(view_channel=False),
               council: discord.PermissionOverwrite(view_channel=True), me: discord.PermissionOverwrite(view_channel=True)}
    plan = [("rules", read_only, 0, "how Seven7 Underground works"),
            ("submit-frequency", {}, 21600, "one track a week: link or mp3 + title + producer"),
            ("7d-listening-room", private, 0, "council only: pick the week's nominees"),
            ("weekly-ballot", read_only, 0, "vote Sat to Sun, closes Sun 8 PM"),
            ("77-drops", read_only, 0, "winners live on SoundCloud")]
    for name, ow, slow, topic in plan:
        ch = discord.utils.get(cat.text_channels, name=name)
        if ch is None:
            ch = await g.create_text_channel(name, category=cat, overwrites=ow, slowmode_delay=slow, topic=topic, reason="Seven7 Underground setup")
            made.append(f"#{name}")
            if name == "rules":
                await ch.send(RULES_TEXT)
    await msg.reply("Seven7 Underground setup done. made: " + (", ".join(made) if made else "nothing new, it was already set up") +
                    "\nslowmode on #submit-frequency is 6h (Discord max). Turn Manage Roles back off for 7Dee if you want.", mention_author=False)

@bot.event
async def on_message(msg):
    if msg.author.bot:
        return
    content = msg.content.strip()
    low = content.lower()
    if not is_owner(msg.author):
        return
    if SETUP_CALL.match(msg.content) and SETUP_CALL.sub("", msg.content, count=1).strip().lower() == "setup":
        try:
            await setup_server(msg)
        except Exception as e:
            print("setup error:", e, flush=True)
            await msg.reply(f"setup hit an error: {e}", mention_author=False)
        return
    mode = None
    if CLAUDE_CALL.match(msg.content):
        mode, content = "claude", CLAUDE_CALL.sub("", msg.content, count=1).strip()
    elif msg.reference and msg.reference.message_id in bot_msgs:
        mode, content = "claude", msg.content.replace(f"<@{bot.user.id}>", "").strip()
    elif bot.user in msg.mentions:
        mode, content = "claude", msg.content.replace(f"<@{bot.user.id}>", "").strip()
    elif isinstance(msg.channel, discord.DMChannel):
        mode = "claude"
    if not mode:
        return
    if content.lower() == "reset":
        memory[(mode, msg.channel.id, msg.author.id)].clear()
        await msg.reply("clean slate.", mention_author=False)
        return
    if not content:
        await msg.reply("what do you need", mention_author=False)
        return
    await ask(mode, msg, content)

bot.run(TOKEN)
