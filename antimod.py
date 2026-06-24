import discord
import json
import os
from discord.ext import commands

# File path to store data locally without needing a 'utils' library
SETTINGS_FILE = "guild_settings.json"

def get_settings():
    if not os.path.exists(SETTINGS_FILE):
        return {}
    try:
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def get_guild(data, guild_id):
    gid = str(guild_id)
    if gid not in data:
        data[gid] = {}
    return data[gid]


class Antimod(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_channel(self, guild, key):
        data = get_settings()
        g = get_guild(data, guild.id)
        cid = g.get(key)
        return guild.get_channel(int(cid)) if cid else None


async def setup(bot):
    await bot.add_cog(Antimod(bot))
