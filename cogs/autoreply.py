import discord
from discord import app_commands
from discord.ext import commands

class Autoreply(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return
        message.content=message.content.lower()
        if "gay" in message.content:
            await message.reply("fag!", mention_author=True)

async def setup(bot):
    await bot.add_cog(Autoreply(bot))
