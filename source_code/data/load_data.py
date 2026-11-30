"""Create constraints/indexes and load users.csv + follows.csv into Neo4j.

Uses batched UNWIND through the Python driver, so it works for both Neo4j
Desktop and AuraDB (which cannot read local files with LOAD CSV).

Usage (from source_code/):
    python data/load_data.py            # add/update data
    python data/load_data.py --reset    # delete all User nodes first
"""

import argparse
import csv
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DATA_DIR.parent))  # so `import db` works from data/

import db  # noqa: E402

BATCH_SIZE = 1000

LOAD_USERS = """
UNWIND $rows AS row
MERGE (u:User {userId: toInteger(row.userId)})
SET u.username = row.username, u.name = row.name, u.email = row.email,
    u.passwordHash = row.passwordHash, u.bio = row.bio,
    u.createdAt = datetime(row.createdAt), u.source = row.source
"""

LOAD_FOLLOWS = """
UNWIND $rows AS row
MATCH (a:User {userId: toInteger(row.followerId)})
MATCH (b:User {userId: toInteger(row.followedId)})
MERGE (a)-[f:FOLLOWS]->(b)
ON CREATE SET f.since = datetime()
"""

DELETE_BATCH = """
MATCH (u:User)
WITH u LIMIT 5000
DETACH DELETE u
RETURN count(*) AS deleted
"""


def run_schema():
    text = (DATA_DIR / "schema.cypher").read_text()
    lines = [line for line in text.splitlines() if not line.strip().startswith("//")]
    for statement in "\n".join(lines).split(";"):
        if statement.strip():
            db.run_query(statement)
    print("Constraints and indexes are in place.")


def delete_all_users():
    total = 0
    while True:
        deleted = db.run_query(DELETE_BATCH)[0]["deleted"]
        total += deleted
        if deleted == 0:
            break
    print(f"Deleted {total:,} existing users.")


def load_in_batches(csv_path, query, label):
    with open(csv_path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for start in range(0, len(rows), BATCH_SIZE):
        db.run_query(query, rows=rows[start:start + BATCH_SIZE])
    print(f"Loaded {len(rows):,} {label}.")


def print_counts():
    users = db.run_query("MATCH (u:User) RETURN count(u) AS users")[0]["users"]
    follows = db.run_query("MATCH ()-[f:FOLLOWS]->() RETURN count(f) AS follows")[0]["follows"]
    by_source = db.run_query(
        "MATCH (u:User) RETURN u.source AS source, count(*) AS users ORDER BY source"
    )
    print(f"Database now has {users:,} User nodes and {follows:,} FOLLOWS relationships.")
    for row in by_source:
        print(f"  source = {row['source']}: {row['users']:,} users")


def main():
    parser = argparse.ArgumentParser(description="Load InstaGraph CSVs into Neo4j.")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR,
                        help="folder containing users.csv and follows.csv")
    parser.add_argument("--reset", action="store_true",
                        help="delete all existing User nodes before loading")
    args = parser.parse_args()

    for name in ("users.csv", "follows.csv"):
        if not (args.data_dir / name).exists():
            sys.exit(f"Missing {args.data_dir / name}. Run data/prepare_data.py first.")

    try:
        db.check_connection()
        run_schema()
        if args.reset:
            delete_all_users()
        load_in_batches(args.data_dir / "users.csv", LOAD_USERS, "users")
        load_in_batches(args.data_dir / "follows.csv", LOAD_FOLLOWS, "follow edges")
        print_counts()
    finally:
        db.close()


if __name__ == "__main__":
    main()
