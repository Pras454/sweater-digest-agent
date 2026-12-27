# Sweater Digest Agent

A personal agent built for [Fly.io Hack-mas 2026](https://fly.io/hackmas/).
It lives on a Fly.io **Sprite** and knits a daily digest of its owner's
GitHub work — recently updated repositories plus open issues and pull
requests — into one gloriously tacky sweater-themed page.

**Live on a Sprite:** https://sweater-digest-canf2.sprites.app/  
Health: https://sweater-digest-canf2.sprites.app/health · JSON: https://sweater-digest-canf2.sprites.app/digest.json (`via_connector: true`)

## How it uses a Sprites connector

The agent reads GitHub through a **Sprites GitHub connector**. The Sprite
calls the connector gateway URL and Fly.io attaches the stored GitHub
credential itself, so no token ever lives on the Sprite and the agent code
cannot leak it. The agent never sends an `Authorization` header.

On the Sprite, discover the connector and its gateway URL with:

```sh
sprite-env connectors find github
```

Then run the agent with the returned gateway base URL:

```sh
GITHUB_CONNECTOR_URL="http://sprite.internal/v1/gateway/github/<connection_id>" \
GITHUB_USER="Pras454" PORT=8080 python3 agent.py
```

Without `GITHUB_CONNECTOR_URL` it falls back to the public GitHub API
(unauthenticated, public data only), which is handy for local testing:

```sh
python3 agent.py            # http://localhost:8080
python3 -m unittest discover tests
```

## Endpoints

- `/` — the sweater digest page
- `/digest.json` — the same digest as JSON
- `/health` — liveness check

Pure Python 3 standard library — no dependencies, no API keys in the code.
