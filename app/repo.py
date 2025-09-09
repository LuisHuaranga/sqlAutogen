from __future__ import annotations
from typing import Any, Mapping, Sequence
from .db import connect

class GenericRepo:
    def __init__(self, table: str, columns: Sequence[str], id_column: str = "id") -> None:
        self.table, self.columns, self.id_column = table, list(columns), id_column

    def insert(self, values: Mapping[str, Any]) -> int:
        cols = [c for c in self.columns if c in values]
        qs = ",".join(["?"]*len(cols))
        sql = f"INSERT INTO {self.table}({','.join(cols)}) VALUES ({qs})"
        with connect() as cn:
            cur = cn.execute(sql, tuple(values[c] for c in cols))
            return int(cur.lastrowid)

    def update(self, id_value: Any, values: Mapping[str, Any]) -> int:
        sets = [f"{k}=?" for k in self.columns if k in values]
        sql = f"UPDATE {self.table} SET {', '.join(sets)} WHERE {self.id_column}=?"
        with connect() as cn:
            cur = cn.execute(sql, tuple(values[k] for k in self.columns if k in values) + (id_value,))
            return int(cur.rowcount)

    def delete(self, id_value: Any) -> int:
        with connect() as cn:
            cur = cn.execute(f"DELETE FROM {self.table} WHERE {self.id_column}=?", (id_value,))
            return int(cur.rowcount)

    def list(self, where_sql: str = "", params: Sequence[Any] = (), order_by: str = ""):
        base_cols = [self.id_column] + self.columns
        sql = f"SELECT {', '.join(base_cols)} FROM {self.table}"
        if where_sql: sql += " WHERE " + where_sql
        if order_by:  sql += " ORDER BY " + order_by
        with connect() as cn:
            cur = cn.execute(sql, params)
            rows = [tuple(r[c] for c in base_cols) for r in cur.fetchall()]
        return base_cols, rows
