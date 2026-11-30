"""Service layer: validates input, calls the repository, raises AppError on bad input."""

import repository


class AppError(Exception):
    """A user-facing error; the menus print its message and return to the menu."""


def clean_username(username):
    """Normalize a typed username: trim, drop a leading '@', lowercase."""
    return (username or "").strip().lstrip("@").lower()


def require_user(username):
    """Return the normalized username, or raise AppError if it does not exist."""
    username = clean_username(username)
    if not username:
        raise AppError("Please enter a username.")
    if not repository.username_exists(username):
        raise AppError(f"No user found with username @{username}.")
    return username
