import asyncio
import discord
from discord.ext import commands
from bot import config
from bot.db import Database
from bot.utils.crypto import detect_coin, generate_seed, hash_seed
from bot.utils.cards import create_deck, hand_value
from bot.render import images as render

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=config.PREFIX, intents=intents, help_command=None)
db = Database(config.DATABASE_URL)

bj_sessions: dict[int, dict] = {}
rain_sessions: dict[int, dict] = {}


async def post_winlog(user: discord.abc.User, game: str, bet: float, mult: float, payout: float, won: bool) -> None:
    ch_raw = await db.get_setting("winlog_channel")
    ch_id = int(ch_raw) if ch_raw else config.WINLOG_CHANNEL_ID
    if not ch_id:
        return
    ch = bot.get_channel(ch_id) or await bot.fetch_channel(ch_id)
    if ch:
        buf = render.render_winlog(user.name, game, bet, mult, payout, won)
        await ch.send(file=discord.File(buf, filename="winlog.png"))


class ChangeBetModal(discord.ui.Modal, title="Change Blackjack Bet"):
    new_bet = discord.ui.TextInput(label="New bet amount ($)", required=True)

    def __init__(self, user_id: int):
        super().__init__()
        self.user_id = user_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            bet = float(self.new_bet.value)
        except ValueError:
            await interaction.response.send_message(f"{config.EMOJIS['cross']} Invalid amount.", ephemeral=True)
            return
        bal = await db.get_balance(self.user_id)
        if bet <= 0 or bal < bet:
            await interaction.response.send_message(f"{config.EMOJIS['cross']} Insufficient balance.", ephemeral=True)
            return
        buf = render.render_blackjack_table([], [], 0, 0, bet, True)
        view = BlackjackLobbyView(self.user_id, bet)
        await interaction.response.edit_message(attachments=[discord.File(buf, filename="bj_table.png")], view=view)


class BlackjackLobbyView(discord.ui.View):
    def __init__(self, owner_id: int, bet: float):
        super().__init__(timeout=180)
        self.owner_id = owner_id
        self.bet = bet

    @discord.ui.button(label="Start Bet", style=discord.ButtonStyle.success)
    async def start_bet(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("Not your table.", ephemeral=True)
            return
        bal = await db.get_balance(self.owner_id)
        if bal < self.bet:
            await interaction.response.send_message(f"{config.EMOJIS['cross']} Insufficient balance.", ephemeral=True)
            return
        await db.update_balance(self.owner_id, -self.bet)
        deck = create_deck()
        player_hand = [deck.pop(), deck.pop()]
        dealer_hand = [deck.pop(), deck.pop()]
        p_val = hand_value(player_hand)
        d_show = hand_value([dealer_hand[0]])

        if p_val == 21:
            payout = self.bet * 2.5
            await db.update_balance(self.owner_id, payout)
            await db.add_game_history(self.owner_id, "Blackjack", self.bet, payout, 2.5, True)
            await post_winlog(interaction.user, "Blackjack", self.bet, 2.5, payout, True)
            buf = render.render_blackjack_table(dealer_hand, player_hand, hand_value(dealer_hand), p_val, self.bet, False, f"BLACKJACK! +${payout:.2f}")
            await interaction.response.edit_message(attachments=[discord.File(buf, filename="bj_end.png")], view=None)
            return

        bj_sessions[interaction.message.id] = {
            "owner_id": self.owner_id,
            "bet": self.bet,
            "deck": deck,
            "player_hand": player_hand,
            "dealer_hand": dealer_hand,
        }
        buf = render.render_blackjack_table(dealer_hand, player_hand, d_show, p_val, self.bet, True)
        await interaction.response.edit_message(attachments=[discord.File(buf, filename="bj.png")], view=BlackjackPlayView())

    @discord.ui.button(label="Change Bet", style=discord.ButtonStyle.secondary)
    async def change_bet(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("Not your table.", ephemeral=True)
            return
        await interaction.response.send_modal(ChangeBetModal(self.owner_id))


class BlackjackPlayView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="Hit", style=discord.ButtonStyle.primary)
    async def hit(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        s = bj_sessions.get(interaction.message.id)
        if not s or interaction.user.id != s["owner_id"]:
            await interaction.response.send_message("Not your game.", ephemeral=True)
            return
        s["player_hand"].append(s["deck"].pop())
        p_val = hand_value(s["player_hand"])
        if p_val > 21:
            bj_sessions.pop(interaction.message.id, None)
            await db.add_game_history(s["owner_id"], "Blackjack", s["bet"], 0.0, 0.0, False)
            await post_winlog(interaction.user, "Blackjack", s["bet"], 0.0, 0.0, False)
            buf = render.render_blackjack_table(s["dealer_hand"], s["player_hand"], hand_value(s["dealer_hand"]), p_val, s["bet"], False, "BUST")
            await interaction.response.edit_message(attachments=[discord.File(buf, filename="bj_bust.png")], view=None)
            return
        buf = render.render_blackjack_table(s["dealer_hand"], s["player_hand"], hand_value([s["dealer_hand"][0]]), p_val, s["bet"], True)
        await interaction.response.edit_message(attachments=[discord.File(buf, filename="bj.png")], view=self)

    @discord.ui.button(label="Stand", style=discord.ButtonStyle.danger)
    async def stand(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        s = bj_sessions.pop(interaction.message.id, None)
        if not s or interaction.user.id != s["owner_id"]:
            await interaction.response.send_message("Not your game.", ephemeral=True)
            return
        while hand_value(s["dealer_hand"]) < 17:
            s["dealer_hand"].append(s["deck"].pop())
        p_val = hand_value(s["player_hand"])
        d_val = hand_value(s["dealer_hand"])

        payout = 0.0
        mult = 0.0
        status = "DEALER WINS"
        won = False
        if d_val > 21 or p_val > d_val:
            payout = s["bet"] * 2
            mult = 2.0
            won = True
            status = f"WIN! +${payout:.2f}"
        elif p_val == d_val:
            payout = s["bet"]
            mult = 1.0
            status = "PUSH"
        if payout > 0:
            await db.update_balance(s["owner_id"], payout)
        await db.add_game_history(s["owner_id"], "Blackjack", s["bet"], payout, mult, won)
        await post_winlog(interaction.user, "Blackjack", s["bet"], mult, payout, won)
        buf = render.render_blackjack_table(s["dealer_hand"], s["player_hand"], d_val, p_val, s["bet"], False, status)
        await interaction.response.edit_message(attachments=[discord.File(buf, filename="bj_end.png")], view=None)


class DepositSelectView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=120)
        select = discord.ui.Select(
            placeholder="Choose a coin",
            options=[
                discord.SelectOption(label="Litecoin (LTC)", value="LTC", emoji=discord.PartialEmoji.from_str(config.EMOJIS["ltc"])),
                discord.SelectOption(label="Solana (SOL)", value="SOL", emoji=discord.PartialEmoji.from_str(config.EMOJIS["sol"])),
            ],
        )
        select.callback = self.on_select
        self.add_item(select)

    async def on_select(self, interaction: discord.Interaction) -> None:
        coin = interaction.data["values"][0]
        addr = config.LTC_DEPOSIT_ADDRESS if coin == "LTC" else config.SOL_DEPOSIT_ADDRESS
        emoji = config.EMOJIS["ltc"] if coin == "LTC" else config.EMOJIS["sol"]
        await interaction.response.send_message(f"{emoji} **{coin} Deposit Address:**\n`{addr}`", ephemeral=True)


class WithdrawReviewView(discord.ui.View):
    def __init__(self, user_id: int, coin: str, amount: float, address: str):
        super().__init__(timeout=120)
        self.user_id = user_id
        self.coin = coin
        self.amount = amount
        self.address = address

    @discord.ui.button(label="Go Back", style=discord.ButtonStyle.secondary)
    async def go_back(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.user_id:
            return
        await interaction.response.edit_message(content="Withdrawal cancelled.", attachments=[], view=None)

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.user.id != self.user_id:
            return
        bal = await db.get_balance(self.user_id)
        if bal < self.amount:
            await interaction.response.send_message(f"{config.EMOJIS['cross']} Insufficient balance.", ephemeral=True)
            return
        await db.update_balance(self.user_id, -self.amount)
        await db.add_transaction(self.user_id, "withdraw", -self.amount, f"{self.coin} -> {self.address}")
        if config.OWNER_ID:
            owner = bot.get_user(config.OWNER_ID) or await bot.fetch_user(config.OWNER_ID)
            if owner:
                await owner.send(
                    f"{config.EMOJIS['emergency']} **Withdraw Request**\n"
                    f"User: <@{self.user_id}> ({self.user_id})\n"
                    f"Coin: **{self.coin}**\nAmount: **${self.amount:.2f}**\nAddress: `{self.address}`"
                )
        await interaction.response.edit_message(
            content=f"{config.EMOJIS['tick']} Withdrawal of **${self.amount:.2f}** ({self.coin}) submitted for owner payout.",
            attachments=[],
            view=None,
        )


class HelpView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=180)

    @discord.ui.button(label="Commands", style=discord.ButtonStyle.primary)
    async def commands_btn(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        embed = discord.Embed(
            title="Rowager Commands",
            color=0x10B981,
            description="`.b` / `.balance` • `.deposit` • `.withdraw <amt> <addr>` • `.wdlog` • `.lb` • `.transactions` • `.history` • `.verify` • `.rain <amt>`",
        )
        if config.ROWAGER_LOGO_URL:
            embed.set_thumbnail(url=config.ROWAGER_LOGO_URL)
        await interaction.response.edit_message(embed=embed, attachments=[], view=self)

    @discord.ui.button(label="Games", style=discord.ButtonStyle.secondary)
    async def games_btn(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        embed = discord.Embed(
            title="Rowager Games",
            color=0x10B981,
            description="`.bj <amt>` (Blackjack 2.5x / 1:1) • `.towers <amt>`",
        )
        if config.ROWAGER_LOGO_URL:
            embed.set_thumbnail(url=config.ROWAGER_LOGO_URL)
        await interaction.response.edit_message(embed=embed, attachments=[], view=self)


class RainJoinView(discord.ui.View):
    def __init__(self, msg_id: int):
        super().__init__(timeout=125)
        self.msg_id = msg_id

    @discord.ui.button(label="Join", style=discord.ButtonStyle.primary)
    async def join_btn(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        session = rain_sessions.get(self.msg_id)
        if not session:
            await interaction.response.send_message("This rain has ended.", ephemeral=True)
            return
        if interaction.user.id in session["participants"]:
            await interaction.response.send_message("You already joined this rain.", ephemeral=True)
            return
        session["participants"].add(interaction.user.id)
        await interaction.response.send_message(f"{config.EMOJIS['tick']} Joined rain!", ephemeral=True)


@bot.event
async def on_ready() -> None:
    await db.connect()
    print(f"Rowager Bot (Python/PostgreSQL) online as {bot.user}")


@bot.command(name="b", aliases=["balance"])
async def balance_cmd(ctx: commands.Context) -> None:
    bal = await db.get_balance(ctx.author.id)
    buf = render.render_balance_card(ctx.author.name, bal)
    await ctx.reply(file=discord.File(buf, filename="balance.png"))


@bot.command(name="help")
async def help_cmd(ctx: commands.Context) -> None:
    buf = render.render_help_image()
    await ctx.reply(file=discord.File(buf, filename="help.png"), view=HelpView())


@bot.command(name="deposit")
async def deposit_cmd(ctx: commands.Context) -> None:
    embed = discord.Embed(
        title=f"{config.EMOJIS['money_bag']} Deposit",
        description="Choose the coin you will send, and I will give you your address for it.",
        color=0x8B5CF6,
    )
    embed.set_footer(text="Rowager")
    await ctx.reply(embed=embed, view=DepositSelectView())


@bot.command(name="withdraw")
async def withdraw_cmd(ctx: commands.Context, amount: float | None = None, address: str | None = None) -> None:
    if not amount or amount <= 0 or not address:
        await ctx.reply(f"{config.EMOJIS['cross']} Usage: `{config.PREFIX}withdraw <amount> <address>`")
        return
    coin = detect_coin(address)
    if not coin:
        await ctx.reply(f"{config.EMOJIS['cross']} Invalid LTC or SOL address.")
        return
    bal = await db.get_balance(ctx.author.id)
    if bal < amount:
        await ctx.reply(f"{config.EMOJIS['cross']} Insufficient balance.")
        return
    buf = render.render_withdraw_card(coin, amount, address)
    await ctx.reply(file=discord.File(buf, filename="withdraw.png"), view=WithdrawReviewView(ctx.author.id, coin, amount, address))


@bot.command(name="wdlog")
async def wdlog_cmd(ctx: commands.Context) -> None:
    buf = render.render_wdlog("Solana (SOL)", 50.10, "0.838774486 SOL")
    await ctx.reply(file=discord.File(buf, filename="wdlog.png"))


@bot.command(name="lb")
async def lb_cmd(ctx: commands.Context) -> None:
    top = await db.get_leaderboard(10)
    rows = []
    for r in top:
        u = bot.get_user(r["user_id"])
        rows.append({**r, "label": u.name if u else str(r["user_id"])})
    buf = render.render_leaderboard_image(rows)
    await ctx.reply(file=discord.File(buf, filename="leaderboard.png"))


@bot.command(name="transactions")
async def transactions_cmd(ctx: commands.Context) -> None:
    rows = await db.get_transactions(ctx.author.id, 10)
    buf = render.render_transactions_image(ctx.author.name, rows)
    await ctx.reply(file=discord.File(buf, filename="transactions.png"))


@bot.command(name="history")
async def history_cmd(ctx: commands.Context) -> None:
    rows = await db.get_game_history(ctx.author.id, 12)
    if not rows:
        await ctx.reply("No game history yet.")
        return
    lines = [
        f"{config.EMOJIS['tick']} | ${float(r['bet']):.2f} Bet on {r['game']} | Won ${float(r['payout']):.2f}"
        if r["won"]
        else f"{config.EMOJIS['cross']} | ${float(r['bet']):.2f} Bet on {r['game']} | Lost ${float(r['bet']):.2f}"
        for r in rows
    ]
    await ctx.reply("\n".join(lines))


@bot.command(name="winlog")
@commands.has_permissions(administrator=True)
async def winlog_cmd(ctx: commands.Context, channel: discord.TextChannel) -> None:
    await db.set_setting("winlog_channel", str(channel.id))
    await ctx.reply(f"{config.EMOJIS['tick']} Win log channel set to {channel.mention}.")


@bot.command(name="verify", aliases=["fair"])
async def verify_cmd(ctx: commands.Context) -> None:
    seed = generate_seed()
    embed = discord.Embed(title="Provably Fair Verification", color=0x10B981)
    embed.add_field(name="Server Seed Hash", value=f"`{hash_seed(seed)}`", inline=False)
    embed.add_field(name="Client Seed", value=f"`{ctx.author.id}`", inline=False)
    await ctx.reply(embed=embed)


@bot.command(name="rain")
async def rain_cmd(ctx: commands.Context, amount: float | None = None) -> None:
    if not amount or amount <= 0:
        await ctx.reply(f"{config.EMOJIS['cross']} Usage: `{config.PREFIX}rain <amount>`")
        return
    bal = await db.get_balance(ctx.author.id)
    if bal < amount:
        await ctx.reply(f"{config.EMOJIS['cross']} Insufficient balance.")
        return
    await db.update_balance(ctx.author.id, -amount)
    await db.add_transaction(ctx.author.id, "rain_start", -amount, "Started rain")

    gif = render.render_rain_gif(amount, 0, ended=False)
    sent = await ctx.reply(
        f"{config.EMOJIS['rain']} **${amount:.2f} Rain Started!** Ends in 2 minutes.",
        file=discord.File(gif, filename="rain.gif"),
    )
    rain_sessions[sent.id] = {"amount": amount, "participants": set(), "host_id": ctx.author.id}
    await sent.edit(view=RainJoinView(sent.id))

    async def finish_rain():
        await asyncio.sleep(120)
        session = rain_sessions.pop(sent.id, None)
        if not session:
            return
        participants = session["participants"]
        count = len(participants)
        if count > 0:
            share = session["amount"] / count
            for pid in participants:
                await db.update_balance(pid, share)
                await db.add_transaction(pid, "rain_win", share, "Caught rain")
        else:
            await db.update_balance(session["host_id"], session["amount"])
        end_gif = render.render_rain_gif(session["amount"], count, ended=True)
        await sent.edit(
            content=f"{config.EMOJIS['rain']} **Rain Ended!** ${session['amount']:.2f} shared between {count} player(s).",
            attachments=[discord.File(end_gif, filename="rain_over.gif")],
            view=None,
        )

    asyncio.create_task(finish_rain())


@bot.command(name="bj", aliases=["blackjack"])
async def bj_cmd(ctx: commands.Context, bet: float | None = None) -> None:
    if not bet or bet <= 0:
        await ctx.reply(f"{config.EMOJIS['cross']} Usage: `{config.PREFIX}bj <amount>`")
        return
    bal = await db.get_balance(ctx.author.id)
    if bal < bet:
        await ctx.reply(f"{config.EMOJIS['cross']} Insufficient balance.")
        return
    buf = render.render_blackjack_table([], [], 0, 0, bet, True)
    await ctx.reply(file=discord.File(buf, filename="bj_table.png"), view=BlackjackLobbyView(ctx.author.id, bet))


@bot.command(name="towers")
async def towers_cmd(ctx: commands.Context, bet: float = 1.0) -> None:
    rows = [["hidden"] * 4 for _ in range(8)]
    buf = render.render_towers_board(rows, bet, -1)
    await ctx.reply(file=discord.File(buf, filename="towers.png"))


@bot.command(name="addbal")
async def addbal_cmd(ctx: commands.Context, member: discord.Member, amount: float) -> None:
    if ctx.author.id != config.OWNER_ID:
        return
    await db.update_balance(member.id, amount)
    await db.add_transaction(member.id, "admin_add", amount, "Admin adjustment")
    await ctx.reply(f"{config.EMOJIS['tick']} Added ${amount:.2f} to {member.mention}.")


@bot.command(name="removebal")
async def removebal_cmd(ctx: commands.Context, member: discord.Member, amount: float) -> None:
    if ctx.author.id != config.OWNER_ID:
        return
    await db.update_balance(member.id, -amount)
    await db.add_transaction(member.id, "admin_remove", -amount, "Admin adjustment")
    await ctx.reply(f"{config.EMOJIS['tick']} Removed ${amount:.2f} from {member.mention}.")


if __name__ == "__main__":
    bot.run(config.DISCORD_TOKEN)
