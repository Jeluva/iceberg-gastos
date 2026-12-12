#!/usr/bin/env python3
"""Libro de gastos personales sobre una tabla Apache Iceberg local (PyIceberg + catalogo SQLite)."""
import argparse
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timezone

import pyarrow as pa
from pyiceberg.catalog.sql import SqlCatalog
from pyiceberg.exceptions import NoSuchTableError
from pyiceberg.expressions import EqualTo
from pyiceberg.schema import Schema
from pyiceberg.types import DateType, DoubleType, LongType, NestedField, StringType

TABLE = "gastos.movimientos"
SCHEMA = Schema(
    NestedField(1, "id", LongType(), required=True),
    NestedField(2, "fecha", DateType(), required=True),
    NestedField(3, "categoria", StringType(), required=True),
    NestedField(4, "monto", DoubleType(), required=True),
    NestedField(5, "nota", StringType(), required=False),
)
ARROW = pa.schema([
    pa.field("id", pa.int64(), nullable=False),
    pa.field("fecha", pa.date32(), nullable=False),
    pa.field("categoria", pa.string(), nullable=False),
    pa.field("monto", pa.float64(), nullable=False),
    pa.field("nota", pa.string()),
])


def get_table(home):
    os.makedirs(home, exist_ok=True)
    cat = SqlCatalog("local", uri=f"sqlite:///{os.path.abspath(home)}/catalog.db",
                     warehouse=f"file://{os.path.abspath(home)}/warehouse")
    cat.create_namespace_if_not_exists("gastos")
    try:
        return cat.load_table(TABLE)
    except NoSuchTableError:
        return cat.create_table(TABLE, schema=SCHEMA)


def rows(tbl, snapshot_id=None):
    scan = tbl.scan(snapshot_id=snapshot_id) if snapshot_id else tbl.scan()
    return sorted(scan.to_arrow().to_pylist(), key=lambda r: r["id"])


def agregar(tbl, fecha, categoria, monto, nota=None):
    nuevo_id = max((r["id"] for r in rows(tbl)), default=0) + 1
    tbl.append(pa.Table.from_pylist(
        [{"id": nuevo_id, "fecha": fecha, "categoria": categoria, "monto": float(monto), "nota": nota}], schema=ARROW))
    return nuevo_id


def borrar(tbl, id_):
    if not any(r["id"] == id_ for r in rows(tbl)):
        return False
    tbl.delete(EqualTo("id", id_))
    return True


def resumen(movs):
    tot = defaultdict(float)
    for r in movs:
        tot[(r["fecha"].strftime("%Y-%m"), r["categoria"])] += r["monto"]
    return dict(sorted(tot.items()))


def imprimir(movs):
    print(f"{'id':>3}  {'fecha':<10}  {'categoria':<12} {'monto':>10}  nota")
    for r in movs:
        print(f"{r['id']:>3}  {r['fecha']}  {r['categoria']:<12} {r['monto']:>10.2f}  {r['nota'] or ''}")
    print(f"total: {sum(r['monto'] for r in movs):.2f} ({len(movs)} movimientos)")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--home", default=os.environ.get("GASTOS_HOME", "./data"), help="carpeta del catalogo y warehouse")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="agrega un gasto")
    a.add_argument("monto", type=float)
    a.add_argument("categoria")
    a.add_argument("--fecha", type=date.fromisoformat, default=date.today())
    a.add_argument("--nota")
    for name, h in (("list", "lista los gastos"), ("summary", "total por mes y categoria")):
        s = sub.add_parser(name, help=h)
        s.add_argument("--snapshot", type=int, help="time travel: leer en ese snapshot id")
    d = sub.add_parser("delete", help="borra un gasto por id")
    d.add_argument("id", type=int)
    sub.add_parser("history", help="snapshots de la tabla (cada cambio crea uno)")
    args = p.parse_args(argv)

    tbl = get_table(args.home)
    if args.cmd == "add":
        print(f"gasto #{agregar(tbl, args.fecha, args.categoria, args.monto, args.nota)} guardado")
    elif args.cmd == "delete":
        if not borrar(tbl, args.id):
            sys.exit(f"no existe el gasto #{args.id}")
        print(f"gasto #{args.id} borrado")
    elif args.cmd == "list":
        imprimir(rows(tbl, args.snapshot))
    elif args.cmd == "summary":
        for (mes, cat), tot in resumen(rows(tbl, args.snapshot)).items():
            print(f"{mes}  {cat:<12} {tot:>10.2f}")
    elif args.cmd == "history":
        for s in tbl.snapshots():
            ts = datetime.fromtimestamp(s.timestamp_ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            print(f"{s.snapshot_id}  {ts}  {s.summary.operation.value}")


if __name__ == "__main__":
    main()
