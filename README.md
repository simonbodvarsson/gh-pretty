# gh-pretty

Render text on your GitHub contribution graph using strategically backdated empty commits.

```
X X .  . X X X X  X . . .  X . . .  . X X .
X X .  . X . . .  X . . .  X . . .  X X . X X
X X .  . X . . .  X . . .  X . . .  X . . . X
X X X X  X X X X  X . . .  X . . .  X . . . X
X X .  . X . . .  X . . .  X . . .  X . . . X
X X .  . X . . .  X . . .  X . . .  X X . X X
X X .  . X X X X  X X X X  X X X X  . X X .
```

Text is right-aligned so it stays visible as long as possible before scrolling off the graph. Uses a dedicated throwaway repo so your real commit history is untouched.

---

## How it works

The GitHub contribution graph shows one cell per day for the past ~52 weeks. By making empty commits with backdated timestamps, you can control which cells are green. Letters are drawn using a 5x7 bitmap font, placed so the last column of text aligns with the last complete week on the graph.

Special sequences like `<3` are rendered as a custom heart bitmap with high-intensity commits (10 per day) so they appear darker green than regular letters.

---

## Setup

You will need Python 3.11+ and Git.

**1. Create a throwaway repo on GitHub**

Go to https://github.com/new and create an empty repo with no README and no .gitignore. This repo will have its history rewritten regularly -- do not use an existing repo.

**2. Run the setup script**

From the directory where you downloaded these files:

```bash
chmod +x setup_repo.sh
./setup_repo.sh <your-github-username> <repo-name>
```

This will create a local git repo, copy all project files into it, and set `repo_name` in `config.toml` automatically.

**3. Add the remote and push**

```bash
cd <repo-name>
git remote add origin git@github.com:<your-username>/<repo-name>.git
git push -u origin main
```

---

## Configuration

Edit `config.toml` to control the output:

```toml
target_text = "HELLO"

# Must match your repo name -- prevents accidentally running in the wrong directory
repo_name = "gh-pretty"

# Gap between characters: "dynamic" (default) or "fixed"
gap_type = "dynamic"
gap_width = 0

# Width of a space character in columns
space_width = 3

# Columns to leave untouched on the right side of the graph.
# Increase this if you have recent commits you don't want overwritten.
right_margin = 0
```

`gap_type = "dynamic"` inserts a gap between characters only when their edges would bleed together visually. `gap_type = "fixed"` always inserts exactly `gap_width` blank columns between characters.

`right_margin` is useful if you have real commits in recent weeks you want to preserve the appearance of. Set it to the number of weeks from the right edge you want to leave alone.

---

## Usage

**Preview** (no git changes):

```bash
python preview.py
```

Generates `outputs/preview.html` -- a faithful mockup of what your contribution graph will look like. Tweak `config.toml` and re-run until happy.

**Dry run** (no git changes):

```bash
python generate_commits.py
```

Prints the commit schedule -- date range, number of days, total commits -- without touching the repo.

**Generate** (rewrites history and force-pushes):

```bash
python generate_commits.py --commit
```

You will be asked to confirm before anything happens. The script will:

1. Verify you are in the correct repo
2. Back up the current HEAD to `refs/backup/pre-prettify`
3. Rewrite history with backdated empty commits
4. Force-push to `origin/main`

GitHub usually updates the contribution graph within a few minutes.

**To restore from backup** if something goes wrong:

```bash
git checkout -b restore-backup refs/backup/pre-prettify
```

---

## Updating the text

Edit `target_text` in `config.toml` and re-run:

```bash
python preview.py                    # check it looks right
python generate_commits.py           # dry run
python generate_commits.py --commit  # push
```

History is rewritten from scratch each time.

---

## Special sequences

| Input | Renders as |
|-------|------------|
| `<3`  | Heart bitmap (dark green, 10 commits/day) |

---

## File structure

```
setup_repo.sh        one-time repo setup
config.toml          your settings
font.py              bitmap font + text renderer (shared)
preview.py           generates outputs/preview.html
generate_commits.py  rewrites git history and pushes
generate_font.py     one-shot script used to produce the font table (optional)
```