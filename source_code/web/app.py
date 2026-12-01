"""InstaGraph web UI (Flask). Uses the same services as the console app.

Run from source_code/:
    python web/app.py        then open http://127.0.0.1:5000
"""

import atexit
import hashlib
import os
import re
import sys
from functools import wraps
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # import db, services

from flask import Flask, flash, g, redirect, render_template, request, session, url_for  # noqa: E402
from neo4j.exceptions import Neo4jError, ServiceUnavailable  # noqa: E402

import db  # noqa: E402  (also loads .env)
from services import AppError, auth_service, discovery_service, profile_service, require_user  # noqa: E402
from services import search_service, social_service  # noqa: E402

app = Flask(__name__)
# Without a configured key, logins simply reset when the server restarts.
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)

SIDEBAR_SUGGESTIONS = 6
atexit.register(db.close)


# Helpers ---------------------------------------------------------------------

def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not g.me:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def safe_next(default="home"):
    """Redirect target from the form, limited to paths on this site."""
    target = request.form.get("next") or ""
    if target.startswith("/") and not target.startswith("//"):
        return target
    return url_for(default)


def page_number():
    try:
        return max(1, int(request.args.get("page", 1)))
    except ValueError:
        return 1


@app.template_filter("hue")
def avatar_hue(username):
    """Stable avatar color for a username."""
    return int(hashlib.md5(username.encode()).hexdigest(), 16) % 360


@app.template_filter("initials")
def initials(name):
    """'Alice Rivera' -> 'AR', 'demo_alice' -> 'DA'."""
    parts = re.split(r"[\s_.]+", (name or "?").strip()) or ["?"]
    parts = [part for part in parts if part] or ["?"]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


@app.before_request
def load_user():
    g.me = session.get("username")


@app.context_processor
def inject_shared():
    """Data every logged-in page needs: who I follow and sidebar suggestions."""
    if not g.get("me"):
        return {}
    try:
        following = social_service.following_usernames(g.me)
        suggestions = discovery_service.recommendations(g.me)[:SIDEBAR_SUGGESTIONS]
    except (ServiceUnavailable, Neo4jError):
        # Keep the error page renderable when the database is down.
        following, suggestions = set(), []
    return {"me": g.me, "following": following, "sidebar_suggestions": suggestions}


@app.errorhandler(ServiceUnavailable)
def database_down(_error):
    return render_template("error.html", message="Cannot reach the database. Is Neo4j running?"), 503


@app.errorhandler(Neo4jError)
def database_error(_error):
    return render_template("error.html", message="The database could not complete that request."), 500


# UC-1 Sign up / UC-2 Log in --------------------------------------------------

@app.route("/signup", methods=["GET", "POST"])
def signup():
    form = request.form
    if request.method == "POST":
        try:
            username = auth_service.register(form.get("name"), form.get("username"),
                                             form.get("email"), form.get("password"),
                                             form.get("bio"))
            flash(f"Account @{username} created. Log in to continue.", "success")
            return redirect(url_for("login"))
        except AppError as error:
            flash(str(error), "error")
    return render_template("signup.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            session["username"] = auth_service.login(request.form.get("username"),
                                                     request.form.get("password"))
            return redirect(url_for("home"))
        except AppError as error:
            flash(str(error), "error")
    return render_template("login.html", username=request.form.get("username", ""))


@app.post("/logout")
def logout():
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for("login"))


# UC-3 My profile + UC-7 Following / Followers --------------------------------

@app.route("/")
@login_required
def home():
    tab = "followers" if request.args.get("tab") == "followers" else "following"
    profile = profile_service.view_profile(g.me)
    following_list, followers_list = social_service.following_and_followers(g.me)
    users = followers_list if tab == "followers" else following_list
    return render_template("home.html", profile=profile, tab=tab, users=users, active="home")


# UC-4 Edit profile -----------------------------------------------------------

@app.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    profile = profile_service.view_profile(g.me)
    if request.method == "POST":
        form = request.form
        try:
            profile_service.edit_profile(g.me, form.get("name"), form.get("email"), form.get("bio"))
            flash("Profile updated.", "success")
            return redirect(url_for("home"))
        except AppError as error:
            flash(str(error), "error")
            profile = {**profile, **{k: form.get(k, "") for k in ("name", "email", "bio")}}
    return render_template("edit.html", profile=profile, active="home")


# Another user's profile (links from every list) ------------------------------

@app.route("/u/<username>")
@login_required
def user_profile(username):
    try:
        profile = profile_service.view_profile(require_user(username))
    except AppError as error:
        flash(str(error), "error")
        return redirect(url_for("people"))
    return render_template("user.html", profile=profile, active="people")


# UC-5 Follow / UC-6 Unfollow -------------------------------------------------

@app.post("/follow")
@login_required
def follow():
    try:
        target = social_service.follow(g.me, request.form.get("username", ""))
        flash(f"You now follow @{target}.", "success")
    except AppError as error:
        flash(str(error), "error")
    return redirect(safe_next())


@app.post("/unfollow")
@login_required
def unfollow():
    try:
        target = social_service.unfollow(g.me, request.form.get("username", ""))
        flash(f"You unfollowed @{target}.", "success")
    except AppError as error:
        flash(str(error), "error")
    return redirect(safe_next())


# UC-9 Suggested for you ------------------------------------------------------

@app.route("/suggested")
@login_required
def suggested():
    return render_template("suggested.html", users=discovery_service.recommendations(g.me),
                           active="suggested")


# UC-10 All accounts ----------------------------------------------------------

@app.route("/people")
@login_required
def people():
    pages = search_service.total_pages()
    page = min(page_number(), pages)
    return render_template("people.html", users=search_service.list_users(page),
                           page=page, pages=pages, active="people")


# UC-11 Search ----------------------------------------------------------------

@app.route("/search")
@login_required
def search():
    query = request.args.get("q", "").strip()
    users = None
    if "q" in request.args:
        try:
            users = search_service.search_users(query)
        except AppError as error:
            flash(str(error), "error")
    return render_template("search.html", query=query, users=users, active="search")


# UC-12 Explore ---------------------------------------------------------------

@app.route("/explore")
@login_required
def explore():
    return render_template("explore.html", users=search_service.popular_users(), active="explore")


# UC-8 Followed by both + UC-13 How you're connected --------------------------

@app.route("/connections")
@login_required
def connections():
    args = request.args
    mutual = path = None
    path_checked = False
    if "b" in args:
        try:
            user_a, user_b, users = social_service.mutual_follows(args.get("a") or g.me, args["b"])
            mutual = {"a": user_a, "b": user_b, "users": users}
        except AppError as error:
            flash(str(error), "error")
    if "to" in args:
        try:
            path = discovery_service.degrees_of_separation(args.get("from") or g.me, args["to"])
            path_checked = True
        except AppError as error:
            flash(str(error), "error")
    return render_template("connections.html", args=args, mutual=mutual, path=path,
                           path_checked=path_checked, max_hops=discovery_service.MAX_HOPS,
                           active="connections")


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
