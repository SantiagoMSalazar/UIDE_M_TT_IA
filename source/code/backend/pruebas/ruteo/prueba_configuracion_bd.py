"""Pruebas de integración de las funciones almacenadas de la configuración vigente sobre PostgreSQL."""
import threading
from dataclasses import replace

import pytest
from django.db import IntegrityError, connection, connections, transaction

from pruebas.ruteo.prueba_comparaciones import COMPARACION
from ruteo.dominio.aco import ParametrosAco
from ruteo.dominio.configuracion import Configuracion
from ruteo.infraestructura import fabrica
from ruteo.infraestructura.repositorio_comparaciones import RepositorioComparacionesPostgres
from ruteo.infraestructura.repositorio_configuracion import RepositorioConfiguracionPostgres

pytestmark = pytest.mark.integracion

PUBLICADOS = ParametrosAco(hormigas=30, iteraciones=250, alfa=1.5, beta=3.0, rho=0.1, p_mejor=0.2)


def crear_comparacion() -> int:
    """Guarda una comparación sin rutas, para publicar desde ella, y devuelve su id."""
    c = COMPARACION
    sin_rutas = [replace(r, rutas_programadas=()) for r in (c.clarke_wright, *c.aco, *c.gwo, c.ortools)]
    return RepositorioComparacionesPostgres().guardar(
        replace(c, clarke_wright=sin_rutas[0], aco=tuple(sin_rutas[1:3]), gwo=tuple(sin_rutas[3:5]), ortools=sin_rutas[5])
    )


def filas() -> int:
    """Cuenta las filas de la tabla de la configuración vigente."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM configuracion_ruteo")
        return cursor.fetchone()[0]


@pytest.mark.django_db
def prueba_sin_guardar_no_hay_configuracion_y_guardar_reemplaza_la_unica_fila() -> None:
    """Sin guardar, obtener da None; cada guardado reemplaza la única fila con todos sus campos, comparación incluida."""
    repositorio, comparacion = RepositorioConfiguracionPostgres(), crear_comparacion()
    vacia = repositorio.obtener()

    repositorio.guardar(Configuracion(20))
    primera = repositorio.obtener()
    repositorio.guardar(Configuracion(30, PUBLICADOS, comparacion))

    assert (vacia, primera) == (None, Configuracion(20, ParametrosAco(), None))
    assert repositorio.obtener() == Configuracion(30, PUBLICADOS, comparacion)
    assert filas() == 1


@pytest.mark.django_db
def prueba_guarda_y_lee_el_horario_de_visita() -> None:
    """El inicio y el fin del horario de visita se guardan y se leen en segundos desde las 00:00."""
    repositorio = RepositorioConfiguracionPostgres()

    repositorio.guardar(Configuracion(20, PUBLICADOS, None, 8 * 3600, 15 * 3600 + 30 * 60))

    assert repositorio.obtener() == Configuracion(20, PUBLICADOS, None, 8 * 3600, 15 * 3600 + 30 * 60)


@pytest.mark.django_db
def prueba_una_configuracion_guardada_sin_horario_se_lee_con_07_30_y_16_00() -> None:
    """La fila guardada con la función anterior al horario toma 07:30 y 16:00 por defecto."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT fn_guardar_configuracion_ruteo(20, 20, 150, 1.0, 4.0, 0.05, 0.05, 0, NULL)")

    assert RepositorioConfiguracionPostgres().obtener() == Configuracion(20, ParametrosAco(), None, 27000, 57600)


@pytest.mark.django_db
def prueba_guarda_y_lee_la_velocidad_segura_y_el_margen() -> None:
    """La velocidad segura en km/h y el margen de contratiempos en % se guardan y se leen junto al resto."""
    repositorio = RepositorioConfiguracionPostgres()
    configuracion = Configuracion(20, PUBLICADOS, None, 8 * 3600, 15 * 3600, 45, 30)

    repositorio.guardar(configuracion)

    assert repositorio.obtener() == configuracion


@pytest.mark.django_db
def prueba_una_configuracion_guardada_sin_velocidad_segura_se_lee_con_60_km_h_y_15_por_ciento() -> None:
    """La fila guardada con la función anterior a la velocidad segura toma 60 km/h y 15 % por defecto."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT fn_guardar_configuracion_ruteo_horario(20, 20, 150, 1.0, 4.0, 0.05, 0.05, 0, NULL, 28800, 54000)")

    assert RepositorioConfiguracionPostgres().obtener() == Configuracion(20, ParametrosAco(), None, 28800, 54000, 60, 15)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "invalida",
    [Configuracion(0), Configuracion(61), Configuracion(15, ParametrosAco(hormigas=0)), Configuracion(15, ParametrosAco(iteraciones=0)),
     Configuracion(15, ParametrosAco(rho=0)), Configuracion(15, ParametrosAco(p_mejor=1)), Configuracion(15, ParametrosAco(semilla=-1)),
     Configuracion(15, hora_inicio_visita_s=9 * 3600, hora_fin_visita_s=9 * 3600), Configuracion(15, hora_inicio_visita_s=-1),
     Configuracion(15, hora_fin_visita_s=24 * 3600), Configuracion(15, velocidad_segura_kmh=9),
     Configuracion(15, velocidad_segura_kmh=121), Configuracion(15, margen_contratiempos_pct=-1),
     Configuracion(15, margen_contratiempos_pct=101)],
)
def prueba_el_esquema_rechaza_valores_fuera_de_las_reglas(invalida: Configuracion) -> None:
    """Las restricciones CHECK repiten las reglas en la base: una configuración inválida no se guarda."""
    repositorio = RepositorioConfiguracionPostgres()

    with pytest.raises(IntegrityError), transaction.atomic():
        repositorio.guardar(invalida)

    assert repositorio.obtener() is None


@pytest.fixture
def sin_configuracion(django_db_setup, django_db_blocker):
    """Permite confirmar transacciones visibles para otras conexiones y al final borra la configuración y las comparaciones guardadas."""
    with django_db_blocker.unblock():
        try:
            yield
        finally:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM configuracion_ruteo")
                cursor.execute("DELETE FROM comparacion_algoritmos")


class RepositorioEnEspera(RepositorioConfiguracionPostgres):
    def __init__(self, barrera: threading.Barrier) -> None:
        """Usa la barrera compartida por los cambios simultáneos."""
        super().__init__()
        self._barrera = barrera

    def obtener(self) -> Configuracion | None:
        """Lee la vigente y espera hasta un segundo al otro cambio, para que ambos partan de la misma lectura si nada los ordena."""
        configuracion = super().obtener()
        try:
            self._barrera.wait(timeout=1)
        except threading.BrokenBarrierError:
            pass
        return configuracion


def prueba_fijar_dias_y_publicar_a_la_vez_no_se_pisan(sin_configuracion, monkeypatch) -> None:
    """Fijar los días y publicar ACO a la vez: el cerrojo los ordena y la vigente conserva ambos cambios."""
    barrera, comparacion = threading.Barrier(2), crear_comparacion()
    monkeypatch.setattr(fabrica, "RepositorioConfiguracionPostgres", lambda: RepositorioEnEspera(barrera))
    acciones = (lambda caso: caso.cambiar(dias_habiles=20), lambda caso: caso.publicar_aco(PUBLICADOS, comparacion))
    errores: list = []

    def correr(accion) -> None:
        """Aplica el cambio con un caso de uso propio y cierra la conexión del hilo."""
        try:
            accion(fabrica.construir_gestionar_configuracion())
        except Exception as error:
            errores.append(error)
        finally:
            connections.close_all()

    hilos = [threading.Thread(target=correr, args=(accion,)) for accion in acciones]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    assert errores == []
    assert RepositorioConfiguracionPostgres().obtener() == Configuracion(20, PUBLICADOS, comparacion)
