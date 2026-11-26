# Lecciones aprendidas

Salieron de hacer muchas versiones de un mismo vídeo vertical, cada una corrigiendo la anterior. Están escritas como reglas para no repetir los mismos errores.

## Antes de animar

- **Revisa en fijo primero.** Saca una hoja con los fotogramas clave y mírala antes de renderizar. Si algo no se lee o está recargado, se arregla ahí, en segundos, no tras diez minutos de render.
- **Después de renderizar, revisa un fotograma cada medio segundo.** Y en las transiciones, todos los fotogramas, uno a uno: los saltos de un solo fotograma no se ven a simple vista y luego se ven en el móvil.
- **Copia lo que ya funciona** antes de reinventarlo. Si una pieza estaba aprobada, se reutiliza tal cual.

## Las letras

- **Siempre sobre negro o sobre una zona oscura y limpia.** Grandes, con pocas palabras a la vez, y que nada les pase por delante (salvo que eso sea justo el efecto, como el texto detrás del sujeto).
- **Cada palabra entra cuando se dice,** ya en su sitio final. Que nada se recoloque cuando entra la siguiente.
- **Un cartel que se arma gana a una palabra que borra la anterior.** Una sola palabra por pantalla deja la pantalla huérfana; un cartel que crece se lee como una frase.
- **Mezcla tamaños:** la cifra enorme y lo demás encajado alrededor.
- **Mide la tinta, no la caja de la letra.** Las tildes, la «¿» y las colas de la Q y la J se salen de la altura de la mayúscula; si no se cuentan, las líneas se pisan.
- **Si cambias una palabra por otra más corta, conserva su tamaño,** o se moverá todo lo de alrededor.

## El montaje

- **Los cortes, en los golpes de la música; las palabras, al ritmo de la voz.** Son dos capas distintas y las dos importan.
- **Una acción grande por escena,** y cada escena nace de lo que deja la anterior.
- **Nada aparece de golpe y nada cambia de sitio sin moverse.** Si un elemento salta de posición en un solo fotograma, se nota aunque nadie sepa decir qué ha pasado.
- **Para acortar una animación, comprime el tiempo; no la cortes.** Al cortar, los elementos que entraban animados aparecen ya puestos, de golpe. Acelerando, conservan su entrada.
- **Un corte por continuidad tiene que coincidir al píxel:** el último fotograma de una escena y el primero de la siguiente, con el mismo encuadre.
- **Con muchas cosas en poco tiempo, no hace falta que se lea cada una:** lo que se ve es la cantidad. Quien quiera, le da a pausa.
- **El tramo final necesita aire:** el último cartel tiene que quedarse al menos un segundo largo, con el final de la música.

## Las escenas

- **Storyboard en fijo antes de animar.** Saca un fotograma por cada momento de la escena y míralos juntos. Si la escena no se entiende en cinco imágenes quietas, tampoco se entenderá en movimiento.
- **Una acción grande por escena.** Las tiras caen, los anillos giran, la cámara se aleja, las piezas se dan la vuelta. Dos acciones grandes a la vez se anulan.
- **El fondo siempre vive.** Unas rayas que tiemblan, unos anillos que giran, unos objetos que ondean: con el fondo quieto, toda la escena parece una foto pegada.
- **Las fotos, una vez colocadas, se quedan quietas.** Lo que se mueve es el mundo alrededor. Una foto que flota o tiembla no se lee y cansa.
- **Movimiento por poses, no suave.** Con recortes de papel, el movimiento a saltitos (una pose cada dos fotogramas) es lo que hace creíble que está hecho a mano. Suave parece de ordenador.
- **Recortes reales mejor que dibujos.** Un objeto de verdad recortado (una bufanda, una entrada, una hoja) da textura y verdad; uno dibujado por código parece un ejemplo.
- **Cada escena nace de lo que deja la anterior.** Acaba en un color plano, y la siguiente empieza en ese color. El corte no se ve porque no hay corte.
- **Tras el último texto de una escena, medio segundo de respiro como mucho,** y se pasa a la siguiente. Más se hace largo. La excepción es el final del vídeo, que sí necesita aire.

## La música y el sonido

- **Busca música con forma:** arranque suave, entrada fuerte, algún parón y un final marcado. Mide varios temas antes de elegir (`python -m ritmo.medir`).
- **Un parón es silencio de verdad,** no bajar el volumen. Es el momento que más pega.
- **Si el tema acaba en fundido, fabrica el final:** medio compás de silencio, el golpe más fuerte y una cola que se apague dentro del vídeo.
- **La música se aparta de la voz con rampas suaves** (unos 100 ms al bajar y 250 ms al subir), no con cortes. Empieza bajándola poco y sube solo si la voz no se entiende.
- **Iguala todas las voces** midiendo solo donde se habla, para que suenen como la misma persona en el mismo sitio.
- **Corta la voz con margen:** 30–50 ms antes y después de cada palabra, y con fundidos. Los cortes medidos a ojo suelen comerse el final de la palabra.
- **Una voz que llega sobre su rótulo** (el nombre dicho justo cuando aparece escrito) se integra; pegada en cualquier otro momento, parece encima.

## Medir

- **Mide, no adivines:** el tempo, los golpes, los niveles, el momento de cada palabra. Y cuando no puedas oír o ver algo, dilo: «medido» no es lo mismo que «escuchado».
- **Comprueba lo que entregas en el formato final,** no en el borrador: el vídeo ya codificado, con su sonido, a su tamaño.

## Licencias

- **Música:** que permita usarla en vídeos y, si vas a YouTube, que no lleve Content ID.
- **Sonidos:** CC0 es lo más limpio. Apunta autor y enlace de todo lo que uses.
- **Fotos de otras personas:** con su permiso.
- **Lo que no tenga la licencia comprobada, no se usa.**
