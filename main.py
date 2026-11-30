import os
import discord
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(
    command_prefix = "!", 
    intents=intents,
    case_insensitive=True,
    help_command=None,
    allowed_mentions=discord.AllowedMentions(everyone=False, roles=True, users=True)
)

async def botTreeSync():
    guild = discord.Object(id=1575993434978648084)
    bot.tree.clear_commands(guild=guild)
    await bot.tree.sync(guild=guild)
    await bot.tree.sync()

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}!")

@bot.event
async def on_command_error(ctx, error):
    await ctx.reply(f"An error has occurred: {error}")

@bot.command()
@commands.is_owner()
async def reload(ctx, extension=None):
    if extension is None:
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                await bot.reload_extension(f"cogs.{filename[:-3]}")        
        await botTreeSync()
        await ctx.send(f"Reloaded all Cogs")
        
    else:
        extension=extension.lower()
        await bot.reload_extension(f"cogs.{extension}")
        await ctx.send(f"Reloaded ./Cogs/{extension}")
        await botTreeSync()

@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    original = getattr(error, "original", error)
    cmd_name = interaction.command.name if interaction.command else "Unknown"
    guild_name = interaction.guild.name if interaction.guild else "DM"

    log_msg = (
        f"**Error in `/{cmd_name}`**\n"
        f"**User:** {interaction.user} (`{interaction.user.id}`)\n"
        f"**Server:** {guild_name} (`{interaction.guild_id}`)\n"
        f"**Channel:** {interaction.channel.mention if interaction.channel else 'Unknown'}\n"
        f"**Options:** `{vars(interaction.namespace)}`\n"
        f"**Error:** `{original}`"
    )
    channel = bot.get_channel(1576024431715680317)
    if channel:
        await channel.send(f"An error has occurred in {interaction.guild.name} ({interaction.guild.id})\n{interaction.user.id} ({interaction.user.mention}))")


class BanConfirmView(discord.ui.View):
    
    # Button timeout + variable setting
    def __init__(self, author: discord.Member, target: discord.Member):
        super().__init__(timeout=15)
        self.author = author
        self.target = target

    # Only message author may confirm
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message(
                "Only the command author may authorize this.", ephemeral=True
            )
            return False
        return True

    # Edits the message to include the embed
    @discord.ui.button(label="Yes", style=discord.ButtonStyle.danger)
    async def confirm_ban(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        embed = discord.Embed(
            description=f"<@{self.target.id}> has been rick rolled! hahaaha",
            color = discord.Color.red(),
        )
        embed.set_image(url="https://media0.giphy.com/media/v1.Y2lkPTc5MGI3NjExZjQ3MHl0NmY2MGt5N3V4bnF6aHFob3hhOGI4ZjJqbmdxOHd6dzBtaCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/UoTiYh27n5nnmVjAi6/giphy.gif")
        
        await interaction.response.edit_message(
            content=f"<@{self.target.id}>", embed=embed, view=None
        )

    # Edits the message to the "Cancelled" response        
    @discord.ui.button(label="No", style=discord.ButtonStyle.secondary)
    async def cancel_ban(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await interaction.response.edit_message(
            content="Cancelled", view=None
        )


@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member):    
    if member is None:
        await ctx.reply("You must specify a member!")
        return
    else:
        view = BanConfirmView(author=ctx.author, target=member)
        await ctx.reply(f"Are you sure you want to ban <@{member.id}>?", view=view)
    
        
async def setup_hook():
    for filename in os.listdir("./cogs"):
        if filename.endswith(".py"):
            await bot.load_extension(f"cogs.{filename[:-3]}")
    await botTreeSync()

bot.setup_hook = setup_hook

bot.run(os.environ['TOKEN'])
