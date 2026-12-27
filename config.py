import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/rowager")
PREFIX = os.getenv("PREFIX", ".")

LTC_DEPOSIT_ADDRESS = os.getenv("LTC_DEPOSIT_ADDRESS", "SET_LTC_ADDRESS_IN_ENV")
SOL_DEPOSIT_ADDRESS = os.getenv("SOL_DEPOSIT_ADDRESS", "SET_SOL_ADDRESS_IN_ENV")
ROWAGER_LOGO_URL = os.getenv("ROWAGER_LOGO_URL", "")
WINLOG_CHANNEL_ID = int(os.getenv("WINLOG_CHANNEL_ID", "0") or 0)

EMOJIS = {
    "rain": "<:Lx_cloud:1586291360221372539>",
    "diamond": "<:white_gem:1586290872721350658>",
    "bomb": "<:bomb:1586290979466649654>",
    "ltc": "<:ltc:1586290009403826206>",
    "sol": "<:sol:1586289983319445516>",
    "tick": "<:tick_yes:1586290135526416444>",
    "emergency": "<:emergency:1586290191549857823>",
    "cross": "<:cross:1586290098713141313>",
    "money_bag": "<:money_bag:1586291572394295369>",
}
