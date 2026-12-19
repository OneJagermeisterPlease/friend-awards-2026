import os

import psycopg


def healthy() -> bool:
    url = os.environ.get("AWARDS_DATABASE_URL", "").replace("postgresql+psycopg://", "postgresql://")
    if not url.startswith("postgresql://"):
        return False
    try:
        with psycopg.connect(url, connect_timeout=2) as connection:
            result = connection.execute(
                "SELECT checked_at IS NOT NULL AND "
                "clock_timestamp() - checked_at < interval '120 seconds' "
                "FROM telegram_poll_state WHERE id = 1"
            ).fetchone()
            return bool(result and result[0])
    except psycopg.Error:
        return False


if __name__ == "__main__":
    raise SystemExit(0 if healthy() else 1)
