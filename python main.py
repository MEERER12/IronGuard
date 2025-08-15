import discord
from discord.ext import commands
import json
import os
import tempfile
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize bot
intents = discord.Intents.all()
bot = commands.Bot(
    command_prefix='!',
    intents=intents,
    help_command=None,
    case_insensitive=True
)

# Constants
DB_FILE = 'database.json'
TOKEN = os.getenv('DISCORD_TOKEN')
if not TOKEN:
    raise ValueError("No DISCORD_TOKEN found in environment variables")

# ================== DATABASE FUNCTIONS ==================
def load_db():
    if not os.path.exists(DB_FILE):
        base_db = {
            'admins': [],
            'whitelist': [],
            'antinuke': {cmd: False for cmd in [
                'antiban', 'antiautomodrulecreate', 'antiautomodruledelete', 'antiautomodruleupdate',
                'antibotadd', 'antichannelcreate', 'antichanneldelete', 'antichannelupdate',
                'antiemojicreate', 'antiemojidelete', 'antiemojiupdate', 'antieveryone',
                'antiguildscheduleeventcreate', 'antiguildscheduleeventdelete', 'antiguildscheduleeventupdate',
                'antiintegration', 'antiinvitedelete', 'antikick', 'antimemberupdate', 'antiprune',
                'antirolecreate', 'antiroledelete', 'antiroleupdate', 'antiroleping',
                'antistickercreate', 'antistickerdelete', 'antistickerupdate',
                'antiwebhookcreate', 'antiwebhookdelete', 'antiwebhookupdate', 'antiguildupdate', 'antiunban'
            ]},
            'modes': {
                'danger': False, 'dark': False, 'frost': False,
                'panic': False, 'trouble': False, 'bigbang': False,
                'quickadmin': False, 'unverified': False, 'suspicious': False
            },
            'roles': {'main': [], 'panic': []},
            'managers': [], 'mods': [], 'extra_owners': [], 'suspicious': [],
            'frost_bypass': [], 'frost_logchannel': None,
            'extra_owner_limit': 5, 'extra_owner_permits': []
        }
        save_db(base_db)
        return base_db
    
    try:
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        backup_file = f"{DB_FILE}.bak"
        if os.path.exists(backup_file):
            with open(backup_file, 'r') as f:
                return json.load(f)
        raise

def save_db(data):
    with tempfile.NamedTemporaryFile('w', dir=os.path.dirname(DB_FILE), delete=False) as tf:
        json.dump(data, tf, indent=4)
        tempname = tf.name
    if os.path.exists(DB_FILE):
        os.replace(DB_FILE, f"{DB_FILE}.bak")
    os.replace(tempname, DB_FILE)

# ================== PERMISSION CHECKS ==================
def is_owner():
    async def predicate(ctx):
        return ctx.author.id == ctx.guild.owner_id
    return commands.check(predicate)

def is_admin():
    async def predicate(ctx):
        data = load_db()
        return (
            ctx.author.id == ctx.guild.owner_id or
            ctx.author.id in data['admins'] or
            ctx.author.guild_permissions.administrator
        )
    return commands.check(predicate)

def is_manager():
    async def predicate(ctx):
        data = load_db()
        return ctx.author.id in data['managers'] or await is_admin().predicate(ctx)
    return commands.check(predicate)

def is_mod():
    async def predicate(ctx):
        data = load_db()
        return ctx.author.id in data['mods'] or await is_manager().predicate(ctx)
    return commands.check(predicate)

# ================== CUSTOM HELP ==================
@bot.command()
async def help(ctx, command_name: Optional[str] = None):
    if command_name:
        cmd = bot.get_command(command_name.lower())
        if not cmd:
            return await ctx.send(f"Command '{command_name}' not found.")
        
        embed = discord.Embed(
            title=f"Help: !{cmd.name}",
            description=cmd.help or "No description available",
            color=0x7289da
        )
        
        if cmd.aliases:
            embed.add_field(name="Aliases", value=", ".join(cmd.aliases))
        
        if isinstance(cmd, commands.Group):
            subcommands = "\n".join(
                f"!{cmd.name} {sub.name} - {sub.help or 'No description'}"
                for sub in cmd.commands
            )
            embed.add_field(name="Subcommands", value=subcommands)
        
        return await ctx.send(embed=embed)
    
    embed = discord.Embed(
        title="Bot Commands Help",
        description="Use `!help <command>` for more info on a command",
        color=0x7289da
    )
    
    categories = {}
    for cmd in bot.commands:
        if cmd.hidden:
            continue
        category = cmd.cog_name or "Miscellaneous"
        if category not in categories:
            categories[category] = []
        categories[category].append(f"!{cmd.name} - {cmd.short_doc or 'No description'}")
    
    for category, commands_list in categories.items():
        embed.add_field(
            name=category,
            value="\n".join(commands_list),
            inline=False
        )
    
    await ctx.send(embed=embed)

# ================== HELPALL COMMAND ==================
@bot.command(name='1', aliases=['allcommands', 'helpall'])
async def show_all_commands(ctx):
    """Displays all bot commands in an organized embed"""
    embed = discord.Embed(
        title="🛡️ ANTI-NUKE BOT - FULL COMMAND LIST",
        description="**Type `!help [command]` for detailed usage**\n\u200b",
        color=0x2b2d31
    )
    categories = {
        "🔐 ADMIN CONTROL": [
            "admin set @user - Add admin",
            "admin remove @user - Remove admin",
            "admin list - List all admins",
            "admin reset - Clear admin list",
            "admin analysis - Protection status"
        ],
        "🛡️ ANTI-NUKE PROTECTIONS": [
            "antinuke antiban [on/off] - Ban protection",
            "antinuke antikick [on/off] - Kick protection",
            "antinuke antichannelcreate [on/off] - Channel creation protection",
            "antinuke antichanneldelete [on/off] - Channel deletion protection",
            "antinuke antirolecreate [on/off] - Role creation protection"
        ],
        "🚨 EMERGENCY MODES": [
            "panicmode enable/disable - Server lockdown",
            "frostmode enable/disable - Freeze suspicious activity",
            "bigbangmode enable/disable - Maximum protection"
        ],
        "👥 ROLE MANAGEMENT": [
            "mainrole add @role - Add protected role",
            "mainrole remove @role - Remove role",
            "mainrole list - Show protected roles"
        ],
        "⚙️ UTILITY": [
            "whitelist @user - Bypass protections",
            "unwhitelist @user - Remove whitelist",
            "wlisted - Show whitelisted users"
        ]
    }
    for category, commands in categories.items():
        embed.add_field(
            name=category,
            value="\n".join(f"`!{cmd}`" for cmd in commands),
            inline=False
        )
    embed.set_footer(text="Use !help [command] for more details about any command")
    await ctx.send(embed=embed)

# ================== ADMIN COMMAND GROUP ==================
@bot.group()
@is_admin()
async def admin(ctx):
    if ctx.invoked_subcommand is None:
        await ctx.send_help('admin')

@admin.command()
@is_owner()
async def set(ctx, member: discord.Member):
    data = load_db()
    if member.id not in data['admins']:
        data['admins'].append(member.id)
        save_db(data)
        await ctx.send(f"{member.mention} has been added as an admin.")
    else:
        await ctx.send("This user is already an admin.")

# ================== ANTINUKE GROUP ==================
@bot.group()
async def antinuke(ctx):
    if ctx.invoked_subcommand is None:
        data = load_db()
        active = [cmd.replace('anti', '') for cmd, active in data['antinuke'].items() if active]
        inactive = [cmd.replace('anti', '') for cmd, active in data['antinuke'].items() if not active]
        embed = discord.Embed(title="Anti-Nuke Status", color=0x00ff00)
        embed.add_field(name="Active Protections", value=", ".join(active) or "None", inline=False)
        embed.add_field(name="Inactive Protections", value=", ".join(inactive) or "None", inline=False)
        await ctx.send(embed=embed)

# ================== EVENT LISTENERS ==================
@bot.event
async def on_member_ban(guild, user):
    data = load_db()
    if data['antinuke']['antiban']:
        try:
            async for entry in guild.audit_logs(action=discord.AuditLogAction.ban, limit=1):
                if entry.user.id not in data['admins'] + data['whitelist'] + data['extra_owners']:
                    await guild.unban(user)
                    await entry.user.ban(reason="Anti-nuke: Unauthorized ban attempt")
                    if data['frost_logchannel']:
                        channel = guild.get_channel(data['frost_logchannel'])
                        if channel:
                            embed = discord.Embed(
                                title="🚨 Anti-Nuke Protection Triggered",
                                description=f"Reversed ban by {entry.user.mention}",
                                color=0xff0000
                            )
                            embed.add_field(name="Target", value=user.mention)
                            await channel.send(embed=embed)
        except discord.Forbidden:
            pass

# ================== ERROR HANDLING ==================
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.CheckFailure):
        await ctx.send("❌ You don't have permission to use this command.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing required argument: `{error.param.name}`")
    elif isinstance(error, commands.BadArgument):
        await ctx.send(f"❌ Invalid argument: {str(error)}")
    else:
        await ctx.send(f"❌ An error occurred: {str(error)}")
        raise error

# ================== RUN BOT ==================
if __name__ == "__main__":
    try:
        bot.run(TOKEN)
    except discord.LoginError:
        print("Invalid Discord token. Please check your .env file")
    except KeyboardInterrupt:
        print("Bot shutting down...")
    except Exception as e:
        print(f"Unexpected error: {e}")
