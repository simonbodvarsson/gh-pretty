"""
Rewrites the entire git history of the current repo to render target text
on the GitHub contribution graph.

- Must be run from inside the target repo directory.
- Defaults to dry run -- pass --commit to actually rewrite history and push.
- Verifies the git remote matches repo_name in config.toml before doing anything.
- Saves a backup ref before wiping history (excluded from git via .gitignore).

Usage:
    cd /path/to/your-repo
    python /path/to/generate_commits.py           # dry run
    python /path/to/generate_commits.py --commit  # rewrite and push
"""

import os
import sys
import subprocess
from datetime import date, timedelta

from font import load_config, text_to_columns

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

cfg = load_config()
TARGET_TEXT = cfg["target_text"]
REPO_NAME   = cfg["repo_name"]
GAP_TYPE    = cfg["gap_type"]
GAP_WIDTH   = cfg["gap_width"]
SPACE_WIDTH   = cfg["space_width"]
RIGHT_MARGIN  = cfg["right_margin"]

BACKUP_REF = "refs/backup/pre-prettify"

# ---------------------------------------------------------------------------
# Graph geometry
# ---------------------------------------------------------------------------

def get_graph_geometry(today: date) -> tuple[date, int]:
    days_since_sunday = (today.weekday() + 1) % 7
    current_week_sunday = today - timedelta(days=days_since_sunday)
    graph_start = current_week_sunday - timedelta(weeks=52)
    total_cols = (current_week_sunday - graph_start).days // 7 + 1
    return graph_start, total_cols

# ---------------------------------------------------------------------------
# Build commit schedule: date -> commit count
# ---------------------------------------------------------------------------

def build_schedule(text: str, today: date) -> dict[date, int]:
    """
    Returns a dict of date -> number of commits.
    Values come from text_to_columns intensity: 1 for normal pixels,
    10 for high-intensity pixels (e.g. heart). Zero cells are omitted.
    """
    graph_start, total_cols = get_graph_geometry(today)
    text_cols = text_to_columns(
        text, gap_type=GAP_TYPE, gap_width=GAP_WIDTH, space_width=SPACE_WIDTH
    )
    n = len(text_cols)
    text_start_col = total_cols - 1 - n - RIGHT_MARGIN  # right margin shifts text left

    schedule = {}
    for col_offset, col_data in enumerate(text_cols):
        graph_col = text_start_col + col_offset
        if graph_col < 0:
            continue
        for row, intensity in enumerate(col_data):
            if intensity > 0:
                d = graph_start + timedelta(days=graph_col * 7 + row)
                if d <= today:
                    schedule[d] = intensity

    return schedule

# ---------------------------------------------------------------------------
# Git helpers
# ---------------------------------------------------------------------------

def run(cmd: list[str], env: dict = None) -> str:
    result = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{result.stderr}")
    return result.stdout.strip()

def make_commit(d: date, message: str):
    dt_str = f"{d.isoformat()}T12:00:00"
    env = {
        **os.environ,
        "GIT_AUTHOR_DATE":    dt_str,
        "GIT_COMMITTER_DATE": dt_str,
    }
    run(["git", "commit", "--allow-empty", "-m", message], env=env)

# ---------------------------------------------------------------------------
# Safety checks
# ---------------------------------------------------------------------------

def check_inside_repo():
    try:
        run(["git", "rev-parse", "--git-dir"])
    except RuntimeError:
        print("Error: not inside a git repo. Run this from inside your target repo.")
        sys.exit(1)

def check_repo_name():
    if not REPO_NAME:
        print("Error: repo_name is not set in config.toml.")
        print("Set it to the name of your throwaway repo to prevent running in the wrong directory.")
        sys.exit(1)
    try:
        remote_url = run(["git", "remote", "get-url", "origin"])
    except RuntimeError:
        print("Error: no remote named 'origin' found.")
        sys.exit(1)
    if REPO_NAME not in remote_url:
        print(f"Error: remote URL '{remote_url}'")
        print(f"       does not contain expected repo name '{REPO_NAME}' from config.toml.")
        print("       Are you in the right directory?")
        sys.exit(1)

def ensure_gitignore_backup():
    gitignore_path = ".gitignore"
    entry = ".git/refs/backup/"
    existing = open(gitignore_path).read() if os.path.exists(gitignore_path) else ""
    if entry not in existing:
        with open(gitignore_path, "a") as f:
            if existing and not existing.endswith("\n"):
                f.write("\n")
            f.write(f"{entry}\n")

def save_backup():
    try:
        head = run(["git", "rev-parse", "HEAD"])
        run(["git", "update-ref", BACKUP_REF, head])
        print(f"Backup saved to {BACKUP_REF} ({head[:8]})")
        print(f"  To restore: git checkout -b restore-backup {BACKUP_REF}")
    except RuntimeError:
        print("No existing commits to back up -- skipping.")

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    dry_run = "--commit" not in sys.argv
    today = date.today()

    check_inside_repo()
    check_repo_name()

    schedule = build_schedule(TARGET_TEXT, today)
    total_days = len(schedule)
    total_commits = sum(schedule.values())
    sorted_dates = sorted(schedule)

    graph_start, _ = get_graph_geometry(today)

    print(f"Target text      : {TARGET_TEXT!r}")
    print(f"Repo             : {REPO_NAME}")
    print(f"Today            : {today}")
    print(f"Graph start      : {graph_start}")
    print(f"Commit date range: {sorted_dates[0]} to {sorted_dates[-1]}")
    print(f"Days with commits: {total_days}")
    print(f"Total commits    : {total_commits}")
    print()

    if dry_run:
        print("DRY RUN -- no changes made.")
        print("Run with --commit to rewrite history and force-push.")
        return

    print("This will rewrite the entire repo history and force-push.")
    confirm = input("Continue? [y/N] ").strip().lower()
    if confirm != "y":
        print("Aborted.")
        return

    ensure_gitignore_backup()
    save_backup()

    print("\nResetting history...")
    run(["git", "checkout", "--orphan", "fresh"])
    run(["git", "rm", "-rf", "--cached", "."])

    for f in ["README.md", ".gitignore"]:
        try:
            run(["git", "add", f])
        except RuntimeError:
            pass

    print(f"Creating {total_commits} commits across {total_days} days...")
    for i, d in enumerate(sorted_dates):
        count = schedule[d]
        for j in range(count):
            make_commit(d, f"prettify {d} ({j+1}/{count})")
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{total_days} days done...")

    run(["git", "branch", "-D", "main"])
    run(["git", "branch", "-m", "fresh", "main"])

    print("\nForce-pushing to origin/main...")
    run(["git", "push", "--force", "origin", "main"])

    print(f"\nDone! {total_commits} commits pushed.")
    print("GitHub may take a few minutes to update the contribution graph.")

if __name__ == "__main__":
    main()