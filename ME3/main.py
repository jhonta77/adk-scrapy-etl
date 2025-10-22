"""Programa principal que coordina la pila de reseñas y la cola de respuestas.

Elementos principales documentados:
    - Constantes de configuracion de rutas hacia los datos de reseñas clasificadas.
    - Funciones utilitarias para imprimir textos seguros y mostrar detalles de reseñas.
    - Rutinas interactivas que generan respuestas y las encolan para su posterior gestion.
"""
from pathlib import Path

from pila import reseña, cargar_reseñas
from queeue import ColaRespuestas, Respuestareseña

# ARCHIVO_reseñaS: ruta relativa al archivo CSV que contiene las reseñas clasificadas.
ARCHIVO_reseñaS = Path("classified_reviews.csv")


def texto_seguro(contenido: str) -> str:
    """
    Normaliza cadenas para minimizar errores de codificacion al imprimir en consolas Windows.

    Args:
        contenido: texto original que podria incluir caracteres no representables en cp1252.

    Returns:
        Cadena segura para imprimir; caracteres problematicos son reemplazados sin fallos.
    """
    try:
        return contenido.encode("cp1252", errors="replace").decode("cp1252")
    except LookupError:
        return contenido


def mostrar_reseña(reseña: reseña) -> None:
    """
    Presenta en pantalla los datos mas relevantes de una reseña determinada.

    Args:
        reseña: objeto obtenido de la pila que describe la experiencia del cliente.
    """
    print("=" * 80)  # Separador visual para delimitar la reseña actual en consola.
    print(texto_seguro(f"Nombre: {reseña.nombre} ({reseña.pais})"))  # Identificacion del autor.
    print(texto_seguro(f"Titulo: {reseña.titulo} | Puntuacion: {reseña.puntuacion}"))  # Resumen y nota.
    print(texto_seguro(f"Comentario positivo: {reseña.comentario_positivo or 'N/A'}"))  # Aspectos favorables.
    print(texto_seguro(f"Comentario negativo: {reseña.comentario_negativo or 'N/A'}"))  # Aspectos desfavorables.
    print(texto_seguro(f"Clasificacion negativa: {reseña.clasificacion_negativa}"))  # Etiqueta negativa.
    print(texto_seguro(f"Clasificacion positiva: {reseña.clasificacion_positiva}"))  # Etiqueta positiva.
    print(texto_seguro(f"Fecha reseña: {reseña.fecha_reseña} | Tipo de viajero: {reseña.tipo_viajero}"))  # Contexto.
    print("=" * 80)  # Separador final antes de solicitar acciones al usuario.


def recopilar_respuestas(pila_reseñas) -> ColaRespuestas:
    """
    Interactua con el usuario para generar respuestas y almacenarlas en una cola FIFO.

    Args:
        pila_reseñas: estructura tipo pila desde la cual se obtienen las reseñas pendientes.

    Returns:
        Cola poblada con los pares reseña-respuesta que el usuario decidió registrar.
    """
    # cola: contenedor donde se colocaran las respuestas en orden de creacion.
    cola = ColaRespuestas()

    while not pila_reseñas.esta_vacia():
        reseña = pila_reseñas.desapilar()  # reseña: elemento mas reciente extraido de la pila.
        if reseña is None:
            continue

        mostrar_reseña(reseña)  # Se muestra el detalle para facilitar la redaccion de la respuesta.
        respuesta = input("Escribe la respuesta para el cliente (o deja vacio para omitir): ").strip()
        # respuesta: contenido ingresado por el usuario; una cadena vacia implica que no respondio.
        if not respuesta:
            print("reseña omitida. No se registro respuesta.\n")
            continue

        cola.encolar(Respuestareseña(reseña=reseña, respuesta=respuesta))  # Se almacena la respuesta confirmada.
        print("Respuesta guardada y encolada.\n")

        continuar = input("Deseas responder otra reseña? (s/n): ").strip().lower()
        # continuar: bandera textual que define si el operador desea seguir atendiendo reseñas.
        if continuar != "s":
            print("Proceso detenido por el usuario.\n")
            break

    return cola


def mostrar_resumen(cola: ColaRespuestas) -> None:
    """
    Muestra un resumen final de todas las respuestas registradas en la cola recibida.

    Args:
        cola: coleccion en orden FIFO con los pares reseña-respuesta a listar.
    """
    print("\nResumen de respuestas registradas:")
    if cola.esta_vacia():
        print("No se guardaron respuestas.")
        return

    for indice, respuesta in enumerate(cola, start=1):
        # indice: posicion en el resumen; respuesta: elemento iterado que contiene reseña y texto.
        print(texto_seguro(f"{indice}. {respuesta.reseña.nombre} - {respuesta.reseña.titulo}"))
        print(texto_seguro(f"   Respuesta: {respuesta.respuesta}"))


def main() -> None:
    """
    Punto de entrada que carga las reseñas, solicita respuestas y presenta un resumen final.

    El flujo ejecuta los siguientes pasos:
        1. Cargar el dataset CSV desde `ARCHIVO_reseñaS` directamente dentro de una pila LIFO.
        2. Solicitar respuestas al usuario y encolarlas para su gestion.
        3. Mostrar un informe final con todas las respuestas generadas.
    """
    print("Cargando reseñas desde:", ARCHIVO_reseñaS)
    pila_reseñas = cargar_reseñas(ARCHIVO_reseñaS)  # pila_reseñas: estructura LIFO cargada desde el CSV.
    print(f"Se cargaron {len(pila_reseñas)} reseñas en la pila.\n")

    cola_respuestas = recopilar_respuestas(pila_reseñas)  # cola_respuestas: respuestas producidas durante la sesion.
    print(f"\nTotal de respuestas almacenadas en la cola: {len(cola_respuestas)}")
    mostrar_resumen(cola_respuestas)


if __name__ == "__main__":
    main()
