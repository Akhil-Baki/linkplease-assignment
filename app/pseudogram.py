import os
import httpx
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://pseudogram-api.onrender.com"
API_KEY = os.getenv("PSEUDOGRAM_API_KEY")


def send_dm(recipient_user_id, message, comment_id, idempotency_key):
    response = httpx.post(
        f"{BASE_URL}/v1/dm/send",
        json={
            "recipient_user_id": recipient_user_id,
            "message": message,
            "comment_id": comment_id
        },
        headers={
            "X-API-Key": API_KEY,
            "Idempotency-Key": idempotency_key
        },
        timeout=20
    )

    return response


def get_dm_status(dm_id):
    response = httpx.get(
        f"{BASE_URL}/v1/dm/{dm_id}",
        headers={
            "X-API-Key": API_KEY
        },
        timeout=20
    )

    return response