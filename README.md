# Rowager Discord Bot (Python + PostgreSQL)

## Setup
1. Create a virtual environment and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in `DISCORD_TOKEN`, `OWNER_ID`, `DATABASE_URL`, deposit addresses, and `ROWAGER_LOGO_URL`.
3. Drop your playing card PNGs into `assets/cards/` (e.g., `ace_of_hearts.png`, `king_of_diamond.png`, `card_back.png`). Vector fallback is built in.
4. Run the bot:
   ```bash
   python main.py
   ```
