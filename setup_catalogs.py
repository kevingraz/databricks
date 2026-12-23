"""Run the bootstrap SQL on the same serverless warehouse used by dbt."""
import os
import time
from pathlib import Path
from uuid import UUID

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


def grant_runtime_access(client, warehouse_id, runtime):
    for privilege, resource in (
        ("USE CATALOG", "CATALOG bronze"),
        ("USE SCHEMA", "SCHEMA bronze.demo"),
        ("SELECT", "TABLE bronze.demo.order_events"),
        ("USE CATALOG", "CATALOG silver"),
        ("USE SCHEMA, CREATE TABLE", "SCHEMA silver.demo"),
    ):
        execute(client, warehouse_id, f"GRANT {privilege} ON {resource} TO `{runtime}`")

    # The original GitHub build created this table. Hand it over once so
    # dbt can replace it on subsequent runs without owning the schema.
    table = "silver.demo.order_events"
    if client.tables.exists(table).table_exists:
        if client.tables.get(table).owner == os.environ["DATABRICKS_CLIENT_ID"]:
            execute(client, warehouse_id, f"ALTER TABLE {table} SET OWNER TO `{runtime}`")


def main():
    runtime = str(UUID(os.environ["BUNDLE_VAR_runtime_sp"]))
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

    grant_runtime_access(client, warehouse.id, runtime)
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"warehouse_id={warehouse.id}", file=output)


if __name__ == "__main__":
    main()
