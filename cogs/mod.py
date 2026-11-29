import discord
from discord import app_commands
from discord.ext import commands

class Mod(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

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
            try:
                await member.send(f"You have been banned (`{duration}`) for `{reason}`.")
                
            except discord.Forbidden:
                pass
            await interaction.guild.ban(member, reason=reason)
            await interaction.response.send_message(
                content=f"{member} has been banned ({duration}) for {reason}."
            )
            return
        else:
            duration = duration.strip().lower()
            seconds = self.parse_duration(duration)
        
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


    @app_commands.command(name="usrkick", description="Kicks a user.")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    async def usrkick(self, interaction: discord.Interaction, member: discord.Member, reason: str = None):
        await interaction.response.send_message("This command is in development.")

    

async def setup(bot):
    await bot.add_cog(Mod(bot))
