import hashlib
import re
import secrets


def detect_coin(address: str) -> str | None:
    if not address:
        return None
    addr = address.strip()
    if re.match(r"^(ltc1[a-zA-HJ-NP-Z0-9]{25,62}|[LM3][a-km-zA-HJ-NP-Z1-9]{26,33})$", addr):
        return "LTC"
    if re.match(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$", addr):
        return "SOL"
    return None


def generate_seed() -> str:
    return secrets.token_hex(16)


def hash_seed(seed: str) -> str:
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()
