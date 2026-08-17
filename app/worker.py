import time
import threading

from app.database import get_db
from app.pseudogram import send_dm, get_dm_status


MAX_ATTEMPTS = 3
SEND_INTERVAL = 6


def process_queue():
    while True:
        try:
            process_one()
        except Exception as e:
            print("Worker error:", e)

        time.sleep(1)


def process_one():
    conn = get_db()

    record = conn.execute(
        """
        SELECT *
        FROM dm_records
        WHERE status = 'queued'
        AND attempts < ?
        ORDER BY id
        LIMIT 1
        """,
        (MAX_ATTEMPTS,)
    ).fetchone()

    conn.close()

    if not record:
        return

    print("Sending DM:", record["id"])

    try:
        response = send_dm(
            record["user_id"],
            record["message"],
            record["comment_id"],
            f"dm-{record['id']}"
        )

        conn = get_db()

        if response.status_code in (200, 202):
            result = response.json()

            conn.execute(
                """
                UPDATE dm_records
                SET status = 'accepted',
                    dm_id = ?,
                    attempts = attempts + 1
                WHERE id = ?
                """,
                (result["dm_id"], record["id"])
            )

            print("DM accepted:", result["dm_id"])

        elif response.status_code == 429:
            retry_after = int(
                response.headers.get("Retry-After", "10")
            )

            conn.close()

            print("Rate limited. Waiting", retry_after, "seconds")
            time.sleep(retry_after)
            return

        elif response.status_code == 500:
            conn.execute(
                """
                UPDATE dm_records
                SET attempts = attempts + 1
                WHERE id = ?
                """,
                (record["id"],)
            )

            print("Temporary error. Will retry.")

        else:
            conn.execute(
                """
                UPDATE dm_records
                SET status = 'failed',
                    attempts = attempts + 1
                WHERE id = ?
                """,
                (record["id"],)
            )

            print("DM permanently failed:", response.status_code)

        conn.commit()
        conn.close()

        time.sleep(SEND_INTERVAL)

    except Exception as e:
        print("Send error:", e)

        conn = get_db()

        conn.execute(
            """
            UPDATE dm_records
            SET attempts = attempts + 1
            WHERE id = ?
            """,
            (record["id"],)
        )

        conn.commit()
        conn.close()


def check_accepted_dms():
    conn = get_db()

    records = conn.execute(
        """
        SELECT *
        FROM dm_records
        WHERE status = 'accepted'
        """
    ).fetchall()

    conn.close()

    for record in records:
        try:
            response = get_dm_status(record["dm_id"])

            if response.status_code != 200:
                continue

            result = response.json()
            status = result["status"]

            conn = get_db()

            if status == "delivered":
                conn.execute(
                    """
                    UPDATE dm_records
                    SET status = 'sent'
                    WHERE id = ?
                    """,
                    (record["id"],)
                )

                print("DM delivered:", record["dm_id"])

            elif status == "failed":

                if record["attempts"] < MAX_ATTEMPTS:
                    conn.execute(
                        """
                        UPDATE dm_records
                        SET status = 'queued'
                        WHERE id = ?
                        """,
                        (record["id"],)
                    )

                    print("DM failed. Retrying:", record["dm_id"])

                else:
                    conn.execute(
                        """
                        UPDATE dm_records
                        SET status = 'failed'
                        WHERE id = ?
                        """,
                        (record["id"],)
                    )

                    print("DM permanently failed:", record["dm_id"])

            conn.commit()
            conn.close()

        except Exception as e:
            print("Status check error:", e)


def start_worker():
    thread = threading.Thread(
        target=process_queue,
        daemon=True
    )

    thread.start()

    status_thread = threading.Thread(
        target=status_loop,
        daemon=True
    )

    status_thread.start()


def status_loop():
    while True:
        try:
            check_accepted_dms()
        except Exception as e:
            print("Status worker error:", e)

        time.sleep(3)