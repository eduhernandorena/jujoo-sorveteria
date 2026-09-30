# Serviço de Produção
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
from src.models.producao import (
    Producao,
    ProducaoCreate,
    ProducaoResponse,
    ItemProducaoCreate,
    ConsumoMateriaPrima,
)
from src.repositories.arquivo_repo import ArquivoRepositorio
from src.core.config import ARQUIVO_PRODUCAO
from src.utils.logger import logger
from src.utils.helpers import gerar_id
from src.services.estoque_service import estoque_service
from src.services.produto_service import produto_service


class ProducaoService:
    """Serviço para gerenciar produção diária"""
    
    def __init__(self):
        self.repo = ArquivoRepositorio(ARQUIVO_PRODUCAO, dict)
    
    def _to_response(self, producao: dict) -> ProducaoResponse:
        """Converte produção para response"""
        return ProducaoResponse(
            id=producao["id"],
            data=producao.get("data"),
            itens=[ItemProducaoCreate(**i) for i in producao.get("itens", [])],
            total_itens=producao.get("total_itens", 0),
            status=producao["status"],
            observacoes=producao.get("observacoes", "")
        )
    
    def _consumos_do_item(
        self, item: ItemProducaoCreate, produto, erros: List[str]
    ) -> List[Tuple[ConsumoMateriaPrima, Any]]:
        """Resolve e valida as matérias-primas consumidas por um item.

        Devolve a lista de (consumo, materia_prima) prontos para baixa e
        adiciona em `erros` as inconsistências encontradas. Não altera o
        estoque.
        """
        consumos = item.materias_primas

        if not consumos and produto.receita:
            consumos = [
                ConsumoMateriaPrima(
                    materia_prima_id=receita.materia_prima_id,
                    materia_prima_nome=receita.materia_prima_id,
                    quantidade=receita.quantidade * item.quantidade,
                    unidade=receita.unidade,
                )
                for receita in produto.receita
            ]

        if not consumos:
            erros.append(
                f"Defina as matérias-primas da produção para {produto.nome} ou cadastre uma receita no produto"
            )
            return []

        validados = []
        for consumo in consumos:
            mp = estoque_service.buscar_por_id(consumo.materia_prima_id)
            if not mp:
                erros.append(f"Matéria-prima {consumo.materia_prima_id} não encontrada")
                continue
            validados.append((consumo, mp))

        return validados

    def _validar_itens(
        self, dados: ProducaoCreate
    ) -> Tuple[List[Tuple[ItemProducaoCreate, List[Tuple[ConsumoMateriaPrima, Any]]]], List[str]]:
        """Valida todos os itens da produção antes de qualquer baixa de estoque.

        A demanda de cada matéria-prima é acumulada entre os itens, para que
        dois itens que somem mais que o estoque disponível sejam rejeitados
        juntos em vez de gerar estoque negativo.

        Devolve (planos, erros) onde cada plano é (item, consumos validados).
        """
        planos: List[Tuple[ItemProducaoCreate, List[Tuple[ConsumoMateriaPrima, Any]]]] = []
        erros: List[str] = []
        demanda: Dict[str, float] = {}

        for item in dados.itens:
            produto = produto_service.buscar_por_id(item.produto_id)
            if not produto:
                erros.append(f"Produto {item.produto_id} não encontrado")
                continue

            validados = self._consumos_do_item(item, produto, erros)
            if not validados:
                continue

            erros_item = []
            aceitos = []
            for consumo, mp in validados:
                reservado = demanda.get(mp.id, 0.0)
                disponivel = mp.quantidade_estoque - reservado
                if disponivel < consumo.quantidade:
                    erros_item.append(
                        f"Estoque insuficiente para {mp.nome}: necessário {consumo.quantidade}, "
                        f"disponível {round(disponivel, 2)}"
                    )
                    continue
                demanda[mp.id] = reservado + consumo.quantidade
                aceitos.append((consumo, mp))

            if erros_item:
                erros.extend(erros_item)
                # Desfaz a reserva deste item para não bloquear itens seguintes
                for consumo, mp in aceitos:
                    demanda[mp.id] -= consumo.quantidade
                continue

            planos.append((item, aceitos))

        return planos, erros

    def criar(self, dados: ProducaoCreate) -> Dict[str, Any]:
        """Cria nova produção.

        Todo o lote é validado antes da primeira baixa: se qualquer item for
        rejeitado, nenhuma matéria-prima é debitada e nada é gravado.
        """
        planos, erros = self._validar_itens(dados)

        if erros:
            logger.warning(f"Produção rejeitada, estoque preservado: {erros}")
            return {"erro": "Erros na produção", "detalhes": erros}

        # Validação completa: agora sim aplicar as baixas de estoque
        materias_utilizadas = []
        for item, validados in planos:
            for consumo, mp in validados:
                estoque_service.remover_estoque(consumo.materia_prima_id, consumo.quantidade)
                materias_utilizadas.append({
                    "produto": item.produto_nome,
                    "materia_prima": mp.nome,
                    "quantidade": consumo.quantidade,
                    "unidade": consumo.unidade or mp.unidade
                })

        # Calcular total de itens produzidos
        total_itens = sum(item.quantidade for item in dados.itens)

        # Criar registro de produção
        producao_dict = {
            "id": gerar_id("prod"),
            "itens": [item.model_dump() for item in dados.itens],
            "total_itens": total_itens,
            "status": "ativo",
            "observacoes": dados.observacoes or ""
        }

        producao = self.repo.criar(producao_dict)

        logger.info(f"Produção criada: {producao['id']} - {total_itens} itens")

        return {
            "producao": self._to_response(self.repo.buscar_por_id(producao["id"])),
            "materias_utilizadas": materias_utilizadas
        }
    
    def listar(self, data: Optional[str] = None) -> List[ProducaoResponse]:
        """Lista produções"""
        producoes = self.repo.listar()
        
        if data:
            from src.utils.helpers import formatar_data_simples
            producoes = [p for p in producoes if formatar_data_simples(datetime.fromisoformat(p.get("data", ""))) == data]
        
        return [self._to_response(p) for p in producoes if p.get("status") == "ativo"]
    
    def buscar_por_id(self, id: str) -> Optional[ProducaoResponse]:
        """Busca produção por ID"""
        producao = self.repo.buscar_por_id(id)
        if producao:
            return self._to_response(producao)
        return None
    
    def get_producoes_do_dia(self) -> List[ProducaoResponse]:
        """Retorna produções do dia"""
        from src.utils.helpers import formatar_data_simples
        return self.listar(data=formatar_data_simples(datetime.now()))
    
    def get_total_produzido_do_dia(self) -> int:
        """Retorna total de itens produzidos no dia"""
        producoes = self.get_producoes_do_dia()
        return sum(p.total_itens for p in producoes)


# Instância global
producao_service = ProducaoService()
