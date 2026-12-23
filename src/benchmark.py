"""Benchmark SQLite window-function cohorts and B-tree index query plans
on 40,000 reproducible synthetic events."""
import json
import random
import sqlite3
import time
from pathlib import Path


def run(n_events: int = 40_000, seed: int = 99) -> dict:
    rng = random.Random(seed)
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            month_idx INTEGER NOT NULL,
            value_cents INTEGER NOT NULL
        );
        """
    )
    types = ["view", "signup", "purchase", "renew"]
    rows = [
        (rng.randint(1, 5000), rng.choice(types), rng.randint(1, 6), rng.randint(100, 9000))
        for _ in range(n_events)
    ]
    conn.executemany("INSERT INTO events(user_id, event_type, month_idx, value_cents) VALUES (?,?,?,?)", rows)

    query = """
        SELECT month_idx, COUNT(*), SUM(value_cents)
        FROM events
        WHERE event_type = 'purchase' AND month_idx = 4
        GROUP BY month_idx
    """

    def time_query(q: str, repeats: int = 8) -> float:
        t0 = time.perf_counter()
        for _ in range(repeats):
            conn.execute(q).fetchall()
        return round((time.perf_counter() - t0) * 1000.0 / repeats, 4)

    scan_plan = [r[3] for r in conn.execute("EXPLAIN QUERY PLAN " + query).fetchall()]
    scan_ms = time_query(query)
    scan_res = conn.execute(query).fetchall()

    conn.execute("CREATE INDEX idx_ev_type_month_val ON events(event_type, month_idx, value_cents)")
    idx_plan = [r[3] for r in conn.execute("EXPLAIN QUERY PLAN " + query).fetchall()]
    idx_ms = time_query(query)
    idx_res = conn.execute(query).fetchall()
    assert scan_res == idx_res, "Query result mismatch after indexing!"

    # Window-function cumulative revenue per month
    cohort = conn.execute(
        """
        WITH m AS (
            SELECT month_idx, SUM(value_cents) AS rev
            FROM events WHERE event_type = 'purchase'
            GROUP BY month_idx
        )
        SELECT month_idx, rev, SUM(rev) OVER (ORDER BY month_idx) AS cum_rev
        FROM m ORDER BY month_idx
        """
    ).fetchall()

    report = {
        "rows": n_events,
        "scan_ms": scan_ms,
        "covering_index_ms": idx_ms,
        "speedup_x": round(scan_ms / max(idx_ms, 0.0001), 1),
        "scan_plan": scan_plan,
        "index_plan": idx_plan,
        "monthly_cumulative_cents": [{"month": r[0], "rev": r[1], "cum_rev": r[2]} for r in cohort],
    }
    Path("results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
