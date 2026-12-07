# DevSecOps App

A simple Python (Flask) task-list API with a complete DevSecOps pipeline in GitHub Actions.
This project brings together TP1 to TP4: Git, Docker, CI/CD, Gitleaks, Trivy, SonarCloud, Prometheus and Grafana.

## The app

| Method | URL | Description |
|---|---|---|
| GET | `/` | Hello message |
| GET | `/health` | Health check (`{"status": "UP"}`) |
| GET | `/tasks` | List tasks |
| POST | `/tasks` | Create a task: `{"title": "..."}` |
| GET | `/tasks/<id>` | Get one task |
| PUT | `/tasks/<id>/done` | Mark a task as done |
| DELETE | `/tasks/<id>` | Delete a task |
| GET | `/metrics` | Prometheus metrics |

## The pipeline (`.github/workflows/ci.yml`)

```
push / pull request on main
        │
        ▼
1. Gitleaks ─────► secrets in the code?            (TP2)
        │
        ▼
2. Tests + Bandit + pip-audit ─► unit tests, insecure code, vulnerable dependencies
        │
        ▼
3. SonarCloud ───► code quality + Quality Gate     (TP3)
        │
        ▼
4. Docker build ─► container test (curl) ─► Trivy scan ─► push to Docker Hub   (TP1 + TP2)
                                                         (only on main, only if everything passed)
```

Each job runs only if the previous one passed, so a leaked secret or a critical vulnerability **blocks the deployment**.

| Tool | What it checks | Type |
|---|---|---|
| Gitleaks | Passwords, tokens and API keys committed in the code | Secrets scanning |
| Bandit | Dangerous Python code (eval, shell injection, ...) | SAST |
| pip-audit | Python libraries with known CVEs | SCA |
| SonarCloud | Bugs, code smells, security hotspots, coverage | Code quality / SAST |
| Trivy | CVEs in the Docker image (OS packages + libraries) | Container scanning |
| Dependabot | Opens PRs to update dependencies | Dependency updates |

Reports are saved as **artifacts** in each run (Actions → run → *Artifacts*):
`gitleaks-report`, `coverage-report`, `trivy-report`. Trivy results also appear in the **Security → Code scanning** tab (public repos).

## Setup

### 1. GitHub repository
```powershell
git init
git add .
git commit -m "feat: initial DevSecOps app"
git branch -M main
git remote add origin https://github.com/<your-user>/devsecops-app.git
git push -u origin main
```

### 2. GitHub secrets
Repository → **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Value |
|---|---|
| `DOCKERHUB_USERNAME` | Your Docker Hub username |
| `DOCKERHUB_TOKEN` | Docker Hub → Account settings → Personal access tokens |
| `SONAR_TOKEN` | SonarCloud → My Account → Security → Generate token |
| `SONAR_ORGANIZATION` | SonarCloud organization key |
| `SONAR_PROJECT_KEY` | SonarCloud project key (e.g. `user_devsecops-app`) |

### 3. SonarCloud
1. Log in at https://sonarcloud.io with GitHub and import the repository.
2. **Important:** Project → Administration → Analysis Method → turn **off Automatic Analysis**
   (we analyse from GitHub Actions instead; both at once makes the scan fail).

### 4. (Recommended) Protect the main branch
Settings → Branches → Add rule for `main` → *Require status checks to pass before merging*.
Then nobody can merge code that fails the security checks.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest --cov=.                 # tests
bandit -r app.py               # SAST
pip-audit -r requirements.txt  # dependency CVEs
flask --app app run --port 8080
```

With Docker:
```powershell
docker build -t devsecops-app .
docker run -p 8080:8080 devsecops-app
```

## Monitoring (TP4)

```powershell
cd monitoring
docker compose up -d --build
```

| Service | URL |
|---|---|
| App | http://localhost:8080 |
| Prometheus | http://localhost:9090 (Status → Targets should show the app as UP) |
| Grafana | http://localhost:3000 (admin / admin) |

The Prometheus data source and the **"DevSecOps App - Flask"** dashboard are provisioned automatically
(Dashboards → DevSecOps). Generate some traffic to see the graphs move:
```powershell
1..50 | ForEach-Object { Invoke-WebRequest http://localhost:8080/tasks -UseBasicParsing | Out-Null }
```

## Demo scenarios (for the report)

| # | What to do | Expected result |
|---|---|---|
| 1 | Add the fake GitHub token from TP2 to `app.py` (`GITHUB_TOKEN = "ghp_` followed by 36 letters/digits `"`), commit `test: inject fake secret`, push | ❌ Gitleaks fails, nothing else runs |
| 2 | Remove the line, commit `fix: remove leaked secret`, push | ✅ Pipeline passes again (but the secret is still in Git history: in real life you must **revoke** it) |
| 3 | Change `flask==3.1.3` to `flask==3.1.2` in `requirements.txt` | ❌ pip-audit fails (PYSEC-2026-2151) |
<<<<<<< HEAD
| 4 | Change the Dockerfile base image to an old one, e.g. `python:3.8-slim` | ❌ Trivy finds CRITICAL/HIGH CVEs |
=======
| 4 | Delete the `RUN apt-get update ... upgrade ...` block (Debian security patches) from the Dockerfile | ❌ Trivy finds HIGH CVEs (OpenSSL, zstd) |
>>>>>>> master
| 5 | Add `eval(request.args.get("x"))` in a route | ❌ Bandit flags insecure code |
| 6 | Open a pull request instead of pushing to main | ✅ Checks run, but **no push** to Docker Hub |

## Commit convention
`feat:` new feature · `fix:` bug fix · `test:` tests · `chore:` maintenance · `docs:` documentation
