"""Deploy Nordvik Unity Catalog metric views with the Databricks CLI."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import time


PRODUCTS = Path(__file__).resolve().parent


def identifier(value):
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", value):
        raise argparse.ArgumentTypeError(f"Expected a simple Unity Catalog identifier: {value}")
    return value


def api(*args, payload=None):
    result = subprocess.run(
        ["databricks", "api", *args, "--output", "json",
         *(["--json", "@-"] if payload is not None else [])],
        input=json.dumps(payload) if payload is not None else None,
        text=True, stdout=subprocess.PIPE, check=True,
    )
    return json.loads(result.stdout)


def execute(statement, warehouse_id, **context):
    result = api("post", "/api/2.0/sql/statements", payload={
        "statement": statement, "warehouse_id": warehouse_id, "wait_timeout": "30s", **context,
    })
    deadline = time.monotonic() + 300
    while result["status"]["state"] in {"PENDING", "RUNNING"}:
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Statement {result['statement_id']} has not finished")
        time.sleep(2)
        result = api("get", f"/api/2.0/sql/statements/{result['statement_id']}")
    if result["status"]["state"] != "SUCCEEDED":
        raise RuntimeError(f"{result['statement_id']}: {result['status']}")
    return result


def definitions(source_catalog, target_catalog, schema):
    for file in sorted((PRODUCTS / "metric_views").glob("mv_*.yml")):
        yaml = file.read_text().replace("__SOURCE_CATALOG__", source_catalog)
        name = f"{target_catalog}.{schema}.{file.stem}"
        yield name, f"CREATE OR REPLACE VIEW {name} WITH METRICS LANGUAGE YAML AS $$\n{yaml}$$"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-catalog", default="daiwt_01_mig_dev", type=identifier)
    parser.add_argument("--target-catalog", type=identifier)
    parser.add_argument("--schema", default="gold", type=identifier)
    parser.add_argument("--warehouse-id", default="6dc4b80538621b7b")
    args = parser.parse_args()
    for name, statement in definitions(args.source_catalog, args.target_catalog or args.source_catalog, args.schema):
        execute(statement, args.warehouse_id)
        print(f"Deployed {name}", flush=True)


if __name__ == "__main__":
    main()
