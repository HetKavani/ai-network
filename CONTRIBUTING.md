# Contributing to AI Network

Search existing issues before starting. Describe the user-visible problem and
which service owns it. For work that crosses the dashboard and orchestrator,
include a sample request and the expected response fields.

## Local setup

From the repository root, with Python 3.12 and Node.js 22 or later installed, run

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
(cd frontend && npm ci)
```

Start the services in the [README](README.md#-how-to-run), activating the
environment in each backend terminal. The registry defaults to local SQLite.
Leave model keys unset to exercise fallback routing. Keep any keys in an
untracked local environment file.

## Check your change

- For dashboard changes, run `cd frontend && npm run build` and exercise the
  affected controls with a keyboard in the development server.
- For registry changes, run `curl -fsS http://127.0.0.1:8003/agents` after
  startup. Check that each specialist advertises the expected capabilities.
- For routing changes, run `python test_intelligent_routing.py` from the root
  with all five backend services running. Paper searches may need internet access.

Open a focused pull request against `main` from a topic branch. Link the issue,
report what you tested and call out anything you could not verify. Remove keys,
private prompts and database URLs from logs and screenshots.
