# Changelog

Cambios notables para usuarios y colaboradores. `Unreleased` reúne el trabajo
que todavía no se ha publicado como release.

El [historial técnico de las fases 0–3](docs/DEVELOPMENT_HISTORY.md) conserva las
entradas originales con decisiones, referencias a la especificación y pruebas.
El estado del trabajo pendiente se mantiene en GitHub Issues.

## [Unreleased]

### Añadido

- `minmark_export`: comando para exportar a PDF las composiciones declaradas
  en el `.mdproject.toml` sin abrir el editor
  (`minmark_export <carpeta-proyecto> [salida.pdf]`); sin destino explícito
  escribe `<nombre-de-la-composición>.pdf` en la carpeta del proyecto. Se
  incluye en los tres paquetes de release: junto a `minmark.exe` en Windows
  (ZIP/MSI/bundle), en el `.tar.gz` de Linux y dentro de `minmark.app` en
  macOS; los scripts de empaquetado verifican su arranque (`--help`) con el
  mismo entorno aislado que el editor.

### Corregido

- Tests: `cargo test` de la UI ejecuta la suite unitaria una sola vez —
  `minmark_export` incluye `src/main.rs` vía `#[path]` y al tener cada bin
  su propio harness de tests, los mismos tests se compilaban y corrían dos
  veces.
- Windows: el stack gtk4-rs de la UI pasa de 0.9 a 0.11 (con `webkit6`
  0.4→0.6 y glib 0.20→0.22) para enlazar contra GTK 4.24. La serie 0.9
  referenciaba `gdk_win32_display_get_win32hcursor`, que GTK 4.24 movió a
  cabecera privada y ya no exporta (LNK2019 al compilar la UI con
  gvsbuild 2026.12.0); `Win32Surface::handle` y `MacosSurface::native`
  siguen disponibles en la serie nueva.

## [0.6.2] — 2026-11-24

### Corregido

- Preview: separación vertical entre tablas y callouts en ambos órdenes,
  con el mismo espaciado relativo que ya tiene el PDF.
- Split: el Preview sigue el desplazamiento y el cursor visible del editor,
  también al volver desde Editor y al escribir contenido nuevo al final. El
  seguimiento espera al render actualizado y usa las anclas del documento.
- Editor: guardar, deshacer, rehacer, aplicar formato y recargar el documento
  conservan el desplazamiento en Markdown y Visual. Cada pestaña recupera su
  posición al volver a ella y cerrar otra pestaña no lleva al inicio. Las
  búsquedas y los enlaces siguen desplazándose a su destino explícito.

## [0.6.1] — 2026-11-12

### Añadido

- `Open With…` (issue #72, §14.8): el menú contextual del explorador
  ofrece «abrir con» sobre archivos (la acción queda insensible en las
  carpetas y en la raíz del proyecto) con el selector de aplicaciones del
  sistema; elegir una app la lanza con el archivo elegido y cancelar,
  Escape o cerrar el diálogo no tiene efectos.

### Cambiado

- CLI (issue #72, ISSUE-021): `minmark .` —cualquier carpeta relativa—
  abre la carpeta canonizada como ventana de proyecto, igual que con una
  ruta absoluta; los archivos de la línea de comandos conservan su grafía.

### Corregido

- Editor: los controles de formato se abren explícitamente con `Ctrl+.`.
  Seleccionar texto con doble clic o arrastrando ya no abre un popover que
  capture los clics e interrumpa la selección, en Markdown y Visual.
- Diagramas DOT (§7.3.1, ADR-007): el SVG perdía el `viewBox` al convertir
  los glifos a contornos y el Preview solo reducía la caja, no el dibujo —
  un diagrama más ancho que el panel se salía del área visible mientras el
  PDF lo escalaba bien (paridad rota). El `viewBox` se restaura con el
  tamaño del SVG y ambas superficies dibujan de nuevo lo mismo.

## [0.6.0] — 2026-10-28

### Corregido

- Windows (#67): la barra lateral restaurada a un ancho pequeño desplazaba
  nombres y controles fuera del borde de la ventana — ahora se respeta el
  ancho mínimo del panel y la cabecera de toggles ya no existe (#70), por lo
  que no hay contenido que se corte; el Preview en ventana restaurada
  dejaba 28 px vacíos a la derecha y solapaba 24 px de las pestañas — la
  conversión GTK → HWND suma los márgenes de decoración para alinearlo; el
  editor incorpora márgenes propios que los tags sin sangría ya no anulan.
  Añadida verificación del ancho lateral mínimo y de las coordenadas reales
  del Preview en la autocomprobación (`--check-preview`), y la prueba de
  composición espera al primer documento cargado antes de consultar WebView2.

### Añadido

- Diagramas DOT (issue #68, §7.3.1, ADR-007): los bloques cercados
  ` ```dot ` con sintaxis Graphviz se renderizan como diagrama en Preview y
  PDF con el **mismo SVG** (paridad obligatoria). Motor Rust puro
  (`layout-rs`, MIT) encapsulado en `minmark-diagram`: sin red, sin binarios
  externos y sin motor de JavaScript. DOT inválido muestra el marcador
  visible `⚠ [diagrama no válido: …]` en ambas superficies (patrón ADR-002)
  y el fuente Markdown sigue siendo el bloque de código, visible y editable.
  El área del diagrama usa fondo claro para que los colores por defecto de
  DOT sean legibles también en tema oscuro (el DOT puede fijar los suyos).

### Cambiado

- Los toggles **Show All Files** y **Show Hidden Files** (issue #70, §14.4/
  §14.5) dejan la cabecera del explorador y pasan al menú **View**, en una
  sección propia al final: ítems marcables sobre acciones stateful booleanas
  `win.show-all-files` / `win.show-hidden-files`, sin aceleradores y con el
  estado por ventana — el menú refleja el filtro vigente, también cuando el
  panel cambia un filtro por código, y activarlos desde él o desde la
  Command Palette §38 actualiza el explorador sin releer el árbol;
  `Show All Files` sigue alimentando Quick Open (ISSUE-029).
- Barra lateral estrecha (issue #70): el explorador ya no lleva cabecera —
  su ancho mínimo pasa de 268px a **46px medidos**, regresión cubierta por
  tests—, las filas elipsan los nombres largos y el `Paned` exterior marca
  `shrink_start_child`, con lo que el ancho mínimo del explorador no se suma
  al de la ventana: el tamaño mínimo de la ventana lo marcan el editor y el
  preview, no el explorador.

### Limitaciones aceptadas (diagramas)

- La sintaxis es DOT (Graphviz), no mermaid: decisión del propietario que
  prioriza la paridad Preview/PDF y la promesa de dependencias lean (§4).
- Subconjunto de DOT validado (ADR-007): `shape` (elipse/círculo, caja,
  record, doble círculo), `rankdir` LR/TB, `style` solid/dashed/filled y
  `label`/`color`/`fillcolor`/`fontsize`/`penwidth`/`width`. Lo que el motor
  aplicaría mal o ignoraría (clusters, `diamond`, `rankdir=BT`, `fontcolor`,
  estilos combinados…) muestra el marcador visible en vez de deformarse.
- Tipografía de las etiquetas resuelta a contornos con fuentes empaquetadas
  (Liberation Sans + typst-assets): los glifos sin fuente empaquetada (p. ej.
  CJK) se dibujan con sustituto en ambas superficies por igual.
- El editor muestra el fuente como bloque de código; el diagrama renderizado
  vive en Preview/PDF.

## [0.5.0] — 2026-10-28

### Añadido

- Controles editoriales contextuales (fase 7, #29; §44): popover flotante
  anclado al cursor/selección del editor que se muestra solo cuando aporta
  utilidad — panel de texto (Heading 1–6, Bold, Italic, Strikethrough, Code,
  Link, Callout) con selección no vacía, «Edit link» con el cursor dentro de
  un enlace, controles de tono (note, info, tip, warning, danger, success)
  dentro de un callout y H1–H6 bajo el cursor en un heading; cursor plano
  sin selección lo mantiene oculto. Escape (y el clic fuera) lo cierra sin
  tocar el documento, `Ctrl+.` lleva el foco del editor a los controles
  —con foco en ellos, Tab los recorre, Enter/Space los activan (GTK
  nativo) y Escape los cierra devolviendo el foco al editor—, y cambiar de
  pestaña o de modo lo cierra sin aplicar nada a otra pestaña.
- Menús **Insert** (Link, Callout) y **Format** (Heading 1–6, Bold, Italic,
  Strikethrough, Code) en el orden §36 `File Edit View Insert Format Project
  Help`, sin toolbar permanente (§36/§44).
- Command Palette §38 (`Ctrl+Shift+P`): ventana fuzzy sobre las etiquetas de
  todos los comandos; Enter o doble click ejecutan el comando, Escape
  cierra.
- Atajos §39 nuevos, sin conflicto con los existentes: `Ctrl+Shift+B` Bold,
  `Ctrl+I` Italic, `Ctrl+K` Link, `Ctrl+Shift+X` Strikethrough,
  `Ctrl+Shift+C` Code, `Ctrl+1..6` Heading 1–6 y `Ctrl+Shift+P` Command
  Palette (`Ctrl+B` sigue siendo Toggle Explorer y `Ctrl+P` Quick Open).
- Cada acción editorial es UNA transacción de undo/redo (§8.5) que registra
  la selección anterior y posterior (§8.6): undo restaura la selección
  original y redo la resultante. Todas las vías de entrada — menús, atajos,
  Command Palette y popover — ejecutan la misma acción `win.*` con destino
  única `TabManager::apply_format_active`; el diálogo de enlace precarga la
  URL del enlace bajo el cursor y Cancelar (o Escape) no toca el documento.
  La ✕ de la Command Palette la oculta en lugar de destruirla: se reutiliza
  en la siguiente apertura.
- Controles para imágenes y tablas (fase 7, #30; §18, §26.3, §35): el
  popover §44 muestra «Edit Image» cuando el cursor o la selección caen
  dentro de un constructo imagen y «Table Attributes» dentro de una tabla —
  mismas garantías de foco, teclado y guardia de pestaña que los controles
  de #29 —, y los formularios precargan Ruta/Alt/ID/Ancho % e ID/Caption
  desde `format::context`. El menú **Insert** gana Image y Table junto a
  Link/Callout: `win.insert-image` abre el selector con los formatos §18.1
  (PNG, JPG/JPEG, SVG, WebP, GIF) y, solo al aceptar, copia el fichero a
  `<raíz>/assets/` con el renombrado §18.3 (`diagram.png`, `diagram-2.png`,
  …, nunca sobrescribe) e inserta la ruta RELATIVA a la carpeta del
  documento (`<raíz>` = raíz del proyecto o, en standalone, la carpeta del
  documento); `win.insert-table` pide filas/columnas (1–50 × 1–8, §35) y
  deja el esqueleto GFM con la selección en la primera celda de cabecera;
  `win.edit-image` y `win.edit-table-attrs` cambian SOLO los campos
  editados —título, caption, `clave=valor` extra y la tabla quedan byte a
  byte intactos— y un campo vacío quita su atributo. Cancelar, Escape o
  cerrar cualquier diálogo (incluido el selector) es cero cambios: ni
  copia, ni edición, ni transacción nueva. Los cuatro comandos comparten
  el destino único `TabManager::apply_format_active` con menús, atajos,
  paleta §38 y popover §44. Sin atajos nuevos: #30 no registra
  aceleradores (los de #39/#29 se conservan intactos).
- Controles para ecuaciones y citas (fase 7, #31; §24, §25.2, §26.4): el
  popover §44 muestra «Edit Equation» + «Equation Attributes» cuando el
  cursor o la selección caen dentro de una ecuación —los atributos SOLO
  para `$$…$$` de bloque (§26.4)— y «Edit Citation» dentro de una cita
  `[@…]`, con las mismas garantías de foco, teclado y guardia de pestaña
  que #29/#30. El menú **Insert** gana Equation y Citation:
  `win.insert-equation` envuelve la selección como LaTeX (monolínea `$…$`,
  multilínea `$$…$$`) o, sin selección, pide el LaTeX en un diálogo
  multilinea con diagnóstico EN VIVO —fuera del subconjunto ADR-002 se
  muestra el marcador «⚠ [math no soportado: …]» como aviso NO bloqueante:
  aceptar sigue siendo válido y el contenido se conserva visible y
  editable (§24) y SIN campos de atributos; `win.edit-equation` precarga
  el LaTeX del contexto y `MathEdit` sustituye SOLO el contenido LaTeX
  (marcadores y línea de atributos intactos); `win.equation-attrs` usa el
  MISMO formulario ID/Caption que Table Attributes para crear, reemplazar
  o eliminar la línea `{#id "caption"}` del bloque; `win.insert-citation` y
  `win.edit-citation` comparten un diálogo de items (clave + localizador)
  con añadir/quitar filas y autocompletado bibliográfico §25.3 (clave,
  autor, título y año) reutilizando `intelligence::citation_completions`
  con el popup de completado existente y cargando la MISMA bibliografía que
  la inteligencia de la fase 5. Los campos se validan contra la gramática
  que consumen parser y núcleo (§25.2): la clave admite letras, dígitos y
  `: . _ - * + / !` y el localizador no puede estar vacío ni contener `;`,
  `]` ni saltos de línea — fuera de esa gramática el diálogo RETIENE el
  error en abierto y no se cierra. Aceptar deja la cita en forma canónica
  `[@k1, loc; @k2]`; Cancelar, Escape o cerrar cualquier diálogo es cero
  cambios y sin transacción nueva. Los cinco comandos comparten el destino
  único `TabManager::apply_format_active` con menú Insert, paleta §38 y
  popover §44. Sin atajos nuevos: #31 no registra aceleradores (los de
  #39/#29 se conservan intactos).

### Limitaciones aceptadas (#29)

- Solo enlaces `[texto](url)`: wiki links y reference links no tienen
  controles contextuales.
- Code inline multilínea no es aplicable: `format::plan` lo rechaza y el
  botón Code queda inoperante en ese rango (el documento no se toca).
- Atajos configurables (§39) fuera de alcance: se registran solo los
  defaults sin conflicto; no hay editor de bindings.

### Limitaciones aceptadas (#30)

- El contenido de las celdas y la alineación de las columnas se editan
  escribiendo sobre el mismo buffer: los controles de tabla no los tocan.
- La detección de imagen y tabla sigue la sintaxis canónica: una tabla sin
  pipes extremos o sin fila de alineación, o una imagen cuyo bloque
  `{...}` esté separado por líneas en blanco, no se detecta como constructo
  y su botón contextual no aparece.
- `Edit Image` y `Table Attributes` no tienen ítem de menú §36: se activan
  desde el popover §44 y desde la Command Palette §38 sobre la MISMA
  acción `win.*`.
- El GIF se renderiza estático (§18.1): es comportamiento de Preview/PDF,
  no de edición.

### Limitaciones aceptadas (#31)

- La detección de `$…$` sigue la sintaxis canónica (§24): `$` escapados
  con `\`, `$` pegados a texto sin separador y ecuaciones multilínea en
  inline no se detectan como constructo, así que su botón contextual no
  aparece —el contenido sigue siendo editable escribiendo sobre el mismo
  buffer—; la detección de bloque exige `$$` en línea propia.
- El control de citas edita la lista de items (§25.2); el estilo CSL y la
  precedencia de citas son de render (§25.4) y no se tocan: «mantener CSL
  y precedencia efectivos» significa no romperlos.
- Los atributos `{#id "caption"}` existen SOLO para ecuaciones de bloque
  (§26.4): en inline `MathAttrs` no aplica y «Equation Attributes» no se
  muestra en el popover.
- Sin atajos nuevos para #31 (el contrato §UI lo pide documentado): Equation
  y Citation se activan desde el menú Insert, la Command Palette §38 y el
  popover §44; los aceleradores de #39/#29 siguen intactos.

### Verificación

- `cargo test` del binario UI: 130 en verde (12 ignorados que requieren
  sesión gráfica) y `cargo clippy --all-targets` sin avisos nuevos respecto
  al HEAD (mismo conjunto de 15 avisos preexistentes del toolchain 1.98).
- Las seis pruebas gráficas nuevas corren bajo Xvfb con `--ignored`:
  Bold vía `win.format-strong` con selección y undo únicos, diálogo de
  enlace cancelado byte a byte idéntico, popover oculto con cursor
  plano/visible con selección, cambio de pestaña y de modo con el popover
  abierto sin aplicar nada, retonado de callout desde el popover y Command
  Palette ejecutando un comando vía `win.*`.
- Fase 7 #30: `cargo test` del binario UI con 144 en verde (los 130 previos
  más 14 headless de #30: comandos hasta el receptor, cancelar formulario
  sin acción, límites §35, parseo de campos —caption verbatim incluido—,
  plan de importación §18.3/§17, validadores, `apply_format_active` de
  imagen/tabla con la regresión del caption precargado con espacios y el
  smoke de render de imagen/tabla editadas con atributos) y 19 ignorados
  gráficos. `cargo clippy --all-targets` reproduce el recuento del HEAD
  (15 avisos bin, 15 de `qa_preview` y 22 del target de test, con el
  mismo reparto de tipos: sin avisos nuevos). Los seis tests gráficos
  nuevos corren cada uno bajo su propio `xvfb-run … --ignored
  --test-threads=1`: edición de imagen con y sin atributos conservando los
  bytes ajenos, diálogo de imagen Cancelar/Escape byte a byte idéntico sin
  transacción nueva, esqueleto de tabla con validación de límites en
  abierto, atributos de tabla creando/reemplazando solo su línea,
  importación a `assets/` con renombrado §18.3 y ruta relativa §17 (proyecto
  y standalone; cancelar no copia) y guardia de pestaña/modo sobre
  «Edit Image». Los 13 tests gráficos previos siguen en verde. El smoke de
  render (§Verificación) comprueba en HTML del Preview que la imagen editada
  `{#fig:…}` y la tabla con `{#tbl:… "caption"}` producen su numeración y
  pie §26.5.
- Fase 7 #31: `cargo test` del binario UI con 153 en verde (los 144 previos
  más 9 headless de #31: comandos hasta el receptor, cancelar formularios
  sin acción, derivación de la forma canónica `$…$`/`$$…$$`, `MathAttrs`
  reutilizando los campos de Table Attributes, parseo de items de cita con
  localizador, `format::context` de ecuación/cita, `apply_format_active` de
  ecuaciones y citas —no-op, fuera de constructo y UNA transacción por
  acción— y el smoke de render de ecuación editada + cita compuesta con
  bibliografía) y 25 ignorados gráficos. `cargo clippy --all-targets`
  reproduce el recuento del HEAD (15 avisos bin, 15 de `qa_preview` y 22
  del target de test, sin avisos nuevos). Los seis tests gráficos nuevos
  corren cada uno bajo su propio `xvfb-run … --ignored --test-threads=1`:
  edición de ecuación válida con el popover inline SIN «Equation
  Attributes» y Escape byte a byte idéntico, ecuación no soportada con el
  marcador ADR-002 visible, contenido editable, aceptación válida y cancelar
  limpio, atributos de ecuación creando/reemplazando/quitando solo su línea
  del bloque (y sin botón en inline), inserción y edición de citas con
  items múltiples y locator (añadir y quitar filas, precarga desde el
  contexto), autocompletado bibliográfico §25.3 —clave y autor con
  `intelligence::citation_completions`, Enter acepta la fila, sin
  coincidencias cierra el popup, Escape cierra SOLO el popup y un segundo
  Escape cancela sin tocar el documento— y guardia de pestaña/modo sobre
  «Edit Equation»/«Edit Citation». Los 19 tests gráficos previos siguen en
  verde. El smoke de render comprueba en HTML del Preview la ecuación
  editada (math con el LaTeX nuevo en `aria-label`) y la cita resuelta con
  la bibliografía §25.4 sin rastro de la cita original.

## [0.4.3] — 2026-10-26

### Corregido

- Las ecuaciones inline cuyo primer carácter es Unicode (por ejemplo
  `$α_0$`) podían cerrar la app al escribir, abrir o guardar. El analizador
  conserva los límites UTF-8 y tolera también las ecuaciones incompletas.
- Windows: Guardar un documento nuevo, Guardar como y otros selectores de
  archivos podían cerrar el proceso con «No GSettings schemas are installed
  on the system». El ZIP y el MSI incluyen los schemas de GTK compilados, y
  la app los localiza junto al ejecutable. Un paquete incompleto muestra un
  error recuperable y conserva el documento abierto.
- Preview nativa de Windows y macOS: su tamaño se actualiza al redimensionar
  la ventana y cambiar las vistas; el layout de la caja anfitriona impedía
  que GTK llamara a la actualización. En Windows también se convierte la
  escala lógica de GTK a píxeles físicos, incluido el DPI fraccionario.
- Cerrar una pestaña guardada con Ctrl+W y confirmar una sobrescritura externa
  ya no mantienen préstamos del modelo durante el refresco de la interfaz,
  que podían provocar un cierre por `RefCell`.

### Verificación y limitaciones

- La autocomprobación `--check-preview` comprueba también el guardado y la
  sobrescritura confirmada, cierre de pestaña, redimensionado, cambios
  Split/Preview y barra lateral. Abre y cancela un selector real en
  Windows/Linux; en macOS esa interacción requiere comprobación manual.
  En Windows incluye maximizar/restaurar.
- La regresión de Unicode cubre parseo, highlighting y modo Visual con
  caracteres de dos, tres y cuatro bytes y sus prefijos durante la edición.
  El diagnóstico gráfico edita una ecuación Unicode en el editor real y
  activa el mismo comando de guardado de Ctrl+S.
- Las comprobaciones del paquete Windows eliminan el GTK del entorno de
  compilación para detectar recursos ausentes en una instalación real.
- La build Windows fija la versión de gvsbuild al GTK validado, y la
  instalación de dependencias Linux acota esperas de red y evita preguntas
  interactivas en CI.
- La CI de Linux ejecuta los seis escenarios gráficos de integración en
  Xvfb, además de la lógica de UI.
- Registro y alcance de la validación adelantada de fase 8:
  [estabilidad Windows](docs/qa/estabilidad-windows-2026-10-25.md).
- Sigue pendiente la matriz manual de instalación/desinstalación MSI en
  Windows 10/11, los cambios entre monitores con distinto DPI y la
  interacción del selector nativo de macOS.

## [0.4.2] — 2026-10-25

### Añadido

- `minmark --check-preview`: autocomprobación de la Preview (pinta el
  documento, sigue las ediciones, funciona sobre una «Sin título» recién
  abierta y rindea el tema oscuro con contraste real) para diagnosticar
  instalaciones reales con un comando; los paquetes la ejecutan en CI (#57).

### Corregido

- Windows: la Preview salía en blanco siempre. WebView2 creaba su carpeta de
  datos junto al ejecutable (su comportamiento por defecto) y el MSI instala
  en `Program Files`, donde un usuario normal no puede escribir: el entorno
  del motor no se creaba y nada llegaba a pintarse. Usa ahora la carpeta por
  usuario `%LOCALAPPDATA%\minmark\webview2` (#57).
- Windows y macOS: los fallos de enganche o colocación de la vista nativa del
  Preview dejan rastro en stderr (antes eran retornos silenciosos) y el
  controlador de WebView2 se reintenta si el `realize` llega antes de que
  exista la superficie o el HWND (#57).
- macOS: el `INSTALL.txt` del paquete recomendaba abrir con «clic derecho →
  Abrir», atajo que Apple eliminó en macOS Sequoia; documenta la vía actual
  (Ajustes → Privacidad y seguridad → «Abrir de todas formas») (#57).

### Verificación y limitaciones

- 422 pruebas del core (Linux, Windows Server 2022 y macOS 15), 119 de UI
  (6 ignoradas: requieren sesión gráfica) y 23 de la política de release
  pasan; la suite de UI completa corre ahora también en Windows y macOS.
- La autocomprobación del Preview (`minmark --check-preview`) pasa en los
  tres SO, tanto sobre el binario como sobre los paquetes que genera la CI
  (fichero, edición, «Sin título» y tema oscuro con contraste real).
- El fix de Windows (carpeta de datos de WebView2) está verificado en CI con
  el paquete generado; queda pendiente la confirmación sobre una instalación
  MSI real en el equipo del usuario.
- macOS: el fallo de Preview reportado no se reproduce en CI ni con el
  binario ni con el `.app`; queda pendiente la verificación en el equipo del
  usuario con `minmark --check-preview` (#57).
- Siguen abiertos la lectura de Preview con Orca (#39) y las fuentes CJK de
  paginado/PDF (#40).

## [0.4.1] — 2026-10-22

### Añadido

- La barra de pestañas muestra una «X» en cada pestaña que cierra esa pestaña
  concreta (#52): no cambia la pestaña activa salvo que se cierre ella, pide
  la misma confirmación que Close Tab cuando tiene cambios sin guardar y
  mantiene siempre ≥1 pestaña.

### Corregido

- La pestaña activa usa grises y un subrayado discreto en lugar del color de
  acento del escritorio.
- Los cambios externos de un archivo se explican con un aviso visible y
  acciones para recargar desde disco o guardar una copia. La recarga pide
  confirmación antes de descartar cambios sin guardar; los guardados propios
  ya no generan falsos avisos de cambio externo.
- La compilación de la UI deja de avisar por cuatro métodos usados solo en
  tests. El ejemplo de desarrollo abre `README.md`, incluido en el repositorio.

### Verificación y limitaciones

- 422 pruebas del core (Linux, Windows Server 2022 y macOS 15), 119 de UI
  (5 ignoradas: requieren sesión gráfica) y 23 de la política de release
  pasan; la matriz de CI compila y empaqueta Linux, Windows y macOS.
- Las cinco pruebas gráficas se ejecutan una por proceso sobre una sesión
  X11 real y la revisión visual de la app queda en
  [docs/qa/evidence](docs/qa/evidence): barra con la «X» por pestaña, la
  confirmación de descarte y la barra del binario ejecutándose.
- Siguen pendientes la QA manual de Windows y macOS, la lectura de Preview
  con Orca (#39) y las fuentes CJK de paginado/PDF (#40).

## [0.4.0] — 2026-10-21

### Añadido

- [Cómo citar minmark](docs/CITING.md) y [`CITATION.cff`](CITATION.cff) en la
  raíz, con referencia APA y BibTeX exportable desde GitHub.
- [Documento de demostración](docs/SHOWCASE.md) con todo el dialecto: énfasis,
  listas y tareas, tablas, imágenes, colores inline, callouts, matemáticas,
  citas y bibliografía, notas, referencias cruzadas y front matter.
- Portabilidad del core a Windows y macOS: los siete crates del core compilan
  y pasan sus tests en los tres sistemas operativos. `minmark-fs` vigila con
  `inotify` en Linux, con `ReadDirectoryChangesW`/FSEvents vía `notify` en
  Windows/macOS (§46: notificaciones nativas, sin rescaneo) y adapta symlinks,
  permisos y papelera (XDG en Linux; Papelera de reciclaje y `~/.Trash` vía
  `trash` en Windows/macOS). El descubrimiento de directorios por SO vive en
  `minmark_config::dirs`, con las ubicaciones XDG de Linux byte-idénticas. La
  matriz de CI ejecuta ahora el workspace completo del core también en
  Windows y en macOS 15 ([CI](docs/CI.md),
  [BUILDING](BUILDING.md)).
- Preview multiplataforma
  ([ADR-005](docs/adr/005-preview-multiplataforma.md)): el motor del Preview
  se oculta tras `PreviewEngine` con tres implementaciones — WebKitGTK en
  Linux (sin cambio de comportamiento), WebView2 en Windows y WKWebView en
  macOS — con el mismo HTML/CSS, los mismos scripts de actualización y la
  misma política de enlaces y navegación.
- Ejecutables por sistema operativo en cada release (§50.2): `.tar.gz`
  (Linux), MSI y ZIP portable (Windows 10/11 x86-64, con el prerrequisito
  WebView2 en el bundle) y `.app` en `.dmg`/`.tar.gz` (macOS arm64), con
  `SHA256SUMS` común. Los paquetes se construyen en los runners de GitHub y
  la disponibilidad y sus límites se documentan en [CI](docs/CI.md) y
  [BUILDING](BUILDING.md).

### Corregido

- El parser interpretaba `::: tipo` y `$$` dentro de fences de código como
  callouts y ecuaciones de bloque, en contra de §7.4.1 («código primero»). Los
  fences de `` ` `` y `~` protegen ahora su contenido también frente a las
  extensiones de bloque.
- Portabilidad del core a Windows y macOS: la rama XDG de
  `minmark_config::dirs` evalúa la absolutitud con semántica POSIX («empieza
  por `/`») en cualquier host — antes `Path::is_absolute` de Windows rechazaba
  bases XDG como `/home/ana` —, y `minmark-fs` fija el namespace canónico de
  las raíces vigiladas y de las claves de evento del backend `notify`
  (macOS: `/var/folders/…` frente a `/private/var/folders/…`), incluida la
  síntesis de bajas cuando un directorio desaparece. Las ubicaciones y el
  comportamiento de Linux siguen siendo byte-idénticos.
- Rutas de proyecto en Windows y compilación de la UI en Windows/macOS:
  `minmark-fs` normaliza el namespace canónico eliminando el prefijo verbatim
  de Windows (`\\?\C:\…` → `C:\…`, `\\?\UNC\…` → `\\servidor\…`), de modo que
  las comparaciones por prefijo dejan de clasificar rutas internas del
  proyecto como ajenas (§48); toda canonicalización del core y de la UI pasa
  por esa vía única. El resolutor admite las rutas absolutas de Windows
  (`C:\…`, `\\servidor\…`) como internas del filesystem y `has_scheme` ya no
  toma la unidad `X:` por un esquema de URL. En la UI el watcher pasa a ser el
  nativo multiplataforma, la tabla de dependencias de macOS se activa de verdad
  (`cfg(target_os = "macos")`) y el host de WKWebView implementa el
  subclaseado GTK y los marcadores de hilo principal que exige objc2.

### Verificación y limitaciones

- 422 pruebas del core (Linux, Windows Server 2022 y macOS 15), 115 de UI
  (3 ignoradas, preexistentes) y 23 de la política de release pasan; la
  matriz de CI compila, empaqueta y hace smoke tests de los tres paquetes
  (`.tar.gz`, MSI + bundle Burn + ZIP portable, `.dmg`/`.tar.gz`).
- Pendientes la QA manual de Windows y macOS (instalación y desinstalación
  del MSI, apertura del `.app`, Preview con scroll, edición y enlaces), la
  lectura del contenido de Preview con Orca (#39) y las fuentes CJK de
  paginado/PDF (#40).

## [0.3.0] — 2026-10-20

### Añadido

- Fase 6: composiciones multiarchivo declaradas en `.mdproject.toml`
  (`[[composition]]`), con Preview combinado (continuo o paginado) y exportación
  de un único PDF desde **Project → Preview Composition** y **File → Export
  Composition PDF**. Enlaces, referencias cruzadas y numeración entre archivos
  incluidos se resuelven como internos del documento final; los niveles de
  heading se preservan y `page_break_between_files` separa archivos. Documentación:
  [Composiciones](docs/COMPOSITIONS.md).
- Cabeceras y pies de página configurables (`pdf_header`/`pdf_footer`) con las
  variables `{title}`, `{author}`, `{project}`, `{chapter}`, `{page}`, `{pages}`
  y `{date}`, posición de número de página en las seis ubicaciones de §32.8 y
  tamaño de página Custom en mm configurable.
- Fuentes base incluidas (sans-serif, serif y monoespaciada) sin depender de las
  fuentes del sistema en PDF, Preview paginado y matemáticas; `{{pagebreak}}`
  muestra un separador discreto en el modo Visual.
- Fase 5: ecuaciones LaTeX compuestas, bibliografía BibTeX/CSL local, citas y
  autocompletado, notas al pie, numeración académica y TOC.
- Preview paginado comparte la composición de páginas, notas y TOC del PDF.
- Fixtures, suite y [registro de QA académica](docs/qa/registro-ejecucion.md).
- Exportación PDF con el ajuste de tablas §35.2 (ISSUE-027): una tabla que no
  cabe se reduce proporcionalmente hasta `table_min_font_pt` (defecto 8 pt) sin
  perder el reparto multipágina ni el caption debajo; si ni siquiera el suelo
  cabe, la exportación se detiene nombrando la tabla problemática —caption
  expandido, ID o nº de orden por orden de documento— con el mensaje
  `error de composición PDF: panicked with: "<tabla>: no cabe en el ancho
  disponible con table_min_font_pt=8pt (§35.2)"` en lugar de recortarla.
  Una tabla que ya cabe nunca se amplía, aunque el cuerpo esté por debajo del
  suelo. Los anchos se miden siempre a la tipografía del cuerpo (sin heredar
  la medida de notas al pie) y como runs sin quiebre que solo parten en
  espacio/tab ASCII; el reparto de columnas se emite con anchos calculados en
  Typst que respetan la mínima por columna (Typst 0.13.1 no admite `minmax`),
  de modo que ningún token inseparable sale del área de texto. Documentación:
  [Composiciones](docs/COMPOSITIONS.md).

### Cambiado

- El editor ajusta visualmente las líneas largas al ancho de la vista
  (`WrapMode::WordChar`): el texto se parte solo en pantalla, sin insertar
  saltos de línea en el documento y sin scroll horizontal. Es un cambio solo
  visual sobre el `wrap-mode` `GTK_WRAP_NONE` de §34.2 en la vista de edición;
  Preview y PDF no cambian.

### Corregido

- La exportación PDF se detenía con «No se puede resolver la imagen: …» cuando
  el documento referenciaba un recurso por su ruta absoluta del filesystem
  (p. ej. `/home/…/imagen.png`), aunque el Preview la mostraba bien: el
  resolutor interpreta ahora una ruta absoluta que cae dentro del proyecto
  como su path relativo (§17/§48, symlinks incluidos) y sigue marcando
  `Missing` todo lo que sale de la raíz. La lectura `/x` = `x` desde la raíz
  del proyecto conserva su prioridad; navegación y diagnósticos de enlaces
  aplican el mismo criterio que Preview y PDF.
- El autocompletado expone la sugerencia seleccionada al lector de pantalla,
  conserva el foco del editor y restaura su nombre accesible al cerrar el popup.
- Tabla PDF de varias columnas, composición de fracciones y aislamiento de
  glifos SVG; exportación con los ajustes vigentes del buffer sin guardar.

### Verificación y limitaciones

- 412 pruebas del core y 115 de UI (3 ignoradas, preexistentes) pasan en Linux;
  el core se verifica además en Windows y macOS. Integración gráfica en
  X11/Wayland, capturas y PDF multipágina inspeccionados; Orca anuncia
  sugerencias de citas.
- Pendientes la lectura del contenido de Preview con Orca (#39) y las fuentes
  CJK de paginado/PDF (#40). Clippy de los paquetes modificados pasa con
  warnings; el workspace conserva un error previo en `minmark-fs`.

## [0.2.0] — 2026-10-13

### Añadido

- Navegación de enlaces con Ctrl+Click/Ctrl+Enter en Markdown y Visual y desde
  Preview; autocompletado de archivos y headings, diagnósticos de enlaces rotos,
  wiki links opcionales y vistas temporales de outline y backlinks.
- Referencias cruzadas a IDs de headings, figuras, tablas y ecuaciones,
  coherentes en Preview/PDF, con idioma español/inglés y numeración configurable.
- Pies de figura numerados a partir del texto alternativo. El PDF incorpora
  las imágenes locales mediante recursos en memoria.
- Resolución compartida de destinos y anclas, con buffers sin guardar,
  archivos ignorados, Unicode y límites del proyecto. Índice reconstruible v3
  con IDs de objetos y timestamps con nanosegundos.
- CI del core en Linux, Windows y macOS; compilación y paquete de la app Linux
  x86_64 con licencias y checksums.

### Corregido

- Preview se actualiza sin recargar la página y sigue el bloque editado cuando
  queda fuera de vista, conservando el scroll en otros refrescos.
- Las flechas mantienen visible la selección en Quick Open, outline, backlinks
  y autocompletado, sin quitar el foco al campo de escritura.

### Verificación y limitaciones

- 335 pruebas del core, 89 de UI y una integración gráfica GTK pasan. Revisión
  manual de los siete pasos de Markdown Intelligence y proyecto de 1000 notas.
- Exportación PDF revisada con buffer sin guardar, menú/atajo, cancelación,
  sobrescritura, destino no escribible y recuperación tras un error del motor.
- Pendientes las comprobaciones con lector de pantalla, Wayland y confirmación
  manual específica del seguimiento de Preview al escribir; este último tiene
  cobertura gráfica automatizada. Detalles en
  [la guía de fase 4](docs/MARKDOWN_INTELLIGENCE.md).
- La aplicación distribuida es para Linux x86_64 (Ubuntu 24.04 y compatibles),
  con GTK ≥ 4.10 y WebKitGTK 6.0. Windows/macOS tienen pruebas de core, no binarios
  de escritorio. Funciones académicas ampliadas, composición y controles
  contextuales siguen en desarrollo.

## [0.1.1] — 2026-10-13

### Cambiado

- Exportación PDF desde `File → Export PDF` y `Ctrl+E`, sin botón adicional
  en la barra de menús.
- Core y UI comparten `target/` para reutilizar dependencias compiladas.
  Desarrollo omite información de depuración y caché incremental; release
  elimina los símbolos del ejecutable para reducir el espacio ocupado.
- Guía de compilación e instalación actualizada, con instrucciones para
  liberar los archivos de compilación después de copiar el ejecutable.

### Eliminado

- Prototipos de la Fase 0 y benchmarks históricos, incluidos los corpus locales.
  Las decisiones de arquitectura conservan sus métricas de referencia.

### Corregido

- Error de compilación por la referencia a `gtk::Button` del botón PDF retirado.

## [0.1.0]

### Añadido

- `CODEOWNERS` con `@ximocm` como revisor de todos los archivos y flujo de
  contribución por pull request para el repositorio público.

- Aplicación Linux en Rust con GTK4 y WebKitGTK: pestañas, ventanas múltiples,
  apertura de archivos y carpetas, diálogos nativos y atajos de teclado.
- Edición Markdown con deshacer/rehacer y modo Visual editable sobre el mismo
  documento. Visual admite encabezados, énfasis, enlaces, código, citas, listas,
  tablas, etiquetas de imagen, callouts y colores inline; permite revelar la
  sintaxis del elemento bajo el cursor.
- Parser CommonMark/GFM con extensiones propias, vista previa HTML y temas
  claro, oscuro y del sistema.
- Modo proyecto: explorador, importación de Markdown, operaciones de archivos,
  actualización de referencias al renombrar o mover, índice incremental y
  detección de cambios externos.
- Búsqueda y reemplazo en archivo y proyecto, opciones de expresiones regulares
  y reemplazo masivo deshacible.
- Quick Open con búsqueda fuzzy, archivos recientes, salto a línea y búsqueda
  de encabezados del documento o proyecto.
- Guardado atómico, preservación de LF/CRLF, validación de rutas y
  almacenamiento de snapshots en el core.
- Motor PDF básico del core basado en Typst, fuentes embebidas y traducción
  de un subconjunto de LaTeX a Typst para matemáticas.
- Especificación, decisiones de arquitectura y
  prototipos con resultados de benchmarks.
- Guías de compilación, contribución y publicación en GitHub, índice de
  documentación y plantillas de errores, propuestas y pull requests.

### Cambiado

- Licencia del proyecto cambiada de PolyForm Noncommercial 1.0.0 a Apache-2.0.
  Actualizados los manifiestos, la documentación y el diálogo Acerca de;
  añadido `NOTICE` con la atribución de autoría.

- Seguimiento trasladado a GitHub Issues; eliminados los archivos de issues
  locales y actualizado el flujo de contribución y las plantillas.

- Historial Git reiniciado con un commit inicial limpio; corpus de benchmarks
  conservados localmente y excluidos del repositorio.

- README reorganizado para distinguir funciones disponibles de trabajo futuro.
- Documentación de arquitectura y prototipos actualizada; comandos desde la
  raíz del repositorio con manifiestos explícitos y lockfiles conservados.
- Historial técnico extenso separado de las notas de cambios para usuarios.
- Especificación actualizada hasta SRS v1.3: gramática de extensiones,
  configuración y gestión de límites de snapshots.

### Corregido

- Comandos con diálogos que no respondían por una referencia débil inválida.
- Fallo de arranque de WebKit en sistemas donde no funciona `bwrap`: se detecta
  la situación y se desactiva su sandbox. La limitación de aislamiento se
  explica en [BUILDING.md](BUILDING.md).
