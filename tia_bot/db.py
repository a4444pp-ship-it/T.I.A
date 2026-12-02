from datetime import datetime, timezone
from pymongo import AsyncMongoClient, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError
from .config import MONGODB_URI, DATABASE_NAME

client = None
db = None

def utcnow():
    return datetime.now(timezone.utc)

async def connect():
    global client, db
    client = AsyncMongoClient(MONGODB_URI, serverSelectionTimeoutMS=15000)
    await client.admin.command("ping")
    db = client[DATABASE_NAME]
    await db.members.create_index("user_id", unique=True)
    await db.cases.create_index("case_id", unique=True)
    await db.cases.create_index([("created_at", DESCENDING)])
    await db.cases.create_index([("status", ASCENDING), ("created_at", DESCENDING)])
    await db.audit.create_index([("created_at", DESCENDING)])
    await db.alerts.create_index([("created_at", DESCENDING)])
    return db

async def close():
    global client
    if client:
        await client.close()

async def audit(actor_id: int, action: str, details: dict | None = None):
    await db.audit.insert_one({
        "actor_id": actor_id,
        "action": action,
        "details": details or {},
        "created_at": utcnow()
    })

async def get_member(user_id: int):
    return await db.members.find_one({"user_id": user_id})

async def create_case(case_doc: dict):
    await db.cases.insert_one(case_doc)

async def next_case_number():
    doc = await db.counters.find_one_and_update(
        {"_id": "case_counter"},
        {"$inc": {"value": 1}},
        upsert=True,
        return_document=True
    )
    return int(doc["value"])

async def safe_case(case_id: str):
    return await db.cases.find_one({"case_id": case_id})
