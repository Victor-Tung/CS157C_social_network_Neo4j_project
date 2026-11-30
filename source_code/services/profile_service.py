"""UC-3 View profile and UC-4 Edit profile."""

import repository
from services import AppError
from services.auth_service import validate_email


def view_profile(username):
    """UC-3: profile fields and follower/following counts (no password)."""
    profile = repository.get_profile(username)
    if profile is None:
        raise AppError(f"No user found with username @{username}.")
    return profile


def edit_profile(username, name, email, bio):
    """UC-4: update name, email and bio. The username cannot be changed."""
    name = (name or "").strip()
    email = (email or "").strip()
    bio = (bio or "").strip()
    if not name:
        raise AppError("Name cannot be empty.")
    if not email:
        raise AppError("Email cannot be empty.")
    validate_email(email)
    updated = repository.update_profile(username, name, email, bio)
    if updated is None:
        raise AppError(f"No user found with username @{username}.")
    return updated
