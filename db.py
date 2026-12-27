import asyncpg
from typing import Any


class Database:
    def __init__(self, dsn: str):
        self.dsn = dsn
        self.pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self.pool = await asyncpg.create_pool(dsn=self.dsn, min_size=1, max_size=10)
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT PRIMARY KEY,
                    balance NUMERIC(18, 4) NOT NULL DEFAULT 0,
                    client_seed TEXT NOT NULL DEFAULT '',
                    server_seed TEXT NOT NULL DEFAULT '',
                    nonce INT NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS transactions (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    tx_type TEXT NOT NULL,
                    amount NUMERIC(18, 4) NOT NULL,
                    details TEXT NOT NULL DEFAULT '',
                    created_at BIGINT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS game_history (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    game TEXT NOT NULL,
                    bet NUMERIC(18, 4) NOT NULL,
                    payout NUMERIC(18, 4) NOT NULL,
                    multiplier NUMERIC(10, 2) NOT NULL,
                    won BOOLEAN NOT NULL,
                    created_at BIGINT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

    async def close(self) -> None:
        if self.pool:
            await self.pool.close()

    async def ensure_user(self, user_id: int) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO users (user_id, balance) VALUES ($1, 0) ON CONFLICT (user_id) DO NOTHING",
                user_id,
            )

    async def get_balance(self, user_id: int) -> float:
        await self.ensure_user(user_id)
        async with self.pool.acquire() as conn:
            val = await conn.fetchval("SELECT balance FROM users WHERE user_id = $1", user_id)
            return float(val or 0)

    async def update_balance(self, user_id: int, delta: float) -> float:
        await self.ensure_user(user_id)
        async with self.pool.acquire() as conn:
            val = await conn.fetchval(
                "UPDATE users SET balance = ROUND(balance + $2::numeric, 4) WHERE user_id = $1 RETURNING balance",
                user_id,
                delta,
            )
            return float(val or 0)

    async def add_transaction(self, user_id: int, tx_type: str, amount: float, details: str = "") -> None:
        import time
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO transactions (user_id, tx_type, amount, details, created_at) VALUES ($1, $2, $3, $4, $5)",
                user_id,
                tx_type,
                amount,
                details,
                int(time.time() * 1000),
            )

    async def get_transactions(self, user_id: int, limit: int = 10) -> list[dict[str, Any]]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT tx_type, amount, details, created_at FROM transactions WHERE user_id = $1 ORDER BY created_at DESC LIMIT $2",
                user_id,
                limit,
            )
            return [dict(r) for r in rows]

    async def add_game_history(
        self, user_id: int, game: str, bet: float, payout: float, multiplier: float, won: bool
    ) -> None:
        import time
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO game_history (user_id, game, bet, payout, multiplier, won, created_at) VALUES ($1, $2, $3, $4, $5, $6, $7)",
                user_id,
                game,
                bet,
                payout,
                multiplier,
                won,
                int(time.time() * 1000),
            )

    async def get_game_history(self, user_id: int, limit: int = 12) -> list[dict[str, Any]]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT game, bet, payout, multiplier, won, created_at FROM game_history WHERE user_id = $1 ORDER BY created_at DESC LIMIT $2",
                user_id,
                limit,
            )
            return [dict(r) for r in rows]

    async def get_leaderboard(self, limit: int = 10) -> list[dict[str, Any]]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT user_id, balance FROM users ORDER BY balance DESC LIMIT $1",
                limit,
            )
            return [dict(r) for r in rows]

    async def set_setting(self, key: str, value: str) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO settings (key, value) VALUES ($1, $2) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                key,
                value,
            )

    async def get_setting(self, key: str) -> str | None:
        async with self.pool.acquire() as conn:
            return await conn.fetchval("SELECT value FROM settings WHERE key = $1", key)
