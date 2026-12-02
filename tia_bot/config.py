import os
from dotenv import load_dotenv

load_dotenv()

def _csv_ids(value: str) -> set[int]:
    result = set()
    for item in (value or "").split(","):
        item = item.strip()
        if item:
            try:
                result.add(int(item))
            except ValueError:
                raise RuntimeError(f"Invalid Telegram numeric ID in ADMIN_IDS: {item}")
    return result

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
DATABASE_NAME = os.getenv("DATABASE_NAME", "tia_intelligence").strip()
FOUNDER_ID = int(os.getenv("FOUNDER_ID", "0"))
ADMIN_IDS = _csv_ids(os.getenv("ADMIN_IDS", ""))
PUBLIC_CHANNEL = os.getenv("PUBLIC_CHANNEL", "").strip()
ENABLE_PUBLIC_ALERTS = os.getenv("ENABLE_PUBLIC_ALERTS", "false").lower() == "true"
ORGANIZATION_NAME = os.getenv("ORGANIZATION_NAME", "T.I.A – Telegram Intelligence Agency")

def validate_config():
    missing = []
    if not BOT_TOKEN:
        missing.append("BOT_TOKEN")
    if not MONGODB_URI:
        missing.append("MONGODB_URI")
    if FOUNDER_ID <= 0:
        missing.append("FOUNDER_ID")
    if missing:
        raise RuntimeError("Missing or invalid environment settings: " + ", ".join(missing))
