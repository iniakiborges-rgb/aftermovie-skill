---
name: aftermovie
description: Edita videos de cualquier carpeta y arma aftermovies en DaVinci Resolve Studio con el estilo del editor (estilo.md). Siempre que pidan editar, curar o armar un pre-corte en una carpeta, primero corre curar_video_gemini.py (Gemini puntúa cada toma, tipo de plano, color, tramo) → pre_corte_resolve.edl + 01_SELECCION_CLIPS + 04_SUBCLIPS_EDITS para Instagram Edits, y busca SFX con Earshot y recursos con Openverse. Para aftermovies completos: filtra clips, bin "Filtrados" + timeline "Selects", drop del tema, subida/hueco/drop con destellos, SFX y zooms; aprende de las correcciones a mano. Usar con /aftermovie o cuando pidan editar/pre-cortar video, un aftermovie o un reel de evento.
---

# /aftermovie

Scripts en `~/.claude/skills/aftermovie/scripts/`. Estilo y parámetros en `~/.claude/skills/aftermovie/estilo.md`
(leelo entero al empezar). Carpeta de trabajo: `~/Movies/aftermovie_work/<proyecto>/`.
Correr siempre con `cd ~/.claude/skills/aftermovie/scripts && PYTHONIOENCODING=utf-8 python3 <script> --project <proyecto> ...`

## Pre-corte automático con Gemini (SIEMPRE primero, en cualquier carpeta)
Cada vez que pidan **editar, curar o armar un pre-corte** de video en una carpeta (aunque no sea un aftermovie y no
haya Resolve abierto), antes de cualquier otra cosa:

1. **Curar con Gemini** sobre el directorio actual (o el que digan), en segundo plano si hay muchos clips:
   ```
   cd "<carpeta>" && PYTHONIOENCODING=utf-8 python3 ~/.claude/skills/aftermovie/scripts/curar_video_gemini.py \
       [--target <s>] [--min-score 6] [--max-clips N] [--fps 25]
   ```
   - Necesita `GEMINI_API_KEY` en el entorno (si falta, pedila: `! export GEMINI_API_KEY=...` o agregarla a `~/.zshrc`).
     Sube 3 fotogramas de 768 px por clip a la API de Gemini (gemini-3.5-flash-lite): es lo que el usuario pidió para este flujo.
   - Por clip: puntaje 1-10, usable, tipo de plano, categoría, nota de color/exposición, `in_s` + `dur_s`, rol narrativo
     (apertura → presentación → desarrollo → clímax → cierre), energía, rotación, SFX y búsquedas Openverse.
   - Salidas (nunca borra ni mueve originales; si ya existen, crea `_v2`, `_v3`…):
     - `00_ANALISIS_GEMINI/` → `curacion.json`, `curacion.csv`, `sfx_recursos.json`, `frames/`, `cache/` (re-ejecutar no
       vuelve a gastar llamadas salvo `--force`).
     - `01_SELECCION_CLIPS/` → enlaces duros numerados en orden narrativo (no ocupan espacio; en otro disco, copia).
     - `pre_corte_resolve.edl` → CMX3600 ordenado narrativamente, con `FROM CLIP NAME` = nombres de `01_SELECCION_CLIPS`.
     - `04_SUBCLIPS_EDITS/` → sub-clips `NN_<clip>_<plano>.mp4/.mov` con `ffmpeg -c copy` (sin recomprimir; el
       inicio cae en el keyframe previo, puede adelantarse unos frames).
   - Si `--target` (duración objetivo) recorta, apertura y cierre se conservan primero.
2. **Revisar:** leé `curacion.csv` y mirá con Read los frames de las tomas dudosas (score 5-7) y de apertura/cierre.
   Si Gemini se equivocó (rol, tramo, rotación), corregí `00_ANALISIS_GEMINI/cache/<id>.json` y volvé a correr el script
   (usa la caché, genera `_v2`). Avisá las tomas con `rotacion` ≠ none y las notas de color relevantes.
3. **SFX con Earshot** según `sfx_recursos.json` (`sfx_earshot` agrupado + `por_toma` con `inicio_en_pre_corte_s`):
   primero la biblioteca propia (real-sfx), después earshot `sfx_list` → `sfx_render` (con `dur`/`apex` para el corte) o
   `make` para lo que falte. Verificá los elegidos con earshot `describe`. Guardá en `<carpeta>/02_SFX/` con el número de
   toma y el segundo en el nombre (ej. `03_t12.4_crowd-cheer.wav`). Nunca digas que los escuchaste.
4. **Recursos extra con Openverse** (ambientes, foley, música) según `recursos_openverse`, con la skill openverse:
   `python3 ~/.claude/skills/openverse/scripts/openverse.py search "<consulta>"` y
   `get ID --out "<carpeta>/03_RECURSOS_OPENVERSE"` (deja `creditos.csv`). Reglas de licencia de esa skill: si no consta
   que el video es personal, se trata como de cliente → nada NC/ND. Validá con earshot `describe`/`rank`.
5. **Entregar listo para las dos salidas:**
   - **DaVinci Resolve:** importar `01_SELECCION_CLIPS` al Media Pool (bin nuevo "Pre-corte") y después
     File › Import › Timeline › `pre_corte_resolve.edl`. Si Resolve está abierto con scripting Local, hacelo por API
     (`mp.AddSubFolder` + `mp.ImportMedia` + `mp.ImportTimelineFromFile(edl, {"timelineName": free_name(...)})`),
     respetando las reglas fijas (nada existente se toca). Los SFX de `02_SFX` van a A2+ en el segundo indicado.
   - **Instagram Edits:** pasar `04_SUBCLIPS_EDITS/` al teléfono (AirDrop) en el orden numerado.
   - Resumen final: tomas por rol/plano, duración, descartes con motivo, SFX y recursos (con licencias), rutas.
6. Si además es un **aftermovie** completo, seguir con las fases de abajo usando el análisis de Gemini como apoyo
   para clasificar y elegir apertura/cierre (las hojas de contacto siguen siendo obligatorias).

## Pre-corte con criterio (bloques + barridos + transientes) — por defecto desde 2026-12-15
**Estándar definitivo (2026-12-16): el perfil del editor** (estilo.md › "Perfil del editor" y `perfil_editor` en los
parámetros), aprendido de su V1. Si hay contradicción con las reglas de abajo, manda el perfil. Para re-aprender de un
nuevo corte a mano: leer el timeline por API (solo lectura), cruzarlo con `00_ANALISIS_GEMINI/` y las métricas de
`motion/*_v2.json`, y actualizar `perfil_editor` (ver `aprendizaje_v1_editor.json` de UOPA DIC como modelo).
Después de `curar_video_gemini.py`, el pre-corte en Resolve se arma con `precorte_bloques.py` (no con el EDL "collage"):
```
cd ~/.claude/skills/aftermovie/scripts && PYTHONIOENCODING=utf-8 python3 precorte_bloques.py --dir "<carpeta>" \
    [--timeline "Timeline 1"] [--min-score 6] [--dry-run]
```
Bloques de 3–4 cortes por sujeto con escala de plano; barridos quirúrgicos (≤25 %, corte en el pico del blur, solo
desde planos estables y en foco); continuidad de eje/lado; largo de toma según la energía de A1 (drop picadito, breakdown
largo y respirado) sobre transientes reales; filtro de foco/luz/figura-fondo e In/Out en el tramo más expresivo
(métricas locales cacheadas en `00_ANALISIS_GEMINI/motion/*_v2.json`, sin llamar a Gemini); duración exacta de A1,
siempre en una pista de video **nueva** (no toca pistas ni bins existentes). Reglas en estilo.md › "Montaje por bloques".

## Diseño sonoro sobre el corte final (estándar 2026-12-16)
Cuando el editor tiene su corte en V1 y el tema en A1, los SFX se arman con:
```
cd ~/.claude/skills/aftermovie/scripts && PYTHONIOENCODING=utf-8 python3 sfx_bloques.py --dir "<carpeta>" \
    [--timeline "Timeline 1"] [--sfx-bin SFX] [--dry-run]
```
Whoosh en barridos/zooms, hit/tonal/sub-drop en Brightness Flash e impactos clave, risers de carga, remate final
riser+hit+cola, ambiente de público en pista propia; pico de cada archivo exacto en el cuadro; cascada A2, A3… sin pisarse;
niveles del editor relativos a los LUFS de A1 (whoosh −9, capa coincidente −17, hit −14, sub-drop −7, riser de entrada
−21, remate −9/−11,5, ambiente −23,5) y fades cortos, todo horneado en copias (la API no deja poner volumen) en un bin nuevo.
Densidad selectiva: sin campanas/tonales, nunca 3 whooshes en ±5 cuadros, archivos de `sfx.evitar` fuera.
Para aprender de un ajuste a mano de los SFX: leer las pistas por API y exportar el timeline a DRT (`tl.Export(...,
EXPORT_DRT)`, solo lectura); el volumen de clip está en `EffectFiltersBA` (campo 0x5f, double LE; 0x61/0x62 = fade in/out en
cuadros) — el FCPXML trae el mismo volumen en `adjust-volume`.
Usa pistas de audio vacías y crea las que falten; nunca toca V1, A1 ni pistas con contenido. Reglas en estilo.md ›
"Diseño sonoro (SFX)". Earshot solo si falta una clase de sonido en la bandeja.

### Variante multibloque (música en varios bloques, A1 + A2) — NO FIESTA 2026-12-26
Cuando la música está partida en bloques (p. ej. tema 1 en A1 → tema 2 en A2 → vuelve el tema 1 en A1), usar:
```
cd ~/.claude/skills/aftermovie/scripts && PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python3 sfx_multibloque.py \
    --dir "<carpeta de clips>" [--timeline "Timeline 1"] --sfx-bin "SONIDOS ORGANIZADOS" [--dry-run]
```
Misma mecánica y niveles que `sfx_bloques.py`, más: LUFS y onsets **por bloque** (cada SFX se nivela contra su bloque);
**riser al inicio** desde el cuadro 0 que aterriza con un hit en el primer marcador de bloque; en cada **cambio de
bloque** riser + whoosh + sub-drop en el corte; remate final riser + hit + cola en el último corte; **nada suena después
del último cuadro de V1** (colas cortadas con fade ≥12 cuadros); ambiente de público hasta el final. No toca A1, A2 ni V1;
pistas nuevas "SFX n" + "Ambiente público". Correr siempre primero con `--dry-run` y revisar el `sfx_plan_vN.json`.

## Reglas fijas
- **No tocar nada existente** en el Media Pool ni en los timelines. Solo se crean bins y timelines nuevos; si el
  nombre existe, los scripts usan "v2", "v3"... No mover, renombrar ni borrar ítems del usuario.
- Requisitos: Resolve Studio abierto con el proyecto, scripting externo en Local y
  `pip3 install --user librosa opencv-python-headless imageio-ffmpeg` (verificar con un import; instalar si falta).
- La API **no** permite: volumen ni fundidos de audio (los SFX llevan la ganancia horneada en copias), keyframes de zoom, transiciones ni efectos de Fusion.
  Volúmenes → checklist al final; zooms animados → marcadores azules "zoom in" / "zoom out".

## 0. Preguntas (máximo 3, en una sola AskUserQuestion)
1. **Clips:** bin del Media Pool (por ejemplo `Master`) o carpeta en disco. Antes de preguntar, listá los bins y las carpetas
   probables para ofrecerlos como opciones.
2. **Tema:** archivo o nombre en el Media Pool. Ofrecé los audios largos que encuentres.
3. **Duración máxima:** 30 / 35 / 45 s.
Todo lo demás sale de estilo.md:
- formato vertical 2160×3840;
- nombre del timeline "<Evento> Aftermovie v1";
- recursos de SFX y destellos buscados en todo el Media Pool.
Solo si el usuario lo menciona: reel de referencia, formato horizontal, otro nombre.
`<proyecto>` = nombre del proyecto de Resolve (o del evento).

## 1. Filtrado (automático)
1. `inventory.py --bin "<bin>"` (o `--folder`) → clips.json
2. `analyze_clips.py` (en segundo plano: tarda unos 0,6× la duración total del material) → metrics/
3. `select_windows.py` → windows.json + `sheets/sheet_NN.jpg` y `sheets/descartados_NN.jpg`
4. **Mirá todas las hojas con Read.**
   - **Quedate con:** gente pasándola bien (bailando, riendo, brindando), banda o DJ, buena luz y foco, y detalles de marca (logos, vasos, carteles, merch).
   - **Descartá:** salones vacíos, tomas fuera de foco, tapadas, oscuras, pies, celulares en primer plano.
   - **Revisá los descartados:** rescatá los momentos valiosos (usan el tramo `rescue_in` de 2 s).
   - **Clasificá cada toma** en `DJ | público | banda | general | marca | detalle`, marcá `"role": "open"` en la mejor marca para abrir (vaso o logo) y `"role": "close"` en un cartel o logo para cerrar.
   - **Tomas de costado:** si el contenido se ve girado, poné `"rotate": "cw"` o `"ccw"` (comprobalo rotando un cuadro con cv2).
5. Escribí `<work>/selection.json` (formato en el docstring de build_selects.py) y corré `build_selects.py` → bin
   "Filtrados" + timeline "Selects" en orden cronológico, con el In/Out exacto.
6. **ÚNICA PARADA:** mostrale al usuario el resumen: cuántas tomas por tipo, qué descartaste y por qué, apertura y cierre
   elegidos, y la ruta de las hojas. Esperá su OK o sus cambios (aplicalos editando selection.json y corriendo de nuevo
   build_selects, que crea "Selects v2" sin pisar el anterior).

## 2. Reel de referencia (opcional, solo si lo pasan)
`analyze_reel.py --reel <ruta>`. Mirá `reel/reel_shots.jpg` y reel_analysis.json. Resumí el estilo en 5–7 puntos.
Si contradice estilo.md, preguntá cuál manda **antes** de montar. Lo nuevo y compatible se agrega a estilo.md, con fecha.

## 3. Montaje (sin paradas)
1. `analyze_song.py --song "<ruta>" --max <s>` → muestra 3 candidatos a drop. Usá el 1, salvo que otro tenga
   claramente un break previo más largo (en ese caso `--candidate N`, o `--drop <s>`).
2. `find_resources.py` → resources.json + `sheets/destellos.jpg`. Mirá la hoja: si un "destello" no es luz o burn,
   agregá su nombre a `flash_exclude` en una copia local, no en estilo.md, salvo que el usuario lo confirme.
3. `build_montage.py --name "<Evento> Aftermovie v1" --dry-run`. Revisá la lista de tomas: tipos alternados,
   tomas largas con buen material, sin la misma escena cerca. Si hace falta, ajustá selection.json (tipo, in/len) y repetí.
   Después corré lo mismo sin `--dry-run`.
4. **Verificá:**
   - exportá 8–12 fotogramas con `project.ExportCurrentFrameAsStill` y miralos: apertura, drop, cierre y tomas rotadas;
   - V1 sin huecos y con la misma duración que el tema;
   - que no haya dos tipos iguales seguidos;
   - que no haya dos planos casi idénticos cerca. Si los hay, ajustá selection.json o el plan y rearmá (el script crea una versión nueva; la
     versión mala que **vos** acabás de crear en esta sesión sí la podés borrar con `mp.DeleteTimelines`).
5. **Reportá:** la estructura (subida, hueco, drop, cierre), las pistas, los marcadores y la **checklist de volúmenes**, más lo que la API no deja hacer.

## 3b. Modo fiesta (bandas + DJs) — estructura estándar
Si el evento tiene bandas y DJs, usá la estructura por bloques de estilo.md (`party_block_order`) en vez de subida/hueco/drop:
1. Si el editor dejó un timeline con solo el tramo del tema, ese es el audio y la duración exactos (no correr analyze_song).
2. Mirá las hojas y escribí `<work>/party_plan.json` (formato en el docstring de `party.py`): por toma, `block`, `clip`,
   `in` o `whip`, `beats` y `punch_in` en el plano general del bloque DJs. Escena de cabina: mano va a la consola → DJ → detalle.
3. `find_whips.py` (lee los clips con `"whip": true` del plan) → whips.json. Los barridos solo van entre planos del mismo bloque.
4. `build_montage.py --name "<Evento> Aftermovie v1" --dry-run` (detecta party_plan.json solo; sin Resolve usa las cachés).
   Revisá los `!` y después corré lo mismo sin `--dry-run`. Siempre queda `montage_plan.json` para learn_diff.
5. Lo que la API no hace queda en marcadores: "Mezcla (a mano)" con los volúmenes, "Fade out", "Brightness Flash" en los
   cortes de cabina, y "punch-in" para ajustar el encuadre.

## 4. Aprender de las correcciones (siempre al final)
1. Pedile al usuario que corrija el timeline a mano y te avise. Preguntale también lo que la API no ve:
   volúmenes finales, fundidos, efectos o zooms agregados, y lo que no le gustó o prefiere.
2. `learn_diff.py` (solo lectura) → learn_report.json: tomas sacadas o cambiadas, duraciones, ripple, zooms,
   rotaciones, modos, zoom y duración de los destellos, pistas vaciadas.
3. Resumí lo aprendido en una lista corta. Después actualizá **estilo.md**:
   - agregá una entrada con fecha en "Aprendizajes (historial)" (nunca borres entradas);
   - ajustá las secciones y el bloque JSON solo si el cambio es consistente o el usuario lo confirmó;
   - **si contradice algo anterior, preguntá cuál vale** (AskUserQuestion) antes de cambiar el parámetro;
   - lo ambiguo queda como "A CONFIRMAR" en el historial;
   - un ripple (cortes corridos) o un final de V1 distinto del tema se toma como **accidente**, no como estilo: avisalo
     y no cambies la grilla;
   - si el editor deja ítems sin completar (placeholders entre corchetes), no los inventes: quedan los valores actuales.

## Versionado (automático, sin preguntar)
La carpeta del skill es un repo git privado (`github.com/iniakiborges-rgb/aftermovie-skill`, rama `main`).
**Cada vez que modifiques `estilo.md`, `SKILL.md` o cualquier archivo de `scripts/`**, apenas termines ese cambio
(no al final de la sesión), hacé commit y push sin pedir confirmación:
```
cd ~/.claude/skills/aftermovie && git add -A && git commit -m "<qué cambió y por qué, en una línea>" && git push
```
- Mensaje concreto: p. ej. `estilo: destellos 6→4 frames (aprendizaje <Evento>)` o `build_montage: fix huecos en V1`.
- Nunca subas material de proyectos (clips, hojas, JSON de `~/Movies/aftermovie_work/`): solo viven fuera del repo.
- Si el push falla (sin red, sesión de gh vencida), avisale al usuario con el error; el commit queda local y se sube
  en el próximo push. No uses `--force`.

## Uso de Higgsfield (IA) — ahorrar créditos
Higgsfield es un recurso de apoyo, no la base del edit. Prioridad SIEMPRE en este orden:
1. Material grabado del evento (clips, audio, fotos del proyecto).
2. Herramientas nativas de DaVinci, gratis: títulos y animaciones en Fusion, transiciones, speed ramps, zooms/reencuadres, estabilización, Magic Mask, etalonaje, efectos de Resolve FX, plantillas propias.
3. Recursos gratuitos o que ya tengo (música, overlays, LUTs, plantillas).
4. Solo si nada de lo anterior lo resuelve bien: Higgsfield.

Sé proactivo: mientras trabajas, si detectas un hueco donde la IA aporte algo que no se consigue de otra forma (un plano que falta, un b-roll imposible de grabar, una intro especial, una imagen fija animada para cerrar), PROPÓNLO, pero no lo generes.
Cada propuesta debe incluir:
- Qué generarías y por qué no basta con el material o DaVinci.
- Alternativa sin IA, si existe.
- Coste estimado en créditos (usa la estimación de Higgsfield) y créditos que me quedan.

Reglas para estirar créditos:
- Nunca generes sin mi "sí" explícito.
- Agrupa las propuestas: como mucho unas pocas por edit, ordenadas por impacto.
- Prefiere lo barato: imagen antes que vídeo, clips cortos (3–5 s), una sola variante primero, y animar o reencuadrar en DaVinci en vez de generar de nuevo.
- Reutiliza lo ya generado en `~/Movies/aftermovie_work/<evento>/assets/higgsfield/` antes de crear algo nuevo.
- Guarda todo lo generado en `~/Movies/aftermovie_work/<evento>/assets/higgsfield/` e impórtalo en DaVinci en el bin "Higgsfield".
