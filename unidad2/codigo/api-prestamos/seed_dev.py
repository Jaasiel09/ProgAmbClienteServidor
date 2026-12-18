from database import Base, SessionLocal, engine
from models import Equipo, Usuario


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def seed():
    reset_db()
    db = SessionLocal()
    try:
        db.add_all(
            [
                Usuario(
                    nombre="Ana López",
                    correo="ana.lopez@itchina.edu.mx",
                    activo=True,
                ),
                Usuario(
                    nombre="Carlos Pérez",
                    correo="carlos.perez@itchina.edu.mx",
                    activo=True,
                ),
                Usuario(
                    nombre="Luis Gómez",
                    correo="luis.gomez@itchina.edu.mx",
                    activo=False,
                ),
                Equipo(
                    nombre="Dell Latitude 5540",
                    tipo="laptop",
                    marca="Dell",
                    modelo="Latitude 5540",
                    numero_inventario="INV-001",
                    estado="disponible",
                ),
                Equipo(
                    nombre="Epson PowerLite X49",
                    tipo="proyector",
                    marca="Epson",
                    modelo="PowerLite X49",
                    numero_inventario="INV-002",
                    estado="disponible",
                ),
                Equipo(
                    nombre="Lenovo ThinkPad E14",
                    tipo="laptop",
                    marca="Lenovo",
                    modelo="ThinkPad E14",
                    numero_inventario="INV-003",
                    estado="mantenimiento",
                ),
            ]
        )
        db.commit()
        print("Usuarios insertados:")
        for u in db.query(Usuario).order_by(Usuario.id).all():
            print(f"  id={u.id} nombre={u.nombre} correo={u.correo} activo={u.activo}")
        print("Equipos insertados:")
        for e in db.query(Equipo).order_by(Equipo.id).all():
            print(
                f"  id={e.id} nombre={e.nombre} tipo={e.tipo} marca={e.marca} "
                f"modelo={e.modelo} numero_inventario={e.numero_inventario} estado={e.estado}"
            )
    finally:
        db.close()


if __name__ == "__main__":
    seed()
