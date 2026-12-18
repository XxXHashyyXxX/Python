"""Export the API as a Postman v2.1 collection (imports into Insomnia as plain requests).

    .venv/bin/python tools/export_collection.py   ->  chatterd.postman_collection.json

Doesn't need the server, Postgres or Redis running. Re-run it after changing endpoints.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from main import app  # noqa: E402

OUT = ROOT / "chatterd.postman_collection.json"
BASE_URL = "http://127.0.0.1:8000"

# Sample values for request bodies / parameters, by field name.
SAMPLES = {
    "username": "alice",
    "password": "password123",
    "refresh_token": "{{refresh_token}}",
    "name": "my chat",
    "content": "hello!",
    "member_ids": [2],
    "status": "blocked",
    "q": "a",
    "emoji": "👍",
}


def resolve(schema: dict, spec: dict) -> dict:
    while "$ref" in schema:
        schema = spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]
    return schema


def example(name: str, schema: dict, spec: dict):
    schema = resolve(schema, spec)
    if name in SAMPLES:
        return SAMPLES[name]
    if "default" in schema:
        return schema["default"]
    if "enum" in schema:
        return schema["enum"][0]
    if "anyOf" in schema:
        return example(name, schema["anyOf"][0], spec)
    kind = schema.get("type")
    if kind == "object":
        return {k: example(k, v, spec) for k, v in schema.get("properties", {}).items()}
    if kind == "array":
        return [example(name, schema.get("items", {}), spec)]
    return {"integer": 1, "number": 1, "boolean": False}.get(kind, "string")


def build_request(path: str, method: str, op: dict, spec: dict) -> dict:
    url_path = path
    query = []
    for param in op.get("parameters", []):
        value = example(param["name"], param.get("schema", {}), spec)
        if param["in"] == "path":
            url_path = url_path.replace("{" + param["name"] + "}", str(value))
        elif param["in"] == "query":
            query.append({
                "key": param["name"],
                "value": str(value).lower() if isinstance(value, bool) else str(value),
                "disabled": not param.get("required", False),
            })

    enabled = [f"{q['key']}={q['value']}" for q in query if not q["disabled"]]
    raw = BASE_URL + url_path + ("?" + "&".join(enabled) if enabled else "")
    request = {
        "method": method.upper(),
        "header": [],
        "url": {
            "raw": raw,
            "host": [BASE_URL],
            "path": [p for p in url_path.split("/") if p],
            "query": query,
        },
        "auth": (
            {"type": "bearer", "bearer": [{"key": "token", "value": "{{access_token}}", "type": "string"}]}
            if op.get("security") else {"type": "noauth"}
        ),
    }

    body_schema = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
    if body_schema:
        request["header"].append({"key": "Content-Type", "value": "application/json"})
        request["body"] = {
            "mode": "raw",
            "raw": json.dumps(example("", body_schema, spec), indent=2, ensure_ascii=False),
            "options": {"raw": {"language": "json"}},
        }
    return {"name": op.get("summary", f"{method.upper()} {path}"), "request": request}


def main() -> None:
    spec = app.openapi()
    folders: dict[str, list] = {}
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            tag = (op.get("tags") or ["other"])[0]
            folders.setdefault(tag, []).append(build_request(path, method, op, spec))

    collection = {
        "info": {
            "name": spec["info"]["title"],
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "item": [{"name": tag, "item": items} for tag, items in folders.items()],
    }
    OUT.write_text(json.dumps(collection, indent=2, ensure_ascii=False) + "\n")
    count = sum(len(items) for items in folders.values())
    print(f"wrote {OUT.name}: {count} requests in {len(folders)} folders")


if __name__ == "__main__":
    main()
