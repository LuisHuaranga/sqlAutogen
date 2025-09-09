from __future__ import annotations
import argparse
from pathlib import Path
from .db import connect
from .repo import GenericRepo
from .io import stdout_csv, export_csv, export_xlsx

try:
    import pandas as pd
except Exception:
    pd = None

def list_user_tables() -> list[str]:
    with connect() as cn:
        cur = cn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name<> '_migrations' ORDER BY name")
        return [r[0] for r in cur.fetchall()]

def table_info(table: str) -> list[dict]:
    with connect() as cn:
        cur = cn.execute(f"PRAGMA table_info({table})")
        return [{"cid":r[0], "name":r[1], "type":r[2], "notnull":r[3], "dflt_value":r[4], "pk":r[5]} for r in cur.fetchall()]

def id_column_of(table: str) -> str:
    cols = table_info(table)
    pks = [c["name"] for c in cols if c["pk"]]
    return pks[0] if pks else "id"

def non_id_columns(table: str, id_col: str) -> list[str]:
    return [c["name"] for c in table_info(table) if c["name"] != id_col]

def text_like_columns(table: str) -> list[str]:
    return [c["name"] for c in table_info(table) if "CHAR" in c["type"].upper() or "TEXT" in c["type"].upper() or "CLOB" in c["type"].upper()]

def register_table_commands(sp: argparse._SubParsersAction, table: str) -> None:
    id_col = id_column_of(table)
    cols   = non_id_columns(table, id_col)
    like_cols = text_like_columns(table)
    repo = GenericRepo(table, cols, id_col)

    p = sp.add_parser(table, help=f"Operaciones sobre la tabla '{table}'")
    sub = p.add_subparsers(dest="action", required=True)

    pi = sub.add_parser("insert", help=f"INSERT en {table}")
    for c in cols:
        pi.add_argument(f"--{c}", required=False)

    pu = sub.add_parser("update", help=f"UPDATE en {table}")
    pu.add_argument(id_col, type=str)
    for c in cols:
        pu.add_argument(f"--{c}")

    pd_ = sub.add_parser("delete", help=f"DELETE en {table}")
    pd_.add_argument(id_col, type=str)

    pl = sub.add_parser("list", help=f"SELECT en {table} (CSV stdout)")
    if like_cols:
        pl.add_argument("--filter", default="", help=f"Filtro LIKE aplicado a {', '.join(like_cols)}")
    pl.add_argument("--csv")
    pl.add_argument("--xlsx")

    pload = sub.add_parser("load-csv", help=f"Carga masiva a {table} desde CSV (requiere pandas)")
    pload.add_argument("ruta")
    pload.add_argument("--no-headers", action="store_true")
    pload.add_argument("--dry-run", action="store_true")

    def handle(args: argparse.Namespace) -> None:
        act = args.action

        if act == "insert":
            values = {c: getattr(args, c) for c in cols if getattr(args, c) is not None}
            repo.insert(values); print("OK"); return

        if act == "update":
            idv = getattr(args, id_col)
            values = {c: getattr(args, c) for c in cols if getattr(args, c) is not None}
            repo.update(idv, values); print("OK"); return

        if act == "delete":
            repo.delete(getattr(args, id_col)); print("OK"); return

        if act == "list":
            where_sql, params = "", ()
            if like_cols and getattr(args, "filter"):
                like = f"%{getattr(args, 'filter')}%"
                where_sql = " OR ".join([f"{c} LIKE ?" for c in like_cols])
                params = tuple(like for _ in like_cols)
            headers, rows = repo.list(where_sql, params, order_by=f"{id_col} DESC")
            stdout_csv(headers, rows)
            if args.csv:  export_csv(Path(args.csv), headers, rows)
            if args.xlsx: export_xlsx(Path(args.xlsx), headers, rows)
            return

        if act == "load-csv":
            if pd is None:
                raise RuntimeError("pandas no está disponible")
            import pandas as pd_
            cols_csv = cols
            df = pd_.read_csv(args.ruta) if not args.no_headers else pd_.read_csv(args.ruta, header=None, names=cols_csv)
            if args.dry_run:
                print(f"OK (validación: {len(df)} filas)"); return
            inserted = 0
            for rec in df.itertuples(index=False):
                values = {c: getattr(rec, c) for c in cols_csv if hasattr(rec, c)}
                repo.insert(values); inserted += 1
            print(f"OK (insertados: {inserted})"); return

        raise ValueError("Acción no reconocida")

    p.set_defaults(handler=handle)
