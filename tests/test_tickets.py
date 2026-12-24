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


def test_ticket_personalizado_ancho_30():
    ticket = {
        "id_venta": "000099",
        "fecha": "2026-12-24 12:00:00",
        "total": "25.00",
        "efectivo": "50.00",
        "cambio": "25.00",
        "productos": [
            {
                "nombre": "Pan Integral Grande Familiar",
                "cantidad": 1,
                "precio": "25.00",
                "importe": "25.00",
            },
        ],
    }

    texto = formatear_ticket(
        ticket,
        nombre_negocio="Abarrotes La Esperanza",
        direccion="Av. Juárez 123, Centro",
        telefono="771 123 4567",
        mensaje_pie="Vuelva pronto",
        ancho=30,
    )
    assert "Abarrotes La Esperanza" in texto
    assert "Av. Juárez 123, Centro" in texto
    assert "Tel: 771 123 4567" in texto
    assert "Vuelva pronto" in texto
    assert all(len(linea) <= 30 for linea in texto.splitlines())
