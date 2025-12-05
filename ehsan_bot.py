# ehsan_bot.py
# Requires: discord.py>=2.0, aiosqlite, matplotlib, python-dotenv
# pip install discord.py aiosqlite matplotlib python-dotenv

import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
import aiosqlite
from datetime import datetime
import io
import matplotlib.pyplot as plt  # keep if you use grade chart later

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID", "0"))

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

DB_PATH = "ehsan.db"

# ---------- DB init (kept minimal) ----------
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS config (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """)
        await db.commit()

@bot.event
async def on_ready():
    await init_db()
    # ensure persistent view (so button works after restart if message was sent before)
    try:
        bot.add_view(VerifyButton())
    except Exception:
        pass
    print(f"Bot ready as {bot.user} (id: {bot.user.id})")

# -------------------------------
# NEW PROFESSIONAL VERIFY SYSTEM
# -------------------------------
import discord
from discord.ui import View, Select, Button

NOT_VERIFIED_ROLE_NAME = "Not Verified"
VERIFIED_ROLE_NAME = "Verified"

# شُعب ریاضی پایه ۱۲ فعلاً
BRANCH_ROLES = {
    "sh1": 1445676133763776574,
    "sh2": 1445676133977686049,
    "sh3": 1445676134988648661
}


# وقتی عضو جدید وارد میشه → فقط رول Not Verified
@bot.event
async def on_member_join(member):
    role = discord.utils.get(member.guild.roles, name=NOT_VERIFIED_ROLE_NAME)
    if role:
        await member.add_roles(role)

    ch = discord.utils.get(member.guild.text_channels, name="verify")
    if ch:
        await ch.send(
            f"👋 سلام {member.mention}، برای شروع احراز هویت دکمه زیر را بزن.",
            view=StartVerifyView()
        )


# دکمه شروع
class StartVerifyView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="شروع احراز هویت", style=discord.ButtonStyle.green, custom_id="start_verify")
    async def start_verify(self, interaction, button):
        await interaction.response.send_message(
            "پایه تحصیلی‌ات را انتخاب کن:",
            view=SelectPayeView(),
            ephemeral=True
        )


# مرحله ۱ → انتخاب پایه
class SelectPayeView(View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(Select(
            placeholder="پایه را انتخاب کن",
            options=[
                discord.SelectOption(label="دهم", value="10"),
                discord.SelectOption(label="یازدهم", value="11"),
                discord.SelectOption(label="دوازدهم", value="12")
            ],
            custom_id="select_paye"
        ))

    @discord.ui.select(custom_id="select_paye")
    async def callback(self, interaction, select):
        paye = select.values[0]
        await interaction.response.send_message(
            f"پایه: {paye}\nحالا رشته‌ات را انتخاب کن:",
            view=SelectReshteView(paye),
            ephemeral=True
        )


# مرحله ۲ → انتخاب رشته
class SelectReshteView(View):
    def __init__(self, paye):
        super().__init__(timeout=None)
        self.paye = paye
        self.add_item(Select(
            placeholder="رشته را انتخاب کن",
            options=[
                discord.SelectOption(label="ریاضی", value="math"),
                discord.SelectOption(label="تجربی", value="exp"),
                discord.SelectOption(label="انسانی", value="hum")
            ],
            custom_id="select_reshte"
        ))

    @discord.ui.select(custom_id="select_reshte")
    async def callback(self, interaction, select):
        reshte = select.values[0]
        await interaction.response.send_message(
            f"رشته: {reshte}\nحالا شعبه‌ات را انتخاب کن:",
            view=SelectShobeView(self.paye, reshte),
            ephemeral=True
        )


# مرحله ۳ → انتخاب شعبه
class SelectShobeView(View):
    def __init__(self, paye, reshte):
        super().__init__(timeout=None)
        self.paye = paye
        self.reshte = reshte

        self.add_item(Select(
            placeholder="شعبه را انتخاب کن",
            options=[
                discord.SelectOption(label="شعبه 1", value="sh1"),
                discord.SelectOption(label="شعبه 2", value="sh2"),
                discord.SelectOption(label="شعبه 3", value="sh3")
            ],
            custom_id="select_shobe"
        ))

    @discord.ui.select(custom_id="select_shobe")
    async def callback(self, interaction, select):
        shobe = select.values[0]

        guild = interaction.guild
        member = interaction.user

        # حذف Not Verified
        not_verified_role = discord.utils.get(guild.roles, name=NOT_VERIFIED_ROLE_NAME)
        if not_verified_role:
            await member.remove_roles(not_verified_role)

        # اضافه کردن Verified
        verified = discord.utils.get(guild.roles, name=VERIFIED_ROLE_NAME)
        if verified:
            await member.add_roles(verified)

        # اضافه کردن رول شعبه
        role_id = BRANCH_ROLES[shobe]
        branch_role = guild.get_role(role_id)
        await member.add_roles(branch_role)

        await interaction.response.send_message(
            f"🎉 احراز هویت انجام شد!\n"
            f"پایه: {self.paye}\nرشته: {self.reshte}\nشعبه: {branch_role.name}",
            ephemeral=True
        )


# دستور ارسال فرم به کانال
@bot.command()
@commands.has_permissions(administrator=True)
async def send_verify(ctx):
    await ctx.send(
        "برای شروع احراز هویت دکمه زیر را بزن:",
        view=StartVerifyView()
    )

@bot.event
async def on_member_join(member):
    """Auto-assign Not Verified on join"""
    role = discord.utils.get(member.guild.roles, name=NOT_VERIFIED_ROLE_NAME)
    if role:
        await member.add_roles(role)

import asyncio

# usage: !start_attendance grade12-math1 60
@bot.command()
@commands.has_role("Teacher")
async def start_attendance(ctx, class_key: str, duration: int = 60):
    """Start attendance: teacher must run this in class channel. duration in seconds."""
    # prepare embed
    embed = discord.Embed(title=f"حضور و غیاب — {class_key}", description=f"برای ثبت حضور ✅ واکنش بزنید\nزمان: {duration} ثانیه", color=0x00cc66)
    embed.set_footer(text=f"Teacher: {ctx.author.display_name}")
    msg = await ctx.send(embed=embed)
    # add react
    await msg.add_reaction("✅")

    # wait for duration
    await asyncio.sleep(duration)

    # fetch message again to get reactions
    msg = await ctx.channel.fetch_message(msg.id)
    reaction = None
    for r in msg.reactions:
        if str(r.emoji) == "✅":
            reaction = r
            break

    users = []
    if reaction:
        async for u in reaction.users():
            if not u.bot:
                users.append(u)

    # save to DB
    async with aiosqlite.connect(DB_PATH) as db:
        for u in users:
            await db.execute("INSERT INTO attendance (discord_id, class_key, timestamp) VALUES (?,?,?)",
                             (u.id, class_key, datetime.utcnow().isoformat()))
        await db.commit()

    # send summary to channel and optional log channel
    names = ", ".join([u.display_name for u in users]) or "هیچ کس"
    summary = f"Attendance for `{class_key}` recorded: {len(users)} present.\n{names}"
    await ctx.send(f"✅ ثبت شد — {len(users)} نفر\n{names}")

    # send to log channel if configured
    att_log_id = await get_config("attendance_log_channel")
    if att_log_id:
        ch = ctx.guild.get_channel(int(att_log_id))
        if ch:
            await ch.send(f"[Attendance][{class_key}] {datetime.utcnow().isoformat()} — {len(users)} present: {names}")

# ---------------------------
# run
# ---------------------------
if __name__ == "__main__":
    if not TOKEN:
        print("ERROR: DISCORD_TOKEN not set in .env")
    else:
        bot.run(TOKEN)
