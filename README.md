# AllensteinRouter

A local, OpenAI-compatible gateway that aggregates the free tiers of several
AI routers behind a single endpoint for [omp](https://omp.sh). One process,
Python standard library only — no dependencies to install.

```
omp  →  AllensteinRouter (127.0.0.1:4010/v1)  →  upstream routers
```

## Upstreams

Model names are prefixed by upstream:

| Prefix    | Upstream                                      | Notes |
|-----------|-----------------------------------------------|-------|
| `or/`     | OpenRouter (`:free` models, dynamic list)     | key via `omp token` or env |
| `kilo/`   | Kilo Gateway (anonymous, static list)         | no key required |
| `orca/`   | OrcaRouter                                    | free lane, rate-limited |
| `uno/`    | UnoRouter (`:free` models, chat-filtered)     | list anonymous; chat needs a free key |
| `any/`    | AnyRouter (zero-price chat models, dynamic)   | list anonymous; chat needs a key |
| `r9/`     | local 9Router on `127.0.0.1:20128`            | your own local instance |

`GET /v1/models` lists every model across all upstreams with its prefix.
Requests are proxied to the matching upstream; streaming is passed through.

## Usage

```bash
python3 router.py
```

Then point omp (or any OpenAI-compatible client) at:

```
http://127.0.0.1:4010/v1
```

and pick models such as `or/meta/muse-ember-1.1:free`,
`kilo/kilo-auto/free`, or `r9/cc/claude-sonnet-5`.

## Configuration (environment variables)

| Variable              | Required | Description |
|-----------------------|----------|-------------|
| `OPENROUTER_API_KEY`  | no       | OpenRouter key. If unset, the router asks `omp token openrouter`. |
| `UNOROUTER_API_KEY`   | no       | UnoRouter key (anonymous access may work). |
| `ALLENSTEIN_ORCA_API_KEY` | no   | OrcaRouter key. Overrides the `models.yml` lookup below. |
| `ALLENSTEIN_NO_R9`    | no       | Set to disable the local 9Router upstream (server installs). |
| `ANYROUTER_API_KEY`   | no       | AnyRouter key for `any/` chat calls. |
| `NASZ_ROUTER_KEY`     | no       | Optional inbound key clients must send as `Authorization: Bearer …`. Off by default. |
| `NASZ_PORT`           | no       | Listen port. Default `4010`. |

OrcaRouter's key is read at runtime from the `orcarouter:` section of
`~/.omp/agent/models.yml` if present.

## Security

- Binds to **loopback only** (`127.0.0.1`) — never exposed to the network
  unless you change that yourself.
- Secrets are read **only at runtime**, from environment variables or your
  local omp config (`~/.omp/agent/models.yml`). No keys are stored in this
  repository, printed, or logged.
- Optional inbound key (`NASZ_ROUTER_KEY`) for multi-process setups on the
  same machine.

## Deploy

See [deploy/DEPLOY.md](deploy/DEPLOY.md) for exposing the router at
`router.allensteincomputing.eu` behind Caddy or nginx with HTTPS.

## License

MIT — see [LICENSE](LICENSE).
