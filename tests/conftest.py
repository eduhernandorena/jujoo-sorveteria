import os
import shutil
import sys
import tempfile
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


# Isola a persistência da suíte: os serviços instanciam seus repositórios na
# importação do módulo, então o redirecionamento precisa acontecer antes do
# primeiro `import src`. Os JSON versionados são copiados para o diretório
# temporário para que os testes que dependem do seed continuem vendo os mesmos
# dados, sem escrever de volta no repositório.
_ARQUIVOS_SEED = [
    "produtos.json",
    "materias_primas.json",
    "vendas.json",
    "compras.json",
    "producao.json",
    "caixa.json",
    "nfce.json",
]

_DADOS_TESTE = Path(tempfile.mkdtemp(prefix="jujoo-teste-"))
_LOGS_TESTE = _DADOS_TESTE / "logs"
_DADOS_TESTE.mkdir(parents=True, exist_ok=True)
_LOGS_TESTE.mkdir(parents=True, exist_ok=True)

for _nome in _ARQUIVOS_SEED:
    _origem = ROOT_DIR / "src" / "data" / _nome
    if _origem.exists():
        shutil.copy2(_origem, _DADOS_TESTE / _nome)

os.environ["JUJOO_DATA_DIR"] = str(_DADOS_TESTE)
os.environ["JUJOO_LOGS_DIR"] = str(_LOGS_TESTE)
