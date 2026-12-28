//! Exporta una composición minmark a PDF sin GUI, reutilizando la lógica
//! de `minmark-ui` (mismo camino que File → Export Composition PDF).

#[path = "../../src/main.rs"]
#[allow(dead_code, unused_imports)]
mod app;

pub use app::*;

fn main() {
    let root = std::path::PathBuf::from(
        std::env::args().nth(1).expect("uso: minmark_export <carpeta-proyecto>"),
    );
    let out = std::env::args()
        .nth(2)
        .unwrap_or_else(|| "composicion.pdf".to_string());

    let comps = composition::discover(&root);
    if comps.is_empty() {
        eprintln!("sin composiciones en {}", root.display());
        std::process::exit(1);
    }
    let comp = &comps[0];
    let combined = composition::build(&root, comp, &[]);
    let suggested = format!("{}.pdf", combined.name);
    let bytes = export::export_composed(
        combined.composed.ast,
        &combined.settings,
        &combined.root,
        &combined.meta,
    )
    .expect("export PDF");
    std::fs::write(&out, &bytes).expect("escribir PDF");
    println!("OK {} ({} bytes) -> {}", combined.name, bytes.len(), out);
    let _ = suggested;
}
