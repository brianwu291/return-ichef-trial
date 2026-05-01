# return-ichef-trial

A practice Django project built to prepare for backend onboarding.
Covers CRUD, GraphQL, service layer, migrations, and testing with a real database.

## Stack

- **Python** 3.11 / **Django** 3.2
- **GraphQL** via graphene-django 3.2
- **PostgreSQL** 14
- **pytest** + **factory-boy** for testing
- **Docker Compose** for local dev and isolated test runs

## Getting Started

```bash
make build   # build Docker image
make up      # start dev server at http://localhost:8000
```

GraphQL playground: http://localhost:8000/graphql/

## Commands

### Development

| Command      | Description                        |
| ------------ | ---------------------------------- |
| `make up`    | Start dev server in background     |
| `make down`  | Stop all containers                |
| `make logs`  | Tail container logs                |
| `make shell` | Open bash inside the web container |
| `make build` | Rebuild Docker image               |

### Database

| Command                                     | Description               |
| ------------------------------------------- | ------------------------- |
| `make migrate`                              | Apply pending migrations  |
| `make makemigrations`                       | Generate migration files  |
| `make showmigrations`                       | Show migration state      |
| `make sqlmigrate APP=orders MIGRATION=0002` | Print SQL for a migration |
| `make dbshell`                              | Open psql shell           |

### Testing

| Command                      | Description                               |
| ---------------------------- | ----------------------------------------- |
| `make test`                  | Run all tests against an isolated test DB |
| `make test-v`                | Same, with verbose output                 |
| `make test-k K=TestGetOrder` | Run tests matching a keyword              |

Tests run in a dedicated `test-db` container — the dev database is never touched.

## Project Structure

```
config/          Django project settings, URLs, WSGI entry point
orders/
  models.py      Restaurant, MenuItem, Order, OrderItem
  services.py    Business logic (OrderService)
  schema.py      GraphQL schema — queries and mutations
  factories.py   factory-boy factories for tests
  exceptions.py  Domain exceptions
  tests/
    test_services.py   Unit tests for service layer
    test_schema.py     Integration tests for GraphQL layer
```
