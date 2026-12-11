import duckdb, glob, os

con = duckdb.connect("data/olist.duckdb")
for path in sorted(glob.glob("data/raw/*.csv")):
    name = os.path.basename(path).replace("olist_", "").replace("_dataset", "").replace(".csv", "")
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM read_csv_auto('{path}')")
    rows = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
    print(f"{name:40} {rows:>8,} rows")