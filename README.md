# InstaGraph: CS 157C Team Project

An Instagram-style social network whose follow graph is stored in **Neo4j**.
All 13 required use cases are implemented and can be used through **two front ends**
that share the same back end:

- a **console app** (`python main.py`)
- a **web app** (`python web/app.py`, then open <http://127.0.0.1:5000>)

**Due: Dec 5, 2026, 11:59 pm.** We submit `project.zip`, containing `report.pdf` and `source_code/`.

Full setup details, the dataset description and the code layout are in
[`source_code/README.md`](source_code/README.md).

---

## Quick start

You need **Python 3.11+** and **Neo4j 5** (Desktop, AuraDB, or Docker).

```bash
git clone <this repo>
cd CS157C_social_network_Neo4j_project/source_code

python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                 # then fill in your own Neo4j URI / user / password
```

No Neo4j yet? The fastest way is Docker:

```bash
docker run -d --name instagraph-neo4j -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your-password-here neo4j:5
```

Load the data. This downloads the SNAP dataset the first time and takes under a minute:

```bash
python data/prepare_data.py          # writes users.csv + follows.csv
python data/load_data.py --reset     # constraints, indexes, data
```

You should see **3,007 User nodes and 35,099 FOLLOWS relationships**.

Run either app:

```bash
python main.py                       # console
python web/app.py                    # web: http://127.0.0.1:5000
```

> Never commit `.env`; it holds your database password. It is already in `.gitignore`.

---

## How to test

Log in as **`alice` / `demo1234`** for most tests. The demo accounts
(`alice`, `bob`, `carol`, `dave`, `erin`, `frank`, `zoe`, all with password `demo1234`)
are wired so every use case has a clear result. Any SNAP user (e.g. `courtney.smith`) can
log in with `password123`.

Run `python data/load_data.py --reset` before testing or taking screenshots, so the
expected results below match.

| Use case | Logged in as | Try this | Expected result |
| --- | --- | --- | --- |
| UC-1 Sign up | (logged out) | Create an account; then the same username again | Success; then "already taken" error |
| UC-2 Log in | (logged out) | `alice` / `demo1234`; then a wrong password | Logged in; then "Invalid username or password" |
| UC-3 My profile | alice | Open My profile | Name, @username, email, bio, 2 followers, 2 following; no password |
| UC-4 Edit profile | alice | Change name / email / bio | Changes show on the profile; username unchanged |
| UC-5 Follow | alice | Follow `dave` from Suggested | "You now follow @dave" |
| UC-5 errors | alice | Follow `alice`, then `bob` (console option, or web All accounts → Follow by username) | "can't follow yourself" / "already follow" |
| UC-6 Unfollow | alice | Unfollow `dave`, then view Following | dave is gone from the list |
| UC-7 Following / Followers | alice | Profile tabs (web) or option 3 (console) | Following: bob, carol · Followers: bob, zoe |
| UC-8 Followed by both | alice | Compare `alice` and `zoe` | bob and carol |
| UC-9 Suggested for you | alice | Open Suggested **before** following dave | dave (once, 2 paths) and erin |
| UC-10 All accounts | `aaron.chandler` / `password123` | First page | Name + username; the logged-in user is first |
| UC-11 Search | anyone | Search `okaf` (name only), then `smith2` (username only) | Dave Okafor; then the `*.smith2` users |
| UC-12 Explore | anyone | Open Explore | Ranked by follower count, highest first |
| UC-13 Path found | alice | From `alice` to `frank` | alice → bob → dave → frank, 3 degrees |
| UC-13 No path | alice | From `frank` to `alice` | "No connection found within 4 hops" |

Also try bad input anywhere: empty fields, unknown usernames, a bad email, or an invalid
menu number. The app should show a message and never crash.

---

## Project structure

```
source_code/
├── main.py            console app (menu loop)
├── web/               web app (Flask): app.py, templates/, static/style.css
├── services/          input checks + business rules, one module per area
├── repository.py      ALL Cypher queries, grouped by use case (# UC-n)
├── db.py              Neo4j connection (settings from .env)
├── ui/menus.py        console screens
└── data/              schema.cypher, prepare_data.py, load_data.py
```

Both front ends call `services/`, which calls `repository.py`. Only `repository.py`
talks to Neo4j, and every query is parameterized. The Cypher for each use case, ready to
paste into the report, is in `repository.py` under its `# UC-n` heading.

---

## What still needs to be done

### Testing (everyone, by Dec 2)
- [ ] Each person clones the repo on **their own machine**, follows Quick start, and runs
      the test table above for **their own use cases** (see roles below). Report or fix
      anything that breaks, especially on Neo4j Desktop / AuraDB and Windows.
- [ ] Cross-test one other person's use cases (1 checks 2, 2 checks 3, 3 checks 4, 4 checks 1).

### Screenshots (everyone, by Dec 2)
- [ ] Run `python data/load_data.py --reset` first.
- [ ] One labelled screenshot per use case **from our app** (web or console), not Neo4j Browser.
- [ ] No passwords or password hashes visible in any screenshot.
- [ ] Take UC-9 (Suggested) **before** UC-5 (Follow dave), since following changes the suggestions.

### Report (`report.pdf`)
- [ ] **Section A:** every member's name and email.
- [ ] **Section B:** schema diagram: `(:User)-[:FOLLOWS {since}]->(:User)`, properties
      (`userId`, `username`, `name`, `email`, `passwordHash`, `bio`, `createdAt`, `source`),
      constraints and indexes (`data/schema.cypher`).
- [ ] **Section C:** dataset: SNAP ego-Twitter, URL, sampling steps, final counts
      (3,007 users / 35,099 follows), which data is real vs synthetic, and the loading
      queries from `data/load_data.py`. Most of this is in `source_code/README.md`.
      Note that all SNAP-sampled users share one demo password.
- [ ] **Section D:** for each of UC-1 to UC-13: number + title, screenshot, the Cypher
      query from `repository.py`, and a short explanation.

### Submission (by Dec 4)
- [ ] Build the zip from a **clean clone** (so `.env`, `.venv/`, CSVs and `__pycache__`
      are not included):
      ```bash
      git clone <this repo> clean && cd clean
      mkdir project && cp -r source_code project/ && cp report.pdf project/
      cd project && zip -r ../project.zip report.pdf source_code
      ```
- [ ] Check the zip contains only `report.pdf` and `source_code/`.
- [ ] Upload before **Dec 5, 11:59 pm**.

### Optional (only after everything above)
- Posts, likes, comments or a feed (would add new node/relationship types).
