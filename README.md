# TMAS Academy Admin Bot

An internal Discord bot built for **TMAS Academy** team operations. It provides slash commands to create and view projects, assign and track team tasks, and record contributor volunteer hours in PostgreSQL.

> **Project Status:** Core functionality implemented and locally verified. Live Discord testing and deployment are pending.

## Features

The bot currently provides eleven slash commands:

| Command | Description |
|---|---|
| `/create-project` | Creates a new project with a name and optional description. |
| `/projects` | Lists all projects stored in the database. |
| `/project` | Displays project details, task counts, and logged volunteer hours. |
| `/create-task` | Creates and assigns a task with priority and optional deadline or estimate. |
| `/task` | Displays full details, status, and timestamps for a specific task. |
| `/task-status` | Updates a task's workflow status and records or clears `completed_at`. |
| `/complete-task` | Marks a task as completed and records its completion timestamp. |
| `/my-tasks` | Lists tasks assigned to you, sorted by priority and deadline. |
| `/log-hours` | Records volunteer hours for a project, task, or both. |
| `/my-hours` | Shows your logged volunteer hours grouped by project. |
| `/project-hours` | Shows volunteer hours logged for a project grouped by contributor. |

### Workflow and Permissions

- **Task Statuses and Priorities:** Tasks support statuses (`Not Started`, `In Progress`, `Blocked`, `Completed`) and priorities (`Low`, `Medium`, `High`).
- **Deadlines, Estimates, and Completion:** Tasks support optional `YYYY-MM-DD` deadlines, positive estimated hour counts, and automatic completion timestamps when finished.
- **Volunteer Hours:** Hours logged through `/log-hours` require a `YYYY-MM-DD` date and are stored separately in `hour_entries` without altering a task's estimated hours.
- **Access Control:** `/project-hours` requires the Discord `Manage Server` permission, and all commands are restricted to Discord server channels.

## Technology Stack

- **Python** — Core programming language
- **discord.py** — Discord API integration and slash commands
- **PostgreSQL** — Persistent relational storage for projects, tasks, and hour entries
- **asyncpg** — Asynchronous PostgreSQL database driver
- **python-dotenv** — Environment-variable management

On startup, the bot automatically creates its three tables (`projects`, `tasks`, `hour_entries`) and supporting lookup indexes if they do not already exist.

## Project Structure

```text
tmas-admin-bot/
├── .github/
│   └── workflows/
│       └── ci.yml
├── src/
│   ├── bot.py
│   ├── config.py
│   ├── database.py
│   ├── formatting.py
│   └── commands/
│       ├── __init__.py
│       ├── complete_task.py
│       ├── create_project.py
│       ├── create_task.py
│       ├── log_hours.py
│       ├── my_hours.py
│       ├── my_tasks.py
│       ├── project.py
│       ├── project_hours.py
│       ├── projects.py
│       ├── task.py
│       └── task_status.py
├── tests/
│   ├── __init__.py
│   ├── test_bot_extensions.py
│   ├── test_commands.py
│   ├── test_config.py
│   └── test_formatting.py
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── LICENSE
```

## Getting Started

### Prerequisites

- Python 3.10 or newer
- A Discord application and bot token
- Access to a Discord server where the bot can be tested
- A PostgreSQL database connection string (`DATABASE_URL`)

### 1. Clone the Repository

```bash
git clone https://github.com/TMAS-Academy/tmas-admin-bot.git
cd tmas-admin-bot
```

### 2. Create a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the repository root using `.env.example` as a template:

```env
DISCORD_TOKEN=your_discord_bot_token
GUILD_ID=your_discord_server_id
DATABASE_URL=your_postgresql_connection_string
```

| Variable | Description |
|---|---|
| `DISCORD_TOKEN` | Authentication token for the Discord bot. |
| `GUILD_ID` | Discord server ID used for guild-specific slash-command synchronization. |
| `DATABASE_URL` | PostgreSQL connection URI used by `asyncpg`. |

**Important:** Never commit your `.env` file or expose your Discord token or database credentials publicly.

### 5. Run the Bot

From the repository root:

**Windows PowerShell:**

```powershell
$env:PYTHONPATH = "src"
python -m bot
```

**macOS / Linux:**

```bash
PYTHONPATH=src python -m bot
```

The bot initializes the database tables and indexes, loads its command extensions, and synchronizes slash commands with the configured server.

## Development and Verification

Commands are organized as separate extensions under `src/commands/` and loaded dynamically by `src/bot.py`.

The following local verification checks have been completed:

- Ruff lint checks (`ruff check src tests`)
- Python syntax compilation (`python -m compileall -q src tests`)
- Unit tests covering configuration, formatting, extension registration, and command handlers (`python -m unittest discover -s tests -v`)
- Dependency consistency verification using `pip check`

Live interaction testing against a PostgreSQL instance in Discord and production deployment remain pending.

## Deployment Status

**Deployment is currently pending.**

The bot has been developed and verified locally, but it is not currently running on a production hosting provider.

Future deployment will require:

- A persistent hosting environment suitable for a continuously running Discord bot
- A managed PostgreSQL database instance configured via `DATABASE_URL`
- Secure configuration of production environment variables
- Live testing of all slash commands in the target Discord server
- Verification of reliable operation and automatic reconnection

No production hosting provider or active 24/7 deployment is currently designated.

## TMAS Academy

- **Website:** https://www.tmasacademy.com/
- **Books:** https://www.tmasacademy.com/books

## License

See the [LICENSE](LICENSE) file for license details.
