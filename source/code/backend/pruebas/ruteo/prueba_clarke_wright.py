"""Pruebas de Clarke-Wright paralelo con 2-opt: ahorros asimétricos, desempate por AMIE, capacidad, hora límite y factibilidad."""
from pruebas.ruteo.prueba_aco import crear_instancia
from ruteo.dominio.clarke_wright import resolver_clarke_wright
from ruteo.dominio.evaluacion import evaluar
from ruteo.dominio.modelo import Escenario, Escuela, Instancia, Punto


def instancia_a_mano() -> Instancia:
    """Cuatro escuelas de 6000 kits a 10 km del depósito y camión de 15000; 1→2 cuesta 2 km y 2→1 8 km; 3↔4 cuesta 3 km; la escuela 4 tiene el AMIE menor."""
    km = [
        [0, 10, 10, 10, 10],
        [10, 0, 2, 20, 20],
        [10, 8, 0, 4, 20],
        [10, 20, 20, 0, 3],
        [10, 20, 20, 3, 0],
    ]
    distancias = tuple(tuple(1000.0 * valor for valor in fila) for fila in km)
    tiempos = tuple(tuple(valor / 10 for valor in fila) for fila in distancias)
    amies = ("10H00001", "10H00002", "10H00004", "10H00003")
    escuelas = tuple(Escuela(amie, f"Escuela {amie}", Punto(0.3, -78.1), 6000) for amie in amies)
    return Instancia(Punto(0.3517, -78.1222), escuelas, distancias, tiempos, Escenario(capacidad_camion=15000))


def prueba_une_por_mayor_ahorro_y_desempata_por_amie() -> None:
    """Une 1→2 (ahorro 18); 3→4 y 4→3 empatan en 17 y gana 4→3 por AMIE; 2→3 no cabe: llevaría 18000 kits."""
    instancia = instancia_a_mano()

    rutas = resolver_clarke_wright(instancia)

    assert rutas == ((1, 2), (4, 3))
    assert evaluar(instancia, rutas).distancia_total_m == 45000.0
    assert evaluar(instancia, rutas).factible is True


def prueba_respeta_capacidad_y_hora_limite_y_visita_cada_escuela_una_vez() -> None:
    """Con capacidad y hora límite activas la solución es factible según el evaluador y cubre cada escuela una vez."""
    escenario = Escenario(capacidad_camion=4, hora_limite_servicio_s=9 * 3600)
    instancia = crear_instancia(40, escenario)

    rutas = resolver_clarke_wright(instancia)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 41))
    assert max(len(ruta) for ruta in rutas) <= 4


def prueba_la_carga_de_cada_ruta_no_supera_la_capacidad() -> None:
    """Con 40 kits por escuela y capacidad de 100 ninguna ruta lleva más de dos escuelas."""
    instancia = crear_instancia(15, Escenario(capacidad_camion=100), demanda=40)

    rutas = resolver_clarke_wright(instancia)

    assert evaluar(instancia, rutas).incumplimientos == ()
    assert max(sum(instancia.kits[nodo - 1] for nodo in ruta) for ruta in rutas) <= 100


def prueba_hora_limite_corta_las_rutas_aunque_la_capacidad_lo_permita() -> None:
    """Si el tiempo solo alcanza para dos escuelas, ninguna ruta tiene más aunque quepan más kits."""
    escenario = Escenario(tiempo_servicio_s=3600, hora_inicio_visita_s=0, hora_limite_servicio_s=7 * 3600 + 2 * 3600 + 1800)
    instancia = crear_instancia(10, escenario)

    rutas = resolver_clarke_wright(instancia)

    assert evaluar(instancia, rutas).factible is True
    assert max(len(ruta) for ruta in rutas) == 2


def prueba_es_determinista() -> None:
    """Dos llamadas sobre la misma instancia devuelven las mismas rutas."""
    instancia = crear_instancia(30, Escenario(capacidad_camion=5))

    assert resolver_clarke_wright(instancia) == resolver_clarke_wright(instancia)


def prueba_escuela_inalcanzable_queda_sola_y_se_reporta() -> None:
    """Una escuela que no se puede atender ni sola no se descarta: va en su propia ruta y el evaluador la reporta."""
    instancia = crear_instancia(8, Escenario(capacidad_camion=4), lejana=3)

    rutas = resolver_clarke_wright(instancia)

    assert (3,) in rutas
    assert sorted(nodo for ruta in rutas for nodo in ruta) == list(range(1, 9))
    assert len(evaluar(instancia, rutas).incumplimientos) == 1
    assert "termina el servicio en la escuela 10H00003" in evaluar(instancia, rutas).incumplimientos[0]
