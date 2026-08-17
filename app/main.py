from fastapi import FastAPI
from pydantic import BaseModel
import uuid
from app.worker import start_worker
from app.database import get_db, init_db
from app.pseudogram import send_dm

app = FastAPI()

init_db()

start_worker()
class Rule(BaseModel):
    keyword: str
    dm_message: str


class WebhookEvent(BaseModel):
    event_id: str
    event_type: str
    sent_at: str
    data: dict


@app.get("/")
def home():
    return {"message": "LinkPlease API is running"}


@app.post("/rules", status_code=201)
def create_rule(rule: Rule):
    rule_id = str(uuid.uuid4())

    conn = get_db()

    conn.execute(
        "INSERT INTO rules (rule_id, keyword, dm_message) VALUES (?, ?, ?)",
        (rule_id, rule.keyword, rule.dm_message)
    )

    conn.commit()
    conn.close()

    return {
        "rule_id": rule_id,
        "keyword": rule.keyword,
        "dm_message": rule.dm_message
    }


@app.post("/webhook")
def webhook(event: WebhookEvent):
    conn = get_db()

    existing = conn.execute(
        "SELECT event_id FROM events WHERE event_id = ?",
        (event.event_id,)
    ).fetchone()

    if existing:
        conn.execute(
        "UPDATE stats SET duplicates_blocked = duplicates_blocked + 1 WHERE id = 1"
    )
        conn.commit()
        conn.close()
        return {"status": "duplicate"}


    conn.execute(
        "INSERT INTO events (event_id) VALUES (?)",
        (event.event_id,)
    )

    if event.event_type != "comment.created":
        conn.commit()
        conn.close()
        return {"status": "ignored"}

    data = event.data
    text = data.get("text", "")
    user = data.get("from", {})

    user_id = user.get("user_id")
    comment_id = data.get("comment_id")

    if not text or not user_id or not comment_id:
        conn.commit()
        conn.close()
        return {"status": "ignored"}

    rules = conn.execute(
        "SELECT rule_id, keyword, dm_message FROM rules"
    ).fetchall()

    queued = False
    duplicate = False

    for rule in rules:

        if rule["keyword"].lower() in text.lower():

            existing_dm = conn.execute(
                """
                SELECT id FROM dm_records
                WHERE rule_id = ? AND user_id = ?
                """,
                (rule["rule_id"], user_id)
            ).fetchone()

            if existing_dm:
                conn.execute(
                    "UPDATE stats SET duplicates_blocked = duplicates_blocked + 1 WHERE id = 1"
                )
                duplicate = True
                continue

            conn.execute(
                """
                INSERT INTO dm_records
                (rule_id, user_id, comment_id, message, status)
                VALUES (?, ?, ?, ?, 'queued')
                """,
                (
                    rule["rule_id"],
                    user_id,
                    comment_id,
                    rule["dm_message"]
                )
            )

            queued = True

    conn.commit()
    conn.close()

    

    if duplicate:
        return {"status": "duplicate_blocked"}

    return {"status": "queued"}
@app.get("/stats")
def stats():
    conn = get_db()

    sent = conn.execute(
        "SELECT COUNT(*) FROM dm_records WHERE status = 'sent'"
    ).fetchone()[0]

    failed = conn.execute(
        "SELECT COUNT(*) FROM dm_records WHERE status = 'failed'"
    ).fetchone()[0]

    queued = conn.execute(
        "SELECT COUNT(*) FROM dm_records WHERE status IN ('queued', 'accepted')"
    ).fetchone()[0]

    duplicates = conn.execute(
        "SELECT duplicates_blocked FROM stats WHERE id = 1"
    ).fetchone()[0]

    conn.close()

    return {
        "sent": sent,
        "failed": failed,
        "queued": queued,
        "duplicates_blocked": duplicates
    }


