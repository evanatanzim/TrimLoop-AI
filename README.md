# TrimLoop AI

TrimLoop AI is a procurement assistant for garment factories. The main idea is to check the available materials in the warehouse before buying new ones.

The admin can add, update and delete materials. A procurement officer can search materials and use the chatbot to check available stock, purchase quantity, possible savings and factory policies.

This project uses sample data and policies. It only gives suggestions and does not place orders, reserve stock or approve materials.

## Main features

- User registration and login
- Admin and procurement officer roles
- Material management (CRUD)
- AI chatbot with database tools
- Policy search using RAG
- MCP tools, resource and prompt
- Simple web interface
- Docker setup

## Technologies used

- Python 3.12 and FastAPI
- PostgreSQL 17 and pgvector
- Gemini API
- JWT authentication
- HTML, CSS and JavaScript
- Docker and uv

## How to run

Make sure Python 3.12, uv and Docker Desktop with Compose are available. If you clone the project, you also need Git. Windows users can use WSL2 (recommended for the course) or Git Bash with Docker Desktop integration.

Open Docker Desktop. Then open a terminal in the project folder and run:

```bash
uv python install 3.12
uv sync --locked
uv run --no-sync python -m scripts.setup_env
```

This creates a `.env` file with the local database settings and JWT and embedding secrets. If the file already exists, it will not be changed.

Open `.env` and set your own values:

```env
GEMINI_API_KEY=your_actual_key
ADMIN_EMAIL=your_admin_email
ADMIN_PASSWORD=your_own_strong_password
```

Use a valid email and a password of at least 8 characters. Do not upload `.env` to GitHub. Keep `uv.lock` because Docker uses it. Only run `uv lock` if you want to update the dependencies.

To check the Gemini models available for your API key:

```bash
uv run --no-sync python -m scripts.check_models
```

The default chat model is `gemini-3.5-flash-lite` and the embedding model is `gemini-embedding-001`. Model access and quota depend on your account. If you change the chat model, make sure it supports `generateContent` and function calling. The embedding model must support 768 dimensions and retrieval tasks. If you change it, load the policies again and check that they use the new model.

### Start the project

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f backend
```

Docker starts the backend, database and embedding service. The backend runs the migrations, creates the admin account, adds 20 sample materials if the material table is empty and loads 6 policies as 12 chunks. Policy loading needs a working Gemini API key with enough quota.

Open these links after startup:

- App: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/v1/health

Register a new account to use the app as a procurement officer. To manage materials, log in using the admin email and password from `.env`. Normal registration cannot create an admin.

### Stop the project

```bash
docker compose down
```

Do not use `docker compose down -v` unless you want to delete the database. If the app does not start, check the Docker logs.

### Database and policy setup

These commands run automatically when the backend starts. You can also run them manually if needed:

```bash
docker compose exec backend uv run --no-sync alembic upgrade head
docker compose exec backend uv run --no-sync python -m scripts.create_admin
docker compose exec backend uv run --no-sync python -m scripts.seed
docker compose exec backend uv run --no-sync python -m scripts.ingest
```

Sample materials are only added when the material table is empty. If you delete all materials, the sample data will be added again on restart.

The policy script skips unchanged files and updates changed sections. If you delete a policy file, its old database rows must be removed separately.

## API endpoints

All endpoints below start with `/api/v1`. The app, `/docs` and `/mcp` have separate routes.

| Method | Endpoint | Access |
|---|---|---|
| POST | /auth/register | Anyone |
| POST | /auth/login | Anyone |
| GET | /auth/me | Logged-in users |
| GET | /materials | Logged-in users |
| GET | /materials/{id} | Logged-in users |
| POST | /materials | Admin |
| PATCH | /materials/{id} | Admin |
| DELETE | /materials/{id} | Admin |
| POST | /chat | Logged-in users |
| POST | /knowledge/search | Logged-in users |
| GET | /health | Anyone |

### Register and login

Example registration request:

```json
{
  "full_name": "Demo Procurement Officer",
  "email": "officer@example.com",
  "password": "replace-with-a-new-password"
}
```

For login, use the form fields `username` and `password`. Enter your email in the `username` field. You can also log in using the Authorize button in Swagger. The JWT token expires after 30 minutes.

### Add a material

Log in as an admin and send a POST request to `/api/v1/materials`.

```json
{
  "material_code": "DEMO-NEW-001",
  "name": "White button",
  "category": "button",
  "specification": "20L",
  "colour": "white",
  "quantity": 1500,
  "unit": "pcs",
  "unit_cost": "3.00",
  "buyer": "",
  "ownership": "factory",
  "restriction": "allowed",
  "quality_status": "approved",
  "warehouse_location": "Rack B2",
  "source_order": "DEMO-125"
}
```

To search materials, try `/api/v1/materials?category=button&q=18L`. The list returns up to 500 records. Use the material ID to view, update or delete a material. For example, send `{"quantity":1400}` in a PATCH request to update its quantity.

### Try the chatbot

Send a POST request to `/api/v1/chat`:

```json
{
  "message": "We need 15000 black 18L buttons, unit pcs. The new purchase price is 2.50 BDT each. Check the shortfall.",
  "history": []
}
```

Expected result with the original sample data:

- Reusable stock: 12,000 pcs
- Need to buy: 3,000 pcs
- Possible savings: BDT 30,000

Pending and buyer-owned lots are not included in this calculation. For follow-up questions, pass the previous `user` and `assistant` messages in `history`.

### Try policy search

Ask the chatbot:

> Can we transfer Buyer A branded labels to a different buyer order? Cite the reuse policy.

You can also send this request to `/api/v1/knowledge/search`:

```json
{
  "query": "Can a pending lot be reused?"
}
```

If no relevant policy is found, the chatbot should say so.

### Error codes

| Code | Meaning |
|---|---|
| 401 | Missing or invalid token |
| 403 | User does not have permission |
| 404 | Record not found |
| 409 | Duplicate record |
| 422 | Invalid input |
| 500 | Database error (general message) |
| 503 | Chat or embedding service unavailable |

## How it works

The backend has four main modules: users, materials, chat and knowledge.

A request goes from the router to the controller and then to the service. Repositories handle database queries. Dependencies connect these parts, and Pydantic is used for data validation.

### Authentication

Passwords are hashed using Argon2. After login, the app creates an HS256 JWT token. Protected routes check the user's account and role in the database.

### Chatbot

The chatbot uses Gemini and the tools in `chat/tools.py` to search materials, calculate purchase quantities and search policies. It can run up to five tool rounds and keeps the original function-call response parts. Stock and price answers are based on tool results.

### RAG

The `scripts/ingest.py` script divides the policy documents into small sections. Their embeddings are stored in pgvector. When a user asks a question, the chatbot searches for related policy sections and uses them to answer.

### Frontend

The frontend is inside the `frontend/` folder. It uses HTML, CSS and JavaScript and is served directly by FastAPI. No separate frontend setup is needed.

## MCP

MCP gives access to three read-only tools:

- `find_reusable_materials`
- `calculate_purchase_shortfall`
- `search_reuse_policies`

It also includes:

- Resource: `trimloop://materials/{material_code}`
- Prompt: `prepare_procurement_review`

The HTTP endpoint is `/mcp` and requires an admin token. Stdio uses the local `.env` and database, so only use it with trusted clients.

To check both MCP connections, keep Docker running and use:

```bash
uv run --no-sync python -m scripts.check_mcp
uv run --no-sync python -m scripts.check_mcp --stdio
```

The HTTP check asks for admin credentials without printing the token. The stdio check starts a local process. Make sure the local database port is set in `.env`. Leave `EMBEDDING_URL` empty to use Gemini directly unless you have a reachable local embedding service. The Docker embedding service is only available inside Docker.

## Limitations

- The project uses sample inventory and factory policies, not real factory data.
- Gemini API access and quota are needed for AI features.
- The policy search threshold still needs testing with real factory documents.
- The chatbot only gives suggestions. A person must check them before making a purchase or approving materials for reuse.


## Project Links

- GitHub: https://github.com/evanatanzim/TrimLoop-AI
- Live Website: https://trimloop-ai.onrender.com/
- Swagger API: https://trimloop-ai.onrender.com/docs
