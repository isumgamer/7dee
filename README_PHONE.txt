7DEE BOT | run it in the cloud from your phone (PC can be off)

WHAT IT DOES
7d <bar or ask>     bar for bar in your style (trained on your keeps, rejects, locked bars)
7d fix: <bar>       fixes the flow, keeps your words
7d count: <bar>     syllables + stresses
7d rhyme: <word>    rhymes by how you say it
7d keep <bar>       saves a keep (it learns from it)
7d reject <bar> | why   saves a reject
7d log              shows the last 20 keeps/rejects
claude <anything>   Claude as your assistant, only you can use it
DM the bot          also goes to Claude
7d setup            builds the Seven7 Underground channels + roles (needs Manage Channels + Manage Roles)
reset               "7d reset" or "claude reset" clears that chat's memory
Reply to any bot message to keep going in the same mode.

WHAT YOU NEED
1. Bot token: Developer Portal > 7Dee > Bot > Reset Token (Message Content Intent ON).
2. Anthropic API key: console.anthropic.com > API Keys. Add a few dollars of credit (pay per use; your Claude subscription doesn't cover bots).
3. Your Discord user ID: Discord > Settings > Advanced > Developer Mode ON. Tap your profile > Copy User ID.

PUT IT ONLINE (Railway, all from phone browser)
1. github.com > New repository > name it 7dee > Private > Create.
2. Unzip 7Dee_bot.zip in the Files app. In the repo tap Add file > Upload files, pick ALL the files (bot.py, BARS_BRAIN.txt, CLAUDE_BRAIN.txt, requirements.txt, Procfile, style_log.txt). Commit.
   Never upload a .env file with real keys.
3. railway.com > log in with GitHub > New Project > Deploy from GitHub repo > pick 7dee.
4. Open the service > Variables > add:
   DISCORD_TOKEN = your token
   ANTHROPIC_API_KEY = your key
   OWNER_ID = your user ID
   BARS_FOR_EVERYONE = no   (yes = anyone in the server can use 7d, on your credits)
5. Settings > Deploy > Start Command: python bot.py
6. Deploy. Logs should say "7Dee online as 7Dee#8467". Type "7d walk in this bitch" in your server.

COST
Railway: free trial, then about $5 a month (check their pricing page).
Anthropic: pay per message, a bar request is around a cent or less.

GOOD TO KNOW
- Keeps/rejects saved with "7d keep" reset when Railway redeploys. Every so often send me "7d log" output so I add them to the real style log and brain.
- To change how it writes: edit BARS_BRAIN.txt in GitHub, Railway redeploys by itself.
- This cloud bot can't touch your PC. PC control is the other guide (CLAUDE_FROM_DISCORD_GUIDE.txt) and needs the PC on.
- Only one program can run the 7Dee token at a time. Don't also run the old START_7D.bat with it.
