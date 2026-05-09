#!/usr/bin/env bash
# claude-statusline installer for Linux / macOS
# Run: bash install.sh

set -e

CLAUDE_DIR="$HOME/.claude"
SCRIPT_DST="$CLAUDE_DIR/statusline-command.py"
SETTINGS="$CLAUDE_DIR/settings.json"
SCRIPT_SRC="$(cd "$(dirname "$0")" && pwd)/statusline-command.py"

# Ensure ~/.claude exists
mkdir -p "$CLAUDE_DIR"

# Copy script
cp "$SCRIPT_SRC" "$SCRIPT_DST"
chmod +x "$SCRIPT_DST"
echo "Copied statusline-command.py -> $SCRIPT_DST"

# Build statusLine JSON
STATUSLINE_JSON="{\"type\":\"command\",\"command\":\"python3 $SCRIPT_DST\"}"

# Merge into settings.json using Python (works everywhere, no jq dependency)
python3 -c "
import json, sys, os

settings_path = os.path.expanduser('~/.claude/settings.json')
settings = {}
if os.path.exists(settings_path):
    try:
        with open(settings_path, 'r') as f:
            settings = json.load(f)
    except Exception:
        print('Warning: could not parse settings.json, will create a new one')

settings['statusLine'] = {
    'type': 'command',
    'command': 'python3 $SCRIPT_DST'
}

with open(settings_path, 'w') as f:
    json.dump(settings, f, indent=2, ensure_ascii=False)

print(f'Updated {settings_path} with statusLine config')
"

echo ""
echo "Done! Restart Claude Code to see the status bar."
