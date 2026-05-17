from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
REQUIRED_FILES = [
    FRONTEND / "index.html",
    FRONTEND / "src" / "main.js",
    FRONTEND / "src" / "api" / "client.js",
    FRONTEND / "src" / "api" / "relatorios.js",
    FRONTEND / "src" / "components" / "ui.js",
    FRONTEND / "src" / "layout" / "AppShell.js",
    FRONTEND / "src" / "pages" / "HojeNaLojaPage.js",
    FRONTEND / "src" / "styles.css",
]


def main() -> int:
    missing = [str(path.relative_to(ROOT)) for path in REQUIRED_FILES if not path.exists()]
    if missing:
        print("Arquivos obrigatorios ausentes:")
        for path in missing:
            print(f"- {path}")
        return 1

    direct_fetch_violations = []
    for path in (FRONTEND / "src").rglob("*.js"):
        if path.name == "client.js":
            continue
        text = path.read_text(encoding="utf-8")
        if "fetch(" in text:
            direct_fetch_violations.append(str(path.relative_to(ROOT)))

    if direct_fetch_violations:
        print("Chamadas fetch diretas fora do api/client.js:")
        for path in direct_fetch_violations:
            print(f"- {path}")
        return 1

    print("Frontend modular verificado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
