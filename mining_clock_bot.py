# ------------------------------
# Imports
# ------------------------------
import discord
from discord.ext import commands, tasks
from discord.ui import Button, View
import datetime
import json

# Keeps track of who is clocked in and when
clocked_in_users = {}

# ------------------------------
# Setup bot and intents
# ------------------------------
intents = discord.Intents.default()
intents.members = True              # Allows bot to add/remove roles
intents.message_content = True      # Allows bot to read messages (needed for !clock)
bot = commands.Bot(command_prefix="!", intents=intents)

# ------------------------------
# Load or create clock data
# ------------------------------
try:
    with open("clock_data.json", "r") as f:
        clock_data = json.load(f)
except:
    clock_data = {}

# ------------------------------
# ClockView Class (Green/Red Buttons)
# ------------------------------
class ClockView(View):
    def __init__(self):
        super().__init__(timeout=None)

    # ------------------------------
    # Clock In Button
    # ------------------------------
    @discord.ui.button(label="⛏️ Clock In", style=discord.ButtonStyle.green, custom_id="clock_in")
    async def clock_in(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = str(interaction.user.id)

        # Check if already clocked in
        if user_id in clock_data and "in" in clock_data[user_id]:
            await interaction.response.send_message("You are already clocked in!", ephemeral=True)
            return

        # Save clock-in time
        clock_data[user_id] = {"in": str(datetime.datetime.now())}
        with open("clock_data.json", "w") as f:
            json.dump(clock_data, f)

        # Add On Duty Miner role
        role = discord.utils.get(interaction.guild.roles, name="⛏️ On Duty Miner")
        if role:
            await interaction.user.add_roles(role)

        # Log to staff/mod channel only
        staff_channel = discord.utils.get(interaction.guild.text_channels, name="👨‍💼logs-of-employes-work-time")
        if staff_channel:
            await staff_channel.send(f"🟢 {interaction.user.name} clocked in at {datetime.datetime.now().strftime('%H:%M')} ⛏️")

        # Ephemeral confirmation to user
        await interaction.response.send_message(
            f"🟢 {interaction.user.name}, welcome on shift at RedM Mining Co.! Get to work in the mine ⛏️",
            ephemeral=True
        )

    # ------------------------------
    # Clock Out Button
    # ------------------------------
    @discord.ui.button(label="🏮 Clock Out", style=discord.ButtonStyle.red, custom_id="clock_out")
    async def clock_out(self, interaction: discord.Interaction, button: discord.ui.Button):
        user_id = str(interaction.user.id)
        if user_id in clock_data and "in" in clock_data[user_id]:
            clock_in_time = datetime.datetime.fromisoformat(clock_data[user_id]["in"])
            clock_out_time = datetime.datetime.now()
            total_time = clock_out_time - clock_in_time

            # Remove from clock_data
            del clock_data[user_id]
            with open("clock_data.json", "w") as f:
                json.dump(clock_data, f)

            # Remove role
            role = discord.utils.get(interaction.guild.roles, name="⛏️ On Duty Miner")
            if role:
                await interaction.user.remove_roles(role)

            # Log to staff/mod channel
            staff_channel = discord.utils.get(interaction.guild.text_channels, name="👨‍💼logs-of-employes-work-time")
            if staff_channel:
                await staff_channel.send(
                    f"🔴 {interaction.user.name} clocked out. Total time worked: {str(total_time).split('.')[0]}"
                )

            # Ephemeral confirmation to user
            await interaction.response.send_message(
                f"🔴 Shift ended, {interaction.user.name}. Total time worked: {str(total_time).split('.')[0]} ⛏️",
                ephemeral=True
            )
        else:
            await interaction.response.send_message("You haven't clocked in yet!", ephemeral=True)

# ------------------------------
# Command to post the Clock In/Out buttons
# ------------------------------
@bot.command()
async def clock(ctx):
    """Posts the Clock In / Clock Out buttons."""
    view = ClockView()  # Links buttons

    embed = discord.Embed(
        title="⛏️ Prospect Express Co Time Clock",
        description=(
            "Welcome Miner! Click a box to start or end your shift.\n\n"
            "🟩 **Clock In** → Start your shift\n"
            "🟥 **Clock Out** → End your shift"
        ),
        color=0x964B00  # Mining brown color
    )
    embed.set_footer(text="Keep track of your shifts like a real miner!")

    await ctx.send(embed=embed, view=view)

# ------------------------------
# Auto Clock-Out Task (5 hours)
# ------------------------------
@tasks.loop(minutes=1)
async def auto_clock_out():
    now = datetime.datetime.now()
    to_remove = []

    # Find users who have been clocked in more than 5 hours
    for user_id, data in clock_data.items():
        if "in" in data:
            clock_in_time = datetime.datetime.fromisoformat(data["in"])
            worked = now - clock_in_time
            if worked.total_seconds() >= 5 * 3600:  # 5 hours in seconds
                to_remove.append(user_id)

    # Auto clock out
    guild = bot.guilds[0]  # assumes bot is only in your server
    for user_id in to_remove:
        member = guild.get_member(int(user_id))
        if member:
            role = discord.utils.get(guild.roles, name="⛏️ On Duty Miner")
            if role:
                await member.remove_roles(role)

            # Staff log
            staff_channel = discord.utils.get(guild.text_channels, name="👨‍💼logs-of-employes-work-time")
            if staff_channel:
                await staff_channel.send(
                    f"🔴 Auto Clock-Out: {member.name} was clocked out automatically after 5 hours. ⏱"
                )

            # DM to user
            try:
                await member.send(
                    f"⏱ You have been automatically clocked out after 5 hours of work. Good job, {member.name}! ⛏️"
                )
            except:
                pass

        # Remove from clock_data
        del clock_data[user_id]

    # Save updated data
    with open("clock_data.json", "w") as f:
        json.dump(clock_data, f)

# ------------------------------
# Start auto clock-out task when bot is ready
# ------------------------------
@bot.event
async def on_ready():
    print(f"{bot.user} is online!")
    auto_clock_out.start()

# ------------------------------
# Run the bot
# ------------------------------
bot.run("import os
bot.run(os.environ["DISCORD_TOKEN"])
")  # <-- Replace with your bot token
