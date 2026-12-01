"""UC-5 Follow, UC-6 Unfollow, UC-7 Following/Followers, UC-8 Followed by both."""

import repository
from services import AppError, clean_username, require_user


def follow(me, target):
    """UC-5: follow a user. Self-follows and duplicates are rejected."""
    target = clean_username(target)
    if target == me:
        raise AppError("You can't follow yourself.")
    target = require_user(target)
    if repository.is_following(me, target):
        raise AppError(f"You already follow @{target}.")
    if not repository.create_follow(me, target):
        raise AppError(f"Could not follow @{target}.")
    return target


def unfollow(me, target):
    """UC-6: unfollow a user you currently follow."""
    target = require_user(target)
    if repository.delete_follow(me, target) == 0:
        raise AppError(f"You don't follow @{target}.")
    return target


def following_and_followers(username):
    """UC-7: (users I follow, users who follow me) as two separate lists."""
    return repository.get_following(username), repository.get_followers(username)


def mutual_follows(user_a, user_b):
    """UC-8: users that both user_a and user_b follow."""
    user_a = require_user(user_a)
    user_b = require_user(user_b)
    if user_a == user_b:
        raise AppError("Please enter two different usernames.")
    return user_a, user_b, repository.get_mutual_follows(user_a, user_b)


def following_usernames(username):
    """UC-5/UC-6 helper for the web UI: set of usernames that username follows."""
    return {user["username"] for user in repository.get_following(username)}
