import discord
import json
import os
from discord.ext import commands

SETTINGS_FILE = "guild_settings.json"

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

def format_text(template, member):
    return (
        template
        .replace("{user}", member.mention)
        .replace("{username}", member.name)
        .replace("{server}", member.guild.name)
        .replace("{count}", str(member.guild.member_count))
    )


class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # ── helpers ─────────────────────────────────────────────────────────────

    def build_welcome_embed(self, member: discord.Member, g: dict) -> discord.Embed:
        welcome_msg = g.get("welcome_message", "Welcome to **{server}**, {user}! 🎉")
        text = format_text(welcome_msg, member)
        embed = discord.Embed(description=text, color=discord.Color.green())
        embed.set_thumbnail(url=member.display_avatar.url)
        gif = self.bot.config.get("welcome_gif")
        if gif:
            embed.set_image(url=gif)
        return embed

    def build_dm_embed(self, member: discord.Member, g: dict) -> discord.Embed:
        dm_msg = g.get(
            "welcome_dm",
            "👋 Hey **{username}**, welcome to **{server}**!\nWe're glad to have you here. Make sure to check the rules and enjoy your stay! 🎉"
        )
        text = format_text(dm_msg, member)
        embed = discord.Embed(description=text, color=discord.Color.blurple())
        embed.set_author(name=member.guild.name, icon_url=member.guild.icon.url if member.guild.icon else None)
        embed.set_thumbnail(url=member.display_avatar.url)
        gif = self.bot.config.get("welcome_gif")
        if gif:
            embed.set_image(url=gif)
        return embed

    # ── listeners ────────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        data = get_settings()
        g = get_guild(data, member.guild.id)

        # Channel welcome message
        channel_id = g.get("welcome_channel")
        if channel_id:
            channel = member.guild.get_channel(int(channel_id))
            if channel:
                try:
                    await channel.send(embed=self.build_welcome_embed(member, g))
                except discord.Forbidden:
                    pass

        # DM the new member (if enabled)
        if g.get("welcome_dm_enabled", False):
            try:
                await member.send(embed=self.build_dm_embed(member, g))
            except discord.Forbidden:
                pass  # user has DMs closed

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        data = get_settings()
        g = get_guild(data, member.guild.id)
        channel_id = g.get("goodbye_channel") or g.get("welcome_channel")
        if not channel_id:
            return
        channel = member.guild.get_channel(int(channel_id))
        if not channel:
            return

        goodbye_msg = g.get(
            "goodbye_message",
            "**{username}** has left **{server}**. Goodbye! 👋"
        )
        text = format_text(goodbye_msg, member)
        embed = discord.Embed(description=text, color=discord.Color.red())
        embed.set_thumbnail(url=member.display_avatar.url)
        gif = self.bot.config.get("goodbye_gif")
        if gif:
            embed.set_image(url=gif)

        try:
            await channel.send(embed=embed)
        except discord.Forbidden:
            pass

    # ── setup commands ───────────────────────────────────────────────────────

    @commands.group(name="welcome", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def welcome(self, ctx):
        await ctx.send(
            f"**Welcome commands:**\n"
            f"`{ctx.prefix}welcome channel set #channel` — set welcome channel\n"
            f"`{ctx.prefix}welcome channel disable` — disable welcome messages\n"
            f"`{ctx.prefix}welcome message set <msg>` — set custom channel message\n"
            f"`{ctx.prefix}welcome goodbye set #channel` — set goodbye channel\n"
            f"`{ctx.prefix}welcome dm enable` — enable DM to new members\n"
            f"`{ctx.prefix}welcome dm disable` — disable DM to new members\n"
            f"`{ctx.prefix}welcome dm message set <msg>` — set custom DM message\n"
            f"`{ctx.prefix}welcome test` — send a test welcome (channel + DM)\n\n"
            f"Variables: `{{user}}` `{{username}}` `{{server}}` `{{count}}`"
        )

    # channel subgroup
    @welcome.group(name="channel", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def welcome_channel(self, ctx):
        await ctx.send(f"Use `{ctx.prefix}welcome channel set #channel` or `{ctx.prefix}welcome channel disable`.")

    @welcome_channel.command(name="set")
    @commands.has_permissions(administrator=True)
    async def welcome_channel_set(self, ctx, channel: discord.TextChannel):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g["welcome_channel"] = channel.id
        save_settings(data)
        await ctx.send(f"✅ Welcome messages will now be sent in {channel.mention}.")

    @welcome_channel.command(name="disable")
    @commands.has_permissions(administrator=True)
    async def welcome_channel_disable(self, ctx):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g.pop("welcome_channel", None)
        save_settings(data)
        await ctx.send("✅ Welcome channel messages disabled.")

    # message subgroup
    @welcome.group(name="message", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def welcome_message(self, ctx):
        await ctx.send(f"Use `{ctx.prefix}welcome message set <your message>`.")

    @welcome_message.command(name="set")
    @commands.has_permissions(administrator=True)
    async def welcome_message_set(self, ctx, *, message: str):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g["welcome_message"] = message
        save_settings(data)
        await ctx.send(f"✅ Welcome message updated to:\n> {message}")

    # goodbye subgroup
    @welcome.group(name="goodbye", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def welcome_goodbye(self, ctx):
        await ctx.send(f"Use `{ctx.prefix}welcome goodbye set #channel`.")

    @welcome_goodbye.command(name="set")
    @commands.has_permissions(administrator=True)
    async def welcome_goodbye_set(self, ctx, channel: discord.TextChannel):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g["goodbye_channel"] = channel.id
        save_settings(data)
        await ctx.send(f"✅ Goodbye messages will now be sent in {channel.mention}.")

    # dm subgroup
    @welcome.group(name="dm", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def welcome_dm(self, ctx):
        await ctx.send(
            f"Use `{ctx.prefix}welcome dm enable`, `{ctx.prefix}welcome dm disable`, "
            f"or `{ctx.prefix}welcome dm message set <msg>`."
        )

    @welcome_dm.command(name="enable")
    @commands.has_permissions(administrator=True)
    async def welcome_dm_enable(self, ctx):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g["welcome_dm_enabled"] = True
        save_settings(data)
        await ctx.send("✅ Welcome DMs enabled. New members will be DM'd when they join.")

    @welcome_dm.command(name="disable")
    @commands.has_permissions(administrator=True)
    async def welcome_dm_disable(self, ctx):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g["welcome_dm_enabled"] = False
        save_settings(data)
        await ctx.send("✅ Welcome DMs disabled.")

    @welcome_dm.group(name="message", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def welcome_dm_message(self, ctx):
        await ctx.send(f"Use `{ctx.prefix}welcome dm message set <your message>`.")

    @welcome_dm_message.command(name="set")
    @commands.has_permissions(administrator=True)
    async def welcome_dm_message_set(self, ctx, *, message: str):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        g["welcome_dm"] = message
        save_settings(data)
        await ctx.send(f"✅ Welcome DM message updated to:\n> {message}")

    # test command
    @welcome.command(name="test")
    @commands.has_permissions(administrator=True)
    async def welcome_test(self, ctx):
        data = get_settings()
        g = get_guild(data, ctx.guild.id)
        member = ctx.author

        results = []

        # Test channel message
        channel_id = g.get("welcome_channel")
        if channel_id:
            channel = ctx.guild.get_channel(int(channel_id))
            if channel:
                try:
                    await channel.send(embed=self.build_welcome_embed(member, g))
                    results.append(f"✅ Welcome embed sent to {channel.mention}.")
                except discord.Forbidden:
                    results.append(f"❌ Missing permission to send in {channel.mention}.")
            else:
                results.append("❌ Welcome channel not found (was it deleted?).")
        else:
            results.append("⚠️ No welcome channel set — use `!welcome channel set #channel`.")

        # Test DM
        if g.get("welcome_dm_enabled", False):
            try:
                await member.send(embed=self.build_dm_embed(member, g))
                results.append("✅ Welcome DM sent to your DMs.")
            except discord.Forbidden:
                results.append("❌ Couldn't DM you — your DMs are closed.")
        else:
            results.append("⚠️ Welcome DMs are disabled — use `!welcome dm enable` to turn them on.")

        await ctx.send("\n".join(results))


async def setup(bot):
    await bot.add_cog(Welcome(bot))
