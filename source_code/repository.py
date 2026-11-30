"""All Cypher queries for InstaGraph, grouped by use case.

Every query is parameterized ($name); nothing is built with string formatting.
Services call these functions; the UI never calls them directly.
"""

from db import run_query


# UC-1 User Registration ------------------------------------------------------

def username_exists(username):
    """UC-1: check whether a username is already taken (also used for lookups)."""
    rows = run_query(
        """
        MATCH (u:User {username: $username})
        RETURN count(u) > 0 AS taken
        """,
        username=username,
    )
    return rows[0]["taken"]


def create_user(username, name, email, password_hash, bio):
    """UC-1: create a new app user with the next free userId."""
    rows = run_query(
        """
        MATCH (m:User)
        WITH coalesce(max(m.userId), 0) + 1 AS nextId
        CREATE (u:User {userId: nextId, username: $username, name: $name,
                        email: $email, passwordHash: $passwordHash, bio: $bio,
                        createdAt: datetime(), source: 'app'})
        RETURN u.username AS username
        """,
        username=username, name=name, email=email,
        passwordHash=password_hash, bio=bio,
    )
    return rows[0]["username"]


# UC-2 User Login -------------------------------------------------------------

def get_password_hash(username):
    """UC-2: fetch the stored bcrypt hash for a username (None if no such user)."""
    rows = run_query(
        """
        MATCH (u:User {username: $username})
        RETURN u.passwordHash AS hash
        """,
        username=username,
    )
    return rows[0]["hash"] if rows else None


# UC-3 View Profile -----------------------------------------------------------

def get_profile(username):
    """UC-3: profile fields and follow counts (never the password hash)."""
    rows = run_query(
        """
        MATCH (u:User {username: $username})
        RETURN u.name AS name, u.username AS username, u.email AS email,
               u.bio AS bio,
               COUNT { (u)<-[:FOLLOWS]-() } AS followers,
               COUNT { (u)-[:FOLLOWS]->() } AS following
        """,
        username=username,
    )
    return rows[0] if rows else None


# UC-4 Edit Profile -----------------------------------------------------------

def update_profile(username, name, email, bio):
    """UC-4: update name, email and bio; username is never in the SET list."""
    rows = run_query(
        """
        MATCH (u:User {username: $username})
        SET u.name = $name, u.email = $email, u.bio = $bio
        RETURN u.name AS name, u.email AS email, u.bio AS bio
        """,
        username=username, name=name, email=email, bio=bio,
    )
    return rows[0] if rows else None


# UC-5 Follow -----------------------------------------------------------------

def is_following(me, target):
    """UC-5: true if $me already follows $target."""
    rows = run_query(
        """
        MATCH (me:User {username: $me}), (t:User {username: $target})
        RETURN EXISTS { (me)-[:FOLLOWS]->(t) } AS alreadyFollowing
        """,
        me=me, target=target,
    )
    return bool(rows) and rows[0]["alreadyFollowing"]


def create_follow(me, target):
    """UC-5: create one FOLLOWS edge unless it is a self-follow or a duplicate."""
    rows = run_query(
        """
        MATCH (me:User {username: $me}), (t:User {username: $target})
        WHERE me <> t AND NOT (me)-[:FOLLOWS]->(t)
        CREATE (me)-[:FOLLOWS {since: datetime()}]->(t)
        RETURN t.username AS username
        """,
        me=me, target=target,
    )
    return bool(rows)


# UC-6 Unfollow ---------------------------------------------------------------

def delete_follow(me, target):
    """UC-6: delete the FOLLOWS edge; returns how many edges were removed (0 or 1)."""
    rows = run_query(
        """
        MATCH (:User {username: $me})-[f:FOLLOWS]->(:User {username: $target})
        DELETE f
        RETURN count(f) AS removed
        """,
        me=me, target=target,
    )
    return rows[0]["removed"]


# UC-7 Following & Followers --------------------------------------------------

def get_following(username):
    """UC-7: users that $username follows."""
    return run_query(
        """
        MATCH (:User {username: $username})-[:FOLLOWS]->(u:User)
        RETURN u.name AS name, u.username AS username
        ORDER BY u.username
        """,
        username=username,
    )


def get_followers(username):
    """UC-7: users who follow $username."""
    return run_query(
        """
        MATCH (u:User)-[:FOLLOWS]->(:User {username: $username})
        RETURN u.name AS name, u.username AS username
        ORDER BY u.username
        """,
        username=username,
    )


# UC-8 Mutual Connections -----------------------------------------------------

def get_mutual_follows(a, b):
    """UC-8: users followed by both $a and $b, found with one graph pattern."""
    return run_query(
        """
        MATCH (:User {username: $a})-[:FOLLOWS]->(m:User)<-[:FOLLOWS]-(:User {username: $b})
        RETURN m.name AS name, m.username AS username
        ORDER BY m.username
        """,
        a=a, b=b,
    )


# UC-9 Friend Recommendations -------------------------------------------------

def get_recommendations(me, limit):
    """UC-9: two-hop follow recommendations (me -> A -> B), each user once."""
    return run_query(
        """
        MATCH (me:User {username: $me})-[:FOLLOWS]->(:User)-[:FOLLOWS]->(rec:User)
        WHERE rec <> me AND NOT (me)-[:FOLLOWS]->(rec)
        RETURN rec.name AS name, rec.username AS username, count(*) AS mutualPaths
        ORDER BY mutualPaths DESC, rec.username
        LIMIT $limit
        """,
        me=me, limit=limit,
    )


# UC-10 View All Users --------------------------------------------------------

def count_users():
    """UC-10: total number of users, used for paging."""
    return run_query("MATCH (u:User) RETURN count(u) AS total")[0]["total"]


def get_all_users(skip, limit):
    """UC-10: one page of all users, ordered by username."""
    return run_query(
        """
        MATCH (u:User)
        RETURN u.name AS name, u.username AS username
        ORDER BY u.username
        SKIP $skip LIMIT $limit
        """,
        skip=skip, limit=limit,
    )


# UC-11 Search Users ----------------------------------------------------------

def search_users(query, limit):
    """UC-11: case-insensitive partial match on name or username."""
    return run_query(
        """
        MATCH (u:User)
        WHERE toLower(u.name) CONTAINS toLower($q)
           OR toLower(u.username) CONTAINS toLower($q)
        RETURN u.name AS name, u.username AS username
        ORDER BY u.username
        LIMIT $limit
        """,
        q=query, limit=limit,
    )


# UC-12 Popular Users ---------------------------------------------------------

def get_popular_users(limit):
    """UC-12: users ranked by follower count, most-followed first."""
    return run_query(
        """
        MATCH (u:User)
        RETURN u.name AS name, u.username AS username,
               COUNT { (u)<-[:FOLLOWS]-() } AS followers
        ORDER BY followers DESC, u.username
        LIMIT $limit
        """,
        limit=limit,
    )


# UC-13 Degrees of Separation -------------------------------------------------

def get_shortest_path(from_username, to_username):
    """UC-13: shortest directed FOLLOWS path of at most 4 hops (None if none)."""
    rows = run_query(
        """
        MATCH (a:User {username: $from}), (b:User {username: $to})
        MATCH p = shortestPath((a)-[:FOLLOWS*..4]->(b))
        RETURN [n IN nodes(p) | n.username] AS path, length(p) AS degrees
        """,
        **{"from": from_username, "to": to_username},
    )
    return rows[0] if rows else None
