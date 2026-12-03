
from datetime import date

import pytest

from app.agents.recepcao.agent import extrair_dados_basicos
from app.services.disponibilidade import resolver_data_referencia


@pytest.mark.parametrize(
    "mensagem, data_esperada",
    [
        ("15/12/2026", "2026-12-15"),
        ("15/12/26", "2026-12-15"),
        ("2026-12-15", "2026-12-15"),
        ("quero agendar para 15/12/2026", "2026-12-15"),
    ],
)
def test_extrair_data_especifica(mensagem, data_esperada):
    dados = extrair_dados_basicos(mensagem)

    assert dados["data_especifica"] == data_esperada


@pytest.mark.parametrize(
    "mensagem",
    [
        "31/02/2026",
        "32/12/2026",
        "15/13/2026",
    ],
)
def test_nao_extrair_data_invalida(mensagem):
    dados = extrair_dados_basicos(mensagem)

    assert "data_especifica" not in dados


def test_resolver_data_especifica():
    resultado = resolver_data_referencia(
        referencia_data=None,
        data_especifica="2026-12-15"
    )

    assert resultado == date(2026, 12, 15)


def test_data_especifica_tem_prioridade():
    resultado = resolver_data_referencia(
        referencia_data="AMANHA",
        data_especifica="2026-12-15"
    )

    assert resultado == date(2026, 12, 15)
