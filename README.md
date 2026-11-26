# Montaje al ritmo

Herramientas para hacer **vídeos verticales** (TikTok, Reels, Shorts) en los que todo va al ritmo: las palabras entran cuando se dicen, los cortes caen en los golpes de la música, las cartas caen una a una sobre la batería y la música se aparta cuando alguien habla.

Todo es código: **Python, PIL y ffmpeg**. Sin programas de edición. Describes tu vídeo en un archivo de texto (una «configuración») y el programa lo monta.

![Ejemplo hecho solo con material libre](docs/ejemplo.gif)

*El ejemplo de arriba está hecho solo con material generado por código y una tipografía libre. Lo puedes rehacer tú en dos minutos (ver «Tu primer vídeo»).*

---

## Qué necesitas

1. **Python 3.10 o más nuevo.**
   - Windows: descárgalo de [python.org](https://www.python.org/downloads/) y, al instalar, marca «Add Python to PATH».
   - Mac: `brew install python` (con [Homebrew](https://brew.sh)).
   - Linux: `sudo apt install python3 python3-venv`.
2. **ffmpeg**, el programa que lee y escribe vídeo y audio.
   - Windows: abre «Terminal» y escribe `winget install ffmpeg`.
   - Mac: `brew install ffmpeg`.
   - Linux: `sudo apt install ffmpeg`.
   - Para comprobarlo, escribe `ffmpeg -version`. Si sale un texto con la versión, está bien.

## Instalación

Descarga este repositorio (botón verde «Code» → «Download ZIP», y descomprímelo) o clónalo con git. Después, en una terminal **dentro de la carpeta**:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Mac y Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Esto crea un entorno aparte para no tocar el resto de tu ordenador. Cada vez que vuelvas, activa el entorno con la segunda línea.

## Tu primer vídeo

**1. Crea el material de ejemplo** (fotos, cartas, una batería y un silbato, todo hecho por código):

```bash
python ejemplos/crear_material.py
```

**2. Mira la hoja de fotogramas antes de montar nada.** Es una imagen con un fotograma cada medio segundo: así ves de una sola mirada si algo no se lee o se pisa, sin esperar al vídeo.

```bash
python -m ritmo.montaje ejemplos/ejemplo.json --hoja
```

Se guarda en `ejemplos/salida/ejemplo-hoja.jpg`.

**3. Monta el vídeo con sonido:**

```bash
python -m ritmo.montaje ejemplos/ejemplo.json
```

Sale en `ejemplos/salida/ejemplo.mp4`.

**4. Hazlo tuyo.** Copia `ejemplos/ejemplo.json` a una carpeta tuya con tus fotos, tu música y tu tipografía, y cambia:

- `tipografia`: la ruta a un archivo `.ttf` u `.otf`. En [Google Fonts](https://fonts.google.com) hay muchas libres (licencia OFL).
- `musica.archivo`: tu tema.
- `palabras`: el segundo en que se dice cada palabra (ver «Sacar los tiempos de tu voz»).
- `planos`: qué se ve en cada momento.
- `voces` y `sonidos`, si los usas.

Las rutas se escriben **relativas al archivo de configuración**, así que puedes llevarte la carpeta a otro ordenador.

**Hay un segundo ejemplo**, con las cuatro escenas de papel encadenadas y una escena comprimida (ver «Escenas de papel»):

```bash
python -m ritmo.montaje ejemplos/escenas.json
```

Los GIF de esta página se rehacen con `python ejemplos/hacer_gifs.py`.

---

## Cómo se describe un vídeo

Un vídeo es una lista de **planos**. Cada plano empieza en un momento (`desde`) y dura hasta que empieza el siguiente.

Los momentos se pueden escribir de tres formas:

| Escribes | Significa |
|---|---|
| `3.5` | el segundo 3,5 del vídeo |
| `"@HOLA"` | cuando se dice «HOLA» (según la lista de `palabras`) |
| `"@HOLA+0.2"` | 0,2 s después de «HOLA» |
| `"golpe@HOLA"` | el golpe de la música más cercano a «HOLA» (si hay uno a menos de 0,12 s) |

Si una palabra se dice dos veces, la segunda se escribe `"AL#2"`: en pantalla sale «AL», pero el programa las distingue.

Un ejemplo mínimo:

```json
{
  "duracion": 6, "tipografia": "fuentes/MiLetra.ttf",
  "musica": {"archivo": "musica/tema.mp3", "desde": 12.0},
  "palabras": [["HOLA", 0.5], ["MUNDO", 0.9]],
  "planos": [
    {"tipo": "texto", "desde": 0, "lineas": [["HOLA"], ["MUNDO"]]}
  ]
}
```

---

## Las herramientas

### Cartel palabra a palabra (`texto`)
Un cartel sobre negro que se arma con la voz: cada palabra entra cuando se dice y **se queda**, ya en su sitio final, hasta completar la frase. Cada línea ocupa el ancho de la caja; con `topes` decides el tamaño máximo de cada línea, para que una palabra sea enorme y otra pequeña.

```json
{"tipo": "texto", "desde": "@MI", "lineas": [["MI", "RETO:"], ["100"], ["KILÓMETROS"]], "topes": [150, 800, 200]}
```

Opciones: `caja` [x0, y0, x1, y1], `alinea` (`izq`, `centro`, `der`), `vert` (`arriba`, `centro`, `abajo`), `interlinea`. Las líneas nunca se pisan: el programa mide las tildes, la «¿» y las colas de letras como la Q.

### La caja que empuja (`caja_sobre_video`)
El vídeo de una persona a pantalla completa. Al decir la primera palabra, una **caja negra cae desde arriba** con la primera línea dentro, frenando al llegar; después **crece hacia abajo** y descubre el resto, que ya estaba en su sitio. El vídeo nunca se mueve: la caja lo tapa por arriba.

```json
{"tipo": "caja_sobre_video", "desde": 0, "video": "yo.mov", "lineas": [["HOY", "EMPIEZA"], ["EL", "VIAJE"]],
 "alto_caja": 600, "cae_en": "@HOY", "crece_en": "@EL"}
```

### Cascada de cartas (`cascada`)
Imágenes que caen una encima de otra, cada una **sobre un golpe real de la música**, en diagonal, con un giro leve distinto, una sombra corta y un rebote de dos fotogramas, hasta formar un montón. El montón se escala solo para llenar el hueco bajo las letras sin salirse.

```json
{"tipo": "cascada", "desde": "@MIS", "ultima_en": "@FOTOS", "lineas": [["MIS", "FOTOS"]],
 "cartas": ["fotos/1.png", {"archivo": "fotos/2.png", "recorte": [0, 300, 1080, 1200]}]}
```

`recorte` [x0, y0, x1, y1] se queda solo con un trozo de la imagen. No hace falta que se lean todas las cartas: lo que impresiona es ver muchas cosas en poco tiempo.

### Fotos en banda con contador (`banda`)
Una foto en una franja horizontal sobre negro, como un encuadre de cine, con letras arriba y un contador abajo («1/3», «2/3»…). Cambia de foto en cada golpe y la nueva entra por franjas.

```json
{"tipo": "banda", "desde": "@TRES", "fotos": ["a.jpg", "b.jpg", "c.jpg"], "lineas": [["TRES"], ["CIUDADES"]], "contador": "{n}/10"}
```

### Foto partida en franjas (`foto`)
Una foto a pantalla completa con la parte de arriba fundida a negro para las letras. Con `franjas_de`, dos franjas de otra foto saltan de sitio en cada golpe. Pocas franjas: una foto clara y dos o tres cortes, no un mosaico.

### Texto detrás del sujeto (`detras`)
La foto, encima las letras y, encima de todo, la persona recortada: las letras quedan **detrás** de ella. Necesita una máscara (blanco donde está la persona) o un PNG con la persona ya recortada. Para hacerla automáticamente:

```bash
pip install "rembg[cli]"
rembg i mi-foto.jpg mi-foto-recortada.png
```

### Entrada por franjas (`"entrada": "franjas"`)
Se añade a cualquier plano: la imagen nueva llega en tres franjas horizontales, una por fotograma, en vez de un corte seco.

---

## Escenas de papel

Cuatro escenas completas con aspecto de **recortes de papel**: colores planos con grano, bordes rasgados, sombras cortas. Cada una hace **una sola acción grande** y su fondo **nunca se queda quieto**. Todo se mueve **por poses** (15 por segundo, cada pose dura dos fotogramas), como el stop-motion: a saltitos, no suave. Y lo que se coloca, una foto o un azulejo, **ya no se mueve**.

Por defecto usan una paleta propia (crema `#f1e9d6`, verde oliva `#6b7a3a`, naranja `#e0762b`, azul petróleo `#1f5c63` y mostaza `#d6a52a`), pero todos los colores se cambian en la configuración: pon los tuyos.

Los tiempos de dentro de cada escena («cae_en», «foto_en»…) se cuentan **desde que empieza la escena**, en segundos. Todas aceptan `titulo`: un rótulo de papel que se escribe letra a letra (con `titulo_en`, `titulo_y`, `titulo_alto`, `titulo_papel` y `titulo_tinta`).

### Tiras que corren (`tiras`)

![Tiras que corren](docs/escena-tiras.gif)

Una foto partida en **tiras verticales** que saltan arriba y abajo en cada golpe de la música, sobre un **fondo de rayas** que tiembla. Al final las rayas y las tiras **caen**, una a una, y **sube el agua** por capas hasta taparlo todo.

- **Cuándo usarla:** para abrir, o para presentar un sitio. Da energía sin tapar la foto.
- **Qué pide:** una foto vertical en la que se entienda lo importante aunque se parta en tiras (un paisaje, un edificio, una grada).
- **Cómo se configura:**

```json
{"tipo": "tiras", "desde": 0, "foto": "fotos/sitio.jpg", "titulo": "MI SITIO",
 "rayas": ["#6b7a3a", "#d6a52a"], "n_tiras": 9, "saltos": "golpes", "cae_en": 2.4,
 "agua": ["#9cc7c1", "#5c9e9b", "#357a7f", "#1f5c63"]}
```

`saltos` es `"golpes"` (los golpes de la música) o una lista de segundos. `agua` son las capas, de la primera a la última: **la escena acaba en el color de la última**.

### Anillos que giran (`anillos`)

![Anillos que giran](docs/escena-anillos.gif)

Anillos concéntricos, partidos en arcos, que **giran** cada uno a su velocidad y en sentido contrario al de al lado. Sobre un anillo va **un texto pintado** que gira con él, y en el **agujero del centro, la foto**. Nace de un punto y crece; al final, **una mancha de color** sale del centro y lo tapa todo.

- **Cuándo usarla:** para un momento hipnótico, centrado en una sola imagen.
- **Qué pide:** una foto que funcione recortada en círculo (lo importante, en el centro).
- **Cómo se configura:**

```json
{"tipo": "anillos", "desde": 3.6, "color_inicial": "anterior", "foto": "fotos/centro.jpg",
 "titulo": "VUELTAS", "texto_anillo": "GIRA Y GIRA", "colores": ["#e0762b", "#d6a52a", "#f1e9d6"], "fondo": "#1f5c63", "tapa": "#6b7a3a"}
```

Más opciones: `agujero` (tamaño del agujero: 0,33 es un tercio del ancho), `ancho_anillo` y `tapa_en`.

### Alejarse a un escenario (`escenario`)

![Alejarse a un escenario](docs/escena-escenario.gif)

La cámara empieza **pegada a un plano de color** y **se aleja**: aparece un fondo lleno de **objetos que ondean** (banderines, bufandas, hojas…). La foto **cae entera** en el centro y se queda quieta. Al final, un **estallido** de estrellas de colores crece desde la foto y lo tapa todo.

- **Cuándo usarla:** para pasar de una escena a otra «abriendo plano», o para poner una foto en su ambiente.
- **Qué pide:** una foto y, para el fondo, **recortes en PNG con transparencia** (objetos reales recortados con `rembg`, ver «Texto detrás del sujeto»). Sin recortes, dibuja banderines triangulares con los `colores` que le des. **Los recortes de verdad quedan mucho mejor que los dibujos**; el ejemplo usa dibujos solo porque no puede llevar fotos de nadie.
- **Cómo se configura:**

```json
{"tipo": "escenario", "desde": 7.0, "color_inicial": "anterior", "foto": "fotos/foto.jpg", "foto_en": 1.0,
 "objetos": ["recortes/bufanda.png", "recortes/banderin.png"],
 "estallido": {"colores": ["#f1e9d6", "#e0762b", "#1f5c63", "#d6a52a"]}}
```

Más opciones: `zoom` (de cuánto de cerca empieza; 6 por defecto), `alejar` (segundos que tarda), `separacion` y `tamano` de los objetos, `foto_tamano` y `foto_y`. El estallido acaba en **el último color de su lista**.

### Alicatar y dar la vuelta (`azulejos`)

![Alicatar y dar la vuelta](docs/escena-azulejos.gif)

Sobre un fondo de **rayos** que gira despacio, la foto en el centro y, alrededor, **azulejos que se colocan pieza a pieza**, de dentro hacia fuera. Después **todas las piezas se dan la vuelta en ola**, en diagonal, y por detrás son **otras imágenes**: un mosaico de cartas. Encima, un título grande.

- **Cuándo usarla:** para cerrar. Pasa de «uno» a «muchos»: una foto se convierte en una colección.
- **Qué pide:** la foto del centro, una o varias imágenes de azulejo (cuadradas) y las imágenes del mosaico (cuantas más, mejor; si faltan, se repiten).
- **Cómo se configura:**

```json
{"tipo": "azulejos", "desde": 10.5, "color_inicial": "anterior", "foto": "fotos/centro.jpg",
 "azulejos": ["material/azulejo-1.png"], "cartas": ["fotos/1.jpg", "fotos/2.jpg", "fotos/3.jpg"],
 "rayos": ["#d6a52a", "#f1e9d6"], "por_pieza": 0.12, "vuelta_en": 4.1, "titulo": "Y MUCHAS MÁS", "titulo_en": 5.2, "titulo_y": 0.5}
```

Más opciones: `rejilla` (columnas y filas: `[5, 7]`), `foto_celdas` (dónde va la foto en la rejilla: columna, fila, ancho y alto) y `ola` (el retraso de la vuelta entre una diagonal y la siguiente).

### Encadenar escenas: cada una nace de lo que deja la anterior

Las escenas no se cortan: **se pasan el testigo**. Cada una acaba en un color plano (el agua, la mancha, el estallido) y la siguiente **empieza en ese mismo color**. Las tiras caen al agua, y el agua es el fondo del que nacen los anillos. La mancha que tapa los anillos es el plano del que se aleja la cámara del escenario. El estallido acaba en el color del que salen los rayos de los azulejos.

Para encadenarlas, basta con poner en la escena siguiente:

```json
"color_inicial": "anterior"
```

y el programa toma el color del último fotograma de la escena de antes. Al montar, te dice cuánto cambia la imagen en cada empalme:

```
empalme   3.60s  tiras → anillos: cambia  0.1 %   (casi idéntico: empalme por continuidad)
```

Si en un empalme que debería ser invisible sale un número alto, hay un salto.

---

## Comprimir una escena (acelerar en vez de cortar)

![Cortar frente a comprimir](docs/comprimir.gif)

Una escena dura 6,8 s a su velocidad natural y solo tienes 5. **Si cortas**, lo que entraba animado en el trozo que tiras aparece **ya puesto, de golpe** (a la izquierda, los azulejos). **Si comprimes**, la escena entera se acelera **por trozos**: no se pierde ninguna entrada y, además, cada entrada cae **en un golpe de la música** (a la derecha).

Se añade a cualquier plano:

```json
"comprimir": {"dura": 6.8, "anclas": [[0.5, "golpe"], [4.1, "golpe"], [5.2, 14.0]]}
```

- `dura`: lo que dura la escena a su velocidad natural.
- `anclas`: pares `[segundo de la escena, momento del vídeo]`. El momento puede ser un número, `"@PALABRA"` o `"golpe"`: el golpe de la música más cercano al sitio donde caería ese instante si se repartiera por igual.
- Entre dos anclas, todo va a velocidad constante. Al montar, te dice la velocidad de cada trozo:

```
comprimida: azulejos en 10.50: 6.80 s naturales en 5.00 s (0.00-0.50s x1.91, 0.50-4.10s x1.60, 4.10-5.20s x1.11, 5.20-6.80s x1.07)
```

Pon anclas en los momentos en que **entra** algo: la foto, la primera pieza, la vuelta, el título. Si un trozo sale por debajo de x1, va más lento que al natural: mueve esa ancla.

---

## Música, voz y medidas

### La música (`musica`)
- `desde`: qué segundo del tema suena en el 0 del vídeo.
- `parones`: `[[inicio, fin], ...]`, silencio **de verdad** (la música se calla y solo queda la voz). Es lo que más pega.
- `vuelve_en`: `[[segundo_del_vídeo, segundo_del_tema], ...]`, para saltar a otra parte del tema (por ejemplo, que entre con el estribillo justo en una palabra).
- `golpe_final`: `{"en": 14.0, "golpe": 80.3, "cola": 2.0}`, un final marcado aunque el tema acabe en fundido: el golpe más fuerte del tema con una cola de sala que se apaga.

### Voces y sonidos (`voces`, `sonidos`)
- `voces`: `[{"archivo": "voz.m4a", "en": 0.0}]`. Todas las voces se igualan al mismo nivel, para que suenen como la misma persona en el mismo sitio, y **la música se aparta** mientras hablas (`apartar_db`, -9 por defecto) con rampas suaves de 100 ms al bajar y 250 ms al subir.
- `sonidos`: `[{"archivo": "silbato.wav", "en": "@YA", "db": -6}]`.

### Medir la música (`ritmo.medir`)
Antes de elegir tema, mídelo:

```bash
python -m ritmo.medir tema1.mp3 tema2.mp3
```

Te dice el tempo, cuánto pesa la batería, la energía segundo a segundo, si tiene parones y dónde está el último golpe fuerte. Un buen tema para esto tiene **forma**: un arranque suave, una entrada fuerte, algún parón y un final marcado. Uno plano, todo igual, hace que el vídeo se aplane.

### Sacar los tiempos de tu voz (`ritmo.palabras`)
Graba tu voz y saca el momento de cada palabra (funciona en tu ordenador, no sube nada a internet):

```bash
pip install faster-whisper
python -m ritmo.palabras mi-voz.m4a
```

Pega el resultado en `palabras` y **revísalo a mano**: Whisper suele adelantarse unas décimas. Si tu voz no empieza en el 0 del vídeo, añade `--desfase 1.8`.

---

## Música y sonidos: de dónde sacarlos

- **Sonidos** (silbatos, golpeos, público, aplausos): en [Freesound](https://freesound.org), filtra por licencia **Creative Commons 0**. CC0 es dominio público: puedes usarlo para lo que quieras. Aun así, apunta autor y enlace de cada uno.
- **Música**: en [Pixabay Music](https://pixabay.com/music/) la licencia permite usarla en tus vídeos, también comerciales, pero **no** redistribuir el archivo tal cual (por eso este repositorio no trae ningún tema). Fíjate en si la pista lleva **Content ID**: si lo lleva, YouTube puede ponerte una reclamación aunque tengas permiso.
- La batería del ejemplo está **sintetizada por código** (`ejemplos/crear_material.py`), así que no es de nadie.

## Lecciones aprendidas

Las reglas que salieron de hacer muchas versiones de un mismo vídeo están en [docs/LECCIONES.md](docs/LECCIONES.md). Las más importantes:

1. **Revisa en fijo antes de animar.** La hoja de fotogramas ahorra horas.
2. **Las letras, sobre negro o sobre una zona limpia,** grandes, con pocas palabras a la vez.
3. **Nada aparece de golpe y nada cambia de sitio sin moverse.** Para acortar, comprime; no cortes.
4. **Una acción grande por escena,** con el fondo siempre vivo y lo ya colocado, quieto.
5. **La música tiene que tener forma,** y los parones son de silencio de verdad.
6. **Mide, no adivines:** tiempos de voz, golpes, niveles.

---

## Derechos

**Cada uno es responsable de los derechos de sus fotos, su música, sus voces y sus tipografías.** Este repositorio te da las herramientas, no permiso sobre el material que metas en ellas. Antes de publicar:

- fotos de otras personas: con su permiso;
- música: con una licencia que permita su uso en vídeos (y fíjate en el Content ID);
- tipografías: comprueba que su licencia permite usarlas en vídeo.

## Licencia

El código es **MIT** (ver [LICENSE](LICENSE)): úsalo, cámbialo y compártelo. La tipografía incluida, **Archivo Black**, es de sus autores y va con su propia licencia libre (SIL Open Font License, en `fuentes/OFL.txt`).

---

**Si lo usas, menciónanos: queremos ver tus creaciones.** → @azofootball
