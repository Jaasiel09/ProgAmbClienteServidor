class AppError(Exception):
    def __init__(self, codigo, mensaje, status_code=400, detalles=None):
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
        self.status_code = status_code
        self.detalles = detalles


def app_error(codigo, mensaje, status_code=400, detalles=None):
    return AppError(
        codigo=codigo,
        mensaje=mensaje,
        status_code=status_code,
        detalles=detalles,
    )


ERRORES = {
    "EQUIPO_NO_ENCONTRADO": {"mensaje": "El equipo no fue encontrado", "status_code": 404},
    "EQUIPO_DUPLICADO": {"mensaje": "El número de inventario ya existe", "status_code": 409},
    "EQUIPO_PRESTADO": {"mensaje": "El equipo está prestado", "status_code": 409},
    "EQUIPO_NO_DISPONIBLE": {"mensaje": "El equipo no está disponible", "status_code": 409},
    "USUARIO_NO_ENCONTRADO": {"mensaje": "El usuario no fue encontrado", "status_code": 404},
    "USUARIO_INACTIVO": {"mensaje": "El usuario está inactivo", "status_code": 409},
    "LIMITE_PRESTAMOS": {"mensaje": "El usuario ya tiene el máximo de préstamos activos", "status_code": 409},
    "PRESTAMO_NO_ENCONTRADO": {"mensaje": "El préstamo no fue encontrado", "status_code": 404},
    "DEVOLUCION_DUPLICADA": {"mensaje": "El préstamo ya fue devuelto o cancelado", "status_code": 409},
}
