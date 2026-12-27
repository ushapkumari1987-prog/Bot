import io
from PIL import Image, ImageDraw, ImageFont
from bot.utils.cards import get_card_image_path


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _to_png_bytes(img: Image.Image) -> io.BytesIO:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def render_balance_card(username: str, balance: float) -> io.BytesIO:
    img = Image.new("RGB", (720, 260), "#0c1f19")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([24, 24, 696, 236], radius=20, fill="#122e25", outline="#245947", width=2)
    draw.text((54, 52), "ROWAGER", fill="#a3c9ba", font=_font(20, True))
    draw.text((54, 92), username, fill="#d1fae5", font=_font(22, False))
    draw.text((54, 150), f"${balance:.2f}", fill="#86efac", font=_font(62, True))
    return _to_png_bytes(img)


def render_withdraw_card(coin: str, amount: float, address: str) -> io.BytesIO:
    img = Image.new("RGB", (800, 320), "#0b1e18")
    draw = ImageDraw.Draw(img)
    draw.text((32, 26), "Rowager", fill="#ffffff", font=_font(26, True))
    draw.text((600, 30), "Review Withdrawal", fill="#8ca89c", font=_font(18, False))

    draw.rounded_rectangle([32, 74, 768, 190], radius=14, fill="#122d24", outline="#265344", width=1)
    draw.text((56, 94), f"{coin} Withdrawal", fill="#ffffff", font=_font(22, True))
    draw.text((56, 134), f"${amount:.2f}", fill="#86efac", font=_font(40, True))

    draw.rounded_rectangle([32, 208, 768, 290], radius=14, fill="#122d24", outline="#265344", width=1)
    draw.text((56, 224), "DESTINATION", fill="#8ca89c", font=_font(14, True))
    draw.text((56, 254), address[:58], fill="#e5e7eb", font=_font(17, True))
    return _to_png_bytes(img)


def render_wdlog(coin: str, amount_usd: float, coin_amount: str) -> io.BytesIO:
    img = Image.new("RGB", (860, 120), "#0d0f14")
    draw = ImageDraw.Draw(img)
    for x, label in [(36, "CASHIER"), (260, "CRYPTO"), (480, "AMOUNT"), (660, "COIN AMOUNT")]:
        draw.text((x, 14), label, fill="#6b7280", font=_font(14, True))
    draw.rounded_rectangle([20, 40, 840, 102], radius=12, fill="#161922")
    draw.rectangle([20, 48, 26, 94], fill="#22c55e")
    draw.text((46, 60), "Withdrawal", fill="#ffffff", font=_font(20, True))
    draw.text((260, 60), coin, fill="#ffffff", font=_font(20, True))
    draw.text((480, 60), f"${amount_usd:.2f}", fill="#4ade80", font=_font(20, True))
    draw.text((660, 60), coin_amount, fill="#e5e7eb", font=_font(20, True))
    return _to_png_bytes(img)


def render_winlog(username: str, game: str, bet: float, multiplier: float, payout: float, won: bool) -> io.BytesIO:
    img = Image.new("RGB", (860, 100), "#0b1e18")
    draw = ImageDraw.Draw(img)
    for x, label in [(28, "USER"), (250, "GAME"), (420, "BET"), (550, "MULTIPLIER"), (710, "PAYOUT")]:
        draw.text((x, 12), label, fill="#8ca89c", font=_font(13, True))
    draw.rounded_rectangle([16, 34, 844, 86], radius=10, fill="#122e25")
    draw.text((28, 50), username[:16], fill="#ffffff", font=_font(18, True))
    draw.text((250, 50), game, fill="#ffffff", font=_font(18, True))
    draw.text((420, 50), f"${bet:.2f}", fill="#ffffff", font=_font(18, True))
    draw.text((550, 50), f"{multiplier:.2f}x", fill="#a3e635" if won else "#f87171", font=_font(18, True))
    draw.text((710, 50), f"${payout:.2f}", fill="#facc15" if won else "#9ca3af", font=_font(18, True))
    return _to_png_bytes(img)


def render_help_image() -> io.BytesIO:
    img = Image.new("RGB", (900, 320), "#0b1e18")
    draw = ImageDraw.Draw(img)
    draw.text((40, 32), "Rowager", fill="#ffffff", font=_font(34, True))
    draw.text((810, 38), "Help", fill="#8ca89c", font=_font(22, False))
    draw.line([(40, 88), (860, 88)], fill="#245947", width=2)

    draw.rounded_rectangle([40, 128, 436, 276], radius=18, fill="#122e25", outline="#2e6b56", width=2)
    draw.text((70, 158), "Commands", fill="#ffffff", font=_font(30, True))
    draw.text((70, 206), "Balance, deposits, rewards & more", fill="#9ca3af", font=_font(18, False))

    draw.rounded_rectangle([464, 128, 860, 276], radius=18, fill="#122e25", outline="#2e6b56", width=2)
    draw.text((494, 158), "Games", fill="#ffffff", font=_font(30, True))
    draw.text((494, 206), "Blackjack, Mines, Towers & Rain", fill="#9ca3af", font=_font(18, False))
    return _to_png_bytes(img)


def render_transactions_image(username: str, rows: list[dict]) -> io.BytesIO:
    height = max(260, 120 + len(rows) * 46)
    img = Image.new("RGB", (820, height), "#0b1e18")
    draw = ImageDraw.Draw(img)
    draw.text((32, 26), f"Transactions — {username}", fill="#ffffff", font=_font(26, True))
    if not rows:
        draw.text((32, 96), "No transactions found.", fill="#9ca3af", font=_font(20, False))
        return _to_png_bytes(img)
    for idx, tx in enumerate(rows):
        y = 84 + idx * 46
        draw.rounded_rectangle([28, y, 792, y + 38], radius=8, fill="#122e25")
        amt = float(tx["amount"])
        draw.text((44, y + 9), str(tx["tx_type"]).upper(), fill="#a7f3d0", font=_font(16, True))
        draw.text((220, y + 9), f"{'+' if amt >= 0 else ''}${amt:.2f}", fill="#4ade80" if amt >= 0 else "#f87171", font=_font(16, True))
        draw.text((360, y + 10), str(tx.get("details", ""))[:48], fill="#d1d5db", font=_font(15, False))
    return _to_png_bytes(img)


def render_leaderboard_image(rows: list[dict]) -> io.BytesIO:
    height = 130 + max(len(rows), 1) * 52
    img = Image.new("RGB", (760, height), "#0b1e18")
    draw = ImageDraw.Draw(img)
    draw.text((34, 28), "ROWAGER LEADERBOARD", fill="#facc15", font=_font(28, True))
    for idx, r in enumerate(rows):
        y = 84 + idx * 52
        fill = "#1c4033" if idx == 0 else "#122e25"
        draw.rounded_rectangle([28, y, 732, y + 42], radius=10, fill=fill)
        label = r.get("label") or str(r["user_id"])
        draw.text((46, y + 11), f"#{idx + 1}  {label}", fill="#ffffff", font=_font(18, True))
        draw.text((590, y + 11), f"${float(r['balance']):.2f}", fill="#4ade80", font=_font(18, True))
    return _to_png_bytes(img)


def render_rain_gif(amount: float, players: int, ended: bool = False) -> io.BytesIO:
    width, height = 800, 360
    frames = []
    count_frames = 1 if ended else 8
    for f in range(count_frames):
        frame = Image.new("RGB", (width, height), "#0b2948")
        draw = ImageDraw.Draw(frame)
        # Water streaks (no falling coins)
        for i in range(36):
            rx = (i * 53 + f * 17) % width
            ry = (i * 71 + f * 48) % height
            draw.line([(rx, ry), (rx - 6, ry + 26)], fill="#7dd3fc", width=2)
        draw.text((36, 30), "RAIN OVER" if ended else "RAINING", fill="#ffffff", font=_font(28, True))
        amt_txt = f"${amount:.2f}"
        draw.text((310, 130), amt_txt, fill="#38bdf8", font=_font(64, True))
        sub = f"SHARED BY {players} PLAYERS" if ended else f"{players} JOINED • CLICK JOIN BELOW"
        draw.text((220, 225), sub, fill="#e0f2fe", font=_font(22, True))
        frames.append(frame)

    buf = io.BytesIO()
    frames[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=90,
        loop=0,
    )
    buf.seek(0)
    return buf


def _draw_card(canvas: Image.Image, card: dict | None, x: int, y: int, w: int, h: int, hidden: bool = False) -> None:
    draw = ImageDraw.Draw(canvas)
    if hidden or card is None:
        draw.rounded_rectangle([x, y, x + w, y + h], radius=10, fill="#1e3a5f", outline="#93c5fd", width=2)
        return
    img_path = get_card_image_path(card)
    if img_path:
        card_img = Image.open(img_path).convert("RGBA").resize((w, h))
        canvas.paste(card_img, (x, y), card_img)
        return
    draw.rounded_rectangle([x, y, x + w, y + h], radius=10, fill="#ffffff", outline="#d1d5db", width=2)
    is_red = card["suit"] in ("hearts", "diamonds")
    color = "#dc2626" if is_red else "#111827"
    draw.text((x + 10, y + 10), card["label"], fill=color, font=_font(22, True))
    draw.text((x + 10, y + 36), card["symbol"], fill=color, font=_font(20, False))
    draw.text((x + w // 2 - 12, y + h // 2 - 16), card["symbol"], fill=color, font=_font(34, False))


def render_blackjack_table(
    dealer_hand: list[dict],
    player_hand: list[dict],
    dealer_total: int,
    player_total: int,
    bet: float,
    hide_dealer_hole: bool = True,
    status_text: str = "",
) -> io.BytesIO:
    img = Image.new("RGB", (720, 520), "#09111f")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([40, 24, 680, 496], radius=48, fill="#243a56", outline="#3b597e", width=6)

    # Deck stack
    _draw_card(img, None, 560, 48, 72, 102, hidden=True)
    _draw_card(img, None, 566, 44, 72, 102, hidden=True)

    for i, card in enumerate(dealer_hand):
        hidden = hide_dealer_hole and i == len(dealer_hand) - 1 and len(dealer_hand) >= 2
        _draw_card(img, card, 240 + i * 74, 70, 88, 126, hidden=hidden)
    if dealer_hand:
        draw.rounded_rectangle([320, 208, 380, 238], radius=12, fill="#111827")
        draw.text((340, 214), str(dealer_total), fill="#ffffff", font=_font(16, True))

    for i, card in enumerate(player_hand):
        _draw_card(img, card, 210 + i * 68, 286, 88, 126, hidden=False)
    if player_hand:
        pill_fill = "#ef4444" if player_total > 21 else "#111827"
        draw.rounded_rectangle([320, 422, 380, 452], radius=12, fill=pill_fill)
        draw.text((340, 428), str(player_total), fill="#ffffff", font=_font(16, True))

    draw.rounded_rectangle([290, 458, 430, 490], radius=16, fill="#0f172a")
    draw.text((328, 464), f"${bet:.2f}", fill="#4ade80", font=_font(18, True))

    if status_text:
        draw.text((250, 250), status_text, fill="#fde047", font=_font(22, True))

    return _to_png_bytes(img)


def render_towers_board(rows: list[list[str]], bet: float, busted_row: int = -1) -> io.BytesIO:
    img = Image.new("RGB", (560, 620), "#140c16")
    draw = ImageDraw.Draw(img)
    draw.text((32, 24), "TOWERS", fill="#e5e7eb", font=_font(22, True))
    draw.text((440, 24), f"${bet:.2f}", fill="#facc15", font=_font(22, True))

    mults = [1.27, 1.69, 2.25, 3.00, 4.00, 5.34, 7.12, 9.49]
    for r in range(8):
        y = 500 - r * 58
        for c in range(4):
            x = 36 + c * 106
            cell = rows[r][c] if r < len(rows) and c < len(rows[r]) else "hidden"
            fill = "#7f1d1d" if cell == "bomb" else "#14532d" if cell == "gem" else "#241c2c"
            outline = "#ef4444" if cell == "bomb" else "#3b2d4a"
            draw.rounded_rectangle([x, y, x + 96, y + 46], radius=8, fill=fill, outline=outline, width=1)
            if cell == "gem":
                draw.text((x + 40, y + 12), "◆", fill="#34d399", font=_font(20, True))
            elif cell == "bomb":
                draw.text((x + 38, y + 12), "☠", fill="#f87171", font=_font(20, True))
        draw.text((470, y + 13), f"{mults[r]:.2f}x", fill="#9ca3af", font=_font(16, True))

    if busted_row >= 0:
        draw.rounded_rectangle([140, 562, 420, 600], radius=18, outline="#ef4444", width=2)
        draw.text((185, 572), f"BUSTED ON ROW {busted_row + 1}", fill="#f87171", font=_font(16, True))

    return _to_png_bytes(img)
