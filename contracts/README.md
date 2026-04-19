# contracts

**Monorepo overview:** [../README.md](../README.md)

OpenAPI contract shared between `python-agent` (FastAPI) and `nodejs-gateway` (TypeScript).

## File structure

```
contracts/
├── openapi.yaml          ← Single source of truth (generated from FastAPI)
├── scripts/
│   └── sync.sh           ← Regenerates openapi.yaml + nodejs-gateway/src/generated.ts
└── README.md
```

## Workflow

```
python-agent (FastAPI)
  │
  │  app.openapi()  →  contracts/openapi.yaml
  │
  └──  openapi-typescript  →  nodejs-gateway/src/generated.ts
                              nodejs-gateway/src/types.ts  (re-export)
```

## Sync command

```bash
# From repo root:
make contracts

# Or directly:
bash contracts/scripts/sync.sh
```

## CI — Contract drift detection

The `.github/workflows/contract-drift.yml` workflow:
1. Starts the Python Agent
2. Re-runs `sync.sh`
3. Checks `git diff --exit-code nodejs-gateway/src/generated.ts`

If the generated types drift from what's committed, the CI fails and blocks merges.

## Adding new endpoints

1. Add the FastAPI route in `python-agent/app/routers/`
2. Run `make contracts` (or `bash contracts/scripts/sync.sh`)
3. Commit both `contracts/openapi.yaml` and `nodejs-gateway/src/generated.ts`
