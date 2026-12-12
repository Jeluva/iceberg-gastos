# iceberg-gastos

Libro de gastos personales por línea de comandos, guardado en una tabla **Apache Iceberg** local
(PyIceberg + catálogo SQLite + archivos Parquet en disco). Es un **proyecto de práctica** para
aprender Iceberg: snapshots, borrados y *time travel*. No es un producto terminado.

## Qué hace

- `add MONTO CATEGORIA [--fecha AAAA-MM-DD] [--nota TEXTO]`: agrega un gasto.
- `list [--snapshot ID]`: lista los gastos y el total.
- `summary [--snapshot ID]`: total por mes y categoría.
- `delete ID`: borra un gasto.
- `history`: muestra los snapshots (cada alta o baja crea uno).

Con `--snapshot` podés ver el libro tal como estaba en un momento anterior (time travel), incluso
después de haber borrado cosas.

## Cómo correrlo

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python gastos.py add 1500 comida --fecha 2026-12-01 --nota super
.venv/bin/python gastos.py add 20000 viaje
.venv/bin/python gastos.py list
.venv/bin/python gastos.py summary
.venv/bin/python gastos.py history      # copiá un id
.venv/bin/python gastos.py list --snapshot <id>
.venv/bin/pytest -q                     # test del flujo completo
```

Los datos van a `./data` (o a `--home` / la variable `GASTOS_HOME`).

## Limitaciones

- Un solo usuario a la vez, sin concurrencia pensada.
- Los ids se calculan leyendo la tabla; el monto es `double`, no apto para contabilidad real.
