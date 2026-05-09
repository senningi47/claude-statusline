# claude-statusline

[English](README.md) | [中文](README_zh-CN.md)

Terminal-style status bar for [Claude Code](https://docs.anthropic.com/en/docs/claude-code). Three compact rows below the input box showing model info, context usage, token counts, and keyboard hints.

## Preview

```
Xiaomi MiMo:mimo-v2.5-pro │ v1.0.39 │ THINK:HIGH │ 14:32:07 │ ~/project
CTX [███░░░░░] 38% │ Win:1.0M │ In:85K │ Out:12K │ Cache:45K │ 5h:32%
▶ bypass permissions on │ │ ctrl+c: interrupt
```

When no proxy is active, the model name comes from Claude Code directly:

```
Opus 4.7 │ v1.0.39 │ Effort:High │ 14:32:07 │ ~/project
CTX [█░░░░░░░] 12% │ Win:200K │ In:18K │ Out:3K
▶ shift+tab: cycle permissions │ │ ctrl+c: interrupt
```

## Features

- **Row 1** — Model name + version, thinking mode / effort level, live clock, working directory, vim mode
- **Row 2** — Context window progress bar (`[████░░░░]`) with color-coded thresholds, window size, input/output/cache tokens, process IO stats, rate limit usage
- **Row 3** — Permission mode indicator with dynamic status, keyboard shortcut hints
- **cc-switch integration** — Automatically detects the real model name when using [cc-switch](https://github.com/nicepkg/cc-switch) as a proxy
- **Cross-platform** — Windows (PowerShell IO), Linux (`/proc/self/io`), macOS (IO stats gracefully skipped)
- **Cached IO stats** — Process IO metrics cached for 30s to avoid spawning subprocesses on every refresh

## Install

### Automatic

**Windows (PowerShell):**

```powershell
git clone https://github.com/senningi47/claude-statusline.git
cd claude-statusline
powershell -ExecutionPolicy Bypass -File install.ps1
```

**Linux / macOS:**

```bash
git clone https://github.com/senningi47/claude-statusline.git
cd claude-statusline
bash install.sh
```

The installer copies the script to `~/.claude/` and adds the `statusLine` entry to your `settings.json` without touching other config.

### Manual

1. Copy `statusline-command.py` to `~/.claude/statusline-command.py`

2. Add to `~/.claude/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 ~/.claude/statusline-command.py"
  }
}
```

On Windows, use `python` instead of `python3`, or use the full path.

3. Restart Claude Code.

## Customization

### Colors

Edit the ANSI color constants at the top of `statusline-command.py`:

```python
G  = "\033[38;2;120;200;120m"   # soft green  (cwd, progress bar)
GL = "\033[38;2;160;220;160m"   # light green  (model name)
C  = "\033[38;2;100;200;200m"   # cyan         (numbers)
W  = "\033[38;2;200;200;200m"   # grey-white   (labels)
D  = "\033[38;2;130;130;130m"   # dim grey     (separators)
Y  = "\033[38;2;210;200;110m"   # muted yellow (thinking/effort)
R  = "\033[38;2;220;120;120m"   # red          (high usage)
O  = "\033[38;2;230;170;100m"   # orange       (medium usage)
```

Format: `\033[38;2;R;G;Bm` where R, G, B are 0-255.

### Add / remove fields

Each row is built from a `row*_parts` list. Add your own:

```python
row1_parts.append(f"{W}my_field:{C}{some_value}{N}")
```

### Available data fields

| Variable | Source | Example |
|---|---|---|
| `model_name` | `data.model.display_name` | "Claude Opus 4.7" |
| `version` | `data.version` | "1.0.39" |
| `thinking` | `data.thinking.enabled` | `True` / `False` |
| `effort` | `data.effort.level` | "high" / "low" |
| `used_pct` | `data.context_window.used_percentage` | 17 |
| `ctx_size` | `data.context_window.context_window_size` | 1048576 |
| `in_tokens` | `current_usage.input_tokens` | 85000 |
| `out_tokens` | `current_usage.output_tokens` | 12000 |
| `cache_read` | `current_usage.cache_read_input_tokens` | 45000 |
| `vim_mode` | `data.vim.mode` | "normal" / "insert" |
| `five_pct` | `data.rate_limits.five_hour.used_percentage` | 32 |
| `week_pct` | `data.rate_limits.seven_day.used_percentage` | 15 |

### Progress bar thresholds

```python
# In progress_bar():
pct >= 85  → red     # critical
pct >= 60  → orange  # warning
pct < 60   → green   # healthy
```

## cc-switch Integration

If you use [cc-switch](https://github.com/nicepkg/cc-switch) to route Claude Code requests to third-party API providers, the status bar automatically reads the real model name and provider from cc-switch's SQLite database (`~/.cc-switch/cc-switch.db`).

- Shows `ProviderName:actual-model` when a proxy is active
- Falls back to Claude Code's reported model name when no proxy is detected
- Model info is cached for 60 seconds

## Dependencies

- **Python 3.7+**
- **Claude Code** with `statusLine` feature support
- No third-party Python packages required (stdlib only)

## License

MIT
