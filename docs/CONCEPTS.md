# Docker Concepts in WorkForge

## Concepts used here

### Image vs container
An image is the built, reusable filesystem and metadata for running the API. A container is one running instance created from that image. In this repository, `Dockerfile` defines the API image and Compose creates the `api` container from it.

### Layer caching
Docker stores the result of each build step and reuses it when that step's inputs have not changed. Copying `backend/requirements.txt` before application code means source edits do not reinstall unchanged packages. This order appears in the dependencies stage of `Dockerfile`.

### Compose
Compose describes related services, their settings, dependencies, and storage in one YAML file. It lets one command build and run the WorkForge API and PostgreSQL together. The service definitions are in `compose.yaml`.

### Service-name DNS
Compose gives services names on a private network, and those names resolve to the current container address. The API can connect to PostgreSQL using the hostname `db`, even if the database container is replaced. The `DATABASE_URL` expression in `compose.yaml` uses `db:5432`.

### Named volumes
A named volume stores data outside a container's writable layer, so replacing a container does not erase the database. `docker compose down` keeps it, while `docker compose down -v` removes it. WorkForge declares `postgres_data` in `compose.yaml` and mounts it at PostgreSQL's data directory.

### Environment variables
Environment variables let one image receive environment-specific settings without baking credentials into the image. Compose reads local values from `.env`, while `backend/app/config.py` validates the API settings through Pydantic Settings. `.env.example` contains placeholders; `.env` is ignored by Git.

### Healthchecks
A healthcheck periodically asks whether a service is ready to handle work; it is separate from whether the process merely exists. PostgreSQL uses `pg_isready`, and the API uses Python's standard library to request `/health`. These checks and the API's healthy-database startup dependency are in `compose.yaml`.

### Non-root user
Processes running as a non-root user have fewer privileges if the application is compromised. The image creates writable upload storage, assigns it to UID 10001, then switches to that user. Those steps appear in the runtime stage of `Dockerfile`.

### Port mapping
Port mapping forwards a host port to a container port so a service can be reached from outside the Compose network. The API maps host port 8000 to container port 8000; PostgreSQL has no published host port. The mapping is in the API service in `compose.yaml`.

### Logs
Container logs are the process's standard output and standard error, which Docker captures for inspection. Uvicorn runs in the foreground and Python output is unbuffered, so logs appear promptly. Follow them with `docker compose logs -f api`.

## Interview questions

1. **What is the difference between an image and a container?** An image is the packaged template; a container is a running instance of it.
2. **Why copy requirements before the application source?** It allows Docker to reuse the dependency installation layer when only source files change.
3. **Why use Compose for this project?** It defines the API, database, health dependencies, environment, and persistent storage together.
4. **Why does the API connect to `db` rather than `localhost`?** `db` is the database service's DNS name on the Compose network; `localhost` inside the API container refers to the API container itself.
5. **What survives `docker compose down`?** The named PostgreSQL volume survives; `docker compose down -v` removes it.
6. **Why keep credentials in environment variables?** The same image can be configured per environment, and credentials do not need to be embedded in the image layers.
7. **What does `depends_on: condition: service_healthy` guarantee?** Compose waits for the database healthcheck to pass before starting the API; it does not promise that every later database operation will succeed.
8. **Why run as a non-root user?** It reduces the privileges available to the application process inside the container.
9. **What does `8000:8000` mean?** It forwards host port 8000 to the API's container port 8000.
10. **How do you inspect API output?** Run `docker compose logs -f api` to follow captured stdout and stderr.
