"""Modulo encargado de leer la informacion de comentarios y agruparla dentro de una pila LIFO.

Secciones documentadas:
    Modelado de datos (`reseña`):
        Define la estructura fuertemente tipada que representa cada fila leida del CSV.
    Estructura LIFO (`Pilareseñas`):
        Adapta la lista enlazada simple del modulo `ListClass` para ofrecer operaciones de pila.
    Operaciones de carga (`cargar_reseñas`, `construir_pila_reseñas`):
        Generan las instancias de reseña desde el archivo y las insertan en la pila resultante.
"""
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

from ListClass import List

# Lista de simbolos exportados cuando otro modulo hace `from pila import *`.
__all__ = [
    "reseña",
    "Pilareseñas",
    "cargar_reseñas",
    "construir_pila_reseñas",
]

# MAPEO_COLUMNAS permite traducir los encabezados del CSV a nombres de atributos en castellano.
# Esto mantiene el codigo legible cuando Creamos objetos reseña.
MAPEO_COLUMNAS: dict[str, str] = {
    "name": "nombre",
    "country": "pais",
    "stay_room": "habitacion",
    "stay_nights": "noches_estadia",
    "stay_date": "periodo_estadia",
    "stay_type": "tipo_viajero",
    "review_date": "fecha_reseña",
    "title": "titulo",
    "score": "puntuacion",
    "positive": "comentario_positivo",
    "negative": "comentario_negativo",
    "clasificacion_negativa": "clasificacion_negativa",
    "clasificacion_positiva": "clasificacion_positiva",
}


@dataclass
class reseña:
    """Entidad de dominio que encapsula los datos de una sola fila del archivo CSV."""

    # nombre: identificador del cliente que emitio la opinion.
    nombre: str
    # pais: procedencia geografica del cliente.
    pais: str
    # habitacion: tipo de habitacion utilizada durante la estadia.
    habitacion: str
    # noches_estadia: cantidad de noches pagadas o disfrutadas.
    noches_estadia: str
    # periodo_estadia: mes o epoca en la que ocurrio el viaje.
    periodo_estadia: str
    # tipo_viajero: categoria del viajero (solitario, pareja, familia, etc.).
    tipo_viajero: str
    # fecha_reseña: momento en el que se publico el comentario.
    fecha_reseña: str
    # titulo: resumen breve asignado por el cliente a su experiencia.
    titulo: str
    # puntuacion: calificacion numerica otorgada al servicio.
    puntuacion: str
    # comentario_positivo: aspectos que el huesped considero favorables.
    comentario_positivo: str
    # comentario_negativo: aspectos que el huesped considero desfavorables.
    comentario_negativo: str
    # clasificacion_negativa: etiqueta de severidad relacionada con el comentario negativo.
    clasificacion_negativa: str
    # clasificacion_positiva: etiqueta que describe la relevancia del comentario positivo.
    clasificacion_positiva: str

    def descripcion_corta(self) -> str:
        """Construye una cadena resumen para mostrar en pantalla."""
        comentario_bueno = self.comentario_positivo or "sin comentario positivo"
        comentario_malo = self.comentario_negativo or "sin comentario negativo"
        return (
            f"{self.nombre} ({self.pais}) - {self.titulo} [{self.puntuacion}] "
            f"+ {comentario_bueno} - {comentario_malo}"
        )


class Pilareseñas:
    """
    Implementa una pila LIFO sobre la lista enlazada simple provista por `ListClass`.

    Todas las operaciones delegan en metodos del contenedor para respetar la abstraccion.
    """

    def __init__(self) -> None:
        # _lista: contenedor que almacena las reseñas encapsuladas en nodos enlazados.
        self._lista = List(None, None, 0)

    def apilar(self, reseña: reseña) -> None:
        """
        Coloca una reseña en la cima de la pila (operacion push) usando `addfirst`.

        Args:
            reseña: objeto a insertar como nodo cabeza de la lista interna.
        """
        self._lista.addfirst(reseña)

    def desapilar(self) -> reseña | None:
        """
        Retira y devuelve la reseña mas recientemente agregada (operacion pop).

        Returns:
            Instancia de `reseña` removida del frente o `None` si la pila esta vacia.
        """
        return self._lista.remove_first()

    def esta_vacia(self) -> bool:
        """Verifica si la pila ya no contiene reseñas por procesar."""
        return self._lista.isempty()

    def __len__(self) -> int:
        """Expone la cantidad de elementos almacenados en la pila."""
        return self._lista.size()

    def __iter__(self) -> Iterator[reseña]:
        """
        Permite recorrer la pila de arriba hacia abajo sin modificar el contenido.

        Yields:
            Objetos `reseña` en el orden en que se desapilarian.
        """
        nodo_actual = self._lista.head
        while nodo_actual is not None:
            yield nodo_actual.data
            nodo_actual = nodo_actual.next


def _normalizar_fila(fila_csv: dict[str, str]) -> dict[str, str]:
    """
    Convierte los pares columna-valor del archivo CSV en un diccionario con llaves descriptivas.

    Se crea como ayuda interna para mantener `cargar_reseñas` mas legible.
    """
    datos_reseña: dict[str, str] = {}
    for nombre_columna, valor_crudo in fila_csv.items():
        if not nombre_columna:
            # Columnas sin nombre se ignoran para evitar fallas al instanciar la dataclass.
            continue

        atributo_destino = MAPEO_COLUMNAS.get(nombre_columna)
        if atributo_destino is None:
            # Si aparece un encabezado desconocido, simplemente no se incorpora.
            continue

        # Se asegura que siempre tengamos una cadena y sin espacios sobrantes.
        datos_reseña[atributo_destino] = (valor_crudo or "").strip()
    return datos_reseña


def cargar_reseñas(ruta_archivo: str | Path, codificacion: str = "cp1252") -> Pilareseñas:
    """
    Lee el archivo CSV indicado y apila cada registro directamente en una `Pilareseñas`.

    Argumentos:
        ruta_archivo: ruta absoluta o relativa al archivo CSV con las reseñas clasificadas.
        codificacion: esquema de caracteres a utilizar al abrir el archivo (por defecto cp1252).

    Retorna:
        Pila con las reseñas cargadas; la reseña mas reciente queda en la cima.
    """
    ruta_normalizada = Path(ruta_archivo)
    if not ruta_normalizada.exists():
        raise FileNotFoundError(f"No se encontro el archivo de datos: {ruta_normalizada}")

    pila = Pilareseñas()
    with ruta_normalizada.open("r", encoding=codificacion, newline="") as archivo_csv:
        lector = csv.DictReader(archivo_csv)
        for fila in lector:
            if not fila:
                # Filas vacias aparecen en algunos CSV, por lo que se ignoran.
                continue

            datos_reseña = _normalizar_fila(fila)
            if not datos_reseña:
                # Si la fila no aporta informacion, omitimos crear el objeto.
                continue

            pila.apilar(reseña(**datos_reseña))

    return pila


def construir_pila_reseñas(reseñas: Iterable[reseña]) -> Pilareseñas:
    """
    Recibe un iterable de reseñas y devuelve una pila con el orden LIFO correspondiente.

    Sirve como punto unico de construccion para mantener la logica encapsulada.
    """
    pila = Pilareseñas()
    for reseña in reseñas:
        pila.apilar(reseña)
    return pila
