# Testes de integração - higiene do versionamento
"""Artefatos de build e runtime não devem ser versionados.

`__pycache__/*.pyc` já estavam rastreados quando o `.gitignore` passou a
listá-los, e regra de ignore não alcança arquivo já rastreado. Rastreados, eles
conflitam em `git stash` e poluem cada `git status`.
"""
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _rastreados() -> set:
    resultado = subprocess.run(
        ["git", "ls-files"],
        cwd=RAIZ, capture_output=True, text=True, check=True,
    )
    return set(resultado.stdout.splitlines())


class TestArtefatosNaoRastreados:
    """Nada gerado por interpretador ou runtime entra no histórico."""

    def test_nenhum_pycache_rastreado(self):
        pycache = sorted(p for p in _rastreados() if "__pycache__" in p)
        assert not pycache, f"__pycache__ rastreado: {pycache}"

    def test_nenhum_pyc_rastreado(self):
        pyc = sorted(p for p in _rastreados() if p.endswith(".pyc"))
        assert not pyc, f"{len(pyc)} .pyc rastreados, começando em {pyc[0]}"

    def test_nenhum_log_rastreado(self):
        """Log é artefato de execução: muda a cada request da aplicação."""
        logs = sorted(p for p in _rastreados() if p.endswith(".log"))
        assert not logs, f"log rastreado: {logs}"

    def test_gitignore_cobre_os_padroes(self):
        """Rede de segurança: as regras precisam existir para novos arquivos."""
        regras = (RAIZ / ".gitignore").read_text(encoding="utf-8").split()
        assert "__pycache__/" in regras
        assert "**/*.pyc" in regras
