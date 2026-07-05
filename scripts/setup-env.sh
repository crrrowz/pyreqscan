#!/usr/bin/env bash
#
# PyReqScan quick setup — creates venv, generates requirements.txt, installs, and activates.
#
# Usage:
#   source setup-env.sh
#   source setup-env.sh ./my-project
#   source setup-env.sh ./my-project myenv
#
# IMPORTANT: Must be run with 'source' (not 'bash') to activate in current shell.

PROJECT_DIR="${1:-.}"
ENV_NAME="${2:-.venv}"

PROJECT_DIR="$(cd "$PROJECT_DIR" && pwd)"
ENV_DIR="$PROJECT_DIR/$ENV_NAME"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  📦 PyReqScan — Full Environment Setup"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Step 1: Create venv
if [ -f "$ENV_DIR/bin/python" ]; then
    echo "  ℹ  venv already exists at $ENV_DIR"
else
    echo "  🐍 Creating virtual environment..."
    python3 -m venv "$ENV_DIR"
    echo "  ✓  Created $ENV_DIR"
fi

# Step 2: Activate (runs in THIS shell because of 'source')
echo "  ⚡ Activating virtual environment..."
source "$ENV_DIR/bin/activate"
echo "  ✓  Activated!"

# Step 3: Run pyreqscan
echo "  📦 Scanning & generating requirements.txt..."
pyreqscan "$PROJECT_DIR" --install --no-backup

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅ Done! Your environment is ready."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
