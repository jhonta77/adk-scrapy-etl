"""Modulo que define la cola FIFO que almacena respuestas creadas para cada reseña.

Se detalla la responsabilidad de cada componente:
    - `Respuestareseña`: encapsula la reseña original y el texto de respuesta.
    - `ColaRespuestas`: enlaza nodos con punteros `head` y `tail` para garantizar FIFO O(1).
    - `construir_cola_respuestas`: factoriza la creacion de colas a partir de iterables iniciales.
"""
from dataclasses import dataclass
from typing import Iterable, Iterator, Optional, TYPE_CHECKING

from NodeClass import Node

if TYPE_CHECKING:
    from pila import reseña


@dataclass
class Respuestareseña:
    """
    Representa la respuesta redactada para una reseña individual.

    Atributos:
        reseña: referencia al objeto que concentra los datos crudos del comentario del cliente.
        respuesta: texto final escrito por el operador para resolver o dar seguimiento al caso.
    """

    # reseña: objeto con la informacion original del comentario del cliente incluida en la pila.
    reseña: "reseña"
    # respuesta: texto generado por el usuario para atender el comentario y almacenado en la cola.
    respuesta: str


class ColaRespuestas:
    """
    Implementa una cola FIFO enlazando manualmente cada respuesta mediante nodos.

    Los atributos `_head` y `_tail` apuntan respectivamente al primer y ultimo nodo,
    mientras que `_size` mantiene el conteo actualizado en tiempo constante.
    """

    def __init__(self) -> None:
        """Inicializa la cola vacia y sus referencias `head`/`tail`."""
        # _head: nodo que sera entregado al desencolar; None indica cola vacia.
        self._head: Optional[Node] = None
        # _tail: nodo mas reciente encolado; permite agregar en O(1).
        self._tail: Optional[Node] = None
        # _size: cantidad de elementos almacenados para metricas y len().
        self._size: int = 0

    def encolar(self, elemento: Respuestareseña) -> None:
        """
        Agrega una respuesta en la parte final de la cola para conservar el orden FIFO.

        Args:
            elemento: paquete que combina la reseña original y la respuesta escrita por el usuario.
        """
        nuevo_nodo = Node(elemento, None)
        if self._tail is None:
            # Cuando la cola estaba vacia, head y tail apuntan al mismo nodo.
            self._head = self._tail = nuevo_nodo
        else:
            self._tail.next = nuevo_nodo
            self._tail = nuevo_nodo
        self._size += 1

    def desencolar(self) -> Optional[Respuestareseña]:
        """
        Obtiene y elimina la respuesta mas antigua registrada en la estructura.

        Returns:
            El siguiente elemento en la cola o `None` si no quedan items pendientes.
        """
        if self._head is None:
            return None

        nodo_extraido = self._head
        self._head = nodo_extraido.next
        self._size -= 1

        if self._head is None:
            # Si ya no quedan elementos, se resetea tail para mantener estados consistentes.
            self._tail = None

        nodo_extraido.next = None
        return nodo_extraido.data

    def frente(self) -> Optional[Respuestareseña]:
        """
        Permite observar el primer elemento sin retirarlo para verificaciones rapidas.

        Returns:
            Instancia de `Respuestareseña` que se entregaria al desencolar; `None` si esta vacia.
        """
        return None if self._head is None else self._head.data

    def esta_vacia(self) -> bool:
        """Confirma si ya se atendieron todas las respuestas almacenadas en la cola."""
        return self._head is None

    def __len__(self) -> int:
        """Devuelve la cantidad de respuestas almacenadas actualmente para su seguimiento."""
        return self._size

    def __iter__(self) -> Iterator[Respuestareseña]:
        """
        Permite recorrer la cola desde la respuesta mas antigua a la mas reciente sin mutarla.

        Yields:
            Cada uno de los elementos `Respuestareseña` en el orden de atencion.
        """
        nodo_actual = self._head  # nodo_actual: puntero que avanza sobre cada enlace de la lista.
        while nodo_actual is not None:
            yield nodo_actual.data
            nodo_actual = nodo_actual.next


def construir_cola_respuestas(respuestas: Iterable[Respuestareseña]) -> ColaRespuestas:
    """
    Genera una cola completamente cargada a partir de un conjunto inicial de respuestas.

    Args:
        respuestas: iterable con elementos preexistentes que deben respetar el orden original.

    Returns:
        Instancia de `ColaRespuestas` lista para consumirse en procesos posteriores.
    """
    cola = ColaRespuestas()  # cola: contenedor FIFO que se poblara con las respuestas recibidas.
    for respuesta in respuestas:  # respuesta: elemento individual que se agregara en el orden original.
        cola.encolar(respuesta)  # Cada encolado conserva la prioridad temporal del iterable fuente.
    return cola
