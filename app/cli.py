from __future__ import annotations
import argparse
from .db import migrate
from .autogen import list_user_tables, register_table_commands
from .queries_loader import register_query_commands

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="app",
        description="CLI autogenerado por esquema (tablas) y consultas declarativas (queries/*.json). CSV en stdout."
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    pm = sub.add_parser("migrate", help="Aplica migraciones SQL de ./sql")
    pm.set_defaults(handler=lambda _a: (migrate(), print("OK")))

    for t in list_user_tables():
        register_table_commands(sub, t)

    register_query_commands(sub)
    return p

def main() -> None:
    args = build_parser().parse_args()
    try:
        args.handler(args)
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    main()
