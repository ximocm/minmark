# Campaña QA de Windows — plan de ejecución

Preparada el 2026-12-30. Seguimiento: [#32](https://github.com/ximocm/minmark/issues/32)
(plan de fase 8), [#33](https://github.com/ximocm/minmark/issues/33) (port),
[#34](https://github.com/ximocm/minmark/issues/34) (CI y distribución) y
[#35](https://github.com/ximocm/minmark/issues/35) (paridad y cierre).

Este documento es la suite que se ejecuta en hardware Windows 10/11 x86-64
(máquinas o VM reales; CI y WSL no la sustituyen). Los resultados se registran
en un informe fechado `docs/qa/windows-AAAA-MM-DD.md` con el formato de
[windows-2026-10-27.md](windows-2026-10-27.md) y
[estabilidad-windows-2026-10-25.md](estabilidad-windows-2026-10-25.md):
entorno, tabla de resultados, fallos corregidos y límites.

## Base y entornos

- Base: release vigente (etiqueta y commit registrados en el informe).
- Cuatro entornos de ejecución: **Win10 MSI**, **Win10 ZIP**, **Win11 MSI**,
  **Win11 ZIP**. Cada combinación en un sistema limpio (sin GTK, sin Rust,
  sin recursos de build heredados); anotar `winver` (versión y build).
- Artefactos de la release: MSI, ZIP portable y `SHA256SUMS`. Verificar los
  hashes de ambos paquetes contra el fichero antes de instalar.
- Fixtures: copiar [fixtures/](fixtures/) (`academic.md`, `references.bib`,
  `extra.bib`, `author-year.csl`) a una carpeta temporal; no trabajar sobre
  documentos reales.
- Dato local esperado: índices y snapshots bajo el directorio de datos del
  usuario, estado del explorador en su fichero de estado (README «Archivos y
  datos locales»); en Windows, comprobar la ubicación real y anotarla.

## Watchlist de regresiones (fallos ya corregidos)

Repetir cada punto en los cuatro entornos; cualquier reaparición es un fallo
de regresión P0:

1. **Schemas GSettings** empaquetados y compilados: `Ctrl+S` sobre «Sin
   título» no cierra el proceso (fallo de 2026-10-25).
2. **Maximizar**: editor, separador y Preview alineados, sin zonas blancas
   ni solapes (WebView2 conserva su caja tras `size_allocate`).
3. **Ventana restaurada**: geometría del Preview correcta con los márgenes
   CSD sumados (sin margen vacío de 28 px ni solape de 24 px).
4. **Barra lateral estrecha** (p. ej. 160 px): cabecera en dos filas, sin
   coordenadas X negativas ni controles fuera de la ventana.
5. **Controlador WebView2 asíncrono**: el Preview combinado no agota el
   plazo al consultar JavaScript.
6. **`--check-preview`** sale 0 desde ambos paquetes y desde rutas con
   espacios y Unicode.

No bloqueantes, conocidos: aviso `win32 session dbus binary not found`;
error de enlace `gdk_win32_screen_get_type` solo en build de desarrollo sin
optimizar (la release, que es la que se distribuye, pasa); WebView2 puede
enviar sus propios diagnósticos a Microsoft (README «Privacidad en
Windows»).

## Casos

Convenciones de la suite de fase 5: prioridad P0/P1/P2; si el entorno falta,
se registra **Bloqueado**, nunca Pasado. Cada caso se ejecuta en los cuatro
entornos salvo indicación contraria.

### WIN-01 · Entornos limpios y checksums

**Prioridad:** P0. **Perfil:** cualquiera. **Antes:** sistemas sin recursos
de build.

1. Descargar MSI, ZIP y `SHA256SUMS` de la release.
2. Verificar SHA-256 de MSI y ZIP contra el fichero.
3. Registrar versión de Windows (`winver`), build, versión de minmark y
   commit de la base.

**Esperado:** hashes coincidentes; entorno anotado. Un hash que no cuadre
invalida toda la campaña: detener y reportar.

### WIN-02 · Instalación y desinstalación MSI

**Prioridad:** P0 (cierra #34). **Antes:** WIN-01 pasado.

1. Instalar el MSI (todas las opciones por defecto; probar también «para
   todos los usuarios» si el MSI lo ofrece).
2. Arranque desde el menú Inicio; `--check-preview` en consola.
3. Abrir un proyecto, editar, exportar PDF.
4. Desinstalar desde «Aplicaciones»; comprobar que se retira el programa.

**Esperado:** instalación y desinstalación completas; sin residuos que
impidan reinstalar; los documentos del usuario nunca se borran al instalar
ni desinstalar; el arranque, la Preview y el PDF funcionan desde el MSI
instalado.

### WIN-03 · ZIP portable desde otra carpeta

**Prioridad:** P0 (cierra #34). **Antes:** WIN-01 pasado.

1. Extraer el ZIP en una ruta con espacios y Unicode (p. ej.
   `C:\Users\<usuario>\Descargas\mis apps ✓\`).
2. Ejecutar `minmark.exe` estando el directorio actual en otra carpeta;
   `--check-preview` sale 0.
3. Crear un documento, guardarlo con el selector nativo y editarlo.
4. Borrar la carpeta completa del ZIP: el programa desaparece sin tocar
   documentos ni datos locales del usuario.

**Esperado:** ejecución sin instalación; el ZIP no escribe fuera de su
carpeta más allá de los datos locales anunciados (registrar dónde quedan);
retirar el ZIP no borra documentos.

### WIN-04 · Dependencias de ejecución en sistema limpio

**Prioridad:** P0 (cierra #34). **Antes:** máquina sin GTK, sin WebView2 SDK
de desarrollo, sin variables de recursos heredadas.

1. Arrancar ambos paquetes con el PATH mínimo del sistema.
2. Verificar Preview (WebView2 Evergreen), fuentes base, licencias y avisos
   incluidos en el paquete.

**Esperado:** ambos paquetes arrancan, renderizan Preview y exportan PDF en
una máquina que solo tenga el runtime WebView2 Evergreen; si falta, el
instalador/bundle lo gestiona (WIN-02) o se documenta como prerrequisito.

### WIN-05 · Archivos: Unicode, espacios y saltos de línea

**Prioridad:** P0 (cierra #33). **Antes:** carpetas con nombre en Unicode y
con espacios.

1. Abrir, editar y guardar archivos con nombres Unicode/acentos/espacios.
2. Crear documentos con LF y con CRLF; verificar que se conservan al guardar.
3. Editar y matar el proceso durante el guardado (administrador del tareas):
   al reabrir, el archivo está completo o el anterior, nunca corrupto
   (guardado atómico).

**Esperado:** texto UTF-8 verificado en disco; LF/CRLF preservados; el
guardado atómico no deja archivos a medio escribir.

### WIN-06 · Recuperación y snapshots

**Prioridad:** P0 (cierra #33/#35: «archivos y recuperación»).

1. Editar un documento sin guardar; cerrar la pestaña: la confirmación
   ofrece guardar/descartar.
2. Matar el proceso con cambios sin guardar; reabrir: los snapshots del
   core permiten recuperar el trabajo perdido (registrar qué se recupera).
3. Modificar un archivo desde fuera (otro editor) con la pestaña limpia y
   con la pestaña modificada: recarga en silencio vs. aviso de conflicto.

**Esperado:** sin pérdida de datos; los avisos de conflicto no sobrescriben
en silencio (mismas promesas que en Linux).

### WIN-07 · Proyecto, búsqueda, Quick Open e índice

**Prioridad:** P0 (cierra #35).

1. Abrir una carpeta de proyecto (`Ctrl+Shift+O`); explorador con
   `Ctrl+B`; abrir archivos desde el explorador.
2. Buscar en el proyecto (`Ctrl+Shift+F`) y en el archivo (`Ctrl+F`/`Ctrl+H`).
3. Quick Open (`Ctrl+P`): recientes primero, sin duplicados; `:N` salta a
   línea, `@heading` del documento, `#heading` del proyecto.
4. Cerrar y reabrir el proyecto: el índice se conserva y reutiliza.

**Esperado:** todos los flujos de proyecto de las fases anteriores funcionan;
la búsqueda y el índice no dependen de red.

### WIN-08 · Editor: vistas, historial y selector nativo

**Prioridad:** P0 (cierra #33/#35).

1. Alternar Markdown/Visual (`Ctrl+Alt+M`) con cambios sin guardar: el
   documento, la selección y undo/redo se conservan en ambas representaciones.
2. Deshacer/rehacer (`Ctrl+Z`/`Ctrl+Shift+Z`) tras cada operación.
3. Guardar (`Ctrl+S`), guardar como (`Ctrl+Shift+S`) y cerrar (`Ctrl+W`) con
   el selector nativo de Windows: cancelar no produce acción; guardar archivo
   nuevo funciona; cerrar pestaña modificada pide confirmación.

**Esperado:** selector nativo utilizable y cancelación sin efectos; el
indicador de cambios sigue al guardar.

### WIN-09 · Preview: vistas, temas y ediciones vivas

**Prioridad:** P0 (cierra #35).

1. Preview continuo y paginado; modo split (`View → Split`) y preview solo.
2. Editar sin guardar: el Preview refleja el cambio (tema claro y oscuro).
3. Redimensionar, maximizar/restaurar, mostrar/ocultar barra lateral:
   geometría correcta en cada combinación (watchlist 2–4).

**Esperado:** la Preview pinta y sigue al editor; sin zonas blancas,
solapes ni desalineaciones en ningún tamaño.

### WIN-10 · Navegación: enlaces, wiki links, backlinks y outline

**Prioridad:** P1 (cierra #35).

1. `Ctrl+Click` y `Ctrl+Enter` sobre enlaces internos y externos; volver.
2. Wiki links opcionales y backlinks (`Ctrl+Alt+B`); outline (`Ctrl+Alt+O`)
   y salto desde el outline.

**Esperado:** navegación interna completa; los enlaces externos se abren en
el navegador predeterminado sin bloquear la app.

### WIN-11 · Académico: matemáticas, CSL, notas, numeración y TOC

**Prioridad:** P0 (cierra #35; suite ACA de fase 5 sobre Windows).

1. Abrir la copia de fixtures en split; revisar `academic.md`: ecuaciones
   inline y display con número, citas simples/múltiples/locator, notas,
   numeración por capítulo y TOC.
2. Cambiar el estilo a `author-year.csl` y exportar; volver a IEEE.
3. Añadir `[@missing]` y un `.bib` roto: diagnóstico visible, sin pérdida.

**Esperado:** paridad con la campaña de fase 5 en Linux: mismas referencias,
orden y numeración en Preview y PDF; los errores son observables.

### WIN-12 · Composiciones y PDF avanzado

**Prioridad:** P0 (cierra #35). **Antes:** proyecto con `.mdproject.toml`
(declarar dos composiciones; una con salto entre archivos).

1. File → Export Composition PDF: destino, sobrescritura confirmada y PDF
   único con los ajustes efectivos (§20.4).
2. Revisión visual página a página del PDF académico exportado (notas al
   pie, tablas, captions, TOC).
3. Con el paquete instalado (o el ZIP portátil): `minmark_export.exe` sobre
   la misma carpeta desde PowerShell — la CLI se distribuye en los paquetes;
   comparar el PDF con el del paso 1 y registrar el resultado por separado.

**Esperado:** el PDF de composición coincide con el Preview paginado; la
revisión visual exhaustiva queda registrada (pendiente desde 2026-10-27).

### WIN-13 · DPI real y varios monitores

**Prioridad:** P0 (pendiente desde ambas campañas).

1. Cambiar la escala real del escritorio (100 %, 125 %, 150 %, 200 %) con
   la app abierta; verificar UI y geometría del Preview.
2. Mover la ventana entre dos monitores con escalas distintas; maximizar,
   restaurar y cambiar de vista.

**Esperado:** sin texto cortado, sin cajas fantasma de WebView2; las
pruebas geométricas de la suite no sustituyen esta verificación.

### WIN-14 · Offline, datos locales y privacidad

**Prioridad:** P1 (cierra #33).

1. Desconectar la red (o firewall que bloquee todo): abrir proyecto,
   editar, Preview, exportar PDF, Quick Open, búsqueda.
2. Verificar que índices, snapshots, logs y estado se guardan en las
   ubicaciones locales anotadas en la preparación; minmark no añade
   telemetría ni acceso a red propio.

**Esperado:** operación completa sin red; datos solo en ubicaciones locales.

### WIN-15 · Teclado, menús contextuales y lector de pantalla

**Prioridad:** P1 (cierra #35: «controles contextuales con teclado»).

1. Recorrer menús, explorador, pestañas, formularios y diagnósticos solo
   con teclado; menús contextuales con cambios sin guardar.
2. Con Narrator (lector de pantalla de Windows): foco, etiquetas y errores
   perceptibles en editor, sugerencias y diálogos. Si no hay lector
   disponible, registrar Bloqueado.

**Esperado:** acciones accesibles equivalentes a las de Linux; sin foco
perdido tras diálogos.

### WIN-16 · Papelera

**Prioridad:** P1 (cierra #33: «papelera»).

1. Borrar un archivo desde la app (si el flujo lo ofrece) o desde el
   explorador de Windows: el archivo va a la Papelera de reciclaje y puede
   restaurarse.

**Esperado:** comportamiento de papelera del core en Windows con el
contrato existente; sin borrado irreversible silencioso.

### WIN-17 · Symlinks con privilegios

**Prioridad:** P2 (tolerante a bloqueo). **Antes:** modo desarrollador o
permiso `SeCreateSymbolicLink` concedido.

1. Ejecutar en la máquina las cuatro pruebas de symlinks de la suite de UI
   que en 2026-10-27 fallaron con WinError 1314 (falta de privilegio).

**Esperado:** pasadas con privilegio, o Bloqueado documentado con el motivo
exacto; no cambiar ajustes de seguridad de la máquina para lograrlo sin
necesidad.

## Comprobaciones automatizadas por máquina (opcional, recomendado)

Si la máquina tiene Rust MSVC y el GTK de gvsbuild (procedimiento de
[windows-2026-10-27.md](windows-2026-10-27.md#repetición-local)):

```powershell
cargo test --locked --manifest-path core/Cargo.toml --workspace
cargo test --locked --release --manifest-path ui/Cargo.toml
& .\minmark.exe --check-preview
```

Los escenarios GTK ignorados se listan con `--ignored --list` y se ejecutan
uno por proceso (`--ignored --exact`); `MINMARK_QA=1` activa `qa_preview`.
Estas baterías complementan la campaña; su ausencia no la bloquea si la CI
de la base está verde.

## Cobertura de los criterios de cierre

| Criterio (issue) | Casos |
| --- | --- |
| #33 compilar/ejecutar completo en Win10/11 (editor, Preview, PDF) | WIN-04, WIN-09, WIN-12 |
| #33 rutas, diálogos, papelera, watchers, archivos | WIN-05, WIN-06, WIN-08, WIN-16 |
| #33 Unicode, espacios, LF/CRLF, guardado atómico, snapshots | WIN-05, WIN-06 |
| #33 configuración/índices/logs locales, sin red | WIN-14 |
| #33 flujos de proyecto, composición y edición | WIN-07, WIN-12 |
| #34 CI construye y valida paquetes coherentes | WIN-01 (+ CI verde de la base) |
| #34 MSI instala/desinstala; ZIP ejecuta sin instalación | WIN-02, WIN-03 |
| #34 arranque, Preview y PDF desde ambos paquetes en limpio | WIN-02, WIN-03, WIN-04 |
| #35 archivos, recuperación, proyecto, búsqueda, Quick Open, índice | WIN-06, WIN-07 |
| #35 Markdown, Visual, Preview | WIN-08, WIN-09 |
| #35 enlaces, wiki links, backlinks, outline | WIN-10 |
| #35 matemáticas, CSL, notas, numeración, TOC | WIN-11 |
| #35 composiciones, PDF avanzado, controles contextuales | WIN-12, WIN-15 |
| #35 registrar versiones, entornos, formatos y fallos | informe fechado (sección «Resultados») |
| #35 documentación, limitaciones y changelog reales | cierre (abajo) + informe |

## Cierre de fase 8

1. Todos los P0 en Pasado o con bloqueo documentado; los fallos encontrados
   se corrigen con prueba de regresión y se registran en el informe.
2. CHANGELOG y documentación reflejan el soporte realmente validado
   (incluidas las limitaciones: ARM64 fuera, sin actualizador interno,
   prerrequisito WebView2 Evergreen).
3. Cerrar #33 y #34; después #35; después cerrar el milestone de fase 8 y
   actualizar #32. Ninguna de las cuatro se cierra sin este informe fechado.