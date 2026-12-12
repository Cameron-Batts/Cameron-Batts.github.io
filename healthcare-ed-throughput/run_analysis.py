"""Load the CMS extracts into SQLite, build clean views and run the analysis queries.

Usage:  python run_analysis.py
Needs only the Python standard library (sqlite3 3.25+ for window functions).
Writes ed_throughput.db and one CSV per query in results/.
"""
import csv
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA, SQL, RESULTS = HERE / "data", HERE / "sql", HERE / "results"

RAW_TABLES = {
    "raw_hospitals": "hospital_general_information.csv",
    "raw_ed_measures": "ed_timeliness_measures.csv",
}


def load_csv(con, table, path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        cols = ", ".join(f'"{c}" TEXT' for c in header)
        con.execute(f'DROP TABLE IF EXISTS "{table}"')
        con.execute(f'CREATE TABLE "{table}" ({cols})')
        marks = ", ".join("?" for _ in header)
        con.executemany(f'INSERT INTO "{table}" VALUES ({marks})', reader)
    return con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]


def named_queries(text):
    parts = re.split(r"^-- name: (\w+)\s*$", text, flags=re.M)
    return list(zip(parts[1::2], parts[2::2]))


def main():
    RESULTS.mkdir(exist_ok=True)
    con = sqlite3.connect(HERE / "ed_throughput.db")
    for table, file in RAW_TABLES.items():
        print(f"loaded {table}: {load_csv(con, table, DATA / file):,} rows")
    con.executescript((SQL / "01_clean.sql").read_text())

    for name, query in named_queries((SQL / "02_analysis.sql").read_text()):
        cur = con.execute(query)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        with open(RESULTS / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"\n== {name}")
        print(" | ".join(cols))
        for r in rows[:12]:
            print(" | ".join(str(x) for x in r))
    con.close()


if __name__ == "__main__":
    main()
