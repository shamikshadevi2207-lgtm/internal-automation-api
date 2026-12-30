# Internal Automation API

A reusable Python/FastAPI REST service for internal workflows: task tracking, team updates, operational records, and data processing. It provides request validation, SQLite persistence, structured logging, error responses, and interactive API documentation.

## Features
- Create, list, retrieve, update, and delete tasks
- Filter tasks by status: `pending`, `in_progress`, or `completed`
- Publish and view team updates
- Create and list operational records, optionally filtered by category
- SQLite database initialized automatically at startup
- Pydantic request validation and clear 404/400 responses
- OpenAPI documentation at Swagger UI
- Configurable database path and log level
- Automated pytest coverage

## Requirements
Python 3.10+ (recommended Python 3.12).

## Run locally
```bash
git clone https://github.com/shamikshadevi2207-lgtm/internal-automation-api.git
cd internal-automation-api
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://127.0.0.1:8000 for service status and http://127.0.0.1:8000/docs for Swagger UI.

## Run tests
```bash
pytest -v
```

## API endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Service welcome/status |
| GET | `/health` | Health check |
| POST | `/tasks` | Create a task |
| GET | `/tasks` | List tasks; optional `?status=pending` |
| GET | `/tasks/{task_id}` | Get one task |
| PATCH | `/tasks/{task_id}` | Update task fields |
| DELETE | `/tasks/{task_id}` | Delete task |
| POST | `/updates` | Publish a team update |
| GET | `/updates` | List team updates |
| POST | `/records` | Create an operational record |
| GET | `/records` | List records; optional `?category=asset` |

## Example requests
Create a task:
```json
{"title":"Prepare weekly report","description":"Collect team metrics","owner":"Alex"}
```
Publish an update:
```json
{"author":"Alex","message":"Weekly report is ready for review"}
```
Create a record:
```json
{"category":"asset","name":"Laptop-014","details":"Assigned to operations"}
```

## Configuration
- `DATABASE_PATH`: SQLite database file (default `automation.db`)
- `SERVICE_NAME`: API title/name (default `Internal Automation API`)
- `LOG_LEVEL`: Python logging level (default `INFO`)

Example:
```bash
DATABASE_PATH=data/automation.db SERVICE_NAME="Operations API" uvicorn main:app --host 0.0.0.0 --port 8000
```

## Project structure
```
internal-automation-api/
├── main.py
├── requirements.txt
├── tests/
│   └── test_api.py
└── README.md
```

## Main output
**Internal Automation API** — a working database-backed REST service for internal business workflow automation.

## Note
This starter project is suitable for a learning/demo deployment. Before production use, add authentication/authorization, migrations, backups, and stricter operational monitoring.
