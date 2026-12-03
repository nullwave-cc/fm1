# manual de nullwave fm1

nullwave convierte el M-VAVE FM-1 en una groovebox de seis canales: catorce instrumentos, loops grabados desde las
teclas, escenas que cambias en vivo y canciones. ¿Es tu primera vez? Empieza con el
[inicio rápido](https://nullwave.cc/fm1/quick-start/).

- **Toca** un botón: sus páginas. **Sostenlo**: su capa (las teclas y KNOB 1–4 hacen el trabajo de ese botón).
- **SHIFT** es OCT− u OCT+ sostenido.
- **◆** marca lo que es propio de nullwave.

<!-- Para programas: una línea "press:" dice qué presionar, en orden ("A,B" juntos, "|" después), con los nombres que usan device.js y howto.json; "screen:" nombra lo que muestra la pantalla después. Los nombres de los controles y de las páginas van en inglés, tal como aparecen en el FM-1. -->

## ¿Cómo hago…?

### Tocar

#### Elegir un canal y su sonido

press: ALGORITHM | PRESETS
screen: PLAY_ANALOG

**ALGORITHM** elige uno de los seis canales, **PRESETS** su sonido: favoritos, los sonidos de cada motor y luego los
tuyos.

#### Cambiar el tempo

press: SELECT | GLO,KEYS
screen: PLAY_MAIN

Gira **SELECT** en la pantalla principal. Para marcarlo con el dedo: sostén **GLO** y toca **G5**.

#### Tocar en una tonalidad, sin notas equivocadas

press: SEL,KEYS | SEL | KNOB2 | KNOB3
screen: PLAY_CHORD

Sostén **SEL** y presiona una tecla: la tónica. Toca SEL: KNOB 2 la SCALE, KNOB 3 KEYS **SNAP** (sin notas
equivocadas) o **WHITE** (las teclas blancas tocan la escala, C4 la tónica).

#### Tocar acordes con un dedo

press: SEL | KNOB4 | KEYS
screen: PLAY_CHORD

Toca **SEL**, gira KNOB 4 CHORD a TRIAD, 7TH, 9TH, SUS4 o POWER. Cada tecla toca un acorde de la escala. Sostén una
tecla negra para darle color (CHORD+).

#### Cambiar de octava

press: OCT- | OCT+ | OCT-,OCT+

Toca **OCT−** u **OCT+**. Las dos juntas: octava 0.

#### Dejar notas sonando (un drone)

press: SHIFT,PLAY STOP | KEYS
screen: PLAY_ANALOG

**SHIFT + PLAY**: HOLD. Cada tecla que tocas se queda sonando; tócala otra vez para terminarla. SHIFT + PLAY otra vez:
todas se apagan.

#### Tocar un efecto en vivo (punch-in)

press: FX,KEYS
screen: LAYER_FX

Sostén **FX** y presiona teclas: 27 efectos (loops, stutter, tape stop, barridos …) mientras las sostienes. Se pueden
apilar.

#### Arpegiar un acorde

press: ARP | KNOB1 | KEYS
screen: PLAY_ANALOG

Toca **ARP**, gira KNOB 1 MODE a UP (o cualquiera de 14 modos) y sostén un acorde.

#### Repetir una nota (roll)

press: ARP,KEYS | ARP,KNOB1

Sostén **ARP** y sostén teclas: se repiten a la velocidad de ROLL (KNOB 1). Con OCT− sostenido: notas fantasma; con
OCT+: fuertes.

### Dar forma al sonido

#### Hacer que el sonido se mueva (un LFO)

press: LFO | KNOB1 | KNOB2 | KNOB3
screen: LFO_VIBRATO

Toca **LFO**, gira KNOB 1 PRESET: VIBRATO, TREMOLO, WOBBLE … KNOB 2 RATE qué tan rápido, KNOB 3 DEPTH qué tanto,
KNOB 4 DEST qué mueve.

#### Hacer que el filtro haga wobble al ritmo

press: LFO | KNOB1 | KNOB2
screen: LFO_WOBBLE

**LFO**, PRESET **WOBBLE**: el filtro se abre y se cierra cada corchea, a tempo. RATE 1/4 más lento, 1/16 más rápido.

#### Hacerlo más brillante u oscuro (el filtro)

press: EDIT | EDIT | KNOB1 | KNOB2
screen: PLAY_ANALOG

Toca **EDIT** dos veces para EDIT 2: KNOB 1 CUT (corte) más oscuro o brillante, KNOB 2 RES (resonancia) un pico, un
"wah".

#### Dar forma a cómo empiezan y terminan las notas

press: ENV | KNOB1 | KNOB4
screen: graph-env

Toca **ENV**: ATK, DEC, SUS, REL. Un ATK largo crece como un pad; un REL corto es un pluck.

#### Hacerlo más ancho (estéreo, unísono)

press: EDIT | KNOB1 | EDIT | KNOB2 | KNOB3
screen: EDIT_UNI

La página VOICE de EDIT: VCE **UNI** (tres voces por nota). VOICE 2: DETUNE las separa en afinación, SPRD en el
estéreo.

#### Desafinar o transponer un sonido

press: EDIT | KNOB1 | KNOB2 | KNOB3
screen: EDIT_PITCH

La página PITCH de EDIT: OCT (octavas), SEMI (semitonos), FINE (cents, ±50).

#### Ajustar un valor con precisión

press: OCT- | KNOB2 | KNOB3
screen: LFO_FINE

Sostén **OCT−** y gira una perilla: **FINE**, un décimo de paso por clic, con el valor exacto en su unidad.

#### Tocar más fuerte para un sonido más brillante (un mod slot)

press: LFO,SELECT | KNOB1 | KNOB2 | KNOB3
screen: LFO_SHAPE

Sostén **LFO** y gira **SELECT** hasta MOD 1: SRC VEL, DEST CUT, AMT 40.

#### Guardar un sonido que hice

press: SAVE | SELECT | KNOB1 | KNOB4
screen: SAVE_USER

Toca **SAVE**, SELECT hasta USER: KNOB 1 un espacio, KNOB 4 SAVE (gíralo dos veces).

#### Ponerle nombre a un canal

press: SHIFT,SAVE | KNOB1 | KNOB2 | SAVE
screen: NAME

**SHIFT + SAVE**: KNOB 1 el cursor, KNOB 2 la letra, KNOB 3 un nombre listo. SAVE lo guarda.

### Grabar y hacer loops

#### Grabar un loop

press: PLAY STOP | REC | KEYS | REC
screen: LOOP_MAIN

**PLAY**, luego **REC**, toca, **REC** otra vez. Cada vuelta suma (OVERDUB). QUANT (página REC) ajusta a los pasos.

#### Grabar desde el silencio

press: REC | KEYS | REC
screen: LOOP_MAIN

Detenido, toca **REC**: listo para grabar. FREE: la primera nota empieza, REC cierra el loop y fija el tempo. COUNT:
PLAY cuenta un compás antes.

#### Sumar o reemplazar

press: SHIFT,REC
screen: LOOP_MAIN

**SHIFT + REC**: OVERDUB (cada vuelta suma) o REPLACE (cada vuelta completa es la nueva toma).

#### Escribir pasos

press: SEQ,KEYS | SEQ,SELECT
screen: SEQ_DRUMS

Sostén **SEQ**: las teclas son los 16 pasos de un compás. SELECT elige el compás.

#### Grabar el movimiento de una perilla (un barrido de filtro)

press: PLAY STOP | SEQ,REC | EDIT | KNOB1 | REC
screen: LOOP_MAIN

Con un loop sonando, **SEQ + REC**: MOTION RECORD. Gira una perilla: el movimiento se repite en cada vuelta. Las notas
no cambian.

#### Deshacer o rehacer

press: EDIT,OCT- | EDIT,OCT+

**EDIT + OCT−** deshace, **EDIT + OCT+** rehace: grabaciones, borrados, notas borradas, movimientos de perillas.

#### Borrar un canal

press: EDIT,REC

**EDIT + REC** lo borra al instante (o sostén REC 2 s). Deshacer lo trae de vuelta.

#### Silenciar, solo y mezcla

press: GLO,KEYS | GLO,KNOB1
screen: LAYER_GLO

Sostén **GLO**: F4–D5 silencian los canales 1–6, las teclas negras F#4–F#5 los ponen en solo, KNOB 1–4 los niveles de
los canales 1–4.

#### Tocar un fill

press: GLO,KEYS
screen: LAYER_GLO

Sostén **GLO**: E4 un fill mientras lo sostienes, C4 un fill en el siguiente compás.

### Escenas y canciones

#### Lanzar una escena

press: SAVE,KEYS
screen: LAYER_SAVE

Sostén **SAVE** y presiona una tecla blanca: esa escena, al soltarla (sonando: en el punto de SCENE LAUNCH).

#### Guardar en una escena lo que suena

press: SAVE,KEYS
screen: LAYER_SAVE

Sostén **SAVE** y sostén una tecla blanca 1 s: `SCENE 3 STORED`.

#### Poner una canción en orden

press: SAVE | SELECT | KEYS
screen: SAVE_CHAIN

**SAVE**, SELECT hasta CHAIN, toca teclas de escena: `A1 A2 A2 A1 A3`. F#3 borra, G#3 deshace, A#3 fija END.

#### Grabar una canción tocándola

press: PLAY STOP | SAVE,KEYS | SAVE,KEYS
screen: SAVE_CHAIN

Sonando, **SAVE + A#**: SONG REC. Cada escena que lanzas se escribe en orden. PLAY la detiene.

#### Guardar la canción

press: SAVE | SAVE

Toca **SAVE** dos veces. AUTOSAVE también guarda 3 s después de detener.

### Ajustes y cuidado

#### Abrir SETTINGS

press: HOME
screen: SET_SCREEN

Sostén **HOME** (o SHIFT + GLO). SELECT cambia de página, HOME tocado el siguiente grupo, sostenido otra vez sale.

#### Cambiar la vista principal (PLAY o LOOP)

press: SHIFT,HOME
screen: LOOP_MAIN

**SHIFT + HOME**: PLAY (el sonido como onda) o LOOP (cuatro canales y sus pasos).

#### Ver el gráfico de una página

press: SHIFT,ENV
screen: graph-env

**SHIFT +** el botón de la página: su gráfico sí o no (ENV, FX, EDIT, ARP, SEL, LFO).

#### Proteger mis oídos

press: HOME | SELECT | KNOB4
screen: SET_SCREEN

SETTINGS → AUDIO, KNOB 4 HP SAFE: AUTO (con audífonos conectados), ON u OFF.

#### Restablecer los ajustes sin perder canciones

press: HOME

Sostén **HOME** al encender: `SETTINGS RESET` `SONGS KEPT`.

#### Empezar de cero (factory reset)

press: HOME | SELECT | KNOB1 | PLAY STOP
screen: FACTORY_RESET

SETTINGS → SYSTEM 2, gira KNOB 1 (RESET), sostén **PLAY** 3 s. Se borran todas las canciones y sonidos.

#### Reinstalar cuando la computadora no lo ve

press: REC
screen: UPDATE_MODE

Sostén **REC** al encender: modo de actualización. El instalador puede escribirlo de nuevo.

## Los botones
<!-- model -->

| Botón | Tocar | Sostener (capa) | SHIFT + botón | Con él |
|---|---|---|---|---|
| **FX** | FX, FILTER, SLICER, INSERT, INSERT 2, DELAY, REVERB | 27 punch-ins en las teclas; K1 FILT (filtro DJ master), K2 DUST, K3 DUCK, K4 el filtro del canal | **◆** gráfico | + OCT−: lanzamiento de reverb, + OCT+: de eco, + SELECT: fundido de punch-in |
| **SEL** | KEY, KEY 2 | Capa de tonalidad: una tecla la tónica; K1 CHORD, K2 SCALE, K3 KEYS, K4 TRANSPOSE | **◆** gráfico de la escala | + tecla: la tónica |
| **ENV** | ENV, ENV DEST, **◆** ENV 2, ENV 2 MORE | — | **◆** gráfico ADSR | — |
| **LFO** | LFO, **◆** LFO SHAPE, LFO 2, LFO 2 SHAPE | + SELECT: ADVANCED (LFO MORE, LFO 2 MORE, LFO VOICE, LFO 2 VOICE, LFO DEST, MOD 1 … MOD 8) | **◆** el dibujo del LFO sí / no | — |
| **EDIT** | EDIT 1, EDIT 2, las del motor, VOICE, VOICE 2, PITCH | Capa de borrar: K1 SHIFT, K2 LENGTH (×2 / ½), K3 TRANSPOSE | **◆** osciloscopio, gráfico del filtro | + tecla: borra esa nota. + teclas negras: OP1–OP6, PIT, GLO, MONO, POLY (un kit: silenciar carriles 1–8). + OCT−: deshacer, + OCT+: rehacer, + REC: borrar |
| **GLO** | GLOBAL, MASTER, TEXTURE, TEXTURE 2, DRUMS | Capa de mezcla: C4 fill en el siguiente compás, D4 MIDI LEARN, E4 fill, F4–D5 mutes, F#4–F#5 solos, G5 tap tempo; K1–K4 niveles | **◆** SETTINGS | — |
| **HOME** | MAIN (la vista principal). En SETTINGS: el siguiente grupo. Con una capa sostenida: la deja abierta | SETTINGS (otra vez: sale) | **◆** PLAY ↔ LOOP | — |
| **SAVE** | La página SONG; tocado otra vez, guarda. SELECT: PRESETS, USER, SONG, SCENE, CHAIN, TOOLS | Capa de escenas: las teclas blancas lanzan escenas (1 s: guardar); varias teclas encadenan; F# copiar; G# loop / canción; A# grabar canción | **◆** NAME | — |
| **ARP** | ARP, ARP 2 | Capa de roll: las teclas sostenidas se repiten a ROLL (K1); OCT− fantasma, OCT+ fuerte | **◆** gráfico | — |
| **SEQ** | PATTERN, NOTES (un sinte) o DRUMS (un kit), **◆** MOTION | Capa de pasos: las teclas son 16 pasos; SELECT el compás; K1 nota, K2 DIV, K3 swing, K4 compases. Sostén un paso: K1 NOTE, K2 VEL, K3 RATCH, K4 NUDGE | — | + REC: **◆** MOTION RECORD. Paso sostenido + OCT−: borra sus extras, + OCT+: condición de fill. Un kit, + tecla negra: el carril |
| **PLAY** | Arrancar / detener | — | **◆** HOLD (retener) | — |
| **REC** | Sonando: grabar (otra vez: parar). Detenido: preparar | 2 s: borrar el canal | **◆** REC MODE | EDIT + REC: borrar al instante |
| **OCT−** / **OCT+** | Octava abajo / arriba. Las dos: octava 0 | SHIFT | — | + una perilla: **◆** FINE |

> **Tiempos.** Un toque (menos de medio segundo, sin tocar nada más) actúa al soltar. Sostener actúa cuando llega su
> momento: una capa a los 0.35 s o en cuanto usas una tecla o perilla, SETTINGS a los 0.7 s, el borrado de REC a los 2 s.
> PLAY actúa al presionarlo. LOAD, SAVE, NEW, CLRSQ, INIT y ERASE preguntan una vez (`AGAIN: …`): gira otra vez antes de
> 1.5 s.

## Combinaciones con SHIFT
<!-- model -->

| Combinación | Hace |
|---|---|
| SHIFT + GLO | SETTINGS |
| SHIFT + HOME | **◆** la vista principal: PLAY ↔ LOOP |
| SHIFT + PLAY | **◆** HOLD: las teclas retienen sus notas |
| SHIFT + REC | REC MODE: OVERDUB ↔ REPLACE |
| SHIFT + SAVE | **◆** NAME del canal |
| SHIFT + ENV | el gráfico de la envolvente |
| SHIFT + LFO | el dibujo del LFO sí / no |
| SHIFT + FX | el gráfico de FILTER, SLICER, INSERT o DELAY |
| SHIFT + EDIT | el osciloscopio o el gráfico del filtro del motor |
| SHIFT + ARP | el gráfico de ARP |
| SHIFT + SEL | el gráfico de la escala |
| SHIFT + una perilla | **◆** FINE: un décimo de paso por clic |
| OCT− + OCT+ | octava 0 |

> Un gráfico se queda encendido o apagado para ese tipo de página. SETTINGS → SCREEN → GRAPHS fija con qué empieza cada
> página (OFF) y borra las elecciones por página.

## Las perillas
<!-- model -->

| Perilla | Hace |
|---|---|
| MASTER | el volumen |
| SELECT | pantalla principal: el tempo. Una página: las páginas de su botón. SETTINGS: sus páginas. Con FX sostenido: el fundido de punch-in |
| ALGORITHM | el canal, 1–6. Con un paso de SEQ sostenido: el parámetro a fijar |
| PRESETS | el sonido del canal. Con un paso de SEQ sostenido: el valor fijado |
| KNOB 1–4 | los cuatro valores del pie de pantalla; en SETTINGS, sus cuatro filas |

## La pantalla

| Vista | Muestra |
|---|---|
| **◆** PLAY | el sonido del canal como onda, en rojo la nota más nueva; el acorde (`Cm7`), las notas y la tonalidad (`C MINOR`) debajo. En rojo: por qué no suena |
| **◆** LOOP | cuatro canales: nombre, los 16 pasos del compás, nivel, **M**ute, **S**olo. KNOB 1–4: SWING, LEVEL, BARS, PAN |
| Barra superior | canción y escena (`A1`), compases, `>A3` una escena en espera, tempo, play, grabación, batería |
| Pie | canal y nombre, título de la página (mensajes por un momento), puntos de página, las cuatro perillas |

> MAIN muestra PLAY al encender (HOME VIEW). PLAY y REC cambian a LOOP mientras duran (AUTO LOOP); SHIFT + HOME mantiene
> la vista que elijas. Una capa sostenida muestra sus 16 teclas como mosaicos. Una perilla atenuada no hace nada con el
> sonido como está (un valor de EDIT sin uso, CUT y RES con FILTER OFF, DTUNE si VCE no es UNI, el AMT de un mod slot con
> su SRC en OFF …).

## Páginas

Lo que cada página de cada botón pone en KNOB 1–4.

### ENV y LFO

| Página | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| ENV | ATK | DEC | SUS | REL |
| ENV DEST | FLT | PIT | SHP | **◆** CURVE |
| **◆** ENV 2 | ATK | DEC | SUS | REL |
| **◆** ENV 2 MORE | CURVE | LOOP OFF / ON | | |
| LFO | PRESET (LFO PRESET) | RATE (LFO RATE) | DEPTH (LFO DEPTH) | DEST |
| **◆** LFO SHAPE | WAVE | SYNC | RETRIG | PHASE |
| LFO MORE | POL | FADE | DELAY | SLEW |
| LFO VOICE | VOICE | RANGE | | |
| LFO DEST | PIT | CUT | SHP | AMP |
| **◆** MOD 1, MOD 2, MOD 3, MOD 4, MOD 5, MOD 6, MOD 7, MOD 8 | SRC | DEST | AMT | VIA |

LFO 2, LFO 2 SHAPE, LFO 2 MORE y LFO 2 VOICE son iguales para el segundo LFO.

> ENV DEST mueve el corte, la afinación y la forma con la envolvente (−64..63). CURVE da forma al ataque: hacia arriba
> un inicio lento, hacia abajo uno rápido. ENV 2 es una segunda envolvente para los mod slots (MOD 1 viene listo como
> ENV 2 → CUT con AMT 0); LOOP ON la hace repetirse mientras la nota se sostiene. LFO DEST son las rutas propias del
> LFO 1, varias a la vez; el LFO 2 llega a sus destinos por los mod slots.

### Presets de LFO

| PRESET | Lo que oyes | Ajustes |
|---|---|---|
| VIBRATO | la afinación ondula | SINE, 5.5 Hz, PITCH |
| TREMOLO | el volumen pulsa | SINE, 6 Hz, AMP |
| WOBBLE | el filtro se abre y cierra al ritmo | SINE, 1/8 sincronizado, CUTOFF |
| SWEEP | el filtro sube y baja lento | TRI, 0.35 Hz, CUTOFF |
| AUTOPAN | el sonido va de izquierda a derecha | SINE, 0.5 Hz, PAN |
| S&H | el filtro salta a pasos al azar | S&H, 1/16 sincronizado, CUTOFF |
| DRIFT | cada nota se desvía, como un análogo viejo | DRIFT, por nota, PITCH |
| GATE | el volumen se corta a tempo | SQUARE, 1/16 sincronizado, AMP |
| CUSTOM | ajustado a mano | |

Un preset es un punto de partida: cambia cualquier cosa y muestra un `*` (WOBBLE*). La pantalla dibuja el LFO desde el
inicio de una nota, un punto rojo donde está ahora y, debajo, lo que mueve.

| Opción | Valores |
|---|---|
| WAVE | SINE, TRI, SAW, SQUARE, S&H (pasos al azar), S&G (al azar, deslizando), SAW DN, DRIFT |
| SYNC | OFF (RATE en Hz) o una duración de nota: 4/1 … 1/64, con puntillo (.), tresillo (T) |
| RETRIG | RETRIG (reinicia en cada nota), FREE (sigue corriendo), ONESHOT (un ciclo) |
| DEPTH | 0..63 (0: apagado) |
| DEST | PITCH, CUTOFF, SHAPE, AMP, PAN |
| POL | BI (arriba y abajo), UNI (solo arriba) |
| VOICE | MONO (uno para todas las notas), POLY (uno por nota) |
| FADE / DELAY | entra gradualmente tras una nota / espera antes de empezar |
| SLEW | redondea los bordes |
| PHASE | dónde empieza el ciclo una nota, en grados |
| RANGE | NORM (0.05–27 Hz), WIDE (0.01–200 Hz) |

### Mod slots

Cada slot suma SRC × AMT a DEST, escalado por VIA, encima de ENV DEST y LFO DEST.

| | Valores |
|---|---|
| SRC | OFF, ENV, ENV2, LFO, VEL, PRS (presión), RND, LFO2, MW (rueda de modulación), KEY (la nota) |
| DEST | OFF, CUT, PIT, SHP, AMP, PAN, LFO, LFO2, L1RT, L2RT, FINE, RES, DRIVE, DLY, REV, GLD, E1 … E8 (los valores EDIT del motor) |
| AMT | −64..63 |
| VIA | OFF, VEL, PRS, MW |

### FX

| Página | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| FX | DST (saturación) | CHO (chorus) | DLY (delay) | REV (reverb) |
| FILTER | FILT (izquierda pasa-bajos, derecha pasa-altos) | FILTER OFF, LP, HP, BP | CUT | RES |
| SLICER | SLCR OFF, GATE, STUT | PAT 1–16 | RATE | DEPTH |
| INSERT | INSRT SOFT, HARD, FOLD, FUZZ, CRUSH, PHASR, FLANG, CHOR | A | B | C |
| INSERT 2 | MIX | | | |
| DELAY | TIME | FDBK | TONE | LEVEL |
| REVERB | SIZE | DAMP | CRT | CDP |

> A, B, C de INSERT: en las saturaciones, drive, tono y nivel; en CRUSH, bits, frecuencia y pasa-bajos; en las
> modulaciones, velocidad, profundidad y realimentación.

### SEL, EDIT, ARP

| Página | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| KEY | ROOT | SCALE | KEYS OFF / SNAP / WHITE | CHORD |
| KEY 2 | TRANSP ±24 | STRUM ±60 ms | VLEAD | |
| EDIT 1, EDIT 2 | los cuatro del motor | | | |
| VOICE | VCE POLY / MONO / LEG / UNI | GLD (GLIDE) | GLMOD RATE / TIME | PRIO LAST / LOW / HIGH |
| VOICE 2 | ALLOC ROT / REUSE | DTUNE (DETUNE) | **◆** SPRD | MUTE |
| **◆** PITCH | OCT −3..3 | SEMI −12..12 | FINE ±50 cents | ENV |
| ARP | MODE | RATE 1/4 … 1/32 | OCT 1–4 | GATE |
| ARP 2 | SWG | PROB | HOLD | ORD NOTE / PLAY |

ANALOG agrega FILTER (TYPE, CUT, RES, KTR). FM6 agrega OPERATOR (OP, RATIO, FINE, LEVEL), OP ENV (OP, STAGE, RATE,
LEVEL), OPERATOR 2 (OP, MODE, DTUN, VEL). DRUM agrega LANES y LANES 2 (el nivel de cada carril).

ARP MODE: OFF, UP, DN, UPDN, RND, ORD, REPEAT, DNUP, UP+8, CONV, DIVG, PINKY, THUMB, WALK, CHORD.

> **MONO** y **LEG** recuerdan las notas sostenidas: suelta la más nueva y vuelve a sonar la anterior. PRIO elige qué
> nota sostenida suena (LAST, LOW, HIGH). MONO reinicia la envolvente; LEG (legato) solo mueve la afinación. **UNI**
> toca tres voces por nota, desafinadas por DTUNE; SPRD las pone a la izquierda, al centro y a la derecha. HOLD con MODE
> OFF retiene las teclas.

### SEQ, REC, GLO

| Página | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| PATTERN | BARS 1–8 | DIV 1/32 … 2 BAR | SWING | PATTERN 1–16 |
| NOTES (un sinte) | NOTE# | PITCH | MOVE | LENGTH |
| DRUMS (un kit) | LANE | STEP | HIT | VEL |
| **◆** MOTION | LANE (MOTION LANE) | ON (LANE ON) | GLIDE | CLEAR (CLEAR LANE) |
| REC (preparado) | MODE FREE / TEMPO | BARS 1 / 2 / 4 / 8 | START NOTE / COUNT | QUANT |
| GLOBAL | BPM | SWING | CLICK OFF / REC / ON | TUNE ±50 cents |
| MASTER | DUST | DUCK | FILT (filtro DJ) | ROLL |
| DRUMS (GLO) | LVL | REV | DLY | |
| TEXTURE | SRC OFF, VINYL, TAPE, RAIN, WIND, RADIO, ROOM | LEVEL | TONE | MOVE |
| TEXTURE 2 | RATE 1–16 compases | WHEN PLAY / ALWAYS | DUCK | |

### SAVE y NAME

| Página | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| PRESETS | SOUND | ENGINE | FAV | |
| USER | SLOT 1–64 | LOAD | ERASE | SAVE |
| SONG | SONG A–H | LOAD | SAVE | NEW |
| SCENE | SCENE | CHANNEL | PATTERN | SOUND |
| **◆** CHAIN | STEP | SCENE | BARS | REPEAT |
| TOOLS | CLRSQ | INIT | NEW | |
| **◆** NAME | CURSOR 1–8 | CHAR | NAME (DRUMS, BASS, KEYS, LEAD, PAD …) | CLEAR |

> NAME: hasta 8 caracteres (A–Z, 0–9, espacio, `- . / + # & !`). SAVE lo guarda, HOME lo deja como estaba. Los nombres
> son de la canción.

## SETTINGS

Sostén HOME (o SHIFT + GLO). Los ajustes se guardan solos.

| Grupo | KNOB 1 | KNOB 2 | KNOB 3 | KNOB 4 |
|---|---|---|---|---|
| SCREEN | THEME DARK / LIGHT | KNOB ACCEL | GRAPHS OFF / ON | |
| SCREEN 2 | HOME VIEW PLAY / LOOP | AUTO LOOP ON / OFF | | |
| LIGHTS | BUTTON LIGHTS OFF / LOW / HIGH | SCALE ON KEYS | | |
| AUDIO | SPEAKER LOWCUT | USB AUDIO MASTER / FULL | FILTER RESO | **◆** HP SAFE (HEADPHONE SAFE) AUTO / ON / OFF |
| AUDIO 2 | **◆** BASS (BASS LIFT) ON / OFF | | | |
| SEQ | STEP ADVANCE | DRUM PREVIEW | SCENE LAUNCH BAR / LOOP / NOW | REC MODE |
| SYSTEM | VERSION | AUTOSAVE | CPU | BATTERY |
| SYSTEM 2 | FACTORY RESET | EDITOR | STALL (STALLS) | PEAK (RENDER PEAK) |
| SYSTEM 3 | **◆** KEY READ COMP / BLANK | | | |
| MIDI 1/4 | CHANNEL 1 | CHANNEL 2 | CHANNEL 3 | CHANNEL 4 |
| MIDI 2/4 | CHANNEL 5 | CHANNEL 6 | MIDI IN | OTHER CH |
| MIDI 3/4 | MIDI OUT KEYS / SEQ | BEND RANGE 1–12 | DRUM MAP GM / 1-16 | FX CHANNEL |
| MIDI 4/4 | REMOTE | CLOCK OUT | SYNC INT / USB / TRS / BLE | |
| KEYS | VELOCITY −5..+5 | KEY LEARN | FIXED VEL | PRESSURE OFF / FILTER / VOLUME / BOTH |
| BLUETOOTH | BLUETOOTH | DEVICE | CONNECT | |

> BATTERY es una estimación a partir del voltaje, en pasos de 5 %, con un margen de unos 15 %; USB o CHARGING con
> corriente conectada. CPU muestra la carga del motor de sonido. STALL y PEAK cuentan los atascos desde el último
> reinicio (gira PEAK para borrarlos): envíalos con un reporte. KEY READ COMP mantiene encendidas las luces de una tecla
> sostenida mientras se lee; BLANK es la forma anterior. BASS LIFT (activado de fábrica)
> evita que las notas graves se pierdan. El oído oye una nota grave más baja que una aguda al mismo nivel, y el altavoz no
> puede tocar los tonos más bajos. En el altavoz añade los armónicos de la nota grave para que se oiga; con audífonos
> sube un poco los graves, más en la parte baja del teclado. Los sonidos que ya tienen muchos armónicos propios quedan
> casi igual.

## Instrumentos

| Motor | EDIT 1 | EDIT 2 | Sonidos |
|---|---|---|---|
| ANALOG | WAVE, DTN, MIX, NOIS | CUT, RES, DRV, KTR | SAW LEAD, SOFT PAD, SQR BASS, PWM STR, ACID, SINE KEY, RAVE, SUB BASS, PLUCK, BRASS, WIND, STRINGS |
| FM6 | ALG, FB, MLVL, MRAT | MEG, VMOD, DTUN, SLOT | TINE EP, BELL, FM BASS, BRASS, PAD, MARIMBA, ORGAN, PLUCK |
| PHASE | WAVE, WAVE2, DCW, ENV | DTN, LINE, SUB, FOLD | BRASS, ORGAN, STRING, RESO, BELL, WIRE |
| LOFI | CHIP, WAVE, DUTY, CRSH | SWP, VIB, ARP, TONE | PULSE LD, WAVE BASS, ARP 8BIT, WAVE LEAD, STEP LEAD |
| SAMPLE | SET, TUNE, BITS, LOOP | CUT, DRV | PIANO, FLUTE, SAX |
| VOICE | VOWL, VOWL2, TALK, SHIFT | BUZZ, BRTH, Q, RAND | CHOIR AAH, VOX LEAD, WOW BASS, WHISPER |
| TRIO | WAVE, INT2, INT3, DTN | MODE, CUT, RES, PW | FAT BASS, ARP LEAD, SYNC LEAD, RING BELL, CHIP CHOIR |
| WHEEL | REG, SUB, BODY, TOP | PERC, CLICK, DRV, ROTR | FULL ORGAN, JAZZ PERC, GOSPEL, SOFT FLUTE, ROCK DRIVE |
| GRAIN | SRC, POS, SIZE, DENS | PTCH, SPRD, RAND, TONE | CLOUD PAD, GLITCH, FROZEN, SHIMMER |
| PHYS | MODEL, STRC, BRIT, DAMP | POS, ACC, BOW, EXC | BELL TREE, MARIMBA, PLUCK, BOWED METAL, KALIMBA, HAND DRUM, TOMS, DRONE STRING, HARP |
| NOISE | MODE, COLR, FREQ, RES | TRK, DENS, DRFT, CRSH | WIND, RAIN, ARCADE, METAL |
| SLICE | SRC, SLCS, TUNE, LEN | RVRS, TONE, DRV, CRSH | CHOP, STUTTER |
| DRUM | KIT, TUNE, DECAY, TONE | DRIVE, CRUSH, ACCENT, LEVEL | DRUM KIT (STD), DEEP KIT, TIGHT KIT, PERC KIT |
| **◆** SUPER | WAVE, DTN, MIX, SHAPE | CUT, RES, DRIFT, SUB | SUPERSAW, HOOVER, SQR PAD, PWM PAD, SYNC LEAD, MORPH KEYS, TRI BASS |

Una canción nueva empieza con:

| Canal | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Motor, sonido | ANALOG, SAW LEAD | FM6, TINE EP | SAMPLE, PIANO | WHEEL, FULL ORGAN | PHASE, BRASS | DRUM, DRUM KIT (llamado DRUMS) |

**Voces.** Hasta 6 notas por canal (FM6, SUPER, VOICE 4; SAMPLE, GRAIN, PHYS 3; MONO y LEG 1), 8 en total (los golpes de DRUM y SLICE aparte). Una nota
de más toma el lugar de la más vieja, nunca el de una que sostienes.

**Teclas de DRUM** (cualquier octava; F3–B3 como F4–B4):

| Tecla | C4 | C#4 | D4 | D#4 | E4 | F#4 | G#4 | A#4 | F4 G4 A4 B4 C5 D5 | C#5 D#5 E5… |
|---|---|---|---|---|---|---|---|---|---|---|
| Toca | KICK | RIM | SNARE | CLAP | SNARE | HATCL | HATCL (pedal) | HATOP | TOM, de grave a agudo | BELL (platillos) |

> Los ocho carriles de DRUM: KICK (MIDI 36), SNARE (38), CLAP (39), HATCL (42), HATOP (46), TOM (45), RIM (37), BELL
> (56). El hi-hat cerrado corta al abierto. KIT: STD, 80, 10, 66, 55, 77, DEEP, TIGHT, PERC (o program change 0–8). EDIT
> + teclas negras 1–8 silencian carriles. SLICE pone un fragmento en cada tecla desde F3. SLOT de FM6: F1–F8 (de fábrica),
> OWN (editado, o una voz DX7 por SysEx), B1–B32 (un banco DX7 enviado por SysEx). WAVE de SUPER: SAW, SQR, TRI en pilas
> de siete; PULSE, SYNC, MORPH.

## Tonalidades, escalas y acordes
<!-- model -->

| Hacer | Cómo |
|---|---|
| Fijar la tónica | sostén SEL + una tecla |
| Elegir una escala | SEL, KNOB 2 |
| Modo de KEYS | SEL, KNOB 3 |
| Acordes con una tecla | SEL, KNOB 4 CHORD |
| Cambiar un acorde al tocar | CHORD activo, sostén teclas negras |
| Transponer la canción | SEL, SEL, KNOB 1 TRANSP |

16 escalas: CHROM, MAJOR, MINOR, DORIAN, PHRYG, LYDIAN, MIXO, LOCR, HARM, MELOD, PENT, MPENT, BLUES, WHOLE, HIRAJ, DIM.

| KEYS | Las teclas |
|---|---|
| OFF | cada tecla su propia nota; la escala solo se ilumina |
| SNAP | una tecla fuera de la escala toca la nota de la escala de abajo |
| WHITE | las teclas blancas recorren la escala, C4 la tónica |

| CHORD+ (tecla negra sostenida) | El acorde |
|---|---|
| F# | mayor ↔ menor |
| G# | agrega la 7ª |
| A# | sus4 |
| C# | agrega la 9ª |
| D# | una inversión |

**Pruébalo.** Sostén SEL, presiona C. Toca SEL: SCALE MINOR, KEYS WHITE, CHORD TRIAD. Presiona C4, A4, E4, B4: Cm, A♭,
E♭, B♭, un dedo cada uno. Sostén G# con C4: Cm7.

> STRUM toca las notas de un acorde por separado (+ hacia arriba, − hacia abajo, hasta 60 ms). VLEAD mantiene cada
> acorde cerca del anterior. TRANSP mueve la canción ±24 semitonos, nunca la batería. Cambiar el acorde, la escala, la
> tónica o la octava termina las notas sostenidas. Los acordes se nombran mientras los sostienes (tríadas, sextas,
> séptimas, 9, 11, 13, acordes con bajo como `C/E`), escritos en la tonalidad de la canción.

## Efectos en vivo
<!-- model -->

Sostén FX y presiona teclas. Duran mientras los sostienes y se apilan.

| Tecla blanca | Efecto | Tecla negra | Efecto |
|---|---|---|---|
| F3 | LOOP 1/4 | F#3 | KILL LOW |
| G3 | LOOP 1/8 | G#3 | KILL MID |
| A3 | LOOP 1/16 | A#3 | KILL HIGH |
| B3 | LOOP 1/32 | C#4 | REWIND |
| C4 | STUTTER | D#4 | OCT UP |
| D4 | REVERSE | F#4 | FLANGER |
| E4 | TAPE STOP | G#4 | AUTO-PAN |
| F4 | HALF | A#4 | FREEZE |
| G4 | LP SWEEP | C#5 | LOOP 8T |
| A4 | HP SWEEP | D#5 | MONO |
| B4 | PHONE | F#5 | FADE OUT |
| C5 | CRUSH | | |
| D5 | ALIAS | | |
| E5 | GATE | | |
| F5 | ECHO | | |
| G5 | WOBBLE | | |

## Secuenciador y movimiento

- **REC MODE:** OVERDUB suma cada vuelta; REPLACE hace de cada vuelta completa la nueva toma (cortada antes:
  `KEPT LAST TAKE`).
- **Pasos:** sostén SEQ, presiona teclas. **Locks:** sostén un paso, ALGORITHM elige el parámetro, PRESETS lo fija.
- **Fills:** GLO + E4 (ahora) o C4 (siguiente compás). Los pasos marcados FILL ONLY suenan solo entonces, NO FILL nunca
  entonces.
- **◆ Drones:** una nota sostenida todo el loop mientras grabas se queda sonando como DRONE hasta detener o borrar.
- **◆ Movimiento:** movimientos de perillas grabados con el patrón, que vuelven deslizándose en cada vuelta. Hasta
  cuatro parámetros por patrón.
- **Deshacer / borrar:** EDIT + OCT− / EDIT + REC, REC sostenido 2 s, o SAVE → TOOLS → CLRSQ.

> Los puntos de movimiento comparten con las notas los 128 eventos del patrón; un patrón lleno dice `PATTERN FULL`. Una
> segunda vuelta cambia solo lo que vuelves a mover. Girar una perilla mientras suena su movimiento lo toma por un
> segundo. En la página MOTION de SEQ: LANE elige un movimiento, ON lo silencia, GLIDE OFF sostiene cada punto, CLEAR
> (gira dos veces) lo borra. Para un LFO de drone lento: RATE 0 es 0.05 Hz; con RANGE WIDE, 0.01 Hz.

## Escenas y canciones

- 16 escenas por canción, una por tecla blanca: el patrón de cada canal, mutes, solos, niveles (y con SOUND activo, los
  sonidos).
- SAVE + tecla lanza (detenido: al instante; sonando: en SCENE LAUNCH, BAR, LOOP o NOW). Sostenida 1 s: guarda.
- SAVE + varias teclas: una cadena rápida. SAVE + F#, luego una tecla: copiar. SAVE + G#: loop ↔ canción.
- **◆** SAVE → CHAIN escribe el orden de la canción; SAVE + A# lo graba mientras lanzas escenas.
- Ocho canciones, A–H, de 32 KB cada una. Mientras suena una canción, el título de LOOP dice dónde va (`SONG 3/5 A2`).

## MIDI

Los canales 1–6 en los canales MIDI 1–6 (SETTINGS → MIDI). Una computadora lo muestra como **FM-1** by nullwave
por USB, y **nullwave FM-1** con cuatro caracteres por Bluetooth (nullwave FM-1 A1B2).

| Entrada | Hace |
|---|---|
| Notas, bend, aftertouch polifónico | tocan el canal |
| CC 1 | rueda de modulación (un vibrato, salvo que un slot use MW) |
| CC 5 / 7, 11 / 10 | GLIDE / nivel / PAN |
| CC 71 / 72 / 73 / 74 / 75 | RES / REL / ATK / CUT / DEC |
| CC 91 / 93 / 94 | REV / CHO / DLY |
| CC 64 / 121 | sustain / reinicio |
| Program change | el preset del motor (DRUM: 0–8 el kit) |
| CC 102–115 | REMOTE: presionan los botones |
| Notas 36–62 en FX CHANNEL | los punch-ins |

**MIDI LEARN:** GLO + D4, gira una perilla, envía un CC (se guardan 8). **Reloj:** SYNC sigue USB, TRS o BLE; CLOCK
OUT lo envía por USB. Si se pierde el reloj, se mantiene el tempo.

## La página del editor

Con el [editor de nullwave](https://nullwave.cc/fm1/editor/) abierto y el FM-1 por USB, el FM-1 abre su página
**EDITOR**: el editor elige qué controlan KNOB 1–4.

| Control | En la página EDITOR |
|---|---|
| KNOB 1–4 | los cuatro parámetros |
| SELECT | los cuatro siguientes, luego la siguiente página del editor |
| ALGORITHM | el canal |
| PRESETS | el sonido siguiente o anterior del editor |
| SAVE | el editor guarda; SAVE + una tecla de escena la lanza |
| HOME | sale de la página |

> SETTINGS → SYSTEM 2 → EDITOR la abre desde el FM-1. El editor también ve y cambia el transporte, el tempo, las
> escenas, mutes y solos, el orden de la canción, las notas, los presets, SEL KEY y los ajustes de MIDI y reloj; las reglas del FM-1
> se siguen cumpliendo.

## Guardar y respaldar

- **Canciones:** SAVE dos veces. SAVE → SONG: LOAD, SAVE, NEW (cada uno girado dos veces). El FM-1 abre la última
  canción que usaste.
- **AUTOSAVE** (activo): guarda 3 s después de detener, cuando ya no suena nada.
- **Sonidos:** SAVE → USER, 64 espacios con sus nombres, cada ajuste del sonido guardado (su modulación, los dos LFO, su patch FM6). El respaldo del editor tiene los 64 y los devuelve. Un sonido enviado desde un pack de sonidos guarda el nombre del pack: PLAY lo muestra después del nombre del sonido (CARAVAN OCHRE), y SAVE → USER y PRESETS lo dicen al llegar a él. FAV pone un sonido al principio de PRESETS.
- **Respaldo:** "Download a backup" en el instalador guarda canciones, sonidos, el banco FM6 y los ajustes.
  `SONG FULL`: la canción es demasiado grande para su espacio.

## Instalar y volver al firmware original
<!-- model -->

Primero haz un respaldo con [M-Flasher](https://github.com/jvitkauskas/m-flasher). Luego abre el
[instalador](https://nullwave.cc/fm1/installer/) en Chrome o Edge, conecta el FM-1 por USB y síguelo. La pantalla
crema UPDATING del propio FM-1 es normal. Las versiones nuevas se instalan encima; canciones y ajustes se conservan.

| Al encender, sostén | Hace |
|---|---|
| REC | modo de actualización: el instalador puede escribirlo de nuevo |
| HOME | ajustes como nuevos (`SETTINGS RESET` `SONGS KEPT`) |
| PLAY | el menú del bootloader de recuperación, si lo instalaste |

| Para | Haz |
|---|---|
| Volver al firmware de M-VAVE | "Back to the stock firmware" en el instalador, o M-UPGRADE |
| Tener exactamente lo que tenías | restaura el respaldo de M-Flasher |
| Empezar de cero | FACTORY RESET: SETTINGS → SYSTEM 2, KNOB 1, sostén PLAY 3 s; o "Reset to factory" en el instalador |

> Desde una terminal: `python3 -m pip install --user mido python-rtmidi` y luego `python3 base/tools/fm1_install.py
> nullwave.fwsc`. FACTORY RESET borra canciones, sonidos de usuario, el banco FM6 y los ajustes; nullwave, la
> calibración, los emparejamientos Bluetooth y el actualizador se conservan. Tras dos arranques fallidos, nullwave abre
> un modo seguro donde el USB sigue funcionando.
> [docs/INSTALL.md](https://github.com/nullwave-cc/fm1/blob/main/docs/INSTALL.md) tiene todos los pasos (en inglés).

## Atajos
<!-- model -->

| Hacer | Cómo |
|---|---|
| Canal / sonido | ALGORITHM / PRESETS |
| Tempo / tap tempo | SELECT / GLO + G5 |
| Tocar, grabar | PLAY, REC |
| Sumar ↔ reemplazar | SHIFT + REC |
| Borrar el canal | EDIT + REC |
| Deshacer / rehacer | EDIT + OCT− / EDIT + OCT+ |
| Pasos / su compás | sostén SEQ / SEQ + SELECT |
| Fijar un paso | SEQ, sostén un paso: ALGORITHM, PRESETS |
| Condición de fill | SEQ, sostén un paso + OCT+ |
| Fill ahora / siguiente compás | GLO + E4 / GLO + C4 |
| Mute / solo | GLO + F4–D5 / GLO + F#4–F#5 |
| Escena: lanzar / guardar / copiar | SAVE + tecla / sostenida 1 s / SAVE + F# |
| Loop ↔ canción / grabar canción | SAVE + G# / SAVE + A# |
| Punch-ins / lanzamientos | sostén FX + teclas / FX + OCT− u OCT+ |
| Rolls | sostén ARP + teclas |
| Tónica | SEL + tecla |
| Silenciar un carril de batería | EDIT + teclas negras 1–8 |
| Operador FM6 / silenciarlo | EDIT + OP1–OP6 / sostenido 0.5 s |
| Página PITCH, glide, mono, poly | EDIT + PIT, GLO, MONO, POLY |
| Dejar una capa abierta | sostén su botón + toca HOME |
| MIDI LEARN | GLO + D4 |
| Guardar la canción | SAVE, SAVE |
| Nombrar un canal | SHIFT + SAVE |
| Retener notas | SHIFT + PLAY |

## Problemas y soluciones
<!-- faq -->

### No suena

La pantalla dice por qué en rojo: `MUTED` o `SOLO ELSEWHERE` (sostén GLO, corrige los mutes), `LEVEL 0` (LOOP,
KNOB 2), `MASTER FILTER` (sostén FX, KNOB 1 al centro), `OPS MUTED` (FM6: EDIT + teclas negras), `TOO LOW` / `TOO HIGH`
(OCT− + OCT+, TRANS a 0). `TAP SEL TO PLAY`: una capa quedó abierta, toca su botón. Con audífonos conectados, la bocina
se silencia. Si sigue sin sonar: sostén HOME al encender.

### Las teclas tocan notas equivocadas

Revisa la octava (OCT− + OCT+), KEYS y CHORD en SEL, y TRANSP.

### Una grabación queda adelantada o atrasada

Activa QUANT (la página REC) o mueve los pasos con NUDGE.

### Una escena no cambia

SCENE LAUNCH (SETTINGS → SEQ) en LOOP espera al patrón más largo. Prueba BAR o NOW.

### El tempo no cambia

SYNC sigue un reloj externo (SETTINGS → MIDI). Ponlo en INT.

### `VOICE LIMIT` o `CPU OVERLOAD`

Los canales comparten un presupuesto; la voz más baja o la más vieja se desvanece en lugar de que el sonido se corte.
Sostén menos notas, usa un motor más ligero que FM6 o SUPER, o acorta los releases. SETTINGS → SYSTEM → CPU muestra la
carga.

> El FM-1 mide cada bloque de sonido y deja libre un tercio de su tiempo. Una voz de FM6 o SUPER cuesta como diez de
> ANALOG. Nunca desvanece las últimas voces: una carga alta con pocas notas es de los efectos.

### Algunos sonidos suenan más fuerte que otros

Los sonidos de fábrica están igualados en sonoridad (unos −19 LUFS con MASTER a la mitad). Un sonido que cambias mucho
puede desviarse: usa el nivel del canal. Un sonido del editor o de un pack trae su TRIM.

### Proteger tus oídos

Un limitador mantiene la salida bajo −1 dBFS. Un sonido nuevo nunca entra de golpe: se contiene 3 s cerca de lo que
acabas de oír. **HEADPHONE SAFE** (SETTINGS → AUDIO, HP SAFE AUTO) baja el techo a −6 dBFS y la sonoridad a unos
−16 LUFS cuando hay audífonos conectados.

### La luz de un botón baja mientras sostengo una tecla

Las teclas se leen a través de las columnas de luces. KEY READ COMP (SETTINGS → SYSTEM 3) las mantiene encendidas; si
la velocidad se siente rara, prueba BLANK.

### Una computadora muestra un nombre viejo del FM-1

macOS: Configuración de Audio MIDI → Ventana → Mostrar estudio MIDI, borra el dispositivo en gris y vuelve a
conectarlo.

### Un ajuste no se queda

Los ajustes se guardan cuando el FM-1 está en silencio: deja dos segundos sin sonido antes de apagarlo.

### El sonido se entrecorta

SETTINGS → SYSTEM 2: STALL y PEAK cuentan lo que pasó. Envía esos números con un reporte.

### Algo anda muy mal

Sostén REC al encender y reinstala, o vuelve al firmware original (Instalar y volver al firmware original).

## Glosario

| Término | Significa |
|---|---|
| ADSR | ataque, decaimiento, sostenido y liberación de una envolvente (ATK, DEC, SUS, REL) |
| AMP | el volumen |
| Corte (cutoff, CUT) | donde el filtro empieza a quitar la parte brillante |
| Resonancia (RES) | un pico en el corte |
| DEPTH, AMOUNT (AMT) | cuánto mueve algo una modulación |
| DEST | lo que mueve una modulación |
| Desafinación (DTN, DETUNE) | voces un poco desafinadas entre sí, para un sonido más gordo |
| Envolvente (ENV) | una forma a lo largo de una nota |
| FINE | un valor movido un décimo de paso |
| Glide (portamento) | la afinación que se desliza entre notas |
| LFO | oscilador de baja frecuencia: un movimiento lento que se repite |
| Legato (LEG) | una nota nueva solo mueve la afinación; retrigger (MONO) reinicia la envolvente |
| Limitador, techo | lo que mantiene la salida bajo su nivel máximo |
| Sonoridad, LUFS | qué tan fuerte suena algo al oído; 1 LU es 1 dB |
| Mod slot | una fuente conectada a un destino por una cantidad |
| Motion | movimientos de perillas grabados en un patrón |
| Prioridad de nota (PRIO) | qué nota sostenida toca un sonido mono |
| Oscilador (OSC) | el generador de tono; su WAVE da el color |
| POL BI / UNI | una modulación en ambos sentidos, o solo hacia arriba |
| RETRIG (key sync) | el LFO que se reinicia en cada nota |
| S&H | sample and hold: un valor al azar en cada paso |
| Slew | un deslizamiento que redondea los saltos |
| Spread (SPRD) | voces repartidas en el estéreo |
| Sync | un LFO fijado a una duración de nota; con puntillo ×1.5, tresillo ×⅔ |
| Unísono (UNI) | varias voces por nota, desafinadas y repartidas |
| Zipper noise | escalones que se oyen cuando un valor salta; el FM-1 desliza el corte, la resonancia y el paneo |

## Todavía no

Samples propios, más kits, ligaduras y slides en los pasos.
