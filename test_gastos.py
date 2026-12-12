from datetime import date
import gastos


def test_flujo(tmp_path):
    t = gastos.get_table(str(tmp_path))
    gastos.agregar(t, date(2026, 12, 1), "comida", 10)
    snap = t.current_snapshot().snapshot_id
    gastos.agregar(t, date(2026, 12, 2), "comida", 5.5)
    gastos.agregar(t, date(2026, 11, 2), "viaje", 100)
    assert gastos.resumen(gastos.rows(t))[("2026-12", "comida")] == 15.5
    assert len(gastos.rows(t, snap)) == 1  # time travel
    assert gastos.borrar(t, 2) and not gastos.borrar(t, 99)
    assert [r["id"] for r in gastos.rows(t)] == [1, 3]
