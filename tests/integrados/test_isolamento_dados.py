# Testes Integrados - isolamento dos dados de seed
"""Rodar a suíte não pode alterar os JSON versionados em src/data.

Os serviços instanciam seus repositórios na importação do módulo, apontando
para src/data. Sem redirecionamento, toda escrita da suíte suja os arquivos
versionados e o repositório fica com milhares de linhas de fixture de teste.
"""
import hashlib
from pathlib import Path

from fastapi.testclient import TestClient

from src.api.main import app
from src.core import config

client = TestClient(app)

ROOT_DIR = Path(__file__).resolve().parents[2]
SEED_DIR = ROOT_DIR / "src" / "data"
ARQUIVOS = [
    "produtos.json",
    "materias_primas.json",
    "vendas.json",
    "compras.json",
    "producao.json",
    "caixa.json",
]


def _checksums(diretorio: Path) -> dict:
    return {
        nome: hashlib.sha256((diretorio / nome).read_bytes()).hexdigest()
        for nome in ARQUIVOS
        if (diretorio / nome).exists()
    }


class TestIsolamentoDeDados:
    def test_app_usa_diretorio_de_dados_fora_do_repositorio(self):
        """O app precisa persistir fora de src/data durante a suíte."""
        assert config.DATA_DIR.resolve() != SEED_DIR.resolve(), (
            "DATA_DIR precisa ser redirecionado nos testes; "
            "caso contrário toda escrita suja os JSON versionados"
        )

    def test_escrita_nao_altera_json_versionado(self):
        """Criar registros pela API não pode modificar src/data."""
        antes = _checksums(SEED_DIR)

        client.post("/api/estoque/", json={
            "nome": "Materia-prima de teste",
            "unidade": "l",
            "quantidade_estoque": 10,
            "quantidade_minima": 2,
            "preco_unitario": 1.0,
        })
        client.post("/api/produtos/", json={
            "nome": "Sorvete de teste",
            "categoria": "sorvete",
            "preco_venda": 10.0,
        })

        assert _checksums(SEED_DIR) == antes

    def test_leitura_comeca_com_o_seed_copiado(self):
        """O diretório de teste começa com uma cópia dos dados versionados."""
        dados = config.DATA_DIR / "produtos.json"
        assert dados.exists(), "esperava uma cópia do seed no diretório de testes"
        assert dados.resolve() != (SEED_DIR / "produtos.json").resolve()