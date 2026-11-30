"""Console screens: prompts and printed tables. No Cypher here; only service calls."""

from getpass import getpass

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from services import AppError, auth_service, discovery_service, profile_service
from services import search_service, social_service

console = Console()


# Small helpers ---------------------------------------------------------------

def ask(label):
    return console.input(f"[bold]{label}[/bold]: ").strip()


def show_error(message):
    console.print(f"[red]✗ {message}[/red]")


def show_success(message):
    console.print(f"[green]✓ {message}[/green]")


def show_title(title):
    console.print()
    console.rule(f"[bold magenta]{title}[/bold magenta]")


def show_user_table(title, users, extra_column=None):
    """Print a numbered table of users; extra_column is an optional (header, key) pair."""
    if not users:
        console.print(f"[dim]{title}: no users to show.[/dim]")
        return
    table = Table(title=title, title_justify="left")
    table.add_column("#", justify="right", style="dim")
    table.add_column("Name")
    table.add_column("Username", style="cyan")
    if extra_column:
        table.add_column(extra_column[0], justify="right")
    for number, user in enumerate(users, start=1):
        row = [str(number), user["name"] or "", f"@{user['username']}"]
        if extra_column:
            row.append(str(user[extra_column[1]]))
        table.add_row(*row)
    console.print(table)


def resolve_choice(choice, users):
    """Turn a typed row number or @username into a username."""
    if choice.isdigit():
        index = int(choice) - 1
        if not 0 <= index < len(users):
            raise AppError(f"Please enter a number between 1 and {len(users)}.")
        return users[index]["username"]
    return choice


def offer_follow(me, users):
    """UC-5: let the user follow someone from the list that was just shown."""
    if not users:
        return
    while True:
        choice = ask("Follow someone? Enter # or @username (Enter to go back)")
        if not choice:
            return
        try:
            followed = social_service.follow(me, resolve_choice(choice, users))
            show_success(f"You now follow @{followed}.")
        except AppError as error:
            show_error(str(error))


# Logged-out screens ----------------------------------------------------------

def sign_up_screen():
    """UC-1: Sign up."""
    show_title("Sign up")
    name = ask("Name")
    username = ask("Username")
    email = ask("Email")
    password = getpass("Password (hidden): ")
    bio = ask("Bio (optional)")
    username = auth_service.register(name, username, email, password, bio)
    show_success(f"Account @{username} created. You can now log in.")


def log_in_screen():
    """UC-2: Log in. Returns the logged-in username."""
    show_title("Log in")
    username = ask("Username")
    password = getpass("Password (hidden): ")
    username = auth_service.login(username, password)
    show_success(f"Welcome back, @{username}!")
    return username


# Logged-in screens -----------------------------------------------------------

def profile_screen(me):
    """UC-3: My profile."""
    profile = profile_service.view_profile(me)
    show_title("My profile")
    body = (
        f"[bold]{profile['name']}[/bold]  [cyan]@{profile['username']}[/cyan]\n"
        f"Email: {profile['email']}\n"
    )
    if profile["bio"]:
        body += f"Bio: {profile['bio']}\n"
    body += (
        f"\n[bold]{profile['followers']}[/bold] followers   "
        f"[bold]{profile['following']}[/bold] following"
    )
    console.print(Panel(body, expand=False))


def edit_profile_screen(me):
    """UC-4: Edit profile. Press Enter to keep a field's current value."""
    current = profile_service.view_profile(me)
    show_title("Edit profile")
    console.print(f"Username: [cyan]@{me}[/cyan] [dim](cannot be changed)[/dim]")
    console.print("[dim]Press Enter to keep the current value.[/dim]")
    name = ask(f"Name [{current['name']}]") or current["name"]
    email = ask(f"Email [{current['email']}]") or current["email"]
    bio = ask(f"Bio [{current['bio'] or ''}] (type - to clear)") or current["bio"] or ""
    if bio == "-":
        bio = ""
    profile_service.edit_profile(me, name, email, bio)
    show_success("Profile updated.")
    profile_screen(me)


def follow_lists_screen(me):
    """UC-7: Following and Followers as two separate lists."""
    following, followers = social_service.following_and_followers(me)
    show_title("Following / Followers")
    show_user_table(f"Following ({len(following)})", following)
    show_user_table(f"Followers ({len(followers)})", followers)


def suggestions_screen(me):
    """UC-9: Suggested for you (two hops away), with the option to follow."""
    users = discovery_service.recommendations(me)
    show_title("Suggested for you")
    show_user_table("People followed by accounts you follow", users,
                    ("Via # follows", "mutualPaths"))
    offer_follow(me, users)


def all_accounts_screen(me):
    """UC-10: All accounts, paged, with the option to follow."""
    page = 1
    while True:
        pages = search_service.total_pages()
        page = min(page, pages)
        users = search_service.list_users(page)
        show_title("All accounts")
        show_user_table(f"Page {page} of {pages}", users)
        choice = ask("[n]ext, [p]revious, # or @username to follow, Enter to go back").lower()
        if not choice:
            return
        if choice == "n":
            if page < pages:
                page += 1
            else:
                show_error("You are on the last page.")
        elif choice == "p":
            if page > 1:
                page -= 1
            else:
                show_error("You are on the first page.")
        else:
            try:
                followed = social_service.follow(me, resolve_choice(choice, users))
                show_success(f"You now follow @{followed}.")
            except AppError as error:
                show_error(str(error))


def search_screen(me):
    """UC-11: Search by name or username, with the option to follow."""
    show_title("Search")
    text = ask("Search name or username")
    users = search_service.search_users(text)
    show_user_table(f'Results for "{text}" ({len(users)})', users)
    offer_follow(me, users)


def explore_screen(me):
    """UC-12: Explore popular accounts, with the option to follow."""
    users = search_service.popular_users()
    show_title("Explore: most-followed accounts")
    show_user_table("Top accounts", users, ("Followers", "followers"))
    offer_follow(me, users)


def mutuals_screen(me):
    """UC-8: Followed by both."""
    show_title("Followed by both")
    first = ask(f"First username (Enter for @{me})") or me
    second = ask("Second username")
    user_a, user_b, users = social_service.mutual_follows(first, second)
    show_user_table(f"Accounts followed by both @{user_a} and @{user_b} ({len(users)})", users)


def connection_screen(me):
    """UC-13: How you're connected (shortest directed path, max 4 hops)."""
    show_title("How you're connected")
    start = ask(f"From username (Enter for @{me})") or me
    end = ask("To username")
    result = discovery_service.degrees_of_separation(start, end)
    if result is None:
        console.print(f"[yellow]No connection found within {discovery_service.MAX_HOPS} hops.[/yellow]")
        return
    path, hops = result
    console.print("  →  ".join(f"[cyan]@{name}[/cyan]" for name in path))
    console.print(f"Degrees of separation: [bold]{hops}[/bold]")


def unfollow_screen(me):
    """UC-6: Unfollow someone you follow."""
    following, _ = social_service.following_and_followers(me)
    show_title("Unfollow")
    show_user_table(f"You follow ({len(following)})", following)
    choice = ask("Enter # or @username to unfollow (Enter to go back)")
    if not choice:
        return
    target = social_service.unfollow(me, resolve_choice(choice, following))
    show_success(f"You unfollowed @{target}.")
