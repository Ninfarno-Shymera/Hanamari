# Hanamari — Progreso

**Version actual: 0.058.9** · Ultima version cerrada: 0.057
**Rama:** `main`
**Modelo de prueba:** Espeon Mint shimeji by Cachomon *(temporal)*
Link: [Shimeji Espeon Alter](https://cachomon.com/shimeji.php?g=1&m=0&a=0&t=0&id=369)

Leyenda: `[~]` aplicado, sin probar en Windows · `[x]` comprobado

---

## Estado actual

### body
- [x] Ventana transparente sin marco, siempre encima, con sprite
- [x] Clic por alfa del pixel (sin mascaras) y arrastre con el raton
- [x] Escalado por DPI y tamano logico configurable
- [x] Motor de animaciones por frames, con cache de imagenes y volteo
- [x] Movimiento autonomo sobre el suelo
- [x] Fisicas: agarrar, lanzar, caer, rebotar y aterrizar, parametrizadas
  por modelo
- [x] Icono de bandeja (mostrar/ocultar, salir)
- [x] Chat como pieza aislada (`body/chat.py` + `dev/chat.py`)
- [~] Menu de rombos como pieza aislada, con efectos (`body/menu.py` +
  `dev/menu.py`)

### brain
- [x] `Driver`: comportamientos al azar con pesos, definidos en
  `behaviors.json`
- [x] Estados forzados por la fisica (DRAGGED, FALLING, BOUNCING)

### panel
- [x] Ventana principal con barra lateral desplegable (`panel/window.py`)
- [x] Galeria de documentos con portada y lista de recientes
  (`panel/gallery.py`)
- [x] Editor de texto enriquecido con TipTap, en su propia ventana
  (`panel/editor.py`, `panel/view.py` y `panel/web/`)

### Resto
- [x] Un modelo = una carpeta (`model.json` + `behaviors.json` +
  `sprites/`)

---

## v0.058.9 — Editor: lista de atajos

### Funciona `[x]`
- Panel con todos los atajos del editor (F1). Los de los menus se leen de
  los propios menus.
- Icono propio para mostrar y ocultar los menus, que ahora se despliegan
  debajo del titulo.

---

## v0.058.8 — Editor: descargas

### Funciona `[x]`
- Descargar en PDF o Word (Ctrl+Shift+D), todas las pestanas o solo la
  abierta. Cada una empieza en una pagina nueva. El archivo no va cifrado
  y se avisa antes.

---

## v0.058.7 — Editor: modo lectura

### Funciona `[x]`
- Modo lectura (Ctrl+Shift+R): sin barra y sin poder cambiar el texto, el
  titulo ni las pestanas. Se puede buscar, copiar y cambiar de pestana.

---

## v0.058.6 — Editor: subpestanas, buscador, espaciado y menus

### Funciona `[x]`
- Subpestanas (hasta 3 niveles), y pestanas que se ordenan o se anidan al
  arrastrarlas.
- Buscar y reemplazar (Ctrl+F): una o todas, con opcion de palabra
  completa.
- Espacio antes y despues del parrafo, y valores de espaciado propios.
- Menus File y View que se pueden ocultar (Ctrl+Shift+F) sin perder los
  atajos. Incluyen documento nuevo, copia con otro titulo y galeria.

---

## v0.058.5 — Panel: ventana, galeria y editor (pieza aislada)

Aun no conectado en `main.py`. La galeria y el editor usan un modulo de
cifrado que no esta publicado, asi que el panel no funciona en un clon.

### Funciona `[x]`
- Barra lateral que se oculta entera y deja solo un boton. Cada apartado
  tiene su pagina, su boton y su propio panel en la barra.
- Tarjetas con portada y titulo que se acomodan al ancho de la ventana.
- Lista con los ultimos 6 documentos modificados.
- Un documento ilegible se muestra desactivado, sin afectar a los demas.

- Autoguardado al dejar de escribir y al cerrar.
- Editor con TipTap dentro de Qt, sin conexion a internet. Hoja negra y
  barra con estilo, fuente, tamano, color, alineacion y listas.
- Enlaces escritos como `[texto](enlace)`; se abren con Ctrl+clic.
- Interlineado y sangria de primera linea (Tab).
- Recuento de palabras y caracteres (Ctrl+Shift+C), con opcion de verlo
  mientras se escribe.
- Pestanas dentro de cada documento: crear, renombrar, mover y eliminar.

### Aplicado `[~]`
- Si no se puede guardar, avisa antes de cerrar.
- Una sola ventana por documento.

### Errores
1. Se perdian las ultimas teclas al cerrar justo despues de escribir `[x]`
   - **Causa:** la pagina es otro proceso y su texto tarda en llegar.
   - **Correccion:** esperar 150 ms antes de guardar y cerrar.
2. Quedaba un hueco debajo de la hoja `[x]`
   - **Causa:** el texto no tomaba el espacio libre de la ventana.
   - **Correccion:** `layout.addWidget(self.text, 1)`.
3. Tab salta al titulo y a la barra en vez de poner sangria, tambien en
   las listas; el interlineado no se aplica `[x]`
   - **Causa:** `ParagraphFormat` se importaba, pero no estaba en
     `extensions` de `editor.js`.
   - **Correccion:** agregarlo a la lista.
4. El simbolo `+` de la galeria no esta centrado en su circulo (pendiente).

---

## v0.058.4 — Cierre al arrancar

### 1. La app se cerraba al arrancar, sin mensaje de error `[x]`
- **Causa:** `main.py` llamaba a `QFontDatabase` antes de crear
  `QApplication`.
- **Correccion:** cargar la fuente despues de crear `QApplication`.

---

## v0.058 / 0.058.2 — Chat (prueba aislada y pulido)

### Funciona (probado en Windows) `[x]`
- Ventana de chat pegada al borde derecho, a toda la altura de la
  pantalla.
- Ancho de arranque 25% de la pantalla (minimo 320 px, maximo 50%).
- Burbujas: usuario a la derecha, modelo a la izquierda; ancho maximo
  3/4 del chat (tope 480 px).
- Palabras largas partidas dentro de la burbuja.
- Caja de texto que crece con las lineas. Enter envia, Mayus+Enter
  salta de linea.
- Interfaz: `addMessage(texto, remitente)` y senal `messageSent`.

### Aplicado, sin probar en Windows `[~]`
- Animacion de entrada y salida: la ventana no se redimensiona, solo se
  mueve; el despliegue se pinta por dentro.
- Asa de ancho en el borde izquierdo, visible solo con el chat abierto.
- Guiones por silaba en palabras de mas de 10 letras (`pyphen`,
  opcional).
- Foco del teclado al abrir.
- Desvanecimiento (`EdgeFade`) en el borde superior de los mensajes y en
  el borde del despliegue.

---

## v0.057 — Correcciones y ajustes de fisicas, anclas, agarre y detalles

### 1. Crasheo al soltar cerca del suelo `[x]`
- **Causa:** `Physic` renombro `threshold` a `rest`, pero `toLetGo`
  seguia usando `f.threshold`.
- **Correccion:** usar `f.rest` en `movement.py`.

### 2. Lanzamiento sin parabola `[x]`
- **Causa A:** `physics.height = 0.1` (gravedad ~9 veces mayor de lo
  esperado).
- **Causa B:** factor de lanzamiento pensado para ~2 kg, no para 26.5 kg.
- **Correccion:** `height` a 0.9, y `throw` calculado desde la masa.

### 3. Salto al pasar de BOUNCING a STAND `[x]`
- **Causa:** anclas distintas entre el ultimo frame de BOUNCING y STAND
  (28 px de diferencia).
- **Correccion:** ancla opcional por frame.

### 4. Punto de agarre incorrecto `[x]`
- **Correccion:** nuevo campo `hold` en DRAGGED, separado de `anchor`.
  Valor que funciono: `[82, 0]`.

### 5. Menores `[x]`
- `animation.py`: `play` emitia `vel[0]` dos veces; corregido a `vel[1]`.
- `Physic.gravity`: unificado el valor por defecto entre codigo y JSON.
- `requirements.txt` regenerado en UTF-8.
- `SLEEP` ahora dura mas `[30, 90]` y desencadena a `STRETCH`.

---

## v0.056 — Primera version publicada tras el reseteo del proyecto

- Estructura nueva: `hanamari/body`, `hanamari/brain`, `resources/`.
- Ventana de sprite transparente, con arrastre y clic por alfa.
- Icono de bandeja para mostrar/ocultar y salir.
- Animador basado en `model.json`; comportamientos en `behaviors.json`.
- Movimiento por el suelo con giro en los bordes.
- Fisicas de agarre, lanzamiento, caida y rebote.
- Modelo de prueba: Espeon Mint (sprites fuera del repositorio).