from logica_pos import agregar_producto, guardar_inventario

# 1. Reiniciamos la lista de inventario
guardar_inventario([])

# 2. Registramos varios productos de prueba
agregar_producto("75010001", "Sabritas Sal 45g", 14.0, 18.50, 24)
agregar_producto("111", "Coca Cola 600ml", 15.0, 20.00, 30)
agregar_producto("222", "Gansito Marinela", 16.0, 22.00, 15)
agregar_producto("333", "Galletas Chokis", 12.0, 17.50, 20)

print("¡Inventario cargado exitosamente en inventario.json!")