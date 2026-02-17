import os
import time
from supabase import create_client
from dotenv import load_dotenv


# ------------------------------------------------
# LOAD ENVIRONMENT
# ------------------------------------------------

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_DEBUG = os.getenv("SUPABASE_DEBUG", "false").lower() == "true"

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "Supabase credentials missing. "
        "Check backend/.env for SUPABASE_URL and SUPABASE_KEY."
    )


# ------------------------------------------------
# CLIENT CREATION WITH RETRY
# ------------------------------------------------

def _create_client_with_retry(retries: int = 3, delay: float = 0.5):
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            start = time.time()

            client = create_client(SUPABASE_URL, SUPABASE_KEY)

            duration = round((time.time() - start) * 1000, 2)

            print(f"[Supabase] Client initialized ({duration}ms)")

            return client

        except Exception as e:
            last_error = e
            print(f"[Supabase] Init attempt {attempt} failed:", e)
            time.sleep(delay)

    raise RuntimeError(f"Failed to initialize Supabase client: {last_error}")


supabase = _create_client_with_retry()


# ------------------------------------------------
# OPTIONAL HEALTH CHECK
# ------------------------------------------------

def check_connection():
    """
    Lightweight DB ping.
    Useful for startup diagnostics or monitoring.
    """

    try:
        start = time.time()

        # simple metadata query
        supabase.table("sessions").select("id").limit(1).execute()

        duration = round((time.time() - start) * 1000, 2)

        if SUPABASE_DEBUG:
            print(f"[Supabase] Health check OK ({duration}ms)")

        return True

    except Exception as e:
        print("[Supabase] Health check failed:", e)
        return False


# Run health check once at startup
check_connection()