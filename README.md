# Hanamari

Mascota virtual de escritorio hecha con Python y PyQt6.

## Que hace hoy
- Sprite animado en una ventana transparente, siempre encima.
- Camina por el suelo (sobre la barra de tareas) y se puede arrastrar y lanzar, con fisicas configurables por modelo.
- Icono en la bandeja del sistema para mostrarla u ocultarla.
- Chat como pieza independiente: panel lateral con burbujas, que entra y sale con animacion.
- Menu de rombos como pieza independiente, con efectos.
- Panel de escritorio (en desarrollo): galeria de documentos con portadas y editor con autoguardado. Usa un modulo de cifrado privado, asi que no funciona en un clon.

## Ejecutar

Requiere Python 3.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Las piezas independientes se prueban por separado:

```
python dev/chat_demo.py
python dev/menu_demo.py
```

## Sprites
Los sprites no se incluyen en el repositorio. El modelo de prueba (Espeon Mint, de Cachomon) se descarga desde su [pagina](https://cachomon.com/shimeji.php?g=1&m=0&a=0&t=0&id=369) y los PNG van en `resources/models/espeon_mint/sprites/`.

## Estructura
```
main.py              punto de entrada
hanamari/body/       lo que se ve y se toca (sprite, animacion, movimiento, chat, menu)
hanamari/brain/      lo que decide (comportamientos)
hanamari/panel/      ventana principal
resources/models/    un modelo por carpeta: model.json, behaviors.json, sprites/
resources/icons/     iconos
dev/                 pruebas de piezas aisladas
```

## Licencia
MIT. Los sprites pertenecen a sus autores.