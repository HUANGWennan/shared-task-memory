# Shared Task Memory

[中文](#chinese) · [English](#english)

<a name="english"></a>
## English

A Python gateway for the open-source MCP Memory server. MCP clients on the same machine can use one local knowledge graph for preferences, decisions, and task checkpoints. Searches return up to three previews by default. Opening a task returns its latest checkpoint, with full history available on request.

## Restricted MCP endpoint

Use `python3 shared_memory_mcp.py --read-only` for a client that only needs `search` and `open`. Omit `--read-only` to allow `remember`. Both modes use `MEMORY_FILE_PATH`. To connect a remote client, configure your own authenticated MCP transport and launch this command as its stdio backend. Keep the memory file and transport credentials outside the repository.

## Setup

Install Python 3.9+ and Node.js 24+ and make both available on your PATH. From the repository directory, run:

```sh
npm ci
mkdir -p data
python3 shared_memory.py status
```

Configure each MCP client to launch `python3 /absolute/path/to/memory_gateway.py` as a stdio server. Set `MEMORY_FILE_PATH` in each client's server environment to the same absolute path, for example `/absolute/path/to/shared-task-memory/data/memory.jsonl`. The command-line helper defaults to that repository's `data/memory.jsonl` unless you set the environment variable.

```sh
python3 shared_memory.py remember --name fact:example --kind fact --text "Synthetic example"
python3 shared_memory.py search example
python3 shared_memory.py open fact:example
```

Use `open --history` to see earlier task checkpoints. Store real memory files outside version control and share access only with clients you trust.

---

<a name="chinese"></a>
## 中文

为开源 MCP Memory 服务提供 Python 网关。同一台电脑上的多个 MCP 客户端可共用本地知识图谱，保存偏好、决策和任务检查点。搜索默认返回最多三条预览；打开任务时先看最新检查点，也可查完整历史。

### 受限 MCP 接口

只需检索时，使用 `python3 shared_memory_mcp.py --read-only`，它只提供 `search` 和 `open`。省略 `--read-only` 可同时使用 `remember`。两种模式都读取 `MEMORY_FILE_PATH`。需要接入远端客户端时，请自行配置带鉴权的 MCP 传输，并将此命令用作 stdio 后端。实际记忆文件和连接凭据单独保管。

### 安装与使用

在 PATH 中准备 Python 3.9+ 和 Node.js 24+，然后在仓库根目录运行：

```sh
npm ci
mkdir -p data
python3 shared_memory.py status
```

在每个 MCP 客户端中，将 `python3 /absolute/path/to/memory_gateway.py` 配为 stdio 服务，并把服务环境变量 `MEMORY_FILE_PATH` 指向同一个绝对路径，例如 `/absolute/path/to/shared-task-memory/data/memory.jsonl`。未设置时，命令行工具默认使用仓库中的 `data/memory.jsonl`。

```sh
python3 shared_memory.py remember --name fact:example --kind fact --text "Synthetic example"
python3 shared_memory.py search example
python3 shared_memory.py open fact:example
```

用 `open --history` 看早期检查点。实际记忆文件不要纳入版本控制，只开放给信任的客户端。