# SQL Cohort & Index Bench

A reproducible **SQLite** query-optimization benchmark comparing full table scans against composite covering B-tree indexes via `EXPLAIN QUERY PLAN`, paired with CTE window-function cumulative revenue calculations across **40,000 synthetic events**.

## Verified Benchmark Results (`n=40,000`, `seed=99`)
- **Full Table Scan (`SCAN events`):** `4.7319 ms` average
- **Covering Index (`SEARCH ... USING COVERING INDEX idx_ev_type_month_val`):** `0.3014 ms` average
- **Observed Speedup:** **`15.7×` faster** with identical aggregate results asserted automatically.

## Benchmark Flowchart
```mermaid
flowchart TD
  A["Seed 40,000 Synthetic Events in SQLite"] --> B["Run Aggregation Query (No Index)"]
  B --> C["Record EXPLAIN QUERY PLAN & scan_ms"]
  C --> D["CREATE INDEX (event_type, month_idx, value_cents)"]
  D --> E["Re-Run Same Query (Covering Index)"]
  E --> F["Assert scan_res == idx_res"]
  F --> G["Compute CTE Window Function Cumulative Revenue"]
  G --> H["Export results.json"]
```

## Run & Test
```bash
python src/benchmark.py
python -m pytest -v
```

## License
MIT License — Copyright (c) 2026 Sathiyapriya S.
