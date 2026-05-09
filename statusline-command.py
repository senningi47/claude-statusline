"""Claude Code statusline - terminal-style 3-row status bar.

Reads JSON from stdin (provided by Claude Code's statusLine feature)
and renders a compact, color-coded status bar with model info, context
usage, token counts, and keyboard hints.

Install: copy to ~/.claude/statusline-command.py, then add to settings.json:
  { "statusLine": { "type": "command", "command": "python ~/.claude/statusline-command.py" } }
"""

import sys, json, os, subprocess, time, io, platform

# Force UTF-8 output (fixes Windows GBK encoding issues with Unicode block chars)
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ── ANSI color palette (edit these to customize) ────────────────────────────

G  = "\033[38;2;120;200;120m"   # soft green (cwd, progress bar)
GL = "\033[38;2;160;220;160m"   # light green (model name highlight)
C  = "\033[38;2;100;200;200m"   # cyan (numeric values)
W  = "\033[38;2;200;200;200m"   # grey-white (labels)
D  = "\033[38;2;130;130;130m"   # dim grey (separators, borders)
Y  = "\033[38;2;210;200;110m"   # muted yellow (thinking/effort)
R  = "\033[38;2;220;120;120m"   # red (high usage / warnings)
O  = "\033[38;2;230;170;100m"   # orange (medium usage)
N  = "\033[0m"                   # reset

try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)

# ── helpers ─────────────────────────────────────────────────────────────────

def fmt_k(n):
    """Format large numbers compactly: 123456 -> 123K, 1234567 -> 1.2M"""
    if n is None:
        return "?"
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.0f}K"
    return str(n)

def progress_bar(pct, width=8):
    """Render a compact block progress bar: [████░░░░]"""
    if pct is None:
        return f"{D}[{'?' * width}]{N}"
    filled = round(pct / 100 * width)
    empty = width - filled
    if pct >= 85:
        c = R
    elif pct >= 60:
        c = O
    else:
        c = G
    bar = f"{c}{'█' * filled}{D}{'░' * empty}{N}"
    return f"{D}[{N}{bar}{D}]{N}"

def home_short(p):
    """Shorten path with ~ for home directory."""
    if not p:
        return ""
    home = os.path.expanduser("~")
    if p.startswith(home):
        p = "~" + p[len(home):]
    return p.replace("\\", "/")

# ── cc-switch integration (optional) ────────────────────────────────────────

CCSWITCH_DB = os.path.join(os.path.expanduser("~"), ".cc-switch", "cc-switch.db")
MODEL_CACHE = os.path.join(os.path.expanduser("~"), ".claude", ".statusline_model_cache.json")
MODEL_CACHE_TTL = 60  # seconds

def get_ccswitch_model():
    """Read actual model name and provider from cc-switch database.

    cc-switch is a proxy tool that routes Claude Code requests to different
    API providers. When active, the real model differs from what Claude Code
    reports. Returns (model_name, provider_name) or (None, None).
    """
    now = time.time()
    try:
        with open(MODEL_CACHE, "r") as f:
            cache = json.load(f)
        if now - cache.get("ts", 0) < MODEL_CACHE_TTL:
            return cache.get("model"), cache.get("provider")
    except Exception:
        pass
    try:
        import sqlite3
        conn = sqlite3.connect(CCSWITCH_DB, timeout=2)
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT model, provider_id FROM proxy_request_logs "
            "WHERE data_source='proxy' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        actual_model = row["model"] if row else None
        provider_id = row["provider_id"] if row else None
        provider_name = None
        if provider_id:
            prow = conn.execute(
                "SELECT name FROM providers WHERE id=?", (provider_id,)
            ).fetchone()
            provider_name = prow["name"] if prow else None
        conn.close()
        try:
            with open(MODEL_CACHE, "w") as f:
                json.dump({"ts": now, "model": actual_model, "provider": provider_name}, f)
        except Exception:
            pass
        return actual_model, provider_name
    except Exception:
        return None, None

# ── IO stats (cross-platform) ───────────────────────────────────────────────

IO_CACHE_FILE = os.path.join(os.path.expanduser("~"), ".claude", ".statusline_io_cache.json")
IO_CACHE_TTL = 30  # seconds

def _io_from_proc():
    """Linux: read /proc/self/io for read/write byte counts."""
    try:
        with open("/proc/self/io", "r") as f:
            fields = {}
            for line in f:
                key, val = line.strip().split(": ", 1)
                fields[key] = int(val)
        return fields.get("read_bytes"), fields.get("write_bytes")
    except Exception:
        return None, None

def _io_from_powershell():
    """Windows: use PowerShell to query process IO counters."""
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process -Id $PID | Select-Object -ExpandProperty IO | "
             "ForEach-Object { '{0} {1}' -f $_.ReadCount, $_.WriteCount }"],
            capture_output=True, text=True, timeout=3
        )
        parts = r.stdout.strip().split()
        if len(parts) == 2:
            return int(parts[0]), int(parts[1])
    except Exception:
        pass
    return None, None

def get_io_stats():
    """Read process IO bytes with platform-specific backend and caching."""
    now = time.time()
    try:
        with open(IO_CACHE_FILE, "r") as f:
            cache = json.load(f)
        if now - cache.get("ts", 0) < IO_CACHE_TTL:
            return cache.get("rd"), cache.get("wr")
    except Exception:
        pass

    system = platform.system()
    if system == "Linux":
        rd, wr = _io_from_proc()
    elif system == "Windows":
        rd, wr = _io_from_powershell()
    else:
        rd, wr = None, None  # macOS: not easily available without root

    if rd is not None:
        try:
            with open(IO_CACHE_FILE, "w") as f:
                json.dump({"ts": now, "rd": rd, "wr": wr}, f)
        except Exception:
            pass
    return rd, wr

# ── extract data from Claude Code statusline JSON ───────────────────────────

model_name = data.get("model", {}).get("display_name", "unknown")
model_id = data.get("model", {}).get("id", "")
version = data.get("version", "")
cwd = home_short(data.get("workspace", {}).get("current_dir", ""))
thinking = data.get("thinking", {}).get("enabled", False)
effort = data.get("effort", {}).get("level", "")
vim_mode = data.get("vim", {}).get("mode", "")
used_pct = data.get("context_window", {}).get("used_percentage")
ctx_size = data.get("context_window", {}).get("context_window_size")
cur_usage = data.get("context_window", {}).get("current_usage") or data.get("current_usage") or {}
in_tokens = cur_usage.get("input_tokens")
out_tokens = cur_usage.get("output_tokens")
cache_read = cur_usage.get("cache_read_input_tokens")
session_name = data.get("session_name", "")
five_pct = data.get("rate_limits", {}).get("five_hour", {}).get("used_percentage")
week_pct = data.get("rate_limits", {}).get("seven_day", {}).get("used_percentage")

io_read, io_write = get_io_stats()
ccs_model, ccs_provider = get_ccswitch_model()
ts = time.strftime("%H:%M:%S")

# ── row 1: model | effort/thinking | timestamp | cwd ────────────────────────

row1_parts = []
if ccs_model:
    if ccs_provider:
        row1_parts.append(f"{GL}{ccs_provider}{N}{D}:{N}{C}{ccs_model}{N}")
    else:
        row1_parts.append(f"{GL}{ccs_model}{N}")
else:
    model_display = model_name.replace("Claude ", "").strip() or model_id
    row1_parts.append(f"{GL}{model_display}{N}")

if version:
    row1_parts.append(f"{D}v{version}{N}")
if thinking:
    effort_tag = effort.upper() if effort else "ON"
    row1_parts.append(f"{Y}THINK:{effort_tag}{N}")
elif effort:
    row1_parts.append(f"{Y}Effort:{effort.capitalize()}{N}")
row1_parts.append(f"{W}{ts}{N}")
if cwd:
    row1_parts.append(f"{G}{cwd}{N}")
if vim_mode:
    row1_parts.append(f"{C}{vim_mode}{N}")
if session_name:
    row1_parts.append(f"{D}[{session_name}]{N}")

sep = f" {D}│{N} "
row1 = sep.join(row1_parts)

# ── row 2: context bar | window | tokens | IO ───────────────────────────────

row2_parts = []
bar_str = progress_bar(used_pct)
if used_pct is not None:
    pct_color = R if used_pct >= 85 else (O if used_pct >= 60 else C)
    row2_parts.append(f"{W}CTX{N} {bar_str} {pct_color}{used_pct:.0f}%{N}")
else:
    row2_parts.append(f"{W}CTX{N} {bar_str} {D}?{N}")

if ctx_size:
    row2_parts.append(f"{W}Win:{C}{fmt_k(ctx_size)}{N}")
if in_tokens is not None:
    row2_parts.append(f"{W}In:{C}{fmt_k(in_tokens)}{N}")
if out_tokens is not None:
    row2_parts.append(f"{W}Out:{C}{fmt_k(out_tokens)}{N}")
if cache_read:
    row2_parts.append(f"{W}Cache:{C}{fmt_k(cache_read)}{N}")
if io_read is not None:
    row2_parts.append(f"{W}Rd:{C}{fmt_k(io_read)}{N}")
if io_write is not None:
    row2_parts.append(f"{W}Wr:{C}{fmt_k(io_write)}{N}")
if five_pct is not None:
    lc = R if five_pct >= 80 else (O if five_pct >= 50 else G)
    row2_parts.append(f"{W}5h:{lc}{five_pct:.0f}%{N}")
if week_pct is not None:
    lc = R if week_pct >= 80 else (O if week_pct >= 50 else G)
    row2_parts.append(f"{W}7d:{lc}{week_pct:.0f}%{N}")

row2 = sep.join(row2_parts)

# ── row 3: permission status + hints ────────────────────────────────────────

perm_mode = data.get("permission_mode", "") or data.get("permissions", {}).get("mode", "")
perm_parts = []

if perm_mode:
    mode_str = perm_mode.lower()
    if "bypass" in mode_str or "yolo" in mode_str:
        perm_parts.append(f"{O}▶ bypass permissions on{N}")
    elif "auto" in mode_str:
        perm_parts.append(f"{Y}▶ auto-accept on{N}")
    else:
        perm_parts.append(f"{G}▶ {perm_mode}{N}")
else:
    perm_parts.append(f"{D}▶ {W}shift+tab: cycle permissions{N}")

perm_parts.append(f"{D}│{N} {W}ctrl+c: interrupt{N}")
if vim_mode:
    perm_parts.append(f"{D}│{N} {W}ESC→i: insert mode{N}")

row3 = f" {D}│{N} ".join(perm_parts)

# ── output ──────────────────────────────────────────────────────────────────

print(row1)
print(row2)
print(row3)
