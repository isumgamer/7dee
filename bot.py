# 7Dee | Dreyy's Discord bot (77hxrtz)
# Two modes, runs 24/7 in the cloud (no PC needed):
#   BARS:   "7d <your bar or ask>"  -> bar for bar writing in Dreyy's style
#   CLAUDE: "claude <anything>"     -> Claude as a personal assistant (owner only)
# Owner only: "7d keep <bar>", "7d reject <bar> | why", "7d log", "7d reset", "claude reset"
import os, re, collections, datetime, discord, anthropic
from dotenv import load_dotenv

load_dotenv()
DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN = os.getenv("DISCORD_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)
MODEL = os.getenv("MODEL", "claude-sonnet-5-5")
BARS_FOR_EVERYONE = os.getenv("BARS_FOR_EVERYONE", "no").lower() in ("yes", "true", "1")
ai = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def read(name):
    p = os.path.join(DIR, name)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""

LOG = os.path.join(DIR, "style_log.txt")

def bars_system():
    log = read("style_log.txt").strip().splitlines()[-80:]
    extra = "\n\nNEW KEEPS AND REJECTS FROM DREYY (newest last, follow them):\n" + "\n".join(log) if log else ""
    return read("BARS_BRAIN.txt") + extra

memory = collections.defaultdict(lambda: collections.deque(maxlen=16))
bot_msgs = {}  # bot message id -> mode, so replying to the bot keeps the same mode

BARS_CALL = re.compile(r"^\s*(yo\s+)?7\s?d(ee)?\b[\s,:]*", re.I)
CLAUDE_CALL = re.compile(r"^\s*(claude|!c)\b[\s,:]*", re.I)

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Game("777 | 7d <bar>"))
    print(f"7Dee online as {bot.user}")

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
    key = (mode, msg.channel.id, msg.author.id)
    memory[key].append({"role": "user", "content": text})
    system = bars_system() if mode == "bars" else read("CLAUDE_BRAIN.txt")
    async with msg.channel.typing():
        try:
            r = await ai.messages.create(model=MODEL, max_tokens=1500 if mode == "claude" else 700,
                                         system=system, messages=list(memory[key]))
            out = "".join(b.text for b in r.content if b.type == "text")
        except Exception as e:
            print("AI error:", e)
            memory[key].pop()
            await msg.reply("glitched, run it back in a sec", mention_author=False)
            return
    memory[key].append({"role": "assistant", "content": out})
    await send(msg, out, mode)

def log_line(kind, text):
    stamp = datetime.date.today().isoformat()
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{stamp} | {kind} | {text}\n")

@bot.event
async def on_message(msg):
    if msg.author.bot:
        return
    content = msg.content.replace(f"<@{bot.user.id}>", "").strip()
    mode = None
    if BARS_CALL.match(msg.content):
        mode, content = "bars", BARS_CALL.sub("", msg.content, count=1).strip()
    elif CLAUDE_CALL.match(msg.content):
        mode, content = "claude", CLAUDE_CALL.sub("", msg.content, count=1).strip()
    elif msg.reference and msg.reference.message_id in bot_msgs:
        mode = bot_msgs[msg.reference.message_id]
    elif bot.user in msg.mentions:
        mode = "bars"
    elif isinstance(msg.channel, discord.DMChannel) and is_owner(msg.author):
        mode = "claude"
    if not mode:
        return

    # who can use what
    if mode == "claude" and not is_owner(msg.author):
        return
    if mode == "bars" and not (BARS_FOR_EVERYONE or is_owner(msg.author)):
        return

    low = content.lower()
    if low == "reset":
        memory[(mode, msg.channel.id, msg.author.id)].clear()
        await msg.reply("clean slate.", mention_author=False)
        return
    if mode == "bars" and is_owner(msg.author):
        if low.startswith("keep "):
            log_line("KEEP", content[5:].strip()); await msg.add_reaction("✅"); return
        if low.startswith("reject "):
            log_line("REJECT", content[7:].strip()); await msg.add_reaction("❌"); return
        if low == "log":
            lines = read("style_log.txt").strip().splitlines()[-20:]
            await send(msg, "\n".join(lines) or "log is empty", "bars"); return
    if not content:
        await msg.reply("drop the bar or tell me what you need", mention_author=False)
        return
    await ask(mode, msg, content)

bot.run(TOKEN)
