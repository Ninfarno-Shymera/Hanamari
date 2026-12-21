# Hanamari — Progreso

**Version actual: 0.058** (en desarrollo: chat como prueba aislada) · Ultima version cerrada: 0.057
**Rama:** `main` · Respaldo del proyecto anterior: `respaldo-v1`
**Modelo de prueba:** Espeon Mint shimeji by Cachomon *(temporal)*
Link: [Shimeji Espeon Alter](https://cachomon.com/shimeji.php?g=1&m=0&a=0&t=0&id=369) · Shimeji gratuito, se descargan desde la pagina (0196 - Espeon Alter [Mint]).

Leyenda de estado: `[ ]` pendiente · `[~]` aplicado, sin probar · `[x]` comprobado

**Nota de versionado:** el proyecto se rehizo desde cero. La 0.056 es la primera version tras el reseteo; el proyecto anterior (rama `respaldo-v1`) llegaba aproximadamente a la 0.0512.

Este archivo es el registro del proyecto: versiones, errores corregidos, errores pendientes, lo que se implementara y notas/mejoras. Tambien sirve de memoria para retomar el trabajo (ver "Notas para retomar").

---

## Estado actual

### body (lo que se ve y se toca)
- [x] Ventana transparente sin marco, siempre encima, con sprite
- [x] Clic por alfa del pixel (sin mascaras) y arrastre con el raton
- [x] Escalado por DPI y tamano logico configurable (`SIZE`)
- [x] Motor de animaciones por frames, con cache de imagenes y volteo
- [x] Movimiento autonomo sobre el suelo (`availableGeometry`, sobre la barra de tareas)
- [x] Fisicas: agarrar, lanzar, caer, rebotar y aterrizar
- [x] Fisicas parametrizadas por modelo (`physics` en `model.json`)
- [x] Icono de bandeja (mostrar/ocultar, salir)
- [x] Chat como pieza aislada (`body/chat.py` + `dev/chat_demo.py`)
- [ ] Chat conectado al sprite y al menu
- [ ] Menu del clic derecho (hoy cierra la app, provisional)
- [ ] Globo de dialogo del sprite

### brain (lo que decide)
- [x] `Driver`: comportamientos al azar con pesos, definidos en `behaviors.json`
- [x] Estados forzados por la fisica (DRAGGED, FALLING, BOUNCING)
- [ ] Reaccion a eventos y entorno
- [ ] Emociones y personalidad *(proyecto aparte, a futuro)*

### Resto
- [x] Un modelo = una carpeta (`model.json` + `behaviors.json` + `sprites/`)
- [ ] Respuesta a una inteligencia artificial basica *(mejora futura)*
- [ ] Bus de eventos y `app.py` (sacar las conexiones de `main.py`)
- [ ] Logs de lo que dice y hace el modelo
- [ ] Datos cifrados (ver seccion)
- [ ] Sentidos (Lo que podra ver en el entorno) y manos (Lo que puede manipular)

---

## Vision y fases

**Hana = asistente personal proactiva:** una agenda (notas, tareas, fechas) y una asistente que la lee, avisa, sugiere, informa y, con confirmacion, actua.

**Dos versiones del mismo asistente:**
- **Laptop (Windows primero, despues Linux):** vive dentro del equipo, no es una aplicacion tal cual. Tiene cuerpo (sprite, burbujas, chat) y vigila el estado del equipo con frecuencia.
- **Movil:** una aplicacion con el chat integrado y sin cuerpo. Vigila poco y es quien avisa cuando no se esta en la laptop.
- En las dos se puede asignar y pedir informes manualmente.

**Agenda y datos:**
- Google Tasks y Google Calendar (en la nube). Las dos versiones leen y escriben los mismos datos, y ninguna depende de que la otra este encendida.
- El codigo no se comparte (Python/Qt en la laptop, otra tecnologia en el movil): se comparten los **datos y las reglas**. Por eso comandos y reglas de recordatorio van en archivos de datos (JSON), no en codigo.
- Correo: lectura y avisos, fase tardia (en el movil requiere revisar cada cierto tiempo o un servidor).

**Reglas:**
- Hana sugiere y tu confirmas.
- Solo Hana notifica (el resto de notificaciones, apagadas).
- El asistente es independiente del cuerpo: sprite y chat son solo una forma de mostrarlo.
- Todo entra por el mismo bus de eventos; el cuerpo no conoce Google.

**Fases (cada una es util por si sola):**
1. Terminar el cuerpo: chat, menu, conectar todo. *(en curso)*
2. Recordatorios y notas locales desde el chat ("recuerdame X a las 5"), sin internet.
3. Informe del sistema en Windows, solo lectura: procesos que mas consumen y programas de arranque ("que esta corriendo?"). Marca los procesos que no reconoce. Apagar cosas = con confirmacion, y nunca servicios del sistema de forma automatica.
4. Portar a Linux: aislar lo especifico de cada sistema en una capa por sistema; la logica (agenda, recordatorios, comandos, chat) se reutiliza.
5. Leer Google Tasks y Calendar al encender y dar el resumen del dia.
6. Escribir hacia Google desde Hana.
6b. Datos cifrados (ver seccion), **antes** de subir nada propio de Hana a Drive.
7. Proactividad con IA (buscar el libro, sugerir), siempre con confirmacion.
8. App movil con el mismo asistente (chat, agenda, avisos).

**Por decidir:**
- Linux: Pop!_OS con **Wayland**. Comprobar si el escritorio es GNOME o COSMIC (`echo $XDG_CURRENT_DESKTOP`). En Wayland el sprite (suelo, posicion) y el chat (anclado al borde) pueden requerir XWayland (`QT_QPA_PLATFORM=xcb`); probar con un sprite suelto antes de portar.
- Plataforma del movil (Android/iPhone).
- Permisos de Google para uso personal.
- Avisos duplicados: empezar con que avisen los dos dispositivos; luego, que avise solo el que se esta usando.

---

## Datos cifrados (idea, antes de usar Drive)

Objetivo: memoria, logs y notas de Hana, historias del usuario y algunas contrasenas de apps sin importancia, guardadas en Drive sin que nadie que lea el Drive pueda verlas.

- **Ocultar no es proteger:** el lenguaje propio (simbolos y reglas) y la fuente son la capa **visual** del editor de Hana, no la de seguridad. La seguridad es cifrado real (`cryptography`, derivacion de clave lenta como scrypt, formato con version en el encabezado).
- **Tres espacios:**
  1. Memoria, logs y notas de Hana: clave **aleatoria** en el almacen de claves del sistema (no en Drive). Hana la usa sola al encender.
  2. Historias y documentos del usuario: **frase de paso** que se escribe al abrir el editor (5-6 palabras al azar).
  3. Contrasenas de apps: KeePassXC / KeePassDX (archivo .kdbx en Drive; Hana podria leerlo con `pykeepass`). No construir un gestor propio.
- **Riesgos a cubrir:**
  - Si el equipo se reinstala, la clave de Hana se pierde y los datos con ella: apuntar una clave de recuperacion en papel desde el primer dia.
  - El historial de versiones de Drive conserva lo que se subio: el editor cifra **antes** de tocar el disco (sin temporales ni autoguardados en claro). Nunca subir una version en claro.
  - Protege contra quien lea el Drive, no contra malware en el equipo con el chat desbloqueado.
  - Nombres y tamanos de archivo siguen siendo visibles: usar nombres neutros.
  - En Linux el almacen de claves depende del escritorio (probar al portar).
- **Cuando:** mientras todo viva en la laptop basta un JSON local. El cifrado se anade sobre un archivo que ya funciona, justo antes de compartir datos con el movil.
- **Editor de texto de Hana:** parecido a Docs, y al guardar actualiza ya cifrado.
- **Migracion de las historias existentes:** al pasar una historia al editor, borrar el original de Drive y vaciar la papelera (el historial de versiones se va con el archivo). Revisar otras copias en claro (carpetas, telefono, correos). No trabajar en los dos sitios a la vez.
- **No depender de Hana para leer las historias:** formato estandar y documentado, un script pequeno e independiente que solo descifre, frase de paso memorizada y apuntada, y una copia cifrada en otro sitio ademas de Drive.

---

## Notas para retomar (contexto)

**Estructura del proyecto**
```
main.py                     conecta las piezas con senales (pasara a app.py)
hanamari/body/              sprite, animacion, movimiento, pantalla, bandeja, chat
hanamari/brain/             driver (decide el comportamiento)
resources/models/<modelo>/  model.json, behaviors.json, sprites/ (los PNG no se suben)
resources/icons/            iconos
dev/                        scripts de prueba de piezas aisladas (chat_demo.py)
progress.md · README.md
```

**Piezas**
- Animador: reproduce frames de `model.json` (anclas por animacion o por frame, `hold` para el agarre, velocidad en px/s).
- Movimiento: posicion del ancla, caminata y fisicas (suelo / agarrado / aire); su timer solo corre cuando hace falta.
- Pantalla: suelo y bordes con `availableGeometry()`.
- Driver: elige el siguiente comportamiento segun `behaviors.json` (pesos y requisitos); la fisica lo fuerza (DRAGGED, FALLING, BOUNCING).
- Chat: `addMessage(texto, remitente)` para entrar, senal `messageSent` para salir; `slideIn()`, `slideOut()`, `toggle()`, `useScreen()`.

**Convenciones**
- Codigo e identificadores en ingles; comentarios en ingles; este archivo y el README en espanol.
- Constantes al inicio de cada archivo. Modelos y reglas como datos (JSON), no codigo.
- Las piezas se comunican con senales de Qt; ninguna importa a otra (solo `main.py`/`app.py` las conecta).

**Como trabajamos**
- Pasos pequenos y la version mas simple que funcione ("no cazar un pato con un canon"); se complica solo cuando algo concreto duele.
- Cada pieza se prueba aislada (`dev/`). Claude prueba sin ventana (`QT_QPA_PLATFORM=offscreen`) lo que se puede; lo que depende de Windows lo prueba el usuario (marcado `[~]`).
- Antes de experimentar, hacer commit (`git diff` muestra lo cambiado). Un `chat.py` mezclado a mano de dos versiones dejo el archivo roto (ver v0.058).

**Entorno del usuario**
- Windows (principal para desarrollar) y Pop!_OS con Wayland (escritorio por confirmar). Cuenta de Google. Telefono por decidir.
- Git: `main` (version actual) y `respaldo-v1` (proyecto anterior).

---

## v0.058 / 0.058.2 — Chat (prueba aislada y pulido)

### Funciona (probado por el usuario en Windows) `[x]`
- Ventana de chat pegada al borde derecho, a toda la altura de la pantalla.
- Ancho de arranque 25% de la pantalla (minimo 320 px, maximo 50%); el ajuste dura la sesion.
- Burbujas: usuario a la derecha, modelo a la izquierda; ancho maximo 3/4 del chat (tope 480 px), se recalculan al ensanchar.
- Palabras largas partidas dentro de la burbuja (antes desbordaban y los mensajes del usuario salian de la vista).
- Caja de texto que crece con las lineas. Enter envia, Mayus+Enter salta de linea.
- Interfaz: `addMessage(texto, remitente)` y senal `messageSent`.

### Aplicado, sin probar en Windows `[~]`
- Animacion de entrada y salida: la ventana ya no se redimensiona (se trababa); solo se mueve y el fondo se pinta creciendo desde abajo, con los mensajes recortados dentro. Cerrar es lo mismo al reves. Verificado sin ventana: la ventana mantiene el mismo tamano durante todo el ciclo.
- Asa de ancho: linea centrada de 1/4 de la altura con un agarre central; solo visible con el chat abierto; arrastrar el borde izquierdo ensancha (`startSystemResize`).
- Guiones por silabas en palabras de mas de 10 letras (`pyphen`, opcional).
- Foco del teclado al abrir.

### Incidente
- El `chat.py` del usuario era un hibrido de dos versiones (animacion de geometria + animacion nueva a medio pegar): `slideIn` llamaba a metodos inexistentes (`_setReveal`, `_growTo`, `_leave`). Se consolido en un solo archivo conservando los ajustes del usuario (nombres de constantes, comentarios en ingles, fuente Times New Roman 11, placeholder, alfa 5 del panel).

- **Mensajes visibles con el chat cerrado:** una mascara vacia en Qt equivale a *sin mascara* (no oculta nada; comprobado: region vacia o de altura 0 = 40 000 px visibles, franja de 1 px = 200). Con `_reveal = 0` el recorte salia vacio y los mensajes se veian al entrar y al salir. Correccion vigente (version del usuario): con `_reveal <= 0.02` se oculta el scroll (`scroll.setVisible(False)`) y la barra se mantiene abajo con `root.addWidget(self.scroll, 1)` + `root.setAlignment(row, AlignBottom)`. Verificado sin ventana: con el chat cerrado solo se ve el boton de enviar.

### Por corregir / siguiente
1. Animacion de entrada y salida: el slide lateral y el asa (aparecer/desaparecer) funcionan en Windows `[x]`. Fallo visto: los mensajes se veian al entrar y al salir (con el chat cerrado) y luego subian con el panel; corregido (ver Incidente) `[~]`
2. Redimensionado desde el borde izquierdo: el asa aparece y desaparece bien; falta confirmar que arrastrar ensancha el chat. `[~]`
3. Comprobar el foco del teclado al abrir. `[~]`
4. Comprobar que se puede hacer clic en lo que hay detras de las zonas vacias del chat (ventana a toda la altura y sin fondo). `[~]`
5. Ajustar la paleta de colores. `[ ]`
6. Pulir el aspecto (se siente tosco): tipografia, radios, espacios, barra de escribir con botones integrados (como la captura de referencia: `+` a la izquierda, enviar dentro de la barra). `[ ]`
7. Lista de comandos: panel sobre la barra (como el de GIF/stickers de WhatsApp) con frases u ordenes rapidas, p. ej. "Programa un recordatorio". Propuesta simple: boton `+` que abre una lista fija; al tocar un comando inserta el texto en la caja. `[ ]`
8. Quitar el margen de la ventana para que quede mas limpio. `[x]` (el usuario puso el borde del panel en alfa 0)
9. Ajustar el color del asa. `[x]` (el usuario cambio los colores y el tamano del asa)
10. 0.058.2 — Desvanecimiento (`EdgeFade`, un `QGraphicsEffect`) en el borde superior de los mensajes: las burbujas ya no se cortan en seco. Tambien suaviza el borde del despliegue, y reemplaza a la mascara. Probado sin ventana; falta Windows. `[~]`

### Decisiones de diseno del chat
- **Visualmente solo burbujas y barra de escribir:** la ventana a toda la altura es un contenedor casi invisible. El asa del ancho es una linea con un agarre en el centro.
- La barra va anclada abajo; entrar y salir es subir y bajar el borde superior (se pinta por dentro).
- **Tres canales de mensajes:** burbuja del sprite (segundos), chat (conversacion y respuestas largas) y log (todo, incluido lo que solo salio en el sprite).
- Cada linea del log lleva hora, canal y motivo ("alerta de memoria", "azar", "orden del usuario"). Archivo de texto, con tamano maximo y rotacion, fuera de git. Solo cuando haya algo que registrar.
- Cada mensaje del modelo lleva un booleano (`inChat`): `True` va al historial del chat; `False` es un pensamiento que solo aparece en el sprite. Ambos van al log.
- El chat no decide a donde va cada mensaje: solo recibe y envia. Lo conecta `app.py`.

### Notas y posibles mejoras
- **Decision: sprite y chat son ventanas separadas** (no dibujar el sprite dentro del chat: viven por separado, el sprite salta desde el suelo hasta la barra, y ya tiene su fisica y su clic por alfa). Posarse es solo una posicion: el chat dice donde esta su barra y el sprite pone ahi su ancla. Al unirlos: subir el sprite (`raise_()`) cada vez que el chat se active, y marcar la ventana del sprite como `Qt.WindowType.WindowDoesNotAcceptFocus` para que no robe el teclado al chat.
- Prueba de clic a traves del chat: con el chat abierto, intentar abrir un icono del escritorio que quede detras. `PANEL_COLOR` con alfa 5 probablemente bloquea el clic; con alfa 0 deberia dejarlo pasar.
- **Idea (0.059, al conectar chat y sprite): el sprite se posa en el chat.** Al abrirse, salta a la barra de escribir y se sienta en su lado izquierdo (animacion `shime30`-`33`, `31a` = parpadeo, volteada hacia el chat); al cerrarse cae desde donde estaba sentado (FALLING/BOUNCING). Requiere: que el chat exponga el rectangulo de su barra en coordenadas de pantalla; que el movimiento acepte una plataforma (suelo y limites en X distintos de los de la pantalla) y un salto con trayectoria; y el bus/`app.py` para coordinar chat y sprite. Duda de diseno: sentado sobre la barra tapa las ultimas burbujas del modelo (van a la izquierda); probar y decidir (aceptar el solape, o sentarse fuera del chat).
- Qt: `setMask(QRegion())` (vacia o de altura 0) = sin mascara. Para ocultar un widget recortado, ocultarlo; no usar una mascara vacia.
- El alfa 5 del panel hace que esa zona bloquee los clics; con alfa 0 los deja pasar (probar). El borde del panel (alfa 50) sigue visible: decidir si queda.
- La fuente Times New Roman 11 es eleccion del usuario.
- Idea: con el chat abierto, su borde izquierdo es la pared derecha del sprite.
- Un tema en archivo (colores) solo cuando haya mas de un estilo; por ahora basta con las constantes.
- Si la animacion aun se siente brusca: ajustar `SLIDE_MS` y `GROW_MS`.

---

## Trabajo para las siguientes versiones

1. Terminar el chat (ver "Por corregir" de la 0.058) y conectarlo al sprite y al menu.
2. Ajustar la sensacion de las fisicas (`gravity`, `throw`, `bounce`) con la altura corregida.
3. Bus de eventos y `app.py`, para sacar las conexiones de `main.py`.
4. Menu del clic derecho sobre el sprite (reemplaza al cierre provisional).
5. Globo de dialogo con medida y dibujo sobre el mismo rectangulo.
6. Mejorar las transiciones posibles de una animacion a otra con el modelo actual.
7. El clic derecho no se "traga" al cerrar: al soltar llega a lo que hay debajo del cursor. Se resuelve con el menu (el `quit()` actual es provisional).
8. Sistema de logs (hora, canal y motivo).
9. Compatibilidad con Linux (fase 4): aislar lo especifico de Windows (quitar bordes, ventana activa, bandeja) en una capa por sistema. La sesion es Wayland.

Mas adelante: modos de posicion (suelo / ventana), hibernacion, sentidos y manos.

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