import random
import string
import discord
import json
import os
from discord.ext import commands

SETTINGS_FILE = "guild_settings.json"
BOOST_COUNTS_FILE = "boost_counts.json"
BOOST_KEYS_FILE = "boost_keys.json"

def get_settings():
    if not os.path.exists(SETTINGS_FILE):
        return {}
    try:
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_settings(data):
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception:
        pass

def get_guild(data, guild_id):
    gid = str(guild_id)
    if gid not in data:
        data[gid] = {}
    return data[gid]

def get_boost_counts():
    if not os.path.exists(BOOST_COUNTS_FILE):
        return {}
    try:
        with open(BOOST_COUNTS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_boost_counts(data):
    try:
        with open(BOOST_COUNTS_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception:
        pass

def get_keys():
    if not os.path.exists(BOOST_KEYS_FILE):
        return {}
    try:
        with open(BOOST_KEYS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_keys(data):
    try:
        with open(BOOST_KEYS_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception:
        pass

def generate_key():
    return "-".join(
        "".join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(3)
    )

def perk_for_count(perks: dict, count: int):
    best = 0
    for tier_str, reward in perks.items():
        try:
            tier = int(tier_str)
        except ValueError:
            continue
        if count >= tier and reward > best:
            best = reward
    return best


class Boost(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def get_boost_channel(self, guild):
        data = get_settings()
        g = get_guild(data, guild.id)
        cid = g.get("boost_channel")
        return guild.get_channel(int(cid)) if cid else None

    # ── listener ────────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if before.premium_since is None and after.premium_since is not None:
            guild = after.guild
            counts = get_boost_counts()
            gid = str(guild.id)
            uid = str(after.id)
            counts.setdefault(gid, {})
            counts[gid][uid] = counts[gid].get(uid, 0) + 1
            save_boost_counts(counts)
            total_boosts = counts[gid][uid]

            perks = self.bot.config.get("boost_perks", {})
            reward = perk_for_count(perks, total_boosts)

            key = generate_key()
            keys = get_keys()
            total_uses = self.bot.config.get("key_uses", 5)
            keys[key] = {
                "guild_id": guild.id,
                "user_id": after.id,
                "boost_count": total_boosts,
                "assets": reward,
                "total_uses": total_uses,
                "uses_left": total_uses,
            }
            save_keys(keys)

            boost_channel = await self.get_boost_channel(guild)
            if boost_channel:
                embed = discord.Embed(
                    title="🚀 New Server Boost!",
                    description=(
                        f"Hey {after.mention}, thanks for boosting **{guild.name}**! 💖\n"
                        f"You've boosted **{total_boosts}** time(s). Check your DMs for a surprise!"
                    ),
                    color=discord.Color.fuchsia(),
                )
                embed.set_thumbnail(url=after.display_avatar.url)
                try:
                    await boost_channel.send(embed=embed)
                except discord.Forbidden:
                    pass

            # DM the key to the booster
            try:
                dm_embed = discord.Embed(
                    title="🎁 Thank you for boosting!",
                    description=(
                        f"Here's your reward key for **{guild.name}**:\n\n"
                        f"```{key}```\n"
                        f"Redeem it with `!redeem {key}` in the server.\n"
                        f"This key has **{total_uses}** use(s)."
                    ),
                    color=discord.Color.fuchsia(),
                )
                await after.send(embed=dm_embed)
            except discord.Forbidden:
                pass

    # ── setup commands ───────────────────────────────────────────────────────

    @commands.group(name="boost", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def boost_cmd(self, ctx):
        await ctx.send(
            f"**Boost commands:**\n"
            f"`{ctx.prefix}boost channel set #channel` — set boost announcement channel\n"
            f"`{ctx.prefix}boost channel disable` — disable boost announcements\n"
            f"`{ctx.prefix}boost channel view` — see current boost channel"
        )

    @boost_cmd.group(name="channel", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def boost_channel(self, ctx):
        await ctx.send(f"Use `{ctx.prefix}boost channel set #channel`.")

    @boost_channel.command(name="set")
    @commands.has_permissions(administrator=True)
    async def boost_channel_set(self, ctx, channel: discord.TextChannel):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g["boost_channel"] = channel.id
        save_settings(data)
        await ctx.send(f"✅ Boost announcements will now be sent in {channel.mention}.")

    @boost_channel.command(name="disable")
    @commands.has_permissions(administrator=True)
    async def boost_channel_disable(self, ctx):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g.pop("boost_channel", None)
        save_settings(data)
        await ctx.send("✅ Boost announcements disabled.")

    @boost_channel.command(name="view")
    @commands.has_permissions(administrator=True)
    async def boost_channel_view(self, ctx):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        cid = g.get("boost_channel")
        if cid:
            channel = ctx.guild.get_channel(int(cid))
            await ctx.send(f"📣 Boost channel is set to {channel.mention if channel else f'<#{cid}> (not found)'}.")
        else:
            await ctx.send("❌ No boost channel set. Use `!boost channel set #channel`.")

    # ── redeem ───────────────────────────────────────────────────────────────

    @commands.command(name="redeem")
    async def redeem(self, ctx, key: str):
        keys = get_keys()
        key = key.strip().upper()
        entry = keys.get(key)

        if not entry:
            await ctx.send("❌ That key doesn't exist or has expired.")
            return

        if entry["guild_id"] != ctx.guild.id:
            await ctx.send("❌ This key isn't valid in this server.")
            return

        if entry["uses_left"] <= 0:
            await ctx.send("❌ That key has no uses left.")
            return

        entry["uses_left"] -= 1
        if entry["uses_left"] <= 0:
            del keys[key]
        save_keys(keys)

        await ctx.send(f"✅ Key successfully redeemed! You received **{entry['assets']}** assets.")


async def setup(bot):
    await bot.add_cog(Boost(bot))
