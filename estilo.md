# Estilo de edición — aftermovies

Fuente: análisis del reel de referencia `UOPAFIESTA.mp4` (28,8 s, 123 BPM) y correcciones a mano sobre
"UOPA Aftermovie v1" (proyecto Resolve `uopafiestafffds`, 2026-11-26). Cada aprendizaje nuevo se agrega
abajo con fecha; no se borra lo anterior. Si algo nuevo contradice lo de acá, **preguntar antes de cambiarlo**.

## Ritmo
- Corte sobre el beat (±4 cuadros); algunos apenas después del golpe (+0,2 s) para empujarlo.
- Unidad de corte ≈ 0,6 s. Por eso a 92 BPM es 1 beat; a 123 BPM, 1–1,5 beats; a 170 BPM, 2 beats.
- Ráfagas de 4–6 tomas de 1 unidad (o media) que cierran con una toma larga de 3–4 unidades para respirar.
- La toma más rápida (media unidad, unos 8 cuadros) se reserva para el arranque del drop.
- **Los cortes no se salen de la grilla:** si una toma se acorta, la siguiente se alarga para compensar. Nunca se usa ripple
  que corra el resto. **V1 termina exactamente con el tema.**
- **Excepción, cola de audio (confirmada, UOPA Tarde 2026-11-26):** cuando el editor fija el tramo, el tema puede seguir
  ~0,5 s (12 cuadros) después del último plano, a propósito. Los cortes de V1 no se corren.

## Estructura estándar · fiestas con bandas y DJs (confirmada 2026-11-26)
Si el evento tiene bandas y DJs, **esta estructura manda** sobre la de subida/hueco/drop de abajo:
1. **Apertura DJs:** unos 2 s, 4–5 tomas de 1 beat.
2. **Bandas:** dos bandas distintas, 1–2 tomas por banda (se pueden intercalar), prioridad a los cantantes principales.
3. **Bloque DJs:** de general a detalle, priorizando acciones a cámara y las DJs juntas. Termina en una **mini escena de cabina**
   (mano que va a la consola → detalle de la mano en la consola).
4. **Flexeo de público:** gente bailando con las DJs de fondo, caras, giros, bien enfocado, en los golpes fuertes.
- **Todos los cortes al beat**, y los de los bloques en los golpes fuertes.
- **Tramo del tema:** si el editor deja un timeline con solo el tramo, se usa ese audio exacto (sin buscar drop, sin hueco ni riser).
- Marcadores de color por bloque: Apertura rosa · Bandas amarillo · DJs violeta · Cabina cian · Público verde.
- **Barridos propios:** los barridos de las tomas fuente **no se descartan**. Son la transición entre planos del mismo tipo
  (banda↔banda, aunque sean bandas distintas; DJ↔DJ; cabina↔cabina): la toma que sale termina en el punto más rápido del barrido, justo en el beat.

## Estructura (sin bandas / reel genérico)
- **Apertura con marca:** un detalle con logo (vaso, cartel proyectado).
- **Subida:** cortes cada 2 unidades que se aceleran a 1, con un riser que crece.
- **Hueco:** unos 0,6 s casi en silencio (se corta el tema 1 beat antes del drop). La toma de antes lo cruza.
- **Drop:** impacto + film burn grande + ráfaga de medias unidades. Después, las ráfagas y las tomas largas alternadas.
- **Cierre con marca:** cartel o logo durante unas 3 unidades.

## Perfil del editor — ESTÁNDAR DEFINITIVO (aprendido de su V1, UOPA DIC, 2026-12-16)
Manda sobre "Montaje por bloques" donde se contradicen. Lo aplica `precorte_bloques.py` (lee `perfil_editor` de abajo).
- **Ritmo picadito parejo:** tomas de mediana 0,6 s (p10 0,36 · p90 1,2), **casi igual en drop y en bajadas**
  (drop 0,60 · bajada 0,68; correlación con la energía −0,07). El 88 % de los cortes cae a ≤2 cuadros de un transiente
  real de A1. V termina **5 cuadros antes** que el tema.
- **Bloques:** apertura lugar → público×2 → marca → artista×2 → bloque largo del **mismo DJ (4–6 tomas)** → público
  (2–7, con 1–2 insertos de marca) → siguiente DJ … → cierre con **tramo largo de público (5–9)**. El 70 % de los cortes
  queda en el mismo sujeto. Escala de plano libre: casi todo plano medio (34/51); no fuerza abierto→detalle.
- **Barridos en ~46 % de los cortes:** la toma que sale termina con su último cuadro **en el pico** del barrido (mediana
  −0,5 cuadros); la que entra arranca **1–2 cuadros después** de su pico. La dirección no se empareja (misma u opuesta).
- **Eje:** sujeto centrado (50/51 tomas), sin saltos de lado.
- **Tramo de cada toma:** zona media del clip (mediana 46 %), algo más nítido y con más movimiento del sujeto que el
  promedio del clip (percentil ~0,6), sin evitar el movimiento de cámara; entra ~2 s después del In que sugiere Gemini.
- **Selección:** Gemini ≥6 (mediana 7); público 27 · DJ 17 · marca 3 · artista 2 · lugar 1 · general 1; reusa 9 clips en
  otro momento. Filtro de foco/figura-fondo más laxo (usó 5 tomas que el anterior descartaba).
- **Transiciones (~24 % de los cortes):** Brightness Flash 2–6 cuadros (8), Fundido aditivo 4–6 cuadros (3), Zoom In 3
  cuadros (1). La API no las crea: el script deja marcadores cian en esos cortes.
- **Transformaciones:** toma de costado → RotationAngle −90 + zoom 0,62. Punch-in estático 1,14–1,66 en ~3 tomas
  seguidas de público (el script lo aplica con SetProperty).

## Montaje por bloques (confirmado 2026-12-15 · manda sobre "Orden de planos" y la unidad de 0,6 s)
Nada de collage aleatorio: se edita con criterio de realización. Lo implementa `scripts/precorte_bloques.py`.
1. **Bloques narrativos de 3–4 cortes con escala de plano.** Micro-secuencias coherentes, nunca sujetos sueltos mezclados:
   entrada (2–3 planos de gente llegando / lugar) → **mismo DJ** escalando plano (abierto/fuera de cabina → medio →
   detalle de mano/consola, o al revés de detalle a abierto, alternando por bloque) → 3–4 planos seguidos de **público**
   disfrutando → **siguiente DJ** → …
2. **Match-on-action y barridos orgánicos.** In/Out elegidos con flujo óptico (FFmpeg + OpenCV) junto con los JSON de
   `00_ANALISIS_GEMINI/`: el corte cae justo sobre los barridos de cámara (caídas hacia abajo, paneos, whip pans); el
   movimiento de salida de un plano empata con el de entrada del siguiente (misma dirección).
3. **Ritmo picadito al beat.** Cortes de 0,4–1,1 s, con ráfagas más cortas (0,24–0,6 s) en el drop (y más largos en las bajadas, ver 6), sincronizados con los
   transientes **reales** del audio de A1 (no una grilla teórica).
4. *(Ajustado 2026-12-16: el editor usa barridos en ~46 % de los cortes, no 25 %.)* **Barridos quirúrgicos, no universales (refinado 2026-12-15):** solo cuando la toma que sale viene estable y en foco,
   como mucho ~25 % de los cortes, nunca dos seguidos ni en las bajadas. El corte cae **exacto en el pico del motion blur**
   (2–4 cuadros): la que sale muestra hasta el cuadro pico y la que entra arranca en su pico y se asienta enseguida.
   Nunca dejar el barrido entero al final del clip (parece un paneo largo).
5. **Eje / 180°:** dentro de un bloque se mantiene el lado del sujeto en cuadro (izquierda/centro/derecha) y la dirección;
   nada de saltos de eje que delaten el corte.
6. *(Superado 2026-12-16 por el perfil del editor: en su V1 el ritmo es parejo, las bajadas no se alargan.)* **Dinámica musical completa de A1:** envolvente de energía → subidas, drops y bajadas. Sube o rompe → cortes más
   picaditos; baja o breakdown → planos más largos, estables y respirados (largo ideal ≈ 1,6 − 1,25·energía s).
7. **Foco, luz y limpieza:** solo tomas en foco, bien iluminadas y con figura-fondo clara (fuera tumultos confusos). El
   In/Out va al tramo donde el sujeto está bien encuadrado/centrado y hace su movimiento más expresivo; sin partes muertas.
- Técnico: `AppendToTimeline` toma `endFrame` como **exclusivo** (Resolve actual): con `-1` quedan huecos de 1 cuadro.

## Orden de planos
- *(Superado el 2026-12-15 por "Montaje por bloques": dentro de un bloque sí van planos seguidos del mismo sujeto; la alternancia de tipos es entre bloques.)*
- El ciclo es DJ → público → banda → plano general. Nunca dos tomas seguidas del mismo tipo.
- Intercalar detalles (manos en el controlador, brindis, corazones) y caras que miran a cámara y sonríen.
- No poner cerca dos planos casi iguales, aunque sean de tipos distintos (por ejemplo, dos generales desde el mismo balcón).

## Cámara y zooms
- La cámara se mueve siempre: acercamientos suaves, algún giro o cámara inclinada, barridos con estela como transición.
- Zoom fijo de 1,15–1,2 en tomas alternas de las ráfagas, para dar golpe.
- **Los zooms animados los hace el editor con sus presets.** El skill solo deja marcadores **azules** "zoom in" / "zoom out":
  en la apertura, en la toma que cruza el hueco, en las tomas largas (alternando in y out) y en el cierre.
- Las tomas grabadas de costado se rotan en el timeline y se les pone zoom para llenar el cuadro.

## Destellos (V2)
- Film burn, light leak o flash con el **pico de luz justo en el corte**, en el drop, al entrar a cada toma larga y en el cierre.
- **Modo de composición (corregido a mano):** prefiere **Add** (3 de 6), después Screen (2) y un Linear Dodge.
  El burn grande del drop va en Add.
- **Tamaño: depende del material (confirmado 2026-11-26).** Dos opciones válidas:
  sin rotar con zoom 1,0–1,1 (UOPA v1) o **rotado −90° con zoom ~2,7** para que el destello horizontal llene el vertical (UOPA Tarde).
  Elegir según el destello; ante la duda, dejar marcador y que el editor decida.
- **Brightness Flash (efecto Fusion del editor):** lo agregó a mano en los cortes de la escena de cabina, centrado en el corte
  (unos 4 cuadros antes y 1–3 después). La API no puede ponerlo: dejar marcador "brightness flash" en esos cortes.
- **Duración (corregido a mano):** destellos cortos de unos 0,45–0,6 s. El burn del drop dura unos 2 s.
- Los leaks largos se recortan a 1–1,2 s y se elige la parte con más color.

## Diseño sonoro (SFX) — estándar definitivo (2026-12-16) · manda sobre "SFX y mezcla"
Lo aplica `scripts/sfx_bloques.py` sobre el corte final del editor (lee V1/A1 por API, no los toca); con la música en
varios bloques (A1 + A2), `scripts/sfx_multibloque.py` (riser al inicio, golpe en cada cambio de bloque, nada sobre negro).
1. **Mapeo por intención visual:** whooshes en barridos/whip pans y zooms (Zoom In o cambio de zoom estático); hits /
   tonal accents / sub-drops en los Brightness Flash y en los cortes de impacto clave; barrido sobre flash → whoosh+hit;
   risers para cargar antes del primer golpe fuerte y para empujar el remate; **remate final** = riser + hit + cola
   corta sobre el último corte de V1, **más un fade-out de 21 cuadros (0,84 s) en A1** al final del tema (confirmado 2026-12-16; se hace a mano, la API no crea fundidos); **ambiente de público** continuo y sutil en pista propia.
2. **Sincronía de pico:** el pico de la envolvente de cada archivo cae exacto en el cuadro del corte/barrido/flash
   (nunca el inicio del WAV).
3. **Cascada:** SFX enteros, con su cola, en A2, A3, A4…; si se pisan, pista nueva. Nada se recorta.
4. *(Superado el 2026-12-16 por el punto 5)* ~~SFX entre −3 y −7 dB respecto del tema; ambiente −12 dB bajo los SFX.~~
5. **Niveles del editor — ESTÁNDAR DEFINITIVO (su ajuste a mano en UOPA DIC, 2026-12-16).** Nivel momentáneo máx
   (400 ms) de cada SFX respecto de los LUFS integrados de A1 (medidos con ebur128):
   | Rol | dB vs A1 | Fade in/out (cuadros) |
   |---|---|---|
   | Whoosh (barrido o zoom) | **−9** (rango que dejó −6…−14) | 6 / 10 |
   | Whoosh en capa coincidente (≤3 cuadros de otro) | **−17** (~8 dB bajo el principal) | 6 / 10 |
   | Whoosh + hit (barrido sobre flash) | **−9** | 8 / 14 |
   | Hit (flash o impacto) | **−14** (rango −11…−17) | 2 / 8 |
   | Sub-drop (flash o impacto) | **−7** | 4 / 8 |
   | Riser de entrada | **−21** (apenas se siente) | 7 / 4 |
   | Remate: riser · hit · cola | **−9 · −11,5 · −9** | 5–17 / 2–7 |
   | Ambiente de público | **−23,5** | 9 / 18 |
   Los fades van horneados en las copias (la API no los crea); el fade-in nunca llega al pico.
6. **Densidad selectiva:** de 40 SFX propuestos quedaron 37 (~1 cada 1 s). Fuera los acentos tonales/campana
   (FM Bell); fuera "Paper Whoosh" (archivo débil: de 3 quedó 1, a −18); nunca 3 whooshes en ±5 cuadros. Cuando
   dos whooshes coinciden, el segundo va ~8 dB abajo. Tendencia A CONFIRMAR: whooshes más bajos (−3…−6 dB extra) en la
   primera mitad y a nivel pleno en el tramo final.
7. Sus ajustes de volumen vienen en pasos de −2,78 dB (0, −2,8, −5,6, −8,3, −11,1, −13,9): probablemente un atajo de
   teclado. Los niveles de arriba ya los incluyen.

## SFX y mezcla
- *(Superado el 2026-12-16 por "Diseño sonoro (SFX)": ahora sí van whooshes en los barridos aunque el corte sea rápido, el remate va junto con un fade-out de 21 cuadros en A1 y los volúmenes son relativos a A1.)*
- Whooshes con el pico en los cortes que entran a las tomas largas y al cierre. En los cortes rápidos, no.
- Riser que termina justo donde empieza el hueco. Impacto (thud) en el cuadro del drop.
- **Ambiente:** nada de pads ni drones (el "TC - SERENE DRONE" se sacó a mano). **Sí** público: "Cheering Crowd Sound Effects"
  **bajito**, debajo del tema durante todo el aftermovie.
- **Volúmenes (confirmados por el editor):** tema 0 dB · riser −5 dB · whooshes −8 dB · impacto 0 dB · público bajito (unos −18 dB, a ajustar a oído).
- **Fundido:** *(actualizado 2026-12-16)* fade-out de **21 cuadros** en A1 al final, junto con el remate; el ambiente lleva su propio fade-out de 18 cuadros, horneado. Se hace a mano; la API no permite fundidos.

## Aprendizajes (historial)
- **2026-11-26 · UOPA Aftermovie v1:**
  - Modos de los destellos: Screen → Add, Linear Dodge en el cierre.
  - Zoom de los destellos: 2,9–3,2 → 1,0–1,1.
  - Chemistry recortado a 0,44 s y leak recortado a 1,16 s, de otra parte del clip.
  - Ambiente (drone) eliminado.
  - Toma larga de banda en 15,0 s acortada 9 cuadros (4 → 3,5 beats), con ripple: todo lo posterior se corrió −0,36 s y el video ahora termina 0,36 s antes que el tema.
    **Confirmado (2026-11-26):** solo quería achicar esa toma; el ripple fue sin querer. Los cortes siguientes quedan en la grilla
    y **el video termina junto con el tema**. La toma larga de banda puede durar 3,5 beats (la siguiente absorbe la diferencia).
  - Volúmenes, fundidos y ambiente: en una primera respuesta quedaron sin completar.
  - **Confirmado después (2026-11-26):** whooshes −8 dB, riser −5 dB (antes sugerido −4), impacto 0 dB, tema 0 dB;
    fade out de 1 s al final; ambiente de público "Cheering Crowd" bajito (antes: sin ambiente).
  - Sin cambios en la elección de tomas, el orden, los zooms fijos, las rotaciones, el riser, el impacto ni los whooshes.
- **2026-11-26 · UOPA Tarde Aftermovie v1 (pedido del editor, entrega urgente):**
  - **Música elegida por el editor:** si deja un timeline con solo el tramo del tema, se usa ese audio y esa duración exactos (sin buscar drop, sin hueco ni riser).
  - **Barridos propios:** los barridos de las tomas fuente NO se descartan. Se usan como transición entre planos del mismo tipo
    (banda-banda, DJ-DJ, cabina-cabina), con el punto más rápido del barrido justo en el corte/beat.
  - **Orden pedido:** apertura de DJs (unos 2 s, 4-5 tomas de 1 beat) → bandas (2 bandas, 1-2 tomas c/u, prioridad cantantes) →
    bloque DJs de general a detalle con mini escena de cabina (mano va a la consola → detalle de la mano), priorizando acciones a cámara
    y las DJs juntas → flexeo de público (bailando con las DJs de fondo, caras, giros) en los golpes fuertes.
  - Marcadores de color por bloque (Apertura rosa, Bandas amarillo, DJs violeta, Cabina cian, Público verde).
  - ~~A CONFIRMAR~~ → **Confirmado (2026-11-26): el orden por bloques es la estructura estándar para fiestas con bandas y DJs.**
- **2026-11-26 · UOPA Tarde · correcciones a mano sobre "UOPA Tarde Aftermovie v1"** (comparado contra el plan del script; no había montage_plan.json):
  - **Resultado:** según el editor, salió **~20 % mejor que UOPA v1**. **Mantener:** el orden por bloques, los barridos propios como
    transiciones, el tramo del tema fijado por el editor y todos los cortes al beat. La grilla de cortes quedó igual: no se movió ningún corte de bloque.
  - **Bandas:** las intercaló y agregó tomas (312 de 6 cuadros → **329 Bardo Tano general** → 314 cantante → 312 con el barrido justo en el corte → 328 → 318).
    El barrido de 312 (banda 1) se usa para pasar a 328 (Bardo Tano), así que "mismo tipo" = banda con banda, aunque sean bandas distintas.
    En 328 corrió el In (el barrido ya no cae en el corte a 318).
  - **Bloque DJs:** el general 386 lo partió en dos con un **punch-in** en la misma toma (zoom 1,49, tilt −109) → general a detalle con corte de zoom.
    361 lo cambió a otro momento (13,2 s en vez de 2,6 s) y lo partió en dos (jump cut). Mi elección de "las dos juntas" en 2,6 s no servía.
  - **Cabina:** reordenó a 369 → **372 (mano va a la consola, barrido) → 359 → 370 detalle**, con Brightness Flash en los cortes 372→359 y 359→370.
  - **Apertura:** 386 desde otro momento (6,2 s en vez de 27,4 s). Público: 367 desde 0,3 s en vez de 2,0 s. Ajustes chicos de In: 314 +6 cuadros, 359 −8 cuadros.
  - **Destellos V2:** los tres en Add (Filmburn1 estaba en Screen), rotados −90° con zoom 2,71; 16mm Burn recortado de 12 a 7 cuadros. Timing igual.
  - **SFX:** whooshes, impacto y ambiente sin cambios (a un whoosh le recortó la cola 5 cuadros).
  - **Marcadores:** sacó el "zoom in" de la apertura; los de bloque y el "zoom out" del cierre quedaron.
  - **Tema:** lo alargó 12 cuadros después del final de V1, a propósito (cola de audio).
  - **Hacerlo directo la próxima vez:** barridos también entre bandas distintas · punch-in para pasar de general a detalle en el bloque DJs ·
    escena de cabina mano→DJ→detalle con marcador de Brightness Flash · revisar más cuadros para elegir el momento de "las dos juntas" ·
    destellos en Add · cola de audio de ~0,5 s · sin marcador de zoom in en la apertura.

- **2026-12-15 · UOPA DIC (pedido explícito del editor):** basta de collages aleatorios. Bloques de 3–4 cortes por
  sujeto con escala de plano (entrada → DJ → público → siguiente DJ), match-on-action sobre barridos detectados con flujo
  óptico, cortes de 0,4–1,1 s (más cortos en el drop) sobre los transientes reales de A1. Reemplaza "nunca dos tomas
  seguidas del mismo tipo" y la unidad fija de 0,6 s para este tipo de pre-corte. Script: `precorte_bloques.py`.

- **2026-12-15 (refinado, mismo día) · UOPA DIC:** barridos quirúrgicos (no en todos los cortes; corte en el pico del
  blur), continuidad de eje/lado en cuadro, dinámica musical completa (drop rápido, breakdown lento y respirado),
  filtro de foco/luz/figura-fondo e In/Out en el tramo más expresivo. Implementado en `precorte_bloques.py` (v2).

- **2026-12-16 · UOPA DIC · perfil definitivo del editor (leído de su V1 por API, 51 tomas + 12 transiciones):**
  ritmo parejo de ~0,6 s sin frenar en las bajadas (contradice la regla del 2026-12-15 de alargar en breakdowns: manda
  la V1, por pedido explícito del editor), barridos en ~46 % de los cortes con corte en el pico, bloques largos de DJ
  (4–6) y cierre con público, escala libre, filtro más laxo, transiciones Brightness Flash / Fundido aditivo, cola de 5
  cuadros. Coincidencia de clips con mis pre-cortes: V3 52 %, V4 45 %. Detalle: `00_ANALISIS_GEMINI/aprendizaje_v1_editor.json`.

- **2026-12-16 · UOPA DIC · diseño sonoro:** SFX por intención visual (whoosh en barridos/zooms, hit/tonal/sub-drop
  en flashes e impactos, risers de carga y remate final riser+hit+cola), pico del archivo exacto en el cuadro, cascada de
  pistas sin pisarse, ganancia −3…−7 dB relativa a los LUFS de A1 (UOPA: −10,4 LUFS → −5,9 dB), ambiente de público en
  pista dedicada. La API no acepta volumen en ítems de audio: ganancia horneada en copias. Script: `sfx_bloques.py`.

- **2026-12-16 · UOPA DIC · ajuste a mano de los SFX (ESTÁNDAR DEFINITIVO):** leído por API + exportación DRT/FCPXML
  (sin tocar nada). De 40 SFX sacó 3: la campana tonal del primer flash y 2 "Paper Whoosh" (en un barrido a 0,5 s de otro
  y en un triple apilado). Bajó casi todo: whooshes −2,8 a −13,9 dB de clip (quedan ~−9…−11 dB vs A1), hits −8,3 (≈−14),
  riser de entrada y ambiente −5,6 (≈−21 y −23,5); sub-drop del flash intacto (−5,8). Agregó fades cortos a casi
  todos (whoosh ~6/10 cuadros, hits ~2/8, ambiente 9/18) y un fade-out de 21 cuadros en A1. Detalle:
  `00_ANALISIS_GEMINI/aprendizaje_sfx_editor.json`. Reemplaza los offsets −3…−7 dB.
  **Confirmado por el editor:** el fade-out de 21 cuadros en A1 es estándar y convive con el remate (no lo reemplaza).

- **2026-12-26 · NO FIESTA · pasada estricta pedida por el editor (V1 por bloques de audio fijos):**
  - **Cero sobrantes de cámara:** usar SOLO la ventana donde la toma ya está quieta, en foco y limpia (nada del arranque de
    grabación, búsqueda de encuadre/foco, reacomodo o tropiezo). Nada de estabilizador por software para salvar un tramo.
    Único movimiento rápido permitido: whip pan intencional para enlazar. Implementado en `~/Movies/aftermovie_work/NO_FIESTA/nf_lib.py`
    (15 cuadros de borde fuera, flujo medio <0,45 px y pico <1,1, sin jitter, nitidez ≥72 % del p80 del clip, sin estallidos de luz).
  - **Cero "fiesta vacía":** fuera los generales desde arriba con el local pelado; priorizar planos cerrados/medios en la pista
    (risas, gente bailando a full). El cierre va con planos cerrados y estéticos de gente celebrando, no un primer plano suelto.
  - **Marca y texto:** el cartel LED y cualquier toma con el texto del evento necesitan aire para leerse (~1,2–1,6 s).
    Un plano de merch/QR aparece UNA sola vez; después del QR, el plano de alguien llevándose los vasos de la barra.
  - **DJ:** solo los planos más nítidos y bien iluminados (cerrados de cara/manos); fuera los generales lejanos de cabina.
  - **Técnico:** clips horizontales (3840×2160) en timeline vertical quedan con el centro del cuadro: encuadrar cada uno con
    `SetProperty("Pan", (0,5 − f)·2160)` (f = centro deseado en fracción del ancho; 1 unidad de Pan = 3,16 px de timeline, medido).

- **2026-12-26 · NO FIESTA · ronda 3 (corrige parte de la pasada estricta):** timeline vertical → **solo clips
  verticales**, ningún horizontal; **sin zoom ni Pan/reencuadre** (el editor hace los zooms a mano después). Después del
  hook, ráfaga de energía en cortes de ~8–10 cuadros (sonrisas, baile). Cartel LED **corto** (~0,5 s), sin hoja de setlist.
  Mini-escena de entrada: general de la puerta → gente entrando → detalle de 3–4 cuadros (control/QR) → bol de caramelos →
  photocall con abanicos → QR una vez → barra → baile. Banda: general → 3–4 de batería → 3–4 de cantante (corte por
  mirada) → 3–4 de guitarra → resto, karaoke, piano. Ningún tramo de un archivo se repite (otro tramo horario sí).
  Material corto que solo existe movido (bol, photocall) se fuerza a 9–12 cuadros en su mejor instante, verificado a ojo.

- **2026-12-26 · NO FIESTA · pasada quirúrgica final:** unidad de escena: el backstage va en **un solo bloque
  continuo** (personas distintas del mismo espacio), nunca intercalado con fiesta ni un plano de backstage en medio del
  baile (el hook-montaje es la única excepción). "Repetido" también es **visual**: dos tramos del mismo archivo a menos
  de ~2 s, o el mismo encuadre/grupo/luz (mismo general de batería tres veces, el mismo vaso en mano dos veces) cuentan
  como repetición → separación mínima de 2 s entre tramos de un archivo y escalas distintas. Banda: **cara visible
  obligatoria** de cada integrante (descartar nucas, pelo tapando, solo manos).
- **2026-12-26 · NO FIESTA · diseño sonoro multibloque (pedido del editor: "guardá esta manera de componer"):** con la
  música en 3 bloques (Salgo Pa' la Calle A1 → Charly A2 → Salgo A1) se aplicó la mecánica de UOPA con
  `scripts/sfx_multibloque.py`: 39 SFX + ambiente "Cheering Crowd" en A3–A9. Agregados a la mecánica: **riser al
  inicio** (cuadro 0 → hit en la entrada al B1), **riser + whoosh + sub-drop en cada cambio de canción**, niveles por
  bloque (Charly −13,3 LUFS vs −8,4/−7,9 → SFX más suaves en la banda), **cierre con SFX** (riser + Boom + bass drop en el
  último corte) y **ningún sonido sobre negro** (colas cortadas en el último cuadro con fade). A CONFIRMAR tras su
  escucha: riser de entrada a −21 (quizá lo quiera más presente).

## Parámetros (los leen los scripts)
```json
{
  "shot_unit_seconds": 0.6,
  "gap_seconds": 0.6,
  "build_seconds": 8,
  "type_cycle": [
    "DJ",
    "público",
    "banda",
    "general"
  ],
  "pattern": {
    "open_units": 3,
    "build_units": [
      2,
      2,
      2,
      1,
      1
    ],
    "burst_count": 8,
    "burst_len_units": 0.5,
    "burst_zoom": 1.2,
    "drop_blocks": [
      {
        "hold": 3
      },
      {
        "run": [
          1,
          1,
          1,
          1
        ]
      },
      {
        "hold": 4
      },
      {
        "run": [
          0.5,
          0.5,
          1,
          1,
          1
        ]
      },
      {
        "hold": 4
      },
      {
        "run": [
          1,
          1,
          1,
          1,
          0.5,
          0.5
        ]
      },
      {
        "hold": 4
      },
      {
        "run": [
          1,
          1,
          1,
          2
        ]
      }
    ],
    "close_units": 3
  },
  "flashes": {
    "len": 0.5,
    "drop_len": 2.0,
    "peak_position": 0.5,
    "zoom": 1.05,
    "party_composite": "Add",
    "party_fit": "rotate",
    "party_rotated_zoom": 2.71,
    "party_big_len": 1.0,
    "party_no_flash_blocks": [
      "Cabina"
    ],
    "composite_cycle": [
      "Add",
      "Add",
      "Screen",
      "Add",
      "Add",
      "LinearDodge"
    ]
  },
  "ambience": {
    "enabled": true,
    "level": "bajito (~-18 dB, a oído)",
    "in_seconds": 5.0
  },
  "fade_out_seconds": 1.0,
  "audio_tail_seconds": 0.48,
  "party_block_order": [
    "Apertura DJs",
    "Bandas",
    "DJs",
    "Cabina",
    "Público"
  ],
  "party_default_beats": {
    "Apertura DJs": 1,
    "Bandas": 4,
    "DJs": 3,
    "Cabina": 4,
    "Público": 2
  },
  "party_punch_in": {
    "zoom": 1.5,
    "beats": 1
  },
  "party_effect_markers": {
    "Cabina": "Brightness Flash"
  },
  "volumes_db": {
    "Tema": "0 dB",
    "Riser": "-5 dB",
    "Whooshes": "-8 dB",
    "Impacto": "0 dB",
    "Ambiente": "bajito, ~-18 dB (a oído)",
    "Fundido": "fade-out de 21 cuadros en A1 al final, junto con el remate (2026-12-16); ambiente 18 cuadros horneado"
  },
  "resource_keywords": {
    "flash": "burn|leak|flash|chemistry|destello|light ?fx",
    "flash_exclude": "grain|scratch|border|borde|frame|countdown|how to use|hud|emoji|rotate your phone|persona_andando_3",
    "riser": "riser|raiser",
    "whoosh": "whoosh|woosh|swoosh|swipe",
    "impact": "impact|hit|thud|boom|bass ?drop|bombo",
    "ambience": "crowd|public|ambien|atmos"
  },
  "preferred_resources": {
    "flashes": [
      "Filmburn1 (Screen).mov",
      "16mm Film Burn (4).mov",
      "Chemistry 2.mov"
    ],
    "riser": [
      "Riser Sound Effect.mp3"
    ],
    "ambience": [
      "Cheering Crowd"
    ],
    "impact": [
      "Trailer Thud Hit.wav"
    ],
    "whoosh": [
      "Woosh Effect 4.wav",
      "Woosh Effect 14.wav",
      "15. Whoosh Swoosh.wav",
      "Paper Whoosh 2 (0-01).wav",
      "Woosh Effect 6.wav",
      "Woosh Effect 5.wav"
    ]
  },
  "montaje_bloques": {
    "bloques": {
      "cortes_por_bloque": [
        3,
        4
      ],
      "orden": [
        "entrada (gente llegando / lugar, 2-3)",
        "DJ (mismo DJ, escala abierto→medio→detalle o al revés, alternando)",
        "público (3-4 seguidos)",
        "siguiente DJ",
        "..."
      ],
      "escala_plano": {
        "general": 0,
        "medio": 1,
        "primer plano": 2,
        "detalle/mano/consola": 3
      },
      "no_mezclar_sujetos_sueltos": true
    },
    "match_on_action": {
      "fuente": "flujo óptico FFmpeg→OpenCV Farneback (72 px, 25 fps) + JSON de 00_ANALISIS_GEMINI",
      "regla": "cortar en el pico de los barridos (whip pan, paneo, caída hacia abajo); la toma entrante arranca en un barrido de dirección parecida (cos>0,4)"
    },
    "ritmo": {
      "corte_s": [
        0.4,
        1.1
      ],
      "drop_corte_s": [
        0.24,
        0.6
      ],
      "sincro": "transientes reales (onsets librosa) del audio de A1, tramo exacto",
      "bajada_corte_s": [
        0.96,
        2.4
      ]
    },
    "script": "scripts/precorte_bloques.py",
    "barridos": {
      "uso": "quirúrgico, no universal: tope ~25 % de los cortes, nunca dos seguidos, nunca en bajadas (energía<0,4)",
      "condicion": "la toma que sale viene estable (flujo medio <1 px/cuadro) y en foco; blur corto (<=4 cuadros antes del pico)",
      "corte": "EXACTO en el pico del motion blur: la que sale muestra hasta el cuadro pico; la que entra arranca en su pico y se asienta en <=3 cuadros; nunca el paneo entero al final del clip"
    },
    "eje_180": "mantener el lado del sujeto en cuadro (centroide de nitidez izq/centro/der) dentro del bloque; penalizar saltos izquierda↔derecha. La dirección de mirada no se mide (sin modelo de pose).",
    "dinamica_musical": {
      "energia": "envolvente RMS + densidad de transientes de A1, normalizada 0-1",
      "largo_ideal_s": "1,6 - 1,25·energía (drop ≈0,35 · medio ≈0,9 · bajada ≈1,6)",
      "subida_drop": "acelerar, cortes picaditos",
      "bajada_breakdown": "planos más largos, estables y respirados (la estabilidad pesa el doble)"
    },
    "calidad": {
      "descartar": "clips blandos (nitidez p70 < p25 global), oscuros (<28), quemados (>225) o sin figura-fondo (nitidez del centro baja)",
      "in_out": "ventana deslizante al tramo más nítido, centrado y expresivo (movimiento del sujeto alto, de cámara bajo), cerca del tramo de Gemini"
    },
    "perfil_editor": {
      "dur_p10": 0.36,
      "dur_med": 0.6,
      "dur_p90": 1.2,
      "dur_ordenada": 0.77,
      "dur_pendiente_energia": -0.11,
      "whip_share": 0.46,
      "whip_salida_offset_f": 0,
      "whip_entrada_offset_f": 1,
      "cola_audio_f": 5,
      "apertura": [
        "lugar",
        "publico",
        "publico",
        "marca",
        "artista",
        "artista"
      ],
      "dj_run": [
        4,
        6
      ],
      "publico_run": [
        2,
        7
      ],
      "cierre_publico_min": 5,
      "transicion_share": 0.24,
      "punch_in_share": 0.06,
      "punch_in_zoom": [
        1.15,
        1.45
      ],
      "rot_costado": -90.0,
      "rot_zoom": 0.62
    }
  },
  "sfx": {
    "version": "2026-12-16",
    "script": "scripts/sfx_bloques.py",
    "mapeo": {
      "whoosh": "barridos/whip pans entre planos (flujo óptico) y zooms (transición Zoom In o cambio de zoom estático)",
      "whoosh_hit": "barrido que cae sobre un Brightness Flash",
      "hit_tonal_subdrop": "Brightness Flash (ciclo hit → tonal → hit → sub-drop) y 3 cortes de impacto clave (transientes más fuertes de A1 que caen a ≤2 cuadros de un corte)",
      "riser": "uno que termina en el primer golpe fuerte (≥1 s) y otro que empuja el remate",
      "remate": "riser + hit + cola (sub-drop/tonal) con el pico en el último corte de V1 (≥0,4 s antes del final), más fade-out de 21 cuadros en A1 (a mano; la API no crea fundidos)",
    "a1_fade_out_f": 21,
      "ambiente": "crowd/público continuo y sutil en pista dedicada (loop) hasta 1 s después del final de V1"
    },
    "sincro": "pico de la envolvente RMS (5 ms) del archivo EXACTO en el cuadro del evento; nunca el inicio del archivo. Recorte sub-cuadro de la cabeza para que el pico caiga justo en un cuadro.",
    "cascada": "cada SFX entero con su cola en la primera pista libre (1 cuadro de margen); si se pisan, pista nueva (A2, A3…); ambiente en la última",
    "mezcla": {
      "medicion": "ebur128 sobre el tramo exacto de A1",
      "objetivo": "nivel momentáneo máx (400 ms) de cada SFX = LUFS(A1) + niveles_rel_A1[rol] (estándar del editor 2026-12-16; reemplaza offset -3…-7)"
    },
    "niveles_rel_A1": {"whoosh": -9.0, "whoosh_secundario": -17.0, "whoosh_hit": -9.0, "hit": -14.0, "subdrop": -7.0, "tonal": -14.0,
                       "riser_intro": -21.0, "remate_riser": -9.0, "remate_hit": -11.5, "remate_cola": -9.0, "ambiente": -23.5},
    "fades_f": {"whoosh": [6, 10], "whoosh_hit": [8, 14], "hit": [2, 8], "subdrop": [4, 8], "tonal": [2, 8], "riser": [7, 4], "ambiente": [9, 18]},
    "ciclo_flash": ["hit", "hit", "subdrop"],
    "evitar": ["Paper Whoosh", "FM BELL"],
    "densidad": "sin acentos tonales; máx 2 whooshes en ±5 cuadros; capa coincidente (≤3 cuadros) a whoosh_secundario; ~1 SFX por segundo",
    "api": "Resolve NO acepta SetProperty('Volume') en ítems de audio: la ganancia se hornea en copias WAV (<dir>/02_SFX_MEZCLA) importadas en un bin nuevo 'SFX mezcla (auto)'",
    "biblioteca": "solo la bandeja SFX del proyecto (preferidos de estilo.md primero, rotando hasta 8 por clase); Earshot solo si falta una clase",
    "impactos_clave": 3
  }
}
```
