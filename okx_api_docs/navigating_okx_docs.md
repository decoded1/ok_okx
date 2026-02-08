# Navigating okx_v5_api.json

## Structure

A single JSON array. The hierarchy IS the data — no separate lookup needed.

```
Array of 14 categories (H1)
  └── .items[] — subsections (H2: "REST API", "WebSocket", etc.)
        └── .items[] — endpoints (H3) with full content inline
```

Every endpoint node can have: `name`, `id`, `description`, `http_method`, `http_path` (REST) or `url_path` (WS), `rate_limit`, `rate_limit_rule`, `permission`, `request_parameters`, `response_parameters`, `push_data_parameters`, `examples`, `notes`, `extra_tables`, `extra_text`.

Parameter tables are `{headers, rows}` where each row is an object keyed by header name.

Companion file: **`okx_index.txt`** — 443-line flat grep-able index for fast keyword search.

---

## Quick recipes

### Discovery (grep the flat index first)

```bash
grep -i "balance" okx_index.txt
grep -i "cancel.*order" okx_index.txt
grep -i "/api/v5/trade" okx_index.txt
grep -i "channel" okx_index.txt
```

### Browse the tree

```bash
# All categories
jq '.[] | .name' okx_v5_api.json

# Subsections under a category
jq '.[] | select(.name == "Order Book Trading") | .items[] | .name' okx_v5_api.json

# All endpoints under a subsection
jq '.[] | select(.name == "Order Book Trading") | .items[] | select(.name == "Trade") | .items[] | .name' okx_v5_api.json
```

### Get endpoint details

```bash
# By index path (fastest — zero search)
jq '.[1].items[0].items[1]' okx_v5_api.json  # Trading Account > REST API > Get balance

# By ID (recursive search)
jq '.. | objects | select(.id? == "trading-account-rest-api-get-balance")' okx_v5_api.json

# By API path
jq '.. | objects | select(.http_path? == "/api/v5/account/balance")' okx_v5_api.json
```

### Pull specific fields

```bash
# Summary
jq '.. | objects | select(.id? == "ID") | {name, http_method, http_path, description, rate_limit, permission}' okx_v5_api.json

# Request parameters
jq '.. | objects | select(.id? == "ID") | .request_parameters.rows[]' okx_v5_api.json

# Response parameters
jq '.. | objects | select(.id? == "ID") | .response_parameters.rows[]' okx_v5_api.json

# Code examples
jq -r '.. | objects | select(.id? == "ID") | .examples[0].code' okx_v5_api.json

# Notes/caveats
jq '.. | objects | select(.id? == "ID") | .notes[]' okx_v5_api.json
```

### Cross-cutting searches

```bash
# All POST endpoints
jq '[.. | objects | select(.http_method? == "POST")] | .[] | .name + " " + .http_path' okx_v5_api.json

# All WS channels
jq '[.. | objects | select(.url_path?)] | .[] | .name + " " + .url_path' okx_v5_api.json

# Find endpoints mentioning a specific parameter
jq '[.. | objects | select(.request_parameters?.rows[]?.Parameters? == "instId")] | .[].name' okx_v5_api.json

# Search descriptions
jq -r '.. | objects | select(.description? // "" | test("margin"; "i")) | .name' okx_v5_api.json
```

---

## Workflow

1. `grep -i "keyword" okx_index.txt` → find the ID
2. `jq '.. | objects | select(.id? == "THE-ID")' okx_v5_api.json` → get everything
3. Narrow to the field you need (`.request_parameters.rows`, `.examples[0].code`, etc.)
