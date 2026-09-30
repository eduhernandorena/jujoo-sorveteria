# Testes Unitários - Mocks
import pytest
from src.core.constants import ICMS_PADRAO, PIS_PADRAO, COFINS_PADRAO
from src.mocks.nfce_mock import MockNFCe
from src.mocks.pagto_mock import MockPagamento
from src.utils.helpers import calcular_cofins, calcular_icms, calcular_pis


class TestMockPagamento:
    """Testes para mock de pagamento"""
    
    def setup_method(self):
        self.mock = MockPagamento()
    
    def test_processar_dinheiro(self):
        """Testa processamento de pagamento em dinheiro"""
        resultado = self.mock.processar_dinheiro(100.00, {})
        
        assert resultado["status"] == "aprovado"
        assert resultado["valor"] == 100.00
        assert resultado["forma"] == "dinheiro"
    
    def test_processar_pix(self):
        """Testa processamento de pagamento PIX"""
        resultado = self.mock.processar_pix(100.00, {})
        
        assert resultado["status"] == "aprovado"
        assert resultado["valor"] == 100.00
        assert resultado["forma"] == "pix"
        assert "qr_code" in resultado
    
    def test_processar_cartao_credito(self):
        """Testa processamento de cartão de crédito"""
        resultado = self.mock.processar_cartao_credito(100.00, {"bandeira": "visa"})
        
        assert resultado["status"] == "aprovado"
        assert resultado["forma"] == "cartao_credito"
        assert resultado["bandeira"] == "visa"
    
    def test_processar_cartao_debito(self):
        """Testa processamento de cartão de débito"""
        resultado = self.mock.processar_cartao_debito(100.00, {})
        
        assert resultado["status"] == "aprovado"
        assert resultado["forma"] == "cartao_debito"
    
    def test_processar_forma_invalida(self):
        """Testa forma de pagamento inválida"""
        resultado = self.mock.processar("forma_invalida", 100.00, {})
        
        assert resultado["status"] == "erro"
    
    def test_estornar(self):
        """Testa estorno"""
        resultado = self.mock.estornar("transacao_123")
        
        assert resultado["status"] == "estornado"


class TestMockNFCe:
    """Testes para mock de NFCe"""
    
    def setup_method(self):
        self.mock = MockNFCe()
    
    def test_emitir_nfce(self):
        """Testa emissão de NFCe"""
        itens = [
            {"produto_id": "prod_001", "produto_nome": "Sorvete", 
             "quantidade": 2, "preco_unitario": 15.00}
        ]
        
        nfce = self.mock.emitir("venda_001", itens, "dinheiro")
        
        assert nfce.numero == 1
        assert nfce.total == 30.00
        assert len(nfce.itens) == 1
        assert nfce.danfe is not None
    
    def test_consultar_nfce(self):
        """Testa consulta de NFCe"""
        itens = [
            {"produto_id": "prod_001", "produto_nome": "Sorvete",
             "quantidade": 1, "preco_unitario": 10.00}
        ]
        
        nfce = self.mock.emitir("venda_001", itens, "dinheiro")
        consultada = self.mock.consultar(nfce.numero)
        
        assert consultada is not None
        assert consultada.numero == nfce.numero
    
    def test_cancelar_nfce(self):
        """Testa cancelamento de NFCe"""
        itens = [{"produto_id": "prod_001", "produto_nome": "Sorvete",
                  "quantidade": 1, "preco_unitario": 10.00}]
        
        nfce = self.mock.emitir("venda_001", itens, "dinheiro")
        resultado = self.mock.cancelar(nfce.numero)
        
        assert resultado is True
        assert self.mock.consultar(nfce.numero).status == "cancelado"
    
    def test_get_emitente(self):
        """Testa obtenção de dados do emitente"""
        emitente = self.mock.get_emitente()
        
        assert "nome" in emitente
        assert "cnpj" in emitente
        assert emitente["nome"] == "Jujoo Sorveteria"
    
    def test_desconto_do_item_entra_no_subtotal(self):
        """O desconto por item precisa entrar no subtotal, como na venda"""
        itens = [{
            "produto_id": "prod_001", "produto_nome": "Sorvete",
            "quantidade": 2, "preco_unitario": 15.00, "desconto": 5.00,
        }]

        nfce = self.mock.emitir("venda_001", itens, "dinheiro")

        # 2 x 15 - 5 = 25, e nao 30
        assert nfce.subtotal == 25.00
        assert nfce.itens[0].total == 25.00

    def test_total_consiste_com_subtotal_menos_desconto(self):
        """Regressão: o DANFE impresso nao fechava a conta (30 - 10 != 15)"""
        itens = [{
            "produto_id": "prod_001", "produto_nome": "Sorvete",
            "quantidade": 2, "preco_unitario": 15.00, "desconto": 5.00,
        }]

        nfce = self.mock.emitir("venda_001", itens, "dinheiro", desconto=10.00)

        assert nfce.subtotal - nfce.desconto == nfce.total

    def test_danfe_impresso_bate_com_o_documento(self):
        """As linhas impressas precisam reconstruir o total declarado"""
        itens = [{
            "produto_id": "prod_001", "produto_nome": "Sorvete",
            "quantidade": 2, "preco_unitario": 15.00, "desconto": 5.00,
        }]

        nfce = self.mock.emitir("venda_001", itens, "dinheiro", desconto=10.00)

        soma_itens = sum(item.total for item in nfce.itens)
        assert soma_itens == nfce.subtotal
        assert f"{nfce.subtotal:>10.2f}" in nfce.danfe
        assert f"{nfce.total:>10.2f}" in nfce.danfe

    def test_impostos_sao_calculados_sobre_o_valor_liquido(self):
        """ICMS/PIS/COFINS não podem ser cobrados sobre o valor bruto"""
        itens = [{
            "produto_id": "prod_001", "produto_nome": "Sorvete",
            "quantidade": 2, "preco_unitario": 15.00, "desconto": 5.00,
        }]

        nfce = self.mock.emitir("venda_001", itens, "dinheiro", desconto=10.00)

        # Base tributavel e o liquido dos itens (25), nao 30
        assert nfce.valor_icms == pytest.approx(calcular_icms(25.00, ICMS_PADRAO), abs=0.01)
        assert nfce.valor_pis == pytest.approx(calcular_pis(25.00, PIS_PADRAO), abs=0.01)
        assert nfce.valor_cofins == pytest.approx(calcular_cofins(25.00, COFINS_PADRAO), abs=0.01)

    def test_item_sem_desconto_continua_valido(self):
        """Itens sem o campo desconto seguem funcionando"""
        itens = [{
            "produto_id": "prod_001", "produto_nome": "Sorvete",
            "quantidade": 2, "preco_unitario": 15.00,
        }]

        nfce = self.mock.emitir("venda_001", itens, "dinheiro")

        assert nfce.subtotal == 30.00
        assert nfce.total == 30.00