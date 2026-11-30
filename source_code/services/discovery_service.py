"""UC-9 Suggested for you and UC-13 How you're connected."""

import repository
from services import require_user

RECOMMENDATION_LIMIT = 20
MAX_HOPS = 4


def recommendations(me):
    """UC-9: users exactly two follows away that I don't follow yet."""
    return repository.get_recommendations(me, RECOMMENDATION_LIMIT)


def degrees_of_separation(from_user, to_user):
    """UC-13: (path, hops) of the shortest directed path, or None if none within 4 hops."""
    from_user = require_user(from_user)
    to_user = require_user(to_user)
    # shortestPath errors when start and end are the same node, so handle it here.
    if from_user == to_user:
        return [from_user], 0
    result = repository.get_shortest_path(from_user, to_user)
    if result is None:
        return None
    return result["path"], result["degrees"]
