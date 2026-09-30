# Serviço de Caixa
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from src.models.caixa import MovimentoCaixa, MovimentoCaixaCreate, MovimentoCaixaResponse, FechamentoDiario, FechamentoMensal
from src.repositories.arquivo_repo import ArquivoRepositorio
from src.core.config import ARQUIVO_CAIXA
from src.core.constants import TIPO_ENTRADA, TIPO_SAIDA
from src.utils.logger import logger
from src.utils.helpers import gerar_id, formatar_data_simples, formatar_mes


class CaixaService:
    """Serviço para gerenciar caixa"""
    
    def __init__(self):
        self.repo = ArquivoRepositorio(ARQUIVO_CAIXA, dict)
    
    def _to_response(self, movimento: dict) -> MovimentoCaixaResponse:
        """Converte movimento para response"""
        return MovimentoCaixaResponse(
            id=movimento["id"],
            data=movimento.get("data"),
            tipo=movimento["tipo"],
            valor=movimento["valor"],
            origem=movimento["origem"],
            descricao=movimento["descricao"],
            referencia_id=movimento.get("referencia_id"),
            forma_pagamento=movimento.get("forma_pagamento", "dinheiro")
        )
    
    def criar_movimento(self, dados: MovimentoCaixaCreate) -> MovimentoCaixaResponse:
        """Cria novo movimento de caixa"""
        movimento_dict = {
            "id": gerar_id("mov"),
            "tipo": dados.tipo,
            "valor": dados.valor,
            "origem": dados.origem,
            "descricao": dados.descricao,
            "referencia_id": dados.referencia_id,
            "forma_pagamento": dados.forma_pagamento
        }
        movimento = self.repo.criar(movimento_dict)
        logger.info(f"Movimento criado: {dados.tipo} - R$ {dados.valor}")
        return self._to_response(movimento)
    
    def listar_movimentos(self, data: Optional[str] = None, tipo: Optional[str] = None) -> List[MovimentoCaixaResponse]:
        """Lista movimentos de caixa"""
        movimentos = self.repo.listar()
        
        if data:
            movimentos = [m for m in movimentos if formatar_data_simples(datetime.fromisoformat(m.get("data", ""))) == data]
        if tipo:
            movimentos = [m for m in movimentos if m.get("tipo") == tipo]
        
        return [self._to_response(m) for m in movimentos]
    
    def get_saldo_atual(self) -> float:
        """Retorna saldo atual do caixa"""
        movimentos = self.repo.listar()
        saldo = 0
        for m in movimentos:
            if m.get("tipo") == TIPO_ENTRADA:
                saldo += m.get("valor", 0)
            else:
                saldo -= m.get("valor", 0)
        return round(saldo, 2)
    
    def get_saldo_do_dia(self) -> float:
        """Retorna saldo do dia"""
        data_atual = formatar_data_simples(datetime.now())
        movimentos = self.repo.listar()
        saldo = 0
        for m in movimentos:
            data_mov = formatar_data_simples(datetime.fromisoformat(m.get("data", "")))
            if data_mov == data_atual:
                if m.get("tipo") == TIPO_ENTRADA:
                    saldo += m.get("valor", 0)
                else:
                    saldo -= m.get("valor", 0)
        return round(saldo, 2)
    
    @staticmethod
    def _parse_data(valor: Optional[str]) -> datetime:
        """Converte o campo `data` de um movimento em datetime.

        Levanta ValueError quando o valor está ausente ou não é uma data ISO
        válida, para que registros corrompidos não sejam contabilizados em
        silêncio dentro de um fechamento.
        """
        if not valor:
            raise ValueError("Movimento sem data informada")
        try:
            return datetime.fromisoformat(valor)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Data inválida em movimento: {valor!r}") from exc

    def _calcular_fechamento(self, movimentos: List[Dict[str, Any]]) -> Dict[str, float]:
        """Agrega movimentos já filtrados por forma de pagamento e tipo.

        Espera a lista de movimentos já selecionada pelo chamador (por dia ou
        por mês) e devolve os totais arredondados usados em FechamentoDiario e
        FechamentoMensal.
        """
        totais: Dict[str, float] = {
            "entrada_dinheiro": 0.0,
            "entrada_pix": 0.0,
            "entrada_cartao_credito": 0.0,
            "entrada_cartao_debito": 0.0,
            "saida_dinheiro": 0.0,
            "saida_pix": 0.0,
            "saida_cartao_credito": 0.0,
            "saida_cartao_debito": 0.0,
        }

        for movimento in movimentos:
            valor = float(movimento.get("valor") or 0)
            forma = movimento.get("forma_pagamento", "dinheiro")
            prefixo = "entrada" if movimento.get("tipo") == TIPO_ENTRADA else "saida"
            chave = f"{prefixo}_{forma}"

            if chave in totais:
                totais[chave] += valor

        total_entradas = (
            totais["entrada_dinheiro"]
            + totais["entrada_pix"]
            + totais["entrada_cartao_credito"]
            + totais["entrada_cartao_debito"]
        )
        total_saidas = (
            totais["saida_dinheiro"]
            + totais["saida_pix"]
            + totais["saida_cartao_credito"]
            + totais["saida_cartao_debito"]
        )

        resultado = {chave: round(valor, 2) for chave, valor in totais.items()}
        resultado["total_entradas"] = round(total_entradas, 2)
        resultado["total_saidas"] = round(total_saidas, 2)
        resultado["saldo"] = round(total_entradas - total_saidas, 2)
        return resultado

    def _movimentos_do_dia(self, data_ref: str) -> List[Dict[str, Any]]:
        """Seleciona os movimentos cujo `data` cai no dia informado (YYYY-MM-DD)."""
        return [
            m for m in self.repo.listar()
            if formatar_data_simples(self._parse_data(m.get("data"))) == data_ref
        ]

    def _movimentos_do_mes(self, mes_ref: str) -> List[Dict[str, Any]]:
        """Seleciona os movimentos cujo `data` cai no mês informado (YYYY-MM)."""
        return [
            m for m in self.repo.listar()
            if formatar_mes(self._parse_data(m.get("data"))) == mes_ref
        ]

    def fazer_fechamento_diario(self, data: Optional[str] = None) -> FechamentoDiario:
        """Faz fechamento diário"""
        data_ref = data or formatar_data_simples(datetime.now())
        totais = self._calcular_fechamento(self._movimentos_do_dia(data_ref))

        fechamento = FechamentoDiario(
            id=gerar_id("fd"),
            data=data_ref,
            **totais,
            status="fechado",
            data_fechamento=datetime.now()
        )

        logger.info(f"Fechamento diário {data_ref}: R$ {fechamento.saldo}")
        return fechamento

    def fazer_fechamento_mensal(self, mes: Optional[str] = None) -> FechamentoMensal:
        """Faz fechamento mensal"""
        mes_ref = mes or formatar_mes(datetime.now())
        totais = self._calcular_fechamento(self._movimentos_do_mes(mes_ref))

        fechamento = FechamentoMensal(
            id=gerar_id("fm"),
            mes=mes_ref,
            **totais,
            status="fechado",
            data_fechamento=datetime.now()
        )

        logger.info(f"Fechamento mensal {mes_ref}: R$ {fechamento.saldo}")
        return fechamento


# Instância global
caixa_service = CaixaService()