"""InstaGraph entry point: the logged-out and logged-in menu loops."""

from neo4j.exceptions import AuthError, Neo4jError, ServiceUnavailable

import db
from services import AppError
from ui import menus

LOGGED_OUT_MENU = [
    ("1", "Sign up"),
    ("2", "Log in"),
    ("0", "Exit"),
]

# Each option maps to a screen function that takes the logged-in username.
LOGGED_IN_MENU = [
    ("1", "My profile", menus.profile_screen),
    ("2", "Edit profile", menus.edit_profile_screen),
    ("3", "Following / Followers", menus.follow_lists_screen),
    ("4", "Suggested for you", menus.suggestions_screen),
    ("5", "All accounts", menus.all_accounts_screen),
    ("6", "Search", menus.search_screen),
    ("7", "Explore", menus.explore_screen),
    ("8", "Followed by both", menus.mutuals_screen),
    ("9", "How you're connected", menus.connection_screen),
    ("10", "Unfollow", menus.unfollow_screen),
    ("0", "Log out", None),
]


def print_menu(title, options):
    menus.show_title(title)
    for key, label, *_ in options:
        menus.console.print(f"  [bold]{key:>2}[/bold]  {label}")


def run_safely(action, *args):
    """Run one screen; show errors as messages instead of stack traces."""
    try:
        return action(*args)
    except AppError as error:
        menus.show_error(str(error))
    except ServiceUnavailable:
        menus.show_error("Cannot reach the database. Is Neo4j running?")
    except Neo4jError:
        menus.show_error("The database could not complete that request. Please try again.")
    return None


def logged_in_loop(me):
    actions = {key: action for key, _, action in LOGGED_IN_MENU}
    while True:
        print_menu(f"InstaGraph · @{me}", LOGGED_IN_MENU)
        choice = menus.ask("Choose an option")
        if choice == "0":
            menus.show_success("Logged out.")
            return
        if choice not in actions:
            menus.show_error("Please choose one of the numbers shown.")
            continue
        run_safely(actions[choice], me)


def main():
    try:
        db.check_connection()
    except AuthError:
        menus.show_error("Neo4j rejected the username/password in .env.")
        return
    except (ServiceUnavailable, ValueError, RuntimeError) as error:
        menus.show_error(f"Cannot connect to Neo4j: {error}")
        return

    try:
        while True:
            print_menu("InstaGraph", LOGGED_OUT_MENU)
            choice = menus.ask("Choose an option")
            if choice == "1":
                run_safely(menus.sign_up_screen)
            elif choice == "2":
                me = run_safely(menus.log_in_screen)
                if me:
                    logged_in_loop(me)
            elif choice == "0":
                menus.console.print("Goodbye!")
                return
            else:
                menus.show_error("Please choose 1, 2 or 0.")
    except (KeyboardInterrupt, EOFError):
        menus.console.print("\nGoodbye!")
    finally:
        db.close()


if __name__ == "__main__":
    main()
