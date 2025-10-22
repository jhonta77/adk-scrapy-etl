# Sistema de Gestión de Reseñas (Pila + Cola)

Este proyecto organiza reseñas de clientes utilizando dos estructuras clásicas:

- **Pila (`pila.Pilareseñas`)**: almacena las reseñas sin responder en modo LIFO.
- **Cola (`queeue.ColaRespuestas`)**: conserva las respuestas generadas en orden FIFO.

El flujo completo vive en `main.py`, donde se coordinan ambas estructuras para guiar al usuario durante la atención de comentarios.

## Flujo General de `main.py`

1. **Carga de datos**  
   - `ARCHIVO_reseñas` señala `classified_reviews.csv`.  
   - `cargar_reseñas()` lee el CSV y va apilando cada `reseña` (la última leída queda en la cima).

2. **Atención interactiva**  
   - `recopilar_respuestas()` desapila reseñas una a una.  
   - Se muestra la reseña con `mostrar_reseña()` para dar contexto.  
   - Si el usuario responde, se crea `Respuestareseña` y se encola con `cola.encolar()`.  
   - El usuario decide si continúa; en caso contrario, se detiene el bucle.

3. **Resumen final**  
   - `mostrar_resumen()` recorre la cola (`for respuesta in cola`) y lista cada respuesta en orden de llegada (el primero en responderse es el primero en mostrarse).

## Detalle de la Pila (`pila.py`)

- **Estructura**: `Pilareseñas` delega en `ListClass.List`, reutilizando sus operaciones sobre nodos enlazados.  
- **Operaciones principales**:  
  - `apilar(reseña)` llama a `List.addfirst()` para insertar en la cabeza (push O(1)).  
  - `desapilar()` utiliza `List.remove_first()` para recuperar la reseña más reciente.  
  - `esta_vacia()` y `__len__()` consultan `List.isempty()` y `List.size()`.  
  - El recorrido se hace tomando `head` y avanzando con `next` sin modificar la pila.
- **Pipeline de carga**:  
  - `_normalizar_fila()` adapta los encabezados del CSV al español.  
  - `cargar_reseñas()` transforma cada fila en un objeto `reseña` y lo apila sobre `Pilareseñas`.  
  - `construir_pila_reseñas()` queda disponible como helper para apilar desde otros iterables.

En `main.py`, la pila es el **buffer de trabajo**: siempre entrega la reseña más reciente pendiente. Cada `desapilar()` reduce la pila, garantizando que una reseña no se procese dos veces.

## Detalle de la Cola (`queeue.py`)

- **Datos encapsulados**: `Respuestareseña` guarda la reseña atendida y el texto de respuesta.
- **Cola FIFO**: `ColaRespuestas` enlaza nodos con punteros `_head` y `_tail`.  
  - `encolar(respuesta)` crea un `Node` y lo conecta desde `_tail` (inserción O(1)).  
  - `desencolar()` avanza `_head` y devuelve la respuesta más antigua.  
  - `frente()` expone el dato en `_head` sin desencolar.  
  - `__len__()` y `__iter__()` aprovechan `_size` y los enlaces `next`.
- **Construcción auxiliar**: `construir_cola_respuestas()` recibe un iterable y encola cada elemento.

En `main.py`, la cola actúa como **registro ordenado** de respuestas: lo primero que se genera es lo primero en procesarse o enviarse. El resumen final refleja esa prioridad.

## Ejecución

```bash
python main.py
```

Durante la ejecución se solicitarán respuestas para las reseñas. Al finalizar, se imprimirá el total de respuestas almacenadas y su contenido, siguiendo el orden FIFO de la cola.
