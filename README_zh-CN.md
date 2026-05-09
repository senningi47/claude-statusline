# claude-statusline

[English](README.md) | [中文](README_zh-CN.md)

为 [Claude Code](https://docs.anthropic.com/en/docs/claude-code) 打造的终端风格状态栏。在输入框下方显示三行紧凑信息：模型信息、上下文用量、token 统计和快捷键提示。

## 效果预览

使用代理时，自动显示真实模型名和提供商：

```
Xiaomi MiMo:mimo-v2.5-pro │ v1.0.39 │ THINK:HIGH │ 14:32:07 │ ~/project
CTX [███░░░░░] 38% │ Win:1.0M │ In:85K │ Out:12K │ Cache:45K │ 5h:32%
▶ bypass permissions on │ │ ctrl+c: interrupt
```

直连官方 API 时，显示 Claude Code 报告的模型名：

```
Opus 4.7 │ v1.0.39 │ Effort:High │ 14:32:07 │ ~/project
CTX [█░░░░░░░] 12% │ Win:200K │ In:18K │ Out:3K
▶ shift+tab: cycle permissions │ │ ctrl+c: interrupt
```

## 功能特性

- **第一行** — 模型名称 + 版本号、思考模式 / 推理强度、实时时钟、当前工作目录、vim 模式
- **第二行** — 上下文窗口进度条（`[████░░░░]`）带颜色阈值、窗口大小、输入/输出/缓存 token 数、进程 IO 统计、速率限制用量
- **第三行** — 权限模式指示器（动态状态）、快捷键提示
- **cc-switch 集成** — 自动从 cc-switch 数据库读取真实模型名，而非 Claude Code 报告的模型名
- **跨平台** — Windows（PowerShell IO）、Linux（`/proc/self/io`）、macOS（IO 统计静默跳过）
- **IO 缓存** — 进程 IO 指标缓存 30 秒，避免每次刷新都启动子进程

## 安装

### 自动安装

**Windows (PowerShell)：**

```powershell
git clone https://github.com/senningi47/claude-statusline.git
cd claude-statusline
powershell -ExecutionPolicy Bypass -File install.ps1
```

**Linux / macOS：**

```bash
git clone https://github.com/senningi47/claude-statusline.git
cd claude-statusline
bash install.sh
```

安装脚本会将脚本复制到 `~/.claude/` 并在 `settings.json` 中添加 `statusLine` 配置，不会覆盖你已有的其他配置项。

### 手动安装

1. 将 `statusline-command.py` 复制到 `~/.claude/statusline-command.py`

2. 在 `~/.claude/settings.json` 中添加：

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 ~/.claude/statusline-command.py"
  }
}
```

Windows 用户将 `python3` 改为 `python`，或使用完整路径。

3. 重启 Claude Code。

## 自定义

### 颜色

编辑 `statusline-command.py` 顶部的 ANSI 颜色常量：

```python
G  = "\033[38;2;120;200;120m"   # 柔和绿   （工作目录、进度条）
GL = "\033[38;2;160;220;160m"   # 浅绿     （模型名高亮）
C  = "\033[38;2;100;200;200m"   # 青色     （数值）
W  = "\033[38;2;200;200;200m"   # 灰白     （标签）
D  = "\033[38;2;130;130;130m"   # 暗灰     （分隔符）
Y  = "\033[38;2;210;200;110m"   # 暖黄     （思考/推理强度）
R  = "\033[38;2;220;120;120m"   # 红色     （高用量警告）
O  = "\033[38;2;230;170;100m"   # 橙色     （中等用量）
```

格式：`\033[38;2;R;G;Bm`，R、G、B 取值范围 0-255。

### 添加 / 移除字段

每行由 `row*_parts` 列表构建，追加自定义字段：

```python
row1_parts.append(f"{W}我的字段:{C}{值}{N}")
```

### 可用数据字段

| 变量 | 来源 | 示例 |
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

### 进度条颜色阈值

```python
# progress_bar() 中的逻辑：
pct >= 85  → 红色   # 危险
pct >= 60  → 橙色   # 警告
pct < 60   → 绿色   # 正常
```

## cc-switch 集成

如果你使用 [cc-switch](https://github.com/nicepkg/cc-switch) 将 Claude Code 请求路由到第三方 API 提供商，状态栏会自动从 cc-switch 的 SQLite 数据库（`~/.cc-switch/cc-switch.db`）中读取真实模型名和提供商名称。

- 代理激活时显示 `提供商名:实际模型名`
- 无代理时回退到 Claude Code 报告的模型名
- 模型信息缓存 60 秒

## 依赖

- **Python 3.7+**
- **Claude Code**（需支持 `statusLine` 功能）
- 无需第三方 Python 包（仅使用标准库）

## 许可证

MIT
