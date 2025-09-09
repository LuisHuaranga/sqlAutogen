from __future__ import annotations
import csv, sys
from pathlib import Path
from typing import Iterable, Sequence

try:
    import pandas as pd
except Exception:
    pd = None

def stdout_csv(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> None:
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(headers)
    for r in rows:
        w.writerow(r)

def export_csv(path: Path, headers: Sequence[str], rows: Iterable[Sequence[object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(headers)
        for r in rows:
            w.writerow(r)
    print(f"# CSV exportado a: {path}", file=sys.stderr)

def export_xlsx(path: Path, headers: Sequence[str], rows: list[Sequence[object]]) -> None:
    if pd is None:
        print("# ADVERTENCIA: instala 'pandas' y 'openpyxl' para XLSX.", file=sys.stderr)
        return
    import pandas as pd_
    path.parent.mkdir(parents=True, exist_ok=True)
    pd_.DataFrame(rows, columns=list(headers)).to_excel(path, index=False)
    print(f"# Excel exportado a: {path}", file=sys.stderr)
