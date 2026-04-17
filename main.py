import discord
from discord.ext import commands
from flask import Flask
from threading import Thread
import subprocess
import asyncio
import os

# --- 1. WEB SERVER VOOR UPTIME ---
app = Flask('')

@app.route('/')
def home():
    return "🚀 VPS Manager Bot is Online! Koppel deze URL aan UptimeRobot."

def run():
    # Werkt op zowel GitHub als Render
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.daemon = True
    t.start()

# --- 2. BOT CONFIGURATIE ---
# We halen het token nu veilig op uit de systeeminstellingen
TOKEN = os.environ.get("DISCORD_TOKEN")
OWNER_ID = 1368587384001789962

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

# --- 3. VPS FUNCTIES (TMATE) ---
async def create_vps_session():
    try:
        subprocess.run("pkill -9 tmate || true", shell=True)
        await asyncio.sleep(1)
        
        # Start tmate sessie
        subprocess.run("tmate -S /tmp/tmate.sock new-session -d 'bash'", shell=True)
        await asyncio.sleep(2)
        subprocess.run("tmate -S /tmp/tmate.sock wait-for-connection", shell=True)
        
        # Haal de web-link op
        web_link = subprocess.check_output("tmate -S /tmp/tmate.sock display -p '#{tmate_web}'", shell=True).decode('utf-8').strip()
        return web_link
    except Exception as e:
        print(f"VPS Error: {e}")
        return None

# --- 4. BOT EVENTS & COMMANDS ---
@bot.event
async def on_ready():
    print(f"--- BOT STATUS ---")
    print(f"✅ Ingelogd als: {bot.user}")
    
    # Installeer tmate (alleen op systemen met sudo rechten)
    print("📦 Systeem checken...")
    subprocess.run("sudo apt-get update && sudo apt-get install -y tmate || echo 'Tmate installatie overgeslagen'", shell=True)
    print("🚀 Bot is klaar voor gebruik!")

@bot.command()
async def vps_create(ctx, target: discord.User):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Alleen de eigenaar kan dit commando gebruiken.")

    status = await ctx.send(f"⏳ **VPS aanvragen voor {target.name}...**")
    
    web_url = await create_vps_session()
    
    if web_url:
        embed = discord.Embed(
            title="🏴‍☠️ Jouw Ubuntu VPS is klaar!",
            description="Je hebt nu toegang tot een privé terminal op GitHub resources.",
            color=0x2ecc71
        )
        embed.add_field(name="🌐 Web Terminal Link", value=f"[KLIK HIER OM TE OPENEN]({web_url})", inline=False)
        embed.set_footer(text="De VPS stopt als de bot offline gaat.")

        try:
            await target.send(embed=embed)
            await status.edit(content=f"✅ **Succes!** De link is gestuurd naar {target.mention}.")
        except:
            await status.edit(content=f"⚠️ Kon geen DM sturen naar {target.mention}. Link: {web_url}")
    else:
        await status.edit(content="❌ Er ging iets mis. Mogelijk ondersteunt de host geen tmate.")

# --- 5. START ---
if __name__ == "__main__":
    if not TOKEN:
        print("❌ FOUT: Geen DISCORD_TOKEN gevonden in de environment variables!")
    else:
        keep_alive()
        try:
            bot.run(TOKEN)
        except Exception as e:
            print(f"Startfout: {e}")