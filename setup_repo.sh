#!/bin/bash
# One-time setup for the contribution graph prettifier repo.
# Run this manually once, then use generate_commits.py to populate it.
#
# Usage: ./setup_repo.sh <github-username> <repo-name>
#   e.g. ./setup_repo.sh alice gh-pretty

set -e

if [ -z "$1" ] || [ -z "$2" ]; then
    echo "Usage: $0 <github-username> <repo-name>"
    exit 1
fi

GITHUB_USER="$1"
REPO_NAME="$2"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(pwd)/$REPO_NAME"

echo "==> Creating local repo at $REPO_DIR"
mkdir -p "$REPO_DIR"
cd "$REPO_DIR"
git init
git checkout -b main

# Create a minimal README so the repo isn't completely empty
cat > README.md << EOF
# $REPO_NAME

GitHub contribution graph art.
EOF

git add README.md
git commit -m "init"

# Copy project files into the repo
echo ""
echo "==> Copying project files..."
for f in font.py preview.py generate_commits.py config.toml; do
    if [ -f "$SCRIPT_DIR/$f" ]; then
        cp "$SCRIPT_DIR/$f" "$REPO_DIR/$f"
        echo "    Copied $f"
    else
        echo "    Warning: $f not found in $SCRIPT_DIR -- skipping"
    fi
done

# Update repo_name in config.toml to match the new repo
if [ -f "$REPO_DIR/config.toml" ]; then
    sed -i.bak "s/^repo_name = .*/repo_name = \"$REPO_NAME\"/" "$REPO_DIR/config.toml"
    rm -f "$REPO_DIR/config.toml.bak"
    echo "    Set repo_name = \"$REPO_NAME\" in config.toml"
fi

echo ""
echo "==> Next steps:"
echo "    1. Create a new EMPTY repo named '$REPO_NAME' on GitHub (no README, no .gitignore)"
echo "       https://github.com/new"
echo "    2. Run:"
echo "       cd $REPO_DIR"
echo "       git remote add origin git@github.com:$GITHUB_USER/$REPO_NAME.git"
echo "       git push -u origin main"
echo ""
echo "    3. Edit config.toml to set your target_text and right_margin"
echo "    4. Run: python preview.py"
echo "    5. Run: python generate_commits.py"
echo "    6. Run: python generate_commits.py --commit"
