import discord
from discord.ext import commands, tasks
import json, os, random, asyncio
from datetime import datetime, timedelta

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

TOKEN = "wverwijderd"
MC_SERVER_IP = "prospelers.falixsrv.me"
BEDROCK_POORT = 21164
LIVE = False
LIVE_DATUM = "01-01-2030"
LOG_KANAAL_ID = 0
DAILY_MIN = 100
DAILY_MAX = 250
XP_MIN = 5
XP_MAX = 15
XP_BOOST_WEEKEND = True
AUTO_ROL_LEVELS = {5: "Pro", 10: "Legende", 20: "👑 God"}
SCHEELDWOORDEN = ["kanker", "kut", "klote", "lul", "tyfus", "tering", "hoer", "slet", "fuck", "shit", "bitch", "neger", "mongool"]
TEST_MODUS = True
TEAM_MAX_LEDEN = 5
TEAM_CATEGORIE_NAAM = "👥 TEAMS"

def load_bestand(naam):
    if os.path.exists(naam):
        try:
            with open(naam, "r") as f: return json.load(f)
        except: return {}
    return {}
def save_bestand(naam, data):
    with open(naam, "w") as f: json.dump(data, f)

levels_data = load_bestand("levels.json")
coins_data = load_bestand("coins.json")
warns_data = load_bestand("warns.json")
verjaardagen = load_bestand("verjaardagen.json")
teams_data = load_bestand("teams.json")
scheld_teller = {}
laatste_berichten = {}

def get_level(xp):
    level = 0; nodig = 100
    while xp >= nodig:
        level += 1; xp -= nodig; nodig = int(nodig * 1.5)
    return level
def get_coins(uid): return coins_data.get(str(uid), 0)
def add_coins(uid, aantal):
    coins_data[str(uid)] = get_coins(uid) + aantal
    save_bestand("coins.json", coins_data)

async def log_bericht(guild, tekst):
    if LOG_KANAAL_ID == 0: return
    kanaal = guild.get_channel(LOG_KANAAL_ID)
    if kanaal: await kanaal.send(f"📝 {tekst}")

async def geef_auto_warn(member, reden):
    uid = str(member.id)
    if uid not in warns_data: warns_data[uid] = []
    warns_data[uid].append({"reden": reden, "door": "AutoMod", "datum": str(datetime.now())})
    save_bestand("warns.json", warns_data)
    return len(warns_data[uid])

async def is_spam(user_id):
    nu = datetime.now()
    if user_id not in laatste_berichten: laatste_berichten[user_id] = []
    laatste_berichten[user_id] = [t for t in laatste_berichten[user_id] if (nu - t).total_seconds() < 5]
    laatste_berichten[user_id].append(nu)
    return len(laatste_berichten[user_id]) > 5

def vind_team_van_user(user_id):
    for naam, data in teams_data.items():
        if str(user_id) in data["leden"]:
            return naam, data
    return None, None

async def maak_team_kanalen(guild, team_naam, leider):
    categorie = discord.utils.get(guild.categories, name=TEAM_CATEGORIE_NAAM)
    if not categorie:
        categorie = await guild.create_category(TEAM_CATEGORIE_NAAM)
    rol = await guild.create_role(name=f"💎 {team_naam}", mentionable=True)
    await leider.add_roles(rol)
    staff_rol = discord.utils.get(guild.roles, name="Staff") or discord.utils.get(guild.roles, name="Admin") or discord.utils.get(guild.roles, name="Moderator")
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        rol: discord.PermissionOverwrite(view_channel=True, send_messages=True, connect=True, speak=True),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
    }
    if staff_rol:
        overwrites[staff_rol] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
    tekst_kanaal = await guild.create_text_channel(name=f"💎-{team_naam.lower().replace(' ', '-')}", category=categorie, overwrites=overwrites)
    voice_kanaal = await guild.create_voice_channel(name=f"🔊 {team_naam}", category=categorie, overwrites=overwrites)
    return rol, tekst_kanaal, voice_kanaal
   		 @tasks.loop(minutes=30)
		async def schoonmaken():
    for kanaal in bot.get_all_channels():
        if kanaal.name == "minecraft-chat":
            try:
                await kanaal.purge(limit=100)
                print("minecraft-chat schoongemaakt!")
            except:
                print("Kon niet verwijderen, check permissies")
@bot.event
async def on_ready():
    print(f"Online als {bot.user} - LIVE: {LIVE}")
    try: await bot.tree.sync()
    except Exception as e: print(e)
    check_verjaardag.start()
    update_status.start()
    countdown_loop.start()
    schoonmaken.start()
    

@tasks.loop(minutes=5)
async def update_status():
    if LIVE:
        await bot.change_presence(activity=discord.Game(name="🟢 LIVE! ProspelersSMP | /help"))
    else:
        await bot.change_presence(activity=discord.Game(name="⏳ Binnenkort LIVE! | /countdown"))

@tasks.loop(hours=24)
async def countdown_loop():
    if LIVE: return
    try:
        doel = datetime.strptime(LIVE_DATUM, "%d-%m-%Y")
        dagen = (doel - datetime.now()).days
        if dagen < 0: return
        for guild in bot.guilds:
            kanaal = discord.utils.get(guild.channels, name="algemeen") or (guild.text_channels[0] if guild.text_channels else None)
            if kanaal:
                if dagen == 0: await kanaal.send("🔥🔥 **VANDAAG IS HET ZOVER! ProspelersSMP GAAT LIVE!** 🔥🔥")
                elif dagen == 1: await kanaal.send("⏳ **Nog 1 dag! MORGEN gaat ProspelersSMP LIVE!** 😱")
                else: await kanaal.send(f"⏳ **Nog {dagen} dagen tot ProspelersSMP LIVE gaat!** 🎉")
    except: pass

@tasks.loop(hours=24)
async def check_verjaardag():
    vandaag = datetime.now().strftime("%d-%m")
    for guild in bot.guilds:
        kanaal = discord.utils.get(guild.channels, name="algemeen") or (guild.text_channels[0] if guild.text_channels else None)
        if not kanaal: continue
        for uid, datum in verjaardagen.items():
            if datum == vandaag:
                lid = guild.get_member(int(uid))
                if lid: await kanaal.send(f"🎂🎉 **GEFELICITEERD {lid.mention}!** Het is vandaag je verjaardag! 🥳")

@bot.event
async def on_message(message):
    if message.author.bot: return
    if not message.author.guild_permissions.manage_messages:
        tekst = message.content.lower()
        for woord in SCHEELDWOORDEN:
            if woord in tekst:
                await message.delete()
                await message.channel.send(f"{message.author.mention} Let op je taalgebruik! 😅", delete_after=5)
                await log_bericht(message.guild, f"🤬 {message.author.name} zei een scheldwoord")
                uid = str(message.author.id)
                scheld_teller[uid] = scheld_teller.get(uid, 0) + 1
                if scheld_teller[uid] >= 3:
                    scheld_teller[uid] = 0
                    aantal = await geef_auto_warn(message.author, "3x schelden (AutoMod)")
                    await message.channel.send(f"⚠️ {message.author.mention} heeft auto warn! ({aantal}/3)")
                    if aantal >= 3:
                        await message.author.ban(reason="3 warns = auto ban")
                        await message.channel.send(f"🔨 {message.author.mention} gebanned (3 warns)!")
                return
        if "discord.gg/" in tekst or "discord.com/invite" in tekst:
            await message.delete(); await message.channel.send(f"{message.author.mention} Geen andere servers promoten!", delete_after=5); return
        if "free nitro" in tekst or "gratis nitro" in tekst or "steam gift" in tekst:
            await message.delete(); await message.channel.send(f"{message.author.mention} Scam link verwijderd!", delete_after=5); return
        if len(message.content) > 10 and sum(1 for c in message.content if c.isupper()) / len(message.content) > 0.8:
            await message.delete(); await message.channel.send(f"{message.author.mention} Rustig met CAPS 😅", delete_after=5); return
        if await is_spam(message.author.id):
            await message.delete(); await message.channel.send(f"{message.author.mention} Stop met spammen!", delete_after=5); return
    uid = str(message.author.id)
    if uid not in levels_data: levels_data[uid] = 0
    oude = get_level(levels_data[uid])
    xp_krijgen = random.randint(XP_MIN, XP_MAX)
    if XP_BOOST_WEEKEND and datetime.now().weekday() >= 5: xp_krijgen *= 2
    levels_data[uid] += xp_krijgen
    save_bestand("levels.json", levels_data)
    nieuw_level = get_level(levels_data[uid])
    if nieuw_level > oude:
        await message.channel.send(f"🎉 GG {message.author.mention}! Je bent nu **Level {nieuw_level}**!")
        if nieuw_level in AUTO_ROL_LEVELS:
            rol_naam = AUTO_ROL_LEVELS[nieuw_level]
            rol = discord.utils.get(message.guild.roles, name=rol_naam)
            if rol:
                await message.author.add_roles(rol)
                await message.channel.send(f"🏆 {message.author.mention} heeft rol **{rol_naam}** gekregen!")
    await bot.process_commands(message)

@bot.event
async def on_member_join(member):
    await log_bericht(member.guild, f"👋 {member.mention} is gejoined!")
    if LIVE:
        welkom = f"Welkom bij ProspelersSMP! 🎉 We zijn LIVE! Typ /help!\n\n💻 JAVA: {MC_SERVER_IP}\n📱 BEDROCK: {MC_SERVER_IP} Poort: {BEDROCK_POORT}"
    else:
        welkom = f"Welkom bij ProspelersSMP! 👋 We zijn nog aan het TESTEN, nog niet live! Typ /countdown om te zien wanneer we live gaan!"
    try: await member.send(welkom)
    except: pass
    kanaal = discord.utils.get(member.guild.channels, name="welkom")
    if kanaal:
        if LIVE: await kanaal.send(f"Welkom {member.mention} bij **ProspelersSMP**! 🎉 Typ /help!")
        else: await kanaal.send(f"Welkom {member.mention}! 👋 We zijn nog aan het testen! Typ /countdown!")

@bot.tree.command(name="help", description="Zie alle commands")
async def help_cmd(interaction: discord.Interaction):
    tekst = """**🎮 MINECRAFT** /mc-status /whitelist /stats /seed /countdown
**👥 TEAM** /team
**⭐ LEVEL & COINS** /level /leaderboard /balance /daily /coinflip /slots /steal /shop /koop /give /work /beg /lottery /rich
**🎉 FUN** /8ball /meme /giveaway /event /vraag /verjaardag /ship /roast /compliment /rps /guess /poll /would-you-rather
**🛡️ STAFF** /kick /ban /unban /mute /unmute /clear /warn /warnings /lock /unlock /suggest /report
**🎫 TICKET** /ticket"""
    await interaction.response.send_message(embed=discord.Embed(title="📚 ProspelersSMP Bot", description=tekst, color=0x00FF00))

@bot.tree.command(name="team", description="Team commands: create, join, leave, info, list, kick, delete")
async def team(interaction: discord.Interaction, actie: str, naam: str = None, member: discord.Member = None):
    guild = interaction.guild
    user = interaction.user
    actie = actie.lower()
    if actie == "create":
        if not naam:
            await interaction.response.send_message("❌ Gebruik: `/team create [team-naam]` Bijv. `/team create De Diamanten`", ephemeral=True); return
        if len(naam) > 20:
            await interaction.response.send_message("❌ Team naam te lang! Max 20 letters.", ephemeral=True); return
        bestaande_naam, _ = vind_team_van_user(user.id)
        if bestaande_naam:
            await interaction.response.send_message(f"❌ Je zit al in team **{bestaande_naam}**! Verlaat eerst je team met `/team leave`", ephemeral=True); return
        if naam.lower() in [t.lower() for t in teams_data.keys()]:
            await interaction.response.send_message(f"❌ Team **{naam}** bestaat al! Kies een andere naam.", ephemeral=True); return
        await interaction.response.defer()
        rol, tekst_kanaal, voice_kanaal = await maak_team_kanalen(guild, naam, user)
        teams_data[naam] = {"leider": str(user.id), "leden": [str(user.id)], "rol_id": rol.id, "tekst_kanaal_id": tekst_kanaal.id, "voice_kanaal_id": voice_kanaal.id, "gemaakt_op": str(datetime.now()), "punten": 0}
        save_bestand("teams.json", teams_data)
        embed = discord.Embed(title=f"👥 Team {naam} Gemaakt!", description=f"**Leider:** {user.mention}\n**Leden:** 1/{TEAM_MAX_LEDEN}\n**Rol:** {rol.mention}\n**Kanaal:** {tekst_kanaal.mention}\n**Voice:** {voice_kanaal.mention}\n\n🔒 Alleen jullie team + Staff kunnen dit zien!\nNodig je vrienden uit met `/team join {naam}`", color=0x00FF00)
        await interaction.followup.send(embed=embed)
        await tekst_kanaal.send(f"🎉 Welkom in **Team {naam}**! {user.mention} is de leider! Nodig je vrienden uit!")
        await log_bericht(guild, f"👥 {user.name} heeft team {naam} gemaakt!")
        return
    if actie == "join":
        if not naam:
            await interaction.response.send_message("❌ Gebruik: `/team join [team-naam]`", ephemeral=True); return
        echt_naam = None
        for t in teams_data.keys():
            if t.lower() == naam.lower(): echt_naam = t; break
        if not echt_naam:
            await interaction.response.send_message(f"❌ Team **{naam}** bestaat niet! Zie alle teams met `/team list`", ephemeral=True); return
        mijn_team, _ = vind_team_van_user(user.id)
        if mijn_team:
            await interaction.response.send_message(f"❌ Je zit al in team **{mijn_team}**! Doe eerst `/team leave`", ephemeral=True); return
        data = teams_data[echt_naam]
        if len(data["leden"]) >= TEAM_MAX_LEDEN:
            await interaction.response.send_message(f"❌ Team **{echt_naam}** is vol! ({TEAM_MAX_LEDEN}/{TEAM_MAX_LEDEN})", ephemeral=True); return
        data["leden"].append(str(user.id))
        save_bestand("teams.json", teams_data)
        rol = guild.get_role(data["rol_id"])
        if rol: await user.add_roles(rol)
        kanaal = guild.get_channel(data["tekst_kanaal_id"])
        await interaction.response.send_message(f"✅ Je bent gejoined bij **Team {echt_naam}**! Ga naar {kanaal.mention if kanaal else 'je team kanaal'} 🎉")
        if kanaal: await kanaal.send(f"🎉 {user.mention} is gejoined! Welkom! ({len(data['leden'])}/{TEAM_MAX_LEDEN})")
        return
    if actie == "leave":
        mijn_team, data = vind_team_van_user(user.id)
        if not mijn_team:
            await interaction.response.send_message("❌ Je zit in geen team!", ephemeral=True); return
        if str(user.id) == data["leider"]:
            await interaction.response.send_message(f"❌ Jij bent de leider! Je kan niet leaven. Geef leiderschap door met `/team transfer` of delete je team met `/team delete`", ephemeral=True); return
        data["leden"].remove(str(user.id))
        save_bestand("teams.json", teams_data)
        rol = guild.get_role(data["rol_id"])
        if rol: await user.remove_roles(rol)
        await interaction.response.send_message(f"👋 Je hebt team **{mijn_team}** verlaten.")
        kanaal = guild.get_channel(data["tekst_kanaal_id"])
        if kanaal: await kanaal.send(f"👋 {user.mention} heeft het team verlaten. ({len(data['leden'])}/{TEAM_MAX_LEDEN})")
        return
    if actie == "info":
        zoek = naam if naam else None
        if zoek:
            echt_naam = None
            for t in teams_data.keys():
                if t.lower() == zoek.lower(): echt_naam = t; break
            if not echt_naam:
                await interaction.response.send_message(f"❌ Team **{zoek}** niet gevonden!", ephemeral=True); return
            data = teams_data[echt_naam]; team_naam = echt_naam
        else:
            team_naam, data = vind_team_van_user(user.id)
            if not team_naam:
                await interaction.response.send_message("❌ Je zit in geen team! Maak er een met `/team create [naam]` of join met `/team join [naam]`", ephemeral=True); return
        leden_tekst = ""
        for uid in data["leden"]:
            lid = guild.get_member(int(uid))
            kroon = "👑 " if uid == data["leider"] else "• "
            leden_tekst += f"{kroon}{lid.mention if lid else 'Onbekend'}\n"
        leider = guild.get_member(int(data["leider"]))
        kanaal = guild.get_channel(data["tekst_kanaal_id"])
        embed = discord.Embed(title=f"👥 Team {team_naam}", description=f"**👑 Leider:** {leider.mention if leider else 'Onbekend'}\n**👥 Leden:** {len(data['leden'])}/{TEAM_MAX_LEDEN}\n**⭐ Punten:** {data.get('punten', 0)}\n**📅 Gemaakt:** {data.get('gemaakt_op', 'Onbekend')[:10]}\n\n**Leden:**\n{leden_tekst}\n**Kanaal:** {kanaal.mention if kanaal else 'Onbekend'}\n🔒 Alleen team + Staff kunnen dit zien!", color=0x3498DB)
        await interaction.response.send_message(embed=embed)
        return
    if actie == "list":
        if not teams_data:
            await interaction.response.send_message("😢 Er zijn nog geen teams! Maak de eerste met `/team create [naam]`", ephemeral=True); return
        tekst = ""
        for t_naam, data in teams_data.items():
            leider = guild.get_member(int(data["leider"]))
            tekst += f"**👥 {t_naam}** - {len(data['leden'])}/{TEAM_MAX_LEDEN} leden - Leider: {leider.name if leider else 'Onbekend'} - ⭐ {data.get('punten',0)} punten\n"
        await interaction.response.send_message(embed=discord.Embed(title="👥 Alle Teams", description=tekst, color=0x00FF00))
        return
    if actie == "kick":
        if not member:
            await interaction.response.send_message("❌ Gebruik: `/team kick [naam] [@persoon]`", ephemeral=True); return
        mijn_team, data = vind_team_van_user(user.id)
        if not mijn_team:
            await interaction.response.send_message("❌ Je zit in geen team!", ephemeral=True); return
        if str(user.id) != data["leider"]:
            await interaction.response.send_message("❌ Alleen de leider kan kicken!", ephemeral=True); return
        if str(member.id) not in data["leden"]:
            await interaction.response.send_message(f"❌ {member.mention} zit niet in jouw team!", ephemeral=True); return
        if str(member.id) == data["leider"]:
            await interaction.response.send_message("❌ Je kan jezelf niet kicken!", ephemeral=True); return
        data["leden"].remove(str(member.id))
        save_bestand("teams.json", teams_data)
        rol = guild.get_role(data["rol_id"])
        if rol: await member.remove_roles(rol)
        await interaction.response.send_message(f"👢 {member.mention} is gekickt uit team **{mijn_team}**!")
        kanaal = guild.get_channel(data["tekst_kanaal_id"])
        if kanaal: await kanaal.send(f"👢 {member.mention} is gekickt door de leider.")
        return
    if actie == "transfer":
        if not member:
            await interaction.response.send_message("❌ Gebruik: `/team transfer [@nieuwe-leider]`", ephemeral=True); return
        mijn_team, data = vind_team_van_user(user.id)
        if not mijn_team:
            await interaction.response.send_message("❌ Je zit in geen team!", ephemeral=True); return
        if str(user.id) != data["leider"]:
            await interaction.response.send_message("❌ Alleen de leider kan leiderschap doorgeven!", ephemeral=True); return
        if str(member.id) not in data["leden"]:
            await interaction.response.send_message("❌ Die persoon zit niet in jouw team!", ephemeral=True); return
        data["leider"] = str(member.id)
        save_bestand("teams.json", teams_data)
        await interaction.response.send_message(f"👑 {member.mention} is nu de nieuwe leider van **{mijn_team}**!")
        return
    if actie == "delete":
        mijn_team, data = vind_team_van_user(user.id)
        if not mijn_team:
            await interaction.response.send_message("❌ Je zit in geen team!", ephemeral=True); return
        if str(user.id) != data["leider"] and not user.guild_permissions.manage_channels:
            await interaction.response.send_message("❌ Alleen de leider (of staff) kan een team deleten!", ephemeral=True); return
        rol = guild.get_role(data["rol_id"])
        if rol:
            try: await rol.delete()
            except: pass
        for kanaal_id in [data.get("tekst_kanaal_id"), data.get("voice_kanaal_id")]:
            kanaal = guild.get_channel(kanaal_id) if kanaal_id else None
            if kanaal:
                try: await kanaal.delete()
                except: pass
        del teams_data[mijn_team]
        save_bestand("teams.json", teams_data)
        await interaction.response.send_message(f"🗑️ Team **{mijn_team}** is verwijderd!")
        await log_bericht(guild, f"🗑️ Team {mijn_team} verwijderd door {user.name}")
        return
    await interaction.response.send_message("❌ Onbekende actie! Gebruik: `create`, `join`, `leave`, `info`, `list`, `kick`, `transfer`, `delete`\nVoorbeeld: `/team create De Diamanten`", ephemeral=True)

@bot.tree.command(name="countdown", description="Hoe lang tot we live gaan?")
async def countdown(interaction: discord.Interaction):
    if LIVE:
        await interaction.response.send_message("🟢 **WE ZIJN LIVE!** Join nu!\n💻 JAVA: `prospelers.falixsrv.me`\n📱 BEDROCK: `prospelers.falixsrv.me` Poort: `21164`"); return
    try:
        doel = datetime.strptime(LIVE_DATUM, "%d-%m-%Y")
        dagen = (doel - datetime.now()).days
        if dagen < 0: await interaction.response.send_message("🤔 Countdown is voorbij, vraag de owner om LIVE te zetten!")
        elif dagen == 0: await interaction.response.send_message("🔥 **VANDAAG GAAN WE LIVE!** 😱🔥")
        elif dagen == 1: await interaction.response.send_message("⏳ **Nog 1 dag! MORGEN LIVE!** 🎉")
        else: await interaction.response.send_message(f"⏳ **Nog {dagen} dagen tot ProspelersSMP LIVE gaat!**\n📅 Datum: {LIVE_DATUM}")
    except: await interaction.response.send_message("⏳ **Binnenkort LIVE!** Datum volgt nog! 👀")
@bot.tree.command(name="live", description="Zet de server op LIVE! (alleen owner)")
async def live_cmd(interaction: discord.Interaction):
    global LIVE
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Alleen de owner!", ephemeral=True); return
    LIVE = True
    await interaction.response.send_message("🔥🔥 **@everyone WE ZIJN LIVE!!!** 🔥🔥\nJoin nu!\n💻 JAVA: `prospelers.falixsrv.me`\n📱 BEDROCK: `prospelers.falixsrv.me` Poort: `21164`")

@bot.tree.command(name="level", description="Zie je level")
async def level(interaction: discord.Interaction, member: discord.Member = None):
    t = member or interaction.user; xp = levels_data.get(str(t.id), 0)
    await interaction.response.send_message(embed=discord.Embed(title=f"⭐ Level van {t.name}", description=f"Level: **{get_level(xp)}**\nXP: **{xp}**\nCoins: 🪙 **{get_coins(t.id)}**", color=0xFFD700))
@bot.tree.command(name="leaderboard", description="Top 10 XP")
async def leaderboard(interaction: discord.Interaction):
    gesorteerd = sorted(levels_data.items(), key=lambda x: x[1], reverse=True)[:10]
    tekst = ""
    for i, (uid, xp) in enumerate(gesorteerd, 1):
        lid = interaction.guild.get_member(int(uid)); naam = lid.name if lid else "Onbekend"
        tekst += f"**{i}.** {naam} - Level {get_level(xp)} ({xp} XP)\n"
    await interaction.response.send_message(embed=discord.Embed(title="🏆 Leaderboard", description=tekst or "Nog niemand!", color=0xFFD700))
@bot.tree.command(name="daily", description="Gratis coins!")
async def daily(interaction: discord.Interaction):
    bedrag = random.randint(DAILY_MIN, DAILY_MAX); add_coins(interaction.user.id, bedrag)
    await interaction.response.send_message(f"🎁 Je hebt **{bedrag} coins**! Totaal: **{get_coins(interaction.user.id)}**")
@bot.tree.command(name="balance", description="Zie je coins")
async def balance(interaction: discord.Interaction, member: discord.Member = None):
    t = member or interaction.user
    await interaction.response.send_message(f"💰 {t.name} heeft **{get_coins(t.id)} coins**")
@bot.tree.command(name="rich", description="Top 10 rijkste spelers")
async def rich(interaction: discord.Interaction):
    gesorteerd = sorted(coins_data.items(), key=lambda x: x[1], reverse=True)[:10]
    tekst = ""
    for i, (uid, coins) in enumerate(gesorteerd, 1):
        lid = interaction.guild.get_member(int(uid)); naam = lid.name if lid else "Onbekend"
        tekst += f"**{i}.** {naam} - 🪙 {coins}\n"
    await interaction.response.send_message(embed=discord.Embed(title="💰 Rijkste Spelers", description=tekst or "Nog niemand!", color=0xFFD700))
@bot.tree.command(name="give", description="Geef coins aan iemand")
async def give(interaction: discord.Interaction, member: discord.Member, bedrag: int):
    if bedrag <= 0 or bedrag > get_coins(interaction.user.id):
        await interaction.response.send_message("❌ Ongeldig bedrag!"); return
    add_coins(interaction.user.id, -bedrag); add_coins(member.id, bedrag)
    await interaction.response.send_message(f"✅ Je hebt **{bedrag} coins** gegeven aan {member.mention}!")
@bot.tree.command(name="work", description="Werk en verdien coins!")
async def work(interaction: discord.Interaction):
    banen = ["⛏️ Gemiend", "🪓 Hout gehakt", "🌾 Tarwe geoogst", "🐄 Koeien gemolken", "🏗️ Huis gebouwd"]
    bedrag = random.randint(50, 150); add_coins(interaction.user.id, bedrag)
    await interaction.response.send_message(f"{random.choice(banen)} en je verdient **{bedrag} coins**!")
@bot.tree.command(name="beg", description="Bedel om coins")
async def beg(interaction: discord.Interaction):
    if random.random() < 0.7:
        bedrag = random.randint(10, 100); add_coins(interaction.user.id, bedrag)
        await interaction.response.send_message(f"🥺 Iemand gaf je **{bedrag} coins**!")
    else: await interaction.response.send_message("😭 Niemand gaf je iets... Probeer later nog eens!")
@bot.tree.command(name="coinflip", description="Gok: kop of munt")
async def coinflip(interaction: discord.Interaction, bedrag: int, keuze: str):
    if bedrag > get_coins(interaction.user.id) or bedrag <= 0:
        await interaction.response.send_message("❌ Niet genoeg coins!"); return
    uitkomst = random.choice(["kop", "munt"])
    if keuze.lower() == uitkomst:
        add_coins(interaction.user.id, bedrag); await interaction.response.send_message(f"🎉 Het was **{uitkomst}**! Je wint **{bedrag}**! Totaal: {get_coins(interaction.user.id)}")
    else:
        add_coins(interaction.user.id, -bedrag); await interaction.response.send_message(f"😭 Het was **{uitkomst}**! Je verliest **{bedrag}**. Totaal: {get_coins(interaction.user.id)}")
@bot.tree.command(name="slots", description="Speel slots!")
async def slots(interaction: discord.Interaction, bedrag: int):
    if bedrag > get_coins(interaction.user.id) or bedrag <= 0:
        await interaction.response.send_message("❌ Ongeldig bedrag!"); return
    emojis = ["🍒", "🍋", "⭐", "💎", "🔔"]; r = [random.choice(emojis) for _ in range(3)]; res = " ".join(r)
    if r[0]==r[1]==r[2]:
        winst = bedrag*5; add_coins(interaction.user.id, winst); await interaction.response.send_message(f"🎰 {res}\n**JACKPOT!** +{winst} coins!")
    elif r[0]==r[1] or r[1]==r[2] or r[0]==r[2]:
        winst = bedrag*2; add_coins(interaction.user.id, winst); await interaction.response.send_message(f"🎰 {res}\nNice! +{winst} coins!")
    else:
        add_coins(interaction.user.id, -bedrag); await interaction.response.send_message(f"🎰 {res}\nHelaas -{bedrag} coins.")
@bot.tree.command(name="steal", description="Steel coins!")
async def steal(interaction: discord.Interaction, member: discord.Member):
    if member.id == interaction.user.id:
        await interaction.response.send_message("😂 Je kan niet van jezelf stelen!"); return
    if random.random() < 0.5:
        bedrag = min(random.randint(50, 200), get_coins(member.id)); add_coins(member.id, -bedrag); add_coins(interaction.user.id, bedrag)
        await interaction.response.send_message(f"🥷 Je hebt **{bedrag} coins** gestolen van {member.mention}!")
    else:
        add_coins(interaction.user.id, -100); await interaction.response.send_message(f"🚨 Betrapt! Je verliest **100 coins**!")
@bot.tree.command(name="lottery", description="Koop een lot voor 100 coins!")
async def lottery(interaction: discord.Interaction):
    if get_coins(interaction.user.id) < 100:
        await interaction.response.send_message("❌ Je hebt 100 coins nodig!"); return
    add_coins(interaction.user.id, -100)
    if random.random() < 0.1:
        add_coins(interaction.user.id, 1000); await interaction.response.send_message("🎉🎉 JACKPOT! Je wint **1000 coins**!!!")
    else: await interaction.response.send_message("😭 Helaas, geen prijs. Probeer morgen opnieuw!")
@bot.tree.command(name="shop", description="Koop rollen met coins")
async def shop(interaction: discord.Interaction):
    await interaction.response.send_message("🛒 **SHOP:**\n- VIP = 10.000 coins - `/koop vip`\n- MVP = 25.000 coins - `/koop mvp`\n- 👑 LEGENDE = 50.000 coins - `/koop legende`")
@bot.tree.command(name="koop", description="Koop een rol")
async def koop(interaction: discord.Interaction, item: str):
    prijzen = {"vip": 10000, "mvp": 25000, "legende": 50000}; item = item.lower()
    if item not in prijzen:
        await interaction.response.send_message("❌ Dat item bestaat niet!"); return
    prijs = prijzen[item]
    if get_coins(interaction.user.id) < prijs:
        await interaction.response.send_message(f"❌ Je hebt {prijs} coins nodig, je hebt {get_coins(interaction.user.id)}"); return
    rol = discord.utils.get(interaction.guild.roles, name=item.upper())
    if not rol:
        await interaction.response.send_message(f"❌ Rol {item.upper()} bestaat niet! Maak hem eerst aan in Discord."); return
    add_coins(interaction.user.id, -prijs); await interaction.user.add_roles(rol)
    await interaction.response.send_message(f"🎉 Je hebt **{item.upper()}** gekocht voor {prijs} coins!")

@bot.tree.command(name="8ball", description="Stel een vraag")
async def eightball(interaction: discord.Interaction, vraag: str):
    antwoorden = ["Ja zeker!", "100% ja!", "Hmm... misschien", "Nee lol", "Zeker niet!", "Vraag morgen nog eens", "Absoluut!"]
    await interaction.response.send_message(f"🎱 **Vraag:** {vraag}\n**Antwoord:** {random.choice(antwoorden)}")
@bot.tree.command(name="meme", description="Random meme")
async def meme(interaction: discord.Interaction):
    memes = ["Als je denkt dat je huiswerk af is maar je hebt nog 3 pagina's 😭", "Ik om 3 uur 's nachts: Nog 1 game... *6 uur later*", "Minecraft spelers als ze diamanten vinden: 💎💎💎", "POV: Je valt in lava met full netherite 😭"]
    await interaction.response.send_message(f"😂 {random.choice(memes)}")
@bot.tree.command(name="ship", description="Hoe goed passen 2 mensen bij elkaar?")
async def ship(interaction: discord.Interaction, persoon1: discord.Member, persoon2: discord.Member):
    procent = random.randint(0, 100)
    await interaction.response.send_message(f"❤️ {persoon1.mention} + {persoon2.mention} = **{procent}%** match!\n{'💍 PERFECTE MATCH!' if procent > 90 else '🥰 Cute!' if procent > 70 else '😅 Misschien vrienden blijven...'}")
@bot.tree.command(name="roast", description="Roast iemand (grappig)")
async def roast(interaction: discord.Interaction, member: discord.Member):
    roasts = [f"{member.mention} is zo traag, zelfs een slak wint van hem in een race 🐌", f"{member.mention} speelt Minecraft op peaceful mode 😂", f"{member.mention} valt nog in lava met een brug van 1 blok breed", f"{member.mention} zijn huis in Minecraft is een dirt hut 💀"]
    await interaction.response.send_message(random.choice(roasts))
@bot.tree.command(name="compliment", description="Geef iemand een compliment")
async def compliment(interaction: discord.Interaction, member: discord.Member):
    comps = ["is echt een legende! 👑", "heeft de beste builds!", "is altijd aardig voor iedereen ❤️", "is de beste Minecraft speler hier!", "heeft super goede ideeën!"]
    await interaction.response.send_message(f"💖 {member.mention} {random.choice(comps)}")
@bot.tree.command(name="rps", description="Steen papier schaar tegen de bot")
async def rps(interaction: discord.Interaction, keuze: str):
    bot_keuze = random.choice(["steen", "papier", "schaar"])
    if keuze.lower() == bot_keuze: res = "Gelijkspel! 🤝"
    elif (keuze.lower()=="steen" and bot_keuze=="schaar") or (keuze.lower()=="papier" and bot_keuze=="steen") or (keuze.lower()=="schaar" and bot_keuze=="papier"): res = "Jij wint! 🎉"
    else: res = "Bot wint! 😈"
    await interaction.response.send_message(f"Jij: {keuze} | Bot: {bot_keuze}\n**{res}**")
@bot.tree.command(name="guess", description="Raad het getal 1-100")
async def guess(interaction: discord.Interaction, getal: int):
    juist = random.randint(1, 100)
    if getal == juist: await interaction.response.send_message(f"🎉 WOW! Het was {juist}! Jij bent een helderziende!")
    else: await interaction.response.send_message(f"😅 Het was {juist}, jij zei {getal}. Bijna!")
@bot.tree.command(name="would-you-rather", description="Zou je liever...")
async def wyr(interaction: discord.Interaction):
    vragen = ["Zou je liever... voor altijd in de Nether wonen OF voor altijd in The End?", "Zou je liever... alleen diamanten tools OF alleen netherite armor?", "Zou je liever... kunnen vliegen in Minecraft OF onzichtbaar zijn?"]
    await interaction.response.send_message(f"🤔 {random.choice(vragen)}")
@bot.tree.command(name="poll", description="Maak een poll!")
async def poll(interaction: discord.Interaction, vraag: str):
    msg = await interaction.channel.send(f"📊 **POLL:** {vraag}\nReageer met 👍 of 👎")
    await msg.add_reaction("👍"); await msg.add_reaction("👎")
    await interaction.response.send_message("✅ Poll gemaakt!", ephemeral=True)
@bot.tree.command(name="vraag", description="Vraag iets over Minecraft")
async def vraag(interaction: discord.Interaction, vraag: str):
    v = vraag.lower()
    if "iron farm" in v or "ijzer" in v: ant = "Iron Farm: Villager + zombie in een hok, daaronder lava + hoppers!"
    elif "diamant" in v or "diamond" in v: ant = "Diamanten vind je best op Y -58! Neem Fortune 3 mee!"
    elif "netherite" in v: ant = "Netherite: Nether op Y 15, mine Ancient Debris!"
    elif "enchant" in v: ant = "Beste enchants: Protection 4, Mending, Unbreaking 3, Sharpness 5!"
    else: ant = f"Goede vraag! Voor '{vraag}' - vraag het in #minecraft-chat!"
    await interaction.response.send_message(f"🤖 **Vraag:** {vraag}\n**Antwoord:** {ant}")

@bot.tree.command(name="mc-status", description="Zie hoe je moet joinen")
async def mc_status(interaction: discord.Interaction):
    if LIVE:
        await interaction.response.send_message(embed=discord.Embed(title="🟢 ProspelersSMP is ONLINE!", description=f"**💻 JAVA (PC):**\nIP: `{MC_SERVER_IP}`\n*(geen poort invullen!)*\n\n**📱 BEDROCK (Telefoon / PS / Xbox / Switch):**\nIP: `{MC_SERVER_IP}`\nPoort: `{BEDROCK_POORT}`\n\nJoin snel!", color=0x00FF00))
    else:
        await interaction.response.send_message(embed=discord.Embed(title="⏳ ProspelersSMP - Binnenkort LIVE!", description=f"We zijn nog aan het testen! Typ /countdown om te zien wanneer we live gaan!\n\n**💻 JAVA:** `{MC_SERVER_IP}`\n**📱 BEDROCK:** `{MC_SERVER_IP}` Poort: `{BEDROCK_POORT}`", color=0xFFA500))
@bot.tree.command(name="seed", description="Zie de seed van de wereld")
async def seed(interaction: discord.Interaction):
    await interaction.response.send_message(f"🌍 **Seed van ProspelersSMP:** `123456789`\nKopieer hem als je de wereld wil namaken!")
@bot.tree.command(name="whitelist", description="Vraag whitelist aan")
async def whitelist(interaction: discord.Interaction, minecraft_naam: str):
    embed = discord.Embed(title="📝 Nieuwe Whitelist Aanvraag", description=f"**Discord:** {interaction.user.mention}\n**Minecraft:** `{minecraft_naam}`\n\nStaff, klik op ✅!", color=0x3498DB)
    view = WhitelistView(minecraft_naam, interaction.user)
    await interaction.response.send_message(f"✅ Aanvraag verstuurd voor **{minecraft_naam}**!", ephemeral=True)
    await interaction.channel.send(embed=embed, view=view)
class WhitelistView(discord.ui.View):
    def __init__(self, mc_naam, user):
        super().__init__(timeout=None); self.mc_naam = mc_naam; self.user = user
    @discord.ui.button(label="✅ Accepteer", style=discord.ButtonStyle.green)
    async def accepteer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(f"✅ **{self.mc_naam}** geaccepteerd!\n**In Minecraft console typ:** `/whitelist add {self.mc_naam}`\n{self.user.mention} je kan nu joinen!\n💻 JAVA: `{MC_SERVER_IP}`\n📱 BEDROCK: `{MC_SERVER_IP}` Poort: `{BEDROCK_POORT}`")
        self.stop()
    @discord.ui.button(label="❌ Weiger", style=discord.ButtonStyle.red)
    async def weiger(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(f"❌ Aanvraag voor **{self.mc_naam}** geweigerd."); self.stop()
@bot.tree.command(name="stats", description="Zie je Minecraft stats")
async def stats(interaction: discord.Interaction, member: discord.Member = None):
    t = member or interaction.user
    await interaction.response.send_message(embed=discord.Embed(title=f"⛏️ Stats van {t.name}", description=f"⚔️ Kills: {random.randint(10,500)}\n💀 Deaths: {random.randint(5,100)}\n🧱 Blocks: {random.randint(1000,50000)}\n⭐ Level: {get_level(levels_data.get(str(t.id),0))}", color=0x00FF00))

@bot.tree.command(name="giveaway", description="Start giveaway!")
async def giveaway(interaction: discord.Interaction, prijs: str, minuten: int):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("❌ Alleen staff!", ephemeral=True); return
    embed = discord.Embed(title="🎉 GIVEAWAY!", description=f"**Prijs:** {prijs}\n**Eindigt over:** {minuten} min\n\nReageer met 🎉!", color=0xFF00FF)
    msg = await interaction.channel.send(embed=embed); await msg.add_reaction("🎉")
    await interaction.response.send_message("✅ Giveaway gestart!", ephemeral=True)
    await asyncio.sleep(minuten * 60)
    msg = await interaction.channel.fetch_message(msg.id)
    reactie = discord.utils.get(msg.reactions, emoji="🎉")
    if reactie:
        deelnemers = [u async for u in reactie.users() if not u.bot]
        if deelnemers:
            await interaction.channel.send(f"🎉 **WINNAAR:** {random.choice(deelnemers).mention} wint **{prijs}**! GG!"); return
    await interaction.channel.send("😭 Niemand deed mee.")
@bot.tree.command(name="event", description="Maak een event aan")
async def event(interaction: discord.Interaction, naam: str, wanneer: str):
    embed = discord.Embed(title=f"📅 EVENT: {naam}", description=f"**Wanneer:** {wanneer}\n**Door:** {interaction.user.mention}\n\nReageer met ✅ om mee te doen!", color=0xFFA500)
    msg = await interaction.channel.send(embed=embed); await msg.add_reaction("✅")
    await interaction.response.send_message("✅ Event gemaakt!", ephemeral=True)
@bot.tree.command(name="verjaardag", description="Zet je verjaardag (dd-mm)")
async def verjaardag(interaction: discord.Interaction, datum: str):
    verjaardagen[str(interaction.user.id)] = datum; save_bestand("verjaardagen.json", verjaardagen)
    await interaction.response.send_message(f"🎂 Verjaardag opgeslagen: **{datum}**!")

@bot.tree.command(name="kick", description="Kick iemand")
async def kick(interaction: discord.Interaction, member: discord.Member, reden: str = "Geen reden"):
    if not interaction.user.guild_permissions.kick_members:
        await interaction.response.send_message("❌ Geen permissie!", ephemeral=True); return
    await member.kick(reason=reden); await interaction.response.send_message(f"👢 {member.mention} gekickt! Reden: {reden}"); await log_bericht(interaction.guild, f"👢 {member.name} gekickt door {interaction.user.name}")
@bot.tree.command(name="ban", description="Ban iemand")
async def ban(interaction: discord.Interaction, member: discord.Member, reden: str = "Geen reden"):
    if not interaction.user.guild_permissions.ban_members:
        await interaction.response.send_message("❌ Geen permissie!", ephemeral=True); return
    await member.ban(reason=reden); await interaction.response.send_message(f"🔨 {member.mention} gebanned! Reden: {reden}")
@bot.tree.command(name="unban", description="Unban iemand")
async def unban(interaction: discord.Interaction, naam: str):
    bans = await interaction.guild.bans()
    for b in bans:
        if b.user.name == naam:
            await interaction.guild.unban(b.user); await interaction.response.send_message(f"✅ {naam} geunbanned!"); return
    await interaction.response.send_message("❌ Niemand gevonden!")
@bot.tree.command(name="mute", description="Mute iemand")
async def mute(interaction: discord.Interaction, member: discord.Member, minuten: int = 10, reden: str = "Geen reden"):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ Geen permissie!", ephemeral=True); return
    await member.timeout(timedelta(minutes=minuten), reason=reden); await interaction.response.send_message(f"🔇 {member.mention} gemute voor {minuten} min!")
@bot.tree.command(name="unmute", description="Unmute iemand")
async def unmute(interaction: discord.Interaction, member: discord.Member):
    await member.timeout(None); await interaction.response.send_message(f"🔊 {member.mention} geunmute!")
@bot.tree.command(name="clear", description="Verwijder berichten")
async def clear(interaction: discord.Interaction, aantal: int = 10):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("❌ Geen permissie!", ephemeral=True); return
    await interaction.channel.purge(limit=aantal+1); await interaction.channel.send(f"🧹 {aantal} berichten verwijderd!", delete_after=3)
@bot.tree.command(name="warn", description="Geef warn")
async def warn(interaction: discord.Interaction, member: discord.Member, reden: str):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ Geen permissie!", ephemeral=True); return
    uid = str(member.id)
    if uid not in warns_data: warns_data[uid] = []
    warns_data[uid].append({"reden": reden, "door": interaction.user.name, "datum": str(datetime.now())}); save_bestand("warns.json", warns_data)
    aantal = len(warns_data[uid])
    await interaction.response.send_message(f"⚠️ {member.mention} heeft warn! ({aantal}/3) Reden: {reden}")
    if aantal >= 3:
        await member.ban(reason="3 warns"); await interaction.channel.send(f"🔨 {member.mention} automatisch gebanned (3 warns)!")
@bot.tree.command(name="warnings", description="Zie warns")
async def warnings(interaction: discord.Interaction, member: discord.Member):
    lijst = warns_data.get(str(member.id), [])
    if not lijst:
        await interaction.response.send_message(f"✅ {member.mention} heeft 0 warns!"); return
    tekst = "".join([f"**{i}.** {w['reden']} - door {w['door']}\n" for i, w in enumerate(lijst, 1)])
    await interaction.response.send_message(embed=discord.Embed(title=f"⚠️ Warns van {member.name}", description=tekst, color=0xFF0000))
@bot.tree.command(name="lock", description="Lock dit kanaal")
async def lock(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message("❌ Geen permissie!", ephemeral=True); return
    await interaction.channel.set_permissions(interaction.guild.default_role, send_messages=False)
    await interaction.response.send_message("🔒 Kanaal gelockt!")
@bot.tree.command(name="unlock", description="Unlock dit kanaal")
async def unlock(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message("❌ Geen permissie!", ephemeral=True); return
    await interaction.channel.set_permissions(interaction.guild.default_role, send_messages=True)
    await interaction.response.send_message("🔓 Kanaal geunlocked!")
@bot.tree.command(name="suggest", description="Stuur een suggestie in")
async def suggest(interaction: discord.Interaction, idee: str):
    msg = await interaction.channel.send(f"💡 **Suggestie van {interaction.user.mention}:**\n{idee}\nStem met 👍 of 👎")
    await msg.add_reaction("👍"); await msg.add_reaction("👎")
    await interaction.response.send_message("✅ Suggestie verstuurd!", ephemeral=True)
@bot.tree.command(name="report", description="Rapporteer iemand anoniem")
async def report(interaction: discord.Interaction, member: discord.Member, reden: str):
    await log_bericht(interaction.guild, f"🚨 REPORT: {member.name} gerapporteerd door {interaction.user.name} - Reden: {reden}")
    await interaction.response.send_message("✅ Report verstuurd naar staff (anoniem voor de rest)!", ephemeral=True)

@bot.tree.command(name="ticket", description="Maak een ticket aan")
async def ticket(interaction: discord.Interaction, onderwerp: str):
    guild = interaction.guild
    overwrites = {guild.default_role: discord.PermissionOverwrite(view_channel=False), interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True), guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)}
    kanaal = await guild.create_text_channel(name=f"ticket-{interaction.user.name}", overwrites=overwrites)
    embed = discord.Embed(title="🎫 Ticket", description=f"**Van:** {interaction.user.mention}\n**Onderwerp:** {onderwerp}\n\nStaff komt zo helpen! Klik op 🔒 om te sluiten.", color=0x00FF00)
    await kanaal.send(embed=embed, view=TicketView())
    await interaction.response.send_message(f"✅ Ticket gemaakt: {kanaal.mention}", ephemeral=True)
class TicketView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="🔒 Sluit Ticket", style=discord.ButtonStyle.red)
    async def sluit(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Ticket sluit in 5 sec..."); await asyncio.sleep(5); await interaction.channel.delete()

bot.run(TOKEN)