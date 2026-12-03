"""Build users.csv and follows.csv from a sample of SNAP ego-Twitter.

Real data: the user IDs and directed "a follows b" edges from SNAP.
Synthetic data: every name, username, email, bio, createdAt and password,
plus a handful of demo accounts (source = 'synthetic') wired for screenshots.

Usage (from source_code/):
    python data/prepare_data.py                # ~3,000-user sample
    python data/prepare_data.py --users 50     # small test set
"""

import argparse
import csv
import gzip
import random
import re
import urllib.request
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
from faker import Faker

DATA_DIR = Path(__file__).resolve().parent
SNAP_URL = "https://snap.stanford.edu/data/twitter_combined.txt.gz"
DEFAULT_INPUT = DATA_DIR / "raw" / "twitter_combined.txt.gz"

# Every sampled SNAP user shares this password so any account can be demoed.
SNAP_USER_PASSWORD = "password123"
DEMO_PASSWORD = "demo1234"

# Demo accounts and their follows, designed so each use case has a clean example:
#   UC-7:  alice follows bob and carol; bob and zoe follow alice
#   UC-8:  alice and zoe both follow bob and carol
#   UC-9:  alice -> bob -> dave and alice -> carol -> dave (dave listed once),
#          alice -> carol -> erin; nobody else is two hops from alice
#   UC-13: alice -> bob/carol -> dave -> frank is the shortest path (3 hops);
#          frank follows no demo user and SNAP users never follow demo users,
#          so frank -> alice has no path
DEMO_USERS = [
    ("alice", "Alice Rivera", "Coffee, film cameras and long walks."),
    ("bob", "Bob Nguyen", "Backend dev. Graph databases fan."),
    ("carol", "Carol Smith", "Travel photos from 30+ countries."),
    ("dave", "Dave Okafor", "Runner. Weekend baker."),
    ("erin", "Erin Park", "Design student at SJSU."),
    ("frank", "Frank Ito", "Jazz, ramen and late-night coding."),
    ("zoe", "Zoe Martin", "Plant mom. Bookworm."),
]
DEMO_FOLLOWS = [
    ("alice", "bob"),
    ("alice", "carol"),
    ("bob", "alice"),
    ("zoe", "alice"),
    ("zoe", "bob"),
    ("zoe", "carol"),
    ("bob", "dave"),
    ("carol", "dave"),
    ("carol", "erin"),
    ("dave", "frank"),
]
# These demo users also follow a few popular SNAP users (outgoing only, so the
# demo paths above stay the shortest ones). Alice, bob and carol follow only
# demo users so alice's suggestions are exactly dave and erin.
DEMO_USERS_FOLLOWING_SNAP = ["dave", "erin", "frank", "zoe"]
DEMO_SNAP_FOLLOWS_PER_USER = 3


def download_if_missing(path):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {SNAP_URL} ...")
    urllib.request.urlretrieve(SNAP_URL, path)


def read_edges(path):
    """Read directed edges (follower, followed), dropping self-follows and duplicates."""
    edges = set()
    with gzip.open(path, "rt") as lines:
        for line in lines:
            parts = line.split()
            if len(parts) != 2:
                continue
            follower, followed = int(parts[0]), int(parts[1])
            if follower != followed:
                edges.add((follower, followed))
    return edges


def sample_users(edges, target_size, rng):
    """Breadth-first sample (ignoring direction) starting from the best-connected user."""
    neighbors = {}
    for a, b in edges:
        neighbors.setdefault(a, set()).add(b)
        neighbors.setdefault(b, set()).add(a)
    start = max(neighbors, key=lambda node: len(neighbors[node]))

    sampled = {start}
    queue = deque([start])
    while queue and len(sampled) < target_size:
        current = queue.popleft()
        next_nodes = sorted(neighbors[current] - sampled)
        rng.shuffle(next_nodes)
        for node in next_nodes[: target_size - len(sampled)]:
            sampled.add(node)
            queue.append(node)
    return sampled


def make_username(name, taken):
    base = re.sub(r"[^a-z0-9]+", ".", name.lower()).strip(".")[:24] or "user"
    username, suffix = base, 1
    while username in taken:
        suffix += 1
        username = f"{base}{suffix}"
    taken.add(username)
    return username


def make_users(user_ids, fake, rng):
    """Synthetic profile attributes for each sampled SNAP user."""
    taken = {username for username, _, _ in DEMO_USERS}
    password_hash = bcrypt.hashpw(SNAP_USER_PASSWORD.encode(), bcrypt.gensalt()).decode()
    now = datetime.now(timezone.utc)
    users = []
    for user_id in sorted(user_ids):
        name = fake.name()
        username = make_username(name, taken)
        created = now - timedelta(days=rng.randint(30, 5 * 365), seconds=rng.randint(0, 86399))
        users.append({
            "userId": user_id,
            "username": username,
            "name": name,
            "email": f"{username}@{fake.free_email_domain()}",
            "passwordHash": password_hash,
            "bio": f"{fake.job()} · {fake.city()}",
            "createdAt": created.isoformat(timespec="seconds"),
            "source": "snap",
        })
    return users


def add_demo_accounts(users, follows):
    """Append demo users (with new IDs) and their follow edges."""
    next_id = max(u["userId"] for u in users) + 1
    password_hash = bcrypt.hashpw(DEMO_PASSWORD.encode(), bcrypt.gensalt()).decode()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ids = {}
    for offset, (username, name, bio) in enumerate(DEMO_USERS):
        ids[username] = next_id + offset
        users.append({
            "userId": ids[username], "username": username, "name": name,
            "email": f"{username}@example.com", "passwordHash": password_hash,
            "bio": bio, "createdAt": now, "source": "synthetic",
        })
    for follower, followed in DEMO_FOLLOWS:
        follows.add((ids[follower], ids[followed]))

    follower_counts = {}
    for _, followed in follows:
        follower_counts[followed] = follower_counts.get(followed, 0) + 1
    demo_ids = set(ids.values())
    popular = sorted((uid for uid in follower_counts if uid not in demo_ids),
                     key=lambda uid: -follower_counts[uid])
    for index, username in enumerate(DEMO_USERS_FOLLOWING_SNAP):
        start = index * DEMO_SNAP_FOLLOWS_PER_USER
        for snap_id in popular[start:start + DEMO_SNAP_FOLLOWS_PER_USER]:
            follows.add((ids[username], snap_id))


def write_csv(path, fieldnames, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT,
                        help="path to twitter_combined.txt.gz (downloaded if missing)")
    parser.add_argument("--users", type=int, default=3000, help="number of SNAP users to sample")
    parser.add_argument("--seed", type=int, default=157, help="random seed for repeatable output")
    parser.add_argument("--out", type=Path, default=DATA_DIR, help="folder for the CSV files")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    fake = Faker()
    Faker.seed(args.seed)

    download_if_missing(args.input)
    print("Reading SNAP edges ...")
    all_edges = read_edges(args.input)
    sampled = sample_users(all_edges, args.users, rng)
    # Induced subgraph: keep only edges with both ends in the sample.
    follows = {(a, b) for a, b in all_edges if a in sampled and b in sampled}
    print(f"Sampled {len(sampled):,} SNAP users with {len(follows):,} follow edges.")

    users = make_users(sampled, fake, rng)
    add_demo_accounts(users, follows)

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "users.csv",
              ["userId", "username", "name", "email", "passwordHash", "bio", "createdAt", "source"],
              users)
    write_csv(args.out / "follows.csv", ["followerId", "followedId"],
              [{"followerId": a, "followedId": b} for a, b in sorted(follows)])
    print(f"Wrote {len(users):,} users and {len(follows):,} follows to {args.out}")
    if len(users) < 1000 or len(follows) < 5000:
        print("Note: below the 1,000 users / 5,000 follows the assignment requires.")


if __name__ == "__main__":
    main()
