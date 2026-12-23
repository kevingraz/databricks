"""Run the bootstrap SQL on the same serverless warehouse used by dbt."""
import os
import time
from pathlib import Path

import sqlparse
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState


def execute(client, warehouse_id, sql):
    api = client.statement_execution
    result = api.execute_statement(
        warehouse_id=warehouse_id, statement=sql, wait_timeout="30s"
    )
    while result.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(3)
        result = api.get_statement(result.statement_id)
    if result.status.state != StatementState.SUCCEEDED:
        error = result.status.error
        raise RuntimeError(error.message if error else result.status.state)
    return result


def main():
    client = WorkspaceClient()
    warehouse = next(
        (w for w in client.warehouses.list() if w.name == "Serverless Starter Warehouse"),
        None,
    )
    if warehouse is None:
        raise RuntimeError("Serverless Starter Warehouse is missing or inaccessible")

    # SQL supports default storage on Free Edition without a metastore storage root.
    setup = Path(__file__).with_name("setup.sql").read_text(encoding="utf-8")
    for statement in sqlparse.split(setup, strip_semicolon=True):
        print(statement.splitlines()[0], flush=True)
        execute(client, warehouse.id, statement)

    for name in ("bronze", "silver", "gold"):
        if client.catalogs.get(name).catalog_type.value != "MANAGED_CATALOG":
            raise RuntimeError(f"Expected a managed catalog named {name}")
        print(f"Verified catalog {name}")

    count = execute(client, warehouse.id, "SELECT count(*) FROM bronze.demo.order_events")
    print(f"Bronze rows: {count.result.data_array[0][0]}")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"http_path=/sql/1.0/warehouses/{warehouse.id}", file=output)


if __name__ == "__main__":
    main()
