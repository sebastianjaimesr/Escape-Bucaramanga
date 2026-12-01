# Cambios

## 2.0.0 — Renovación visual (diciembre de 2026)

Evolución visual completa del juego 2D sin cambiar niveles, mecánicas de movimiento ni controles (teclado, mando y táctil).

### Personajes y animaciones
- Nuevo rig de personajes por partes (`tools/art_v2/characters.py`) con sombreado automático de tres tonos (luz cálida arriba, sombra fría a la derecha y abajo), contorno selectivo del color de cada material, luz de borde fría para separar la silueta del fondo nocturno y línea interior en el brazo delantero.
- Proporciones nuevas: cabeza más expresiva (ojos, cejas, boca y rubor según la animación), torso, cadera y piernas con cinemática inversa de dos huesos.
- Sebas, Buitrago (buzo con capucha y gorra hacia atrás), Diaz (alto, rizos, bermuda) y Gordo (corpulento, gafas) mantienen su identidad en todas las animaciones.
- 9 animaciones por personaje: idle (6 cuadros con respiración y parpadeo), walk (8), run (8, con inclinación y brazos flexionados), jump (3), fall (2), hurt (3, con destello blanco y rojo), interact (4), **land** (3, nueva) y **death** (6, voltereta hacia atrás, nueva).
- Retratos de diálogo dibujados al doble de detalle.
- Policía con 8 cuadros de caminata; dron patrulla de 6 cuadros (rotores con desenfoque, barra de luces alterna, sensor) que se inclina según su velocidad; dron vigía de 4 cuadros con ojo que parpadea y que se inclina al moverse.

### Escenarios
- Cada nivel tiene cielo, cerros y ciudad lejana propios (`sky_/mountains_/city_far_<tema>.png`) y fachadas cercanas redibujadas:
  - **Centro**: casas republicanas en tonos pastel con balcones de madera, materas, aleros de teja, puertas en arco, faroles y cables; luna y atardecer rojizo.
  - **Cabecera**: torres de vidrio con reflejos, avisos de neón, valla publicitaria y haces de reflectores animados; lluvia magenta.
  - **CAI de San Pío**: edificios de apartamentos, árboles de barrio, torre de comunicaciones; noche fría y despejada con destello rojo y azul en el ambiente.
  - **Parque San Pío**: copas de árboles en tres capas con guayacanes florecidos, reja del parque y faroles; luna llena verde azulada.
  - **García Rovira**: casas apiladas en la ladera con tejas, tanques de agua y ropa tendida; atardecer violeta con aguacero.
  - **Viaducto de la Novena**: puente atirantado detallado y ciudad iluminada en el cañón; tormenta con llovizna y relámpagos.
  - **Cerro del Santísimo**: ladera con vegetación, luces del sendero y baranda del mirador; amanecer rosa con estrellas fugaces.
- Tileset redibujado: sillares de piedra, baldosas, césped con briznas, ladrillo, concreto con encofrado y sendero con musgo; bordillos pintados, toldos de rayas, tablones con clavos y andamios metálicos.
- Luz ambiental distinta por escenario, bruma delantera tintada, lluvia en dos capas, charcos con reflejo de neón, salpicaduras, vapor de alcantarillas, murciélagos, polillas y haces de luz bajo las farolas (algunas titilan), y letreros de neón que respiran y parpadean.

### Efectos visuales
- Polvo animado al despegar y al aterrizar (más grande cuanto más fuerte la caída), onda de impacto en caídas fuertes y pisotones.
- Destello, onda de color y chispas al recoger granizados, pistas, corazones, vidas y hormigas; halo suave bajo cada coleccionable y puntos flotantes con rebote.
- Destello blanco del sprite al recibir daño y al pisar un dron; estela tenue al correr a toda velocidad; sombra de contacto que se achica con la altura; luz suave que acompaña a Sebas.

### Interfaz
- Tema nuevo (`UITheme`): paneles de vidrio oscuro con franja de acento, botones con barra lateral y leve crecimiento al enfocarse, jerarquía tipográfica con mayúsculas pequeñas.
- Logotipo nuevo con relleno degradado, extrusión 3D y contorno doble; el menú entra en cascada y el logo se acomoda.
- Selección de nivel en dos columnas con miniatura de cada escenario, estrellas, récord y hormigas.
- HUD: corazones que se rompen con destello y laten con la última vida, objetivo en una placa, barra de persecución con un mini dron que se desliza, avisos con rebote.
- Pausa, victoria (confeti), derrota (luces de patrulla) y final con los cuatro personajes animados; créditos con el elenco.
- Transición entre pantallas con cortina de franjas diagonales (shader compatible con WebGL 2) y tarjeta de título «NIVEL N» + nombre + subtítulo.

### Técnica
- `tools/generate_art_v2.py` (paquete `tools/art_v2/`) genera todo el arte nuevo después de `generate_art.py` y `generate_landmarks.py`.
- `SpriteFactory` lee 9 filas y es compatible con hojas antiguas de 7 filas (land y death usan respaldo).
- `AmbientDirector` (nuevo) agenda relámpagos, estrellas fugaces, murciélagos, reflectores, destello del CAI, vapor y salpicaduras.
- `ParallaxBuilder` usa las capas por escenario si existen y cae en las genéricas si no.
- Todo usa sprites, tweens, partículas de CPU y mezcla aditiva: sin coste notable (prueba de rendimiento 16,8 ms por cuadro, igual que antes).

## 1.1.0 — Bucaramanga protagonista (noviembre de 2026)

### Mundo e identidad
- Niveles renombrados y ambientados en lugares reales: Centro (Calle 35), Cabecera, CAI de San Pío, Parque San Pío, Barrio García Rovira, Viaducto de la Novena y Cerro del Santísimo.
- Nueva capa de lugar por nivel (`landmark_*.png`) colocada con precisión mediante `ParallaxBuilder.offset_for()`.
- La silueta del Santísimo se ve a lo lejos desde el nivel 1 y crece con cada nivel: la meta de la historia siempre está a la vista.
- Ambiente animado (`AmbientBuilder`): nubes, bruma, luciérnagas, flores de guayacán, cabinas del teleférico, tráfico sobre el Viaducto y viñeta.

### Jugabilidad
- Sistema de puntaje con combo por enemigos pisados seguidos, bonos de nivel (completar, tiempo y sin perder vidas) y 3 estrellas por nivel.
- Hormigas culonas: 3 secretos por nivel, ubicados automáticamente por `build_levels.py` en las rutas más altas de cada tramo.
- Sensación de control: squash & stretch, gravedad reducida en la cima del salto, corrección de esquinas de techo y *hit stop*.
- Puntos de control dan puntos solo la primera vez.

### Interfaz y audio
- Pantalla de título con entrada cinematográfica y “presiona para empezar”, que además desbloquea el audio en el navegador.
- “Cómo jugar”, selección de nivel con estrellas, récord y hormigas, pausa con objetivo y estado, y victoria con desglose y conteo animado.
- HUD con paneles translúcidos, puntaje animado, combo, hormigas e indicador de silencio.
- Música con fundido cruzado; tecla M para silenciar; opción de desactivar las sacudidas de cámara.
- Efectos nuevos: hormiga, estrella, conteo y título.

### Web y móvil
- Página de carga propia (`web/shell.html`) con metadatos para compartir y aviso para girar el teléfono.
- Controles táctiles escalados según la pantalla, con la pausa reubicada para no tapar el HUD; ayudas y diálogos adaptados al tacto.

### Calidad
- Guardado versión 2 compatible con la versión 1.
- 6 pruebas nuevas (20 en total), validador ampliado y capturas de menús en `tests/screenshots.gd`.
