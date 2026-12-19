import discord
from discord.ext import commands, tasks
import random
import asyncio
import datetime
import itertools
import os

TOKEN = os.getenv("TOKEN")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# DATUMS
OPENING = datetime.date(2027, 2, 13)
LIVE = datetime.date(2029, 12, 31)

# LIJSTEN VOOR FUN
FEITEN = [
    "Een creeper is ontstaan door een fout in de code van een varken!",
    "Minecraft is het best verkochte spel ooit!",
    "De Ender Dragon is de eindbaas van Minecraft!",
    "Er zijn meer dan 100 verschillende blokken in Minecraft!",
    "Jij bent een legende in Minecraft!"
]

COMPLIMENTEN = [
    "Je bent echt een pro in Minecraft!",
    "Jouw bouwwerken zijn amazing!",
    "Je bent de beste speler op deze server!",
    "Jij kan echt alles bouwen!",
    "Met jou in je team win je altijd!"
]

STEEN_PAPIER_SCHAAR = ["steen", "papier", "schaar"]

@bot.event
async def on_ready():
    print(f"Ingelogd als {bot.user}")
    print(f"Bot is in {len(bot.guilds)} server(s)")
    try:
        synced = await bot.tree.sync()
        print(f"Gesynced {len(synced)} slash commands")
    except Exception as e:
        print(e)

# FEIT
@bot.tree.command(name="feit", description="Een random Minecraft feit!")
async def feit(interaction: discord.Interaction):
    await interaction.response.send_message(f"💡 **Feit:** {random.choice(FEITEN)}")

# COMPLIMENT
@bot.tree.command(name="compliment", description="Geef iemand een compliment!")
async def compliment(interaction: discord.Interaction, persoon: discord.Member = None):
    if persoon is None:
        persoon = interaction.user
    await interaction.response.send_message(f"💖 {persoon.mention} {random.choice(COMPLIMENTEN)}")

# DOBBEL
@bot.tree.command(name="dobbel", description="Gooi een dobbelsteen!")
async def dobbel(interaction: discord.Interaction):
    await interaction.response.send_message(f"🎲 Je gooide: **{random.randint(1, 6)}**!")

# STEEN PAPIER SCHAAR
@bot.tree.command(name="sps", description="Speel steen papier schaar!")
async def sps(interaction: discord.Interaction, keuze: str):
    bot_keuze = random.choice(STEEN_PAPIER_SCHAAR)
    keuze = keuze.lower()
    if keuze not in STEEN_PAPIER_SCHAAR:
        await interaction.response.send_message("Kies steen, papier of schaar!", ephemeral=True)
        return
    if keuze == bot_keuze:
        result = "Gelijkspel!"
    elif (keuze == "steen" and bot_keuze == "schaar") or (keuze == "papier" and bot_keuze == "steen") or (keuze == "schaar" and bot_keuze == "papier"):
        result = "Jij wint! 🎉"
    else:
        result = "Ik win! 😈"
    await interaction.response.send_message(f"Jij: {keuze} | Ik: {bot_keuze} -> **{result}**")

# TICKET
@bot.tree.command(name="ticket", description="Maak een ticket aan!")
async def ticket(interaction: discord.Interaction, onderwerp: str = "Hulp nodig"):
    guild = interaction.guild
    bestaande = discord.utils.get(guild.channels, name=f"ticket-{interaction.user.name.lower()}")
    if bestaande:
        await interaction.response.send_message(f"❌ Je hebt al een ticket: {bestaande.mention}", ephemeral=True)
        return
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(read_messages=False),
        interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
    }
    kanaal = await guild.create_text_channel(f"ticket-{interaction.user.name}", overwrites=overwrites)
    await kanaal.send(f"🎫 Ticket van {interaction.user.mention} | Onderwerp: **{onderwerp}**\nStaff komt zo helpen! Typ `/sluit` om dit ticket te sluiten.")
    await interaction.response.send_message(f"✅ Ticket aangemaakt: {kanaal.mention}", ephemeral=True)

@bot.tree.command(name="sluit", description="Sluit dit ticket!")
async def sluit(interaction: discord.Interaction):
    if "ticket-" not in interaction.channel.name:
        await interaction.response.send_message("❌ Dit is geen ticket kanaal!", ephemeral=True)
        return
    await interaction.response.send_message("🔒 Ticket wordt gesloten in 3 seconden...")
    await asyncio.sleep(3)
    await interaction.channel.delete()

# COUNTDOWN
@bot.tree.command(name="opening", description="Hoeveel dagen tot de server opening?")
async def opening(interaction: discord.Interaction):
    dagen = (OPENING - datetime.date.today()).days
    await interaction.response.send_message(f"🎉 Nog **{dagen} dagen** tot de server opening! Op 13 februari 2027!")

@bot.tree.command(name="live", description="Hoeveel dagen tot ProSpelers LIVE?")
async def live(interaction: discord.Interaction):
    dagen = (LIVE - datetime.date.today()).days
    await interaction.response.send_message(f"🔴 Nog **{dagen} dagen** tot ProSpelers LIVE! Tot 31 december 2029, ik probeer het dan!")

@bot.tree.command(name="countdown", description="Countdown in een keer!")
async def countdown(interaction: discord.Interaction):
    dagen = (OPENING - datetime.date.today()).days
    await interaction.response.send_message(f"⏳ **Countdown:**\nNog **{dagen} dagen** tot de opening! (13 feb 2027)")

bot.run(TOKEN)
