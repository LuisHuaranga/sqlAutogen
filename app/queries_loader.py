from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Any
from .config import QUERIES_DIR
from .db import connect
from .io import stdout_csv, export_csv, export_xlsx

def discover_queries() -> dict[str, list[dict]]:
    """Descubre consultas SOLO en JSON. Estructura esperada:
    [
      {"name":"activos","sql":"SELECT ..."},
      {"name":"buscar","params":["q"],"sql":"SELECT ... WHERE ... LIKE '%'||?||'%' "}
    ]
    """
    result: dict[str, list[dict]] = {}
    if not QUERIES_DIR.exists():
        return result
    for p in QUERIES_DIR.iterdir():
        if p.suffix.lower() != ".json":
            continue
        key = p.stem
        items = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            raise ValueError(f"{p.name} debe contener una lista JSON")
        result[key] = items
    return result

def register_query_commands(sp: argparse._SubParsersAction) -> None:
    all_q = discover_queries()
    if not all_q:
        return
    p = sp.add_parser("query", help="Ejecuta consultas definidas en queries/*.json")
    sub = p.add_subparsers(dest="target", required=True)

    for group, queries in all_q.items():
        pg = sub.add_parser(group, help=f"Consultas para '{group}'")
        ssub = pg.add_subparsers(dest="name", required=True)
        for q in queries:
            name, sql, params = q["name"], q["sql"], q.get("params", [])
            pq = ssub.add_parser(name, help=sql.strip().splitlines()[0][:80])
            for prm in params:
                pq.add_argument(f"--{prm}", required=True)
            pq.add_argument("--csv"); pq.add_argument("--xlsx")

            def make_handler(sql=sql, params=params):
                def _h(args: argparse.Namespace) -> None:
                    bind = tuple(getattr(args, prm) for prm in params)
                    with connect() as cn:
                        cur = cn.execute(sql, bind)
                        headers = [c[0] for c in cur.description] if cur.description else []
                        rows = [tuple(r) for r in cur.fetchall()]
                    if headers:
                        stdout_csv(headers, rows)
                        if args.csv:  export_csv(Path(args.csv), headers, rows)
                        if args.xlsx: export_xlsx(Path(args.xlsx), headers, rows)
                    else:
                        print("OK")
                return _h
            pq.set_defaults(handler=make_handler())
    p.set_defaults(handler=lambda args: None)
