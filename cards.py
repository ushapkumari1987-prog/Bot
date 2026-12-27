import random
from pathlib import Path

SUITS = ["hearts", "diamonds", "clubs", "spades"]
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "jack", "queen", "king", "ace"]

RANK_LABELS = {
    "2": "2", "3": "3", "4": "4", "5": "5", "6": "6", "7": "7", "8": "8", "9": "9", "10": "10",
    "jack": "J", "queen": "Q", "king": "K", "ace": "A",
}

SUIT_SYMBOLS = {
    "hearts": "♥",
    "diamonds": "♦",
    "clubs": "♣",
    "spades": "♠",
}


def create_deck() -> list[dict]:
    deck = [
        {"rank": r, "suit": s, "label": RANK_LABELS[r], "symbol": SUIT_SYMBOLS[s]}
        for s in SUITS
        for r in RANKS
    ]
    random.shuffle(deck)
    return deck


def hand_value(hand: list[dict]) -> int:
    total = 0
    aces = 0
    for card in hand:
        rank = card["rank"]
        if rank == "ace":
            aces += 1
            total += 11
        elif rank in ("jack", "queen", "king"):
            total += 10
        else:
            total += int(rank)
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    return total


def get_card_image_path(card: dict) -> Path | None:
    base = Path(__file__).resolve().parent.parent.parent / "assets" / "cards"
    candidates = [
        f"{card['rank']}_of_{card['suit']}.png",
        f"{card['rank']}_of_{card['suit'][:-1]}.png",  # e.g. king_of_diamond.png
        f"{card['label']}_of_{card['suit']}.png",
    ]
    for name in candidates:
        full = base / name
        if full.exists():
            return full
    return None
