//! Exporta una composición minmark a PDF sin GUI, reutilizando la lógica
//! de `minmark-ui` (mismo camino que File → Export Composition PDF, §20.4).
//!
//! uso: `minmark_export <carpeta-proyecto> [salida.pdf]`
//!
//! Exporta la primera composición declarada en el `.mdproject.toml` de la
//! raíz (orden de declaración, §20) con la misma AST compuesta y los mismos
//! ajustes efectivos (cadena §58) que la exportación desde la ventana. Sin
//! GUI no hay buffers abiertos: los fuentes se leen enteros del disco y lo
//! que falte conserva su hueco con diagnóstico visible (§20.1) sin abortar.
//!
//! Sin `salida`, el PDF se escribe como `<nombre-de-la-composición>.pdf` en
//! la carpeta del proyecto (misma convención de nombre sugerido que usa el
//! diálogo de la GUI). Sale 0 si el PDF se escribió y 1 en cualquier error
//! (uso, carpeta, exportación o escritura), con el motivo en stderr.

#[path = "../../src/main.rs"]
#[allow(dead_code, unused_imports)]
mod app;

pub use app::*;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.iter().any(|arg| arg == "--help" || arg == "-h") {
        println!("uso: minmark_export <carpeta-proyecto> [salida.pdf]");
        return;
    }
    let (root_arg, out_arg) = match args.as_slice() {
        [root] => (root.as_str(), None),
        [root, out] => (root.as_str(), Some(out.as_str())),
        _ => {
            eprintln!("uso: minmark_export <carpeta-proyecto> [salida.pdf]");
            std::process::exit(1);
        }
    };

    let root = std::path::Path::new(root_arg);
    if !root.is_dir() {
        eprintln!("minmark_export: no es una carpeta: {}", root.display());
        std::process::exit(1);
    }

    let comps = composition::discover(root);
    let comp = match comps.first() {
        Some(comp) => comp,
        None => {
            eprintln!("minmark_export: sin composiciones en {}", root.display());
            std::process::exit(1);
        }
    };
    if comps.len() > 1 {
        println!(
            "nota: hay {} composiciones declaradas; se exporta la primera ({})",
            comps.len(),
            comp.name
        );
    }

    let combined = composition::build(root, comp, &[]);
    let out = out_arg
        .map(std::path::PathBuf::from)
        .unwrap_or_else(|| root.join(format!("{}.pdf", nombre_seguro(&combined.name))));

    let bytes = match export::export_composed(
        combined.composed.ast,
        &combined.settings,
        &combined.root,
        &combined.meta,
    ) {
        Ok(bytes) => bytes,
        Err(error) => {
            eprintln!("minmark_export: no se pudo exportar {}: {error}", combined.name);
            std::process::exit(1);
        }
    };
    if let Err(error) = std::fs::write(&out, &bytes) {
        eprintln!(
            "minmark_export: no se pudo escribir {}: {error}",
            out.display()
        );
        std::process::exit(1);
    }
    println!(
        "OK {} ({} bytes) -> {}",
        combined.name,
        bytes.len(),
        out.display()
    );
}

/// Nombre de fichero seguro para el PDF sugerido: los títulos de composición
/// son texto libre (§20), así que todo carácter fuera de `[A-Za-z0-9._-]`
/// (separadores de ruta, espacios, signos) se convierte en `-`; si no queda
/// nada utilizable, se usa `composicion`.
fn nombre_seguro(nombre: &str) -> String {
    let limpio: String = nombre
        .chars()
        .map(|c| {
            if c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-') {
                c
            } else {
                '-'
            }
        })
        .collect();
    let limpio = limpio.trim_matches('-');
    if limpio.is_empty() || limpio == "." || limpio == ".." {
        "composicion".to_owned()
    } else {
        limpio.to_owned()
    }
}