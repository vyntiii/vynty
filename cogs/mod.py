import asyncio
import json
import os
import time
import discord
from discord import app_commands
from discord.ext import commands, tasks

class Mod(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_tempbans.start()

    def cog_unload(self):
        self.check_tempbans.cancel()

    # Error handler
    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        original = getattr(error, "original", error)
        if isinstance(original, discord.HTTPException):
            msg = "I don't have permission to do that.\n-# Their role might be higher than mine! Please ensure my role is above theirs."
        elif isinstance(error, app_commands.MissingPermissions):
            msg = "You do not have the required permissions to run this command."
        else:
            msg = f"An unexpected error has occurred: {original}"
            channel = self.bot.get_channel(1576024431715680317)
            if channel:
                await channel.send(msg)

        if interaction.response.is_done():
            await interaction.followup.send(msg, ephemeral=True)
        else:
            await interaction.response.send_message(msg, ephemeral=True)

    # Checks tempbans.json to see if a user should be unbanned yet
    @tasks.loop(seconds=30)
    async def check_tempbans(self):
        if not os.path.exists("tempbans.json"):
            return
        
        with open("tempbans.json", "r") as f:
            data = json.load(f)

        now = time.time()
        expired = []
        for uid, info in data.items():
            if now >= info["unban_time"]:
                expired.append(uid)

        for uid in expired:
            guild = self.bot.get_guild(data[uid]["guild_id"])
            if guild:
                try:
                    await guild.unban(discord.Object(id=int(uid)), reason="Ban expired.")
                except discord.NotFound:
                    pass
            del data[uid]

        if expired:
            with open("tempbans.json", "w") as f:
                json.dump(data, f, indent=4)

    @check_tempbans.before_loop
    async def before_check_bans(self):
        await self.bot.wait_until_ready()

    # Parses a string duration to seconds for Discord
    def parse_duration(self, duration: str):
        units = {
            "s": 1,
            "m": 60,
            "h": 3600,
            "d": 86400,
            "w": 604800,
            "mo": 2678400,
            "yr": 31536000
        }
        for unit, multiplier in sorted(units.items(), key=lambda x: len(x[0]), reverse=True):
            if duration.endswith(unit):
                amount_str = duration[:-len(unit)]
                try:
                    amount = int(amount_str)
                    if amount <= 0:
                        return None
                    return amount * multiplier
                except ValueError:
                    return None
        return None

    # /usrban Command
    @app_commands.command(name="usrban", description="Bans a user, optionally for a specified amount of time.")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    async def usrban(self, interaction: discord.Interaction, member: discord.User, reason: str = None, duration: str = None):
        # Prevents mods from self-banning
        if member == interaction.user:
            await interaction.response.send_message(
                content="You cannot ban yourself!",
                ephemeral=True
            )
            return
        
        # Prevents bot from self-banning
        if member == self.bot.user:
            await interaction.response.send_message(
                content="I cannot ban myself!",
                ephemeral=True
            )
            return

        if reason is None:
            reason="No reason provided"

        if duration is None:
            duration="indefinitely"
        else:
            duration = duration.strip().lower()
            seconds = self.parse_duration(duration)
            if seconds is None:
                await interaction.response.send_message(
                    content="Invalid `duration`.\n Allowed `duration` suffixes:\ns: seconds\nm: minutes\nh: hours\nd: days\nw: weeks\nmo: months\nyr: years",
                    ephemeral=True
                )
                return
            else:
                
                unban_time = time.time() + seconds
                data = {}
                if os.path.exists("tempbans.json"):
                    with open("tempbans.json", "r") as f:
                        data = json.load(f)
                data[str(member.id)] = {
                    "guild_id": interaction.guild.id, 
                    "unban_time": unban_time
                }
                
                with open("tempbans.json", "w") as f:
                    json.dump(data, f, indent=4)

        # Attempts to message users they are banned.
        try:
            await member.send(f"You have been banned (`{duration}`) for `{reason}`.")

        except discord.HTTPException:
            pass

        # Checks if bot has permissions to ban a user.
        try:
            await interaction.guild.ban(member, reason=reason)
        except discord.HTTPException:
            await interaction.response.send_message(
                content="I do not have permission to ban that member (their role is higher or equal to mine)!",
                ephemeral=True
            )
            return
        
        # Bans the user.
        await interaction.response.send_message(
            content=f"{member} has been banned ({duration}) for {reason}."
        )
        await asyncio.sleep(3)
        await interaction.delete_original_response()


    # /usrkick Command
    @app_commands.command(name="usrkick", description="Kicks a user.")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    async def usrkick(self, interaction: discord.Interaction, member: discord.Member, reason: str = None):
        async def server_info(self, interaction: discord.Interaction):
            if interaction.guild:
                guild_name = interaction.guild.name

        if member == interaction.user:
            await interaction.response.send_message(
                content="You cannot kick yourself!",
                ephemeral=True
            )
            return
        
        if member == interaction.guild.me:
            await interaction.response.send_message(
                content="I cannot kick myself!",
                ephemeral=True
            )
            return

        if not interaction.user.guild_permissions.kick_members:
            await interaction.response.send_message(
                content="You may not run this command.\n-#**Missing permissions: Kick Members**",
                ephemeral=True
            )
            return

        if not interaction.guild.me.guild_permissions.kick_members:
            await interaction.response.send_message(
                content="I do not have the proper permissions to run this command!\n```Missing Permissions: kick_members```",
                ephemeral=True
            )
            return

        if member.top_role >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                content="I do not have permission to ban that member (their role is higher or equal to mine)!",
                ephemeral=True
            )
            return

        if member.top_role >= interaction.user.top_role:
            await interaction.response.send_message(
                content="You cannot kick someone who has the same role, or a higher role, than yours!",
                ephemeral=True
            )
            return

        if member.id == interaction.guild.owner_id:
            await interaction.response.send_message(
                content="You cannot kick the server owner!",
                ephemeral=True
            )
            return

        if reason is None:
            reason="No reason provided"

        await interaction.response.defer(ephemeral=True)

        try: 
            await member.send(
                embed=discord.Embed(
                    title=f"{guild_name} - Moderation Action",
                    description=f"You have been kicked from {guild_name}",
                    color=discord.Color.red()
                ).add_field(
                    name="Reason",
                    value=reason,
                    inline=False
                )
            )
            dm_sent = True

        except discord.Forbidden:
            pass

        except discord.HTTPException:
            pass

        try:
            await member.kick(reason=reason)
        except discord.Forbidden:
            await interaction.followup.send(
                content="I do not have permission to kick this member!",
                ephemeral=True
            )
            return
        except discord.HTTPException:
            await interaction.followup.send(
                content="Something went wrong while trying to kick this member.",
                ephemeral=True
            )

        embed = discord.embed(
            title="Moderation Action - Member Kicked",
            description=f"Successfully kicked {member.mention}",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(
            name="Member",
            value=f"{member} ({member.id})",
            inline=False
        )
        embed.add_field(
            name="Moderator",
            value=f"{interaction.user.mention}",
            inline=True
        )
        embed.add_field(
            name="Reason",
            value=reason,
            inline=False
        )
        embed.add_field(
            name="DM Sent?",
            value="Successfully notified!" if dm_sent else "Could not notify.",
            inline=True
        )

        await interaction.followup.send(embed=embed)

    

async def setup(bot):
    await bot.add_cog(Mod(bot))
