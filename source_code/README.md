# InstaGraph

An Instagram-style social network for CS 157C. The follow graph is stored in
Neo4j, and the app is a Python console program.

## Requirements

- Python 3.11 or newer
- Neo4j 5 (Neo4j Desktop, AuraDB, or Docker)

## Setup

```bash
cd source_code
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then edit NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
```

No Neo4j installed? Run one in Docker:

```bash
docker run -d --name instagraph-neo4j -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your-password-here neo4j:5
```

## Load the data

```bash
python data/prepare_data.py        # downloads SNAP ego-Twitter, writes users.csv + follows.csv
python data/load_data.py --reset   # constraints + indexes, then loads the CSVs
```

`prepare_data.py --users 50` builds a small test set instead of the full sample.
`--reset` deletes all existing `User` nodes first, so the database matches the CSVs.

### Dataset

- **Source:** SNAP ego-Twitter, `twitter_combined.txt.gz`
  (<https://snap.stanford.edu/data/ego-Twitter.html>). Edges are directed: "a follows b".
- **Sampling:** breadth-first from the best-connected user until 3,000 users are
  collected; only edges with both ends in the sample are kept. Self-follows and
  duplicate edges are dropped.
- **Real data:** user IDs (`userId`) and follow edges of `source = 'snap'` users.
- **Synthetic data:** every name, username, email, bio and `createdAt` (generated
  with Faker), all passwords, and 7 demo accounts (`source = 'synthetic'`).
- **Final size:** 3,007 `User` nodes and 35,099 `FOLLOWS` relationships.

## Run the app

```bash
python main.py
```

### Web UI (optional)

The same features are also available in a browser:

```bash
python web/app.py                  # then open http://127.0.0.1:5000
```

The web UI calls the same services and queries as the console app (`web/` → `services`
→ `repository`). Set `FLASK_SECRET_KEY` in `.env` so logins survive a server restart.

### Demo accounts

| Username | Password |
| --- | --- |
| `alice`, `bob`, `carol`, `dave`, `erin`, `frank`, `zoe` | `demo1234` |
| any SNAP-sampled user (e.g. `courtney.smith`) | `password123` |

They are wired so each use case has a clear example:

- **Following / Followers** (as `alice`): following bob and carol; followed by bob and zoe.
- **Followed by both** `alice` and `zoe`: bob and carol.
- **Suggested for you** (as `alice`): dave (listed once, reached by 2 paths) and erin.
- **How you're connected:** `alice` → `frank` is 3 hops;
  `frank` → `alice` has no connection within 4 hops.

## Use cases and menu

| Use case | Menu option |
| --- | --- |
| UC-1 Registration | Sign up |
| UC-2 Login | Log in |
| UC-3 View profile | My profile |
| UC-4 Edit profile | Edit profile |
| UC-5 Follow | from Suggested for you, All accounts, Search or Explore |
| UC-6 Unfollow | Unfollow |
| UC-7 Following / Followers | Following / Followers |
| UC-8 Mutual connections | Followed by both |
| UC-9 Recommendations | Suggested for you |
| UC-10 All users | All accounts |
| UC-11 Search | Search |
| UC-12 Popular users | Explore |
| UC-13 Degrees of separation | How you're connected |

## Code layout

```
main.py              entry point, menu loops, error handling
db.py                Neo4j driver and query helper (settings from .env)
repository.py        every Cypher query, grouped by use case (# UC-n)
services/            input checks and business rules, one module per area
ui/menus.py          console prompts and printed tables
web/                 optional Flask web UI (app.py, templates/, static/style.css)
data/                schema.cypher, prepare_data.py, load_data.py
```

The layers call downward only: `ui` → `services` → `repository` → Neo4j.
All queries use parameters (`$username`), and passwords are stored only as bcrypt hashes.
