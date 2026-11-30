"""Neo4j connection: one shared driver, configured from .env."""

import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load .env from the source_code folder no matter where the app is started from.
load_dotenv(Path(__file__).resolve().parent / ".env")

_driver = None


def get_driver():
    """Create the driver on first use and reuse it afterwards."""
    global _driver
    if _driver is None:
        uri = os.getenv("NEO4J_URI")
        user = os.getenv("NEO4J_USER")
        password = os.getenv("NEO4J_PASSWORD")
        if not uri or not user or not password:
            raise RuntimeError(
                "Missing Neo4j settings. Copy .env.example to .env and fill in "
                "NEO4J_URI, NEO4J_USER and NEO4J_PASSWORD."
            )
        # Server notifications (e.g. deprecation hints) are silenced so they
        # never clutter the console screens.
        _driver = GraphDatabase.driver(
            uri, auth=(user, password), notifications_min_severity="OFF"
        )
    return _driver


def _database():
    return os.getenv("NEO4J_DATABASE") or None


def run_query(cypher, **params):
    """Run one parameterized Cypher query and return its rows as dicts."""
    records, _, _ = get_driver().execute_query(
        cypher, parameters_=params, database_=_database()
    )
    return [record.data() for record in records]


def check_connection():
    """Raise an exception if the database cannot be reached."""
    get_driver().verify_connectivity()


def close():
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None
