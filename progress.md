# Hanamari — Progreso

**Version actual: 0.058.2** · Ultima version cerrada: 0.057
**Rama:** `main`
**Modelo de prueba:** Espeon Mint shimeji by Cachomon *(temporal)*
Link: [Shimeji Espeon Alter](https://cachomon.com/shimeji.php?g=1&m=0&a=0&t=0&id=369) · Shimeji gratuito, se descargan desde la pagina (0196 - Espeon Alter [Mint]).

Leyenda de estado: `[ ]` pendiente · `[~]` aplicado, sin probar · `[x]` comprobado

**Nota de versionado:** el proyecto se rehizo desde cero. La 0.056 es la primera version tras el reseteo; el proyecto anterior llegaba aproximadamente a la 0.0512.

Este archivo es el registro del proyecto: versiones, errores corregidos y errores conocidos.

---

## Estado actual

### body (lo que se ve y se toca)
- [x] Ventana transparente sin marco, siempre encima, con sprite
- [x] Clic por alfa del pixel (sin mascaras) y arrastre con el raton
- [x] Escalado por DPI y tamano logico configurable
- [x] Motor de animaciones por frames, con cache de imagenes y volteo
- [x] Movimiento autonomo sobre el suelo (`availableGeometry`)
- [x] Fisicas: agarrar, lanzar, caer, rebotar y aterrizar (parametrizadas por modelo)
- [x] Icono de bandeja (mostrar/ocultar, salir)
- [x] Chat como pieza aislada (`body/chat.py` + `dev/chat_demo.py`)
- [~] Menu de rombos como pieza aislada (`body/menu.py` + `dev/menu_demo.py`)

### brain (lo que decide)
- [x] `Driver`: comportamientos al azar con pesos, definidos en `behaviors.json`
- [x] Estados forzados por la fisica (DRAGGED, FALLING, BOUNCING)

### Resto
- [x] Un modelo = una carpeta (`model.json` + `behaviors.json` + `sprites/`)

### Errores conocidos
- El clic derecho sobre el sprite cierra la app (comportamiento provisional) y, al soltarlo, el clic llega a lo que hay debajo del cursor.

---

## v0.058.2 — Chat (pieza aislada)

### Que hace (`[x]` comprobado)
- Panel pegado al borde derecho, a toda la altura de la pantalla.
- Ancho de arranque 25% de la pantalla (minimo 320 px, maximo 50%); el ajuste dura la sesion.
- Burbujas: usuario a la derecha, modelo a la izquierda; ancho maximo 3/4 del chat (tope 480 px), se recalculan al ensanchar.
- Palabras largas partidas dentro de la burbuja; las de mas de 10 letras, por silabas con guion (`pyphen`, opcional).
- Caja de texto que crece con las lineas. Enter envia, Mayus+Enter salta de linea, Esc cierra.
- Interfaz: `addMessage(texto, remitente)` y senal `messageSent`.
- Visualmente solo se ven las burbujas y la barra de escribir (el fondo del panel es casi transparente); asa de ancho en el borde izquierdo.

### Animacion de entrada y salida
- La ventana no se redimensiona al animar (se trababa): solo se mueve, y el despliegue se pinta por dentro con los mensajes recortados. Cerrar es lo mismo al reves.
- Desvanecimiento (`EdgeFade`, un `QGraphicsEffect`) en el borde superior de los mensajes y en el borde del despliegue: las burbujas ya no se cortan en seco.

### Errores corregidos
- Palabra larga sin espacios que ensanchaba la burbuja y sacaba de la vista los mensajes del lado derecho: ahora se parte dentro de la burbuja.
- Mensajes visibles con el chat cerrado: en Qt una mascara vacia (o de altura 0) equivale a *sin mascara* y no oculta nada. Correccion: con `_reveal <= 0.02` se oculta el scroll y la barra de escribir se mantiene abajo (`root.addWidget(self.scroll, 1)` + `root.setAlignment(row, AlignBottom)`).

### Pendiente de comprobar `[~]`
- Que arrastrar el asa del borde izquierdo ensancha el chat.
- Foco del teclado al abrir.
- Que se puede hacer clic en lo que hay detras de las zonas vacias del chat (con el alfa del panel en 0).

---

## Menu de rombos (pieza aislada)

Menu de rombos alrededor de un punto, sobre una cuadricula isometrica. Cada rombo es una celda `(col, fila)`; el centro `(0,0)` queda en el hueco entre los cuatro principales y no activa nada.

**Estructura (opciones definidas como datos en `defaultOptions`):**

| Posicion | Principal | Submenu |
|---|---|---|
| Abajo | Apagar (`quit`) | — |
| Izquierda | Ocultar / Mostrar (`hide` / `show`) | Hibernar / Despertar (`hibernate` / `wake`) |
| Derecha | Chat (`chat`) | Limpiar chat (`clearChat`, pide Si/No) · Historial (`history`) |
| Arriba | App (`app`) | Desactivada |

- Una sola senal de salida: `chosen(actionId)`. Se abre con `showAt(punto)` o `showCentered()`; se recoloca para caber en la pantalla.
- Se cierra con clic fuera o Esc. Las flechas eligen los principales y Enter confirma.
- Si una opcion pide confirmacion, aparecen dos rombos pequenos *Si* / *No* pegados a ese rombo, en su lado exterior.

**Efectos:** rombos principales encogidos y apagados en reposo; al pasar el cursor crecen a tamano completo y se iluminan (brillo de tres anillos); aspecto de gema con cuatro facetas; al abrir salen desde el centro; los submenus salen desde detras del padre como cristales pequenos y crecen al pasar el cursor. La zona sensible es la celda completa (sin huecos muertos). El temporizador de animacion solo corre mientras algo se mueve.

**Paleta (Hielo):** principal (205,230,250) · arriba (150,225,225) · izquierda (180,175,245) · derecha (245,175,215) · abajo (250,225,160).

**Pendiente de comprobar `[~]`:** que ya no tenga sombra de ventana (`NoDropShadowWindowHint`), que se cierre al hacer clic fuera, el foco del teclado y la fluidez de la animacion.

**Arreglos hechos al probar:** el centro es el vertice comun de las cuatro celdas y contaba como la celda de arriba (zona muerta `CENTER_DEAD`); el texto de cada rombo se encoge hasta caber.

---

## v0.057 — Correcciones y ajustes de fisicas, anclas, agarre y detalles puntuales

### 1. Crasheo al soltar cerca del suelo `[x]`
- **Sintoma:** error al soltar al pie del suelo o por debajo.
- **Causa:** `Physic` renombro `threshold` a `rest`, pero `toLetGo` seguia usando `f.threshold`. Solo se evalua cuando `y >= floor - 1`.
- **Correccion:** usar `f.rest` en `movement.py`.

### 2. Lanzamiento sin parabola `[x]`
- **Sintoma:** caida recta, el impulso apenas se nota.
- **Causa A:** `physics.height = 0.1` (el cuadro de 128 px mediria 10 cm), gravedad ~9 veces mayor de lo esperado. Valor probable: 0.9 m.
- **Causa B:** factor de lanzamiento `2.0 / masa` pensado para ~2 kg; con 26.5 kg el gesto se multiplica por 0.075.
- **Correccion:** `height` a 0.9 (probar 0.45) y `throw = data.get("throw", max(0.4, min(1.0, (2.0 / mass) ** 0.5)))`.

### 3. Salto al pasar de BOUNCING a STAND `[x]`
- **Sintoma:** el sprite retrocede unos pixeles al volver al idle.
- **Causa:** el ultimo frame de BOUNCING es `shime1.png` con ancla `[64,128]`, y STAND usa el mismo PNG con `[92,128]` (28 px de diferencia).
- **Correccion:** ancla opcional por frame (`"anchor"` dentro del frame) y `[92,128]` en ese frame.

### 4. Punto de agarre incorrecto `[x]`
- **Sintoma:** al arrastrar, el sprite cuelga de su parte inferior y no de la superior.
- **Aclaracion de anclas:** las coordenadas cuentan desde arriba-izquierda, con Y hacia abajo. `82,120` en `shime9.png` (164x161) esta a media anchura y a ~41 px del borde inferior.
- **Hipotesis A:** el 120 es la distancia al punto agarrado, que seria el borde superior (y = 0).
- **Hipotesis B:** el punto agarrado esta en `alto - 120` (= 41).
- **Correccion:** nuevo campo `hold` en DRAGGED, separado de `anchor`. Probar `[82, 0]` y `[82, 41]`.
- **Valor que funciono:** _`[82, 0]`_ (hipotesis A confirmada)

### 5. Menores `[x]`
- `animation.py`: `play` emitia `vel[0]` dos veces; la segunda debe ser `vel[1]`.
- `Physic`: `gravity` por defecto 0.1 en codigo vs 1.0 en el JSON; unificar.
- `requirements.txt` estaba en UTF-16; regenerar con `pip freeze | Out-File -Encoding utf8 requirements.txt`.
- Ajuste leve de animación: `SLEEP` ahora dura más `[30, 90]` y desencadena a `STRETCH`.

---

## v0.056 — Primera version publicada tras el reseteo del proyecto

Primera version subida a git despues de reiniciar el proyecto desde cero.

### Lo que se hizo para empezar a funcionar
- Estructura nueva: `hanamari/body`, `hanamari/brain`, `resources/`.
- Ventana de sprite transparente, con arrastre y clic por alfa.
- Icono de bandeja para mostrar/ocultar y salir.
- Animador basado en `model.json`; comportamientos en `behaviors.json`.
- Movimiento por el suelo con giro en los bordes.
- Fisicas de agarre, lanzamiento, caida y rebote.
- Modelo de prueba: Espeon Mint (sprites fuera del repositorio).

### Errores vistos (corregidos en la 0.057)
- Crasheo al soltar cerca del suelo.
- Lanzamiento sin parabola.
- Sprite que se desplaza al aterrizar.
- El modelo se sujeta por un punto distinto al del dibujo.