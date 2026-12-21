from core.tickets import formatear_ticket, guardar_ticket_txt


def test_formatear_y_guardar_ticket_txt(tmp_path):
    ticket = {
        "id_venta": "000042",
        "fecha": "2026-12-21 10:30:00",
        "total": "45.50",
        "efectivo": "100.00",
        "cambio": "54.50",
        "productos": [
            {"nombre": "Coca Cola 600ml", "cantidad": 2, "precio": "20.00", "importe": "40.00"},
            {"nombre": "Mazapán", "cantidad": 1, "precio": "5.50", "importe": "5.50"},
        ],
    }

    texto = formatear_ticket(ticket)
    assert "TICKET: #000042" in texto
    assert "Coca Cola 600ml" in texto
    assert "45.50" in texto
    assert "54.50" in texto

    ruta = guardar_ticket_txt(ticket, carpeta=tmp_path)
    assert ruta.exists()
    assert ruta.name == "ticket_000042.txt"
    assert ruta.read_text(encoding="utf-8") == texto
