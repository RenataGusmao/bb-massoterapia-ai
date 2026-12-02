from datetime import timedelta
from unittest.mock import Mock, call
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core import security
from app.database.repositories import agendamentos
from app.database.supabase import SupabaseConfigurationError
from app.main import app
from app.schemas.auth import UsuarioRole


@pytest.fixture
def contexto(monkeypatch):
    colaborador_id, usuario_id, agendamento_id, vaga_id = (uuid4() for _ in range(4))
    usuario = {
        "id": str(usuario_id),
        "role": "colaborador",
        "ativo": True,
        "email": "teste@example.com",
        "colaborador_id": str(colaborador_id),
    }
    registro = {
        "id": str(agendamento_id),
        "colaborador_id": str(colaborador_id),
        "horario_id": str(vaga_id),
        "data_agendamento": "2099-01-02",
        "hora_inicio": "10:00:00",
        "hora_fim": "10:30:00",
        "status": "AGENDADO",
        "criado_em": "2026-12-02T12:00:00Z",
        "atualizado_em": "2026-12-02T12:00:00Z",
    }
    monkeypatch.setattr(security, "buscar_usuario_por_id", {usuario_id: usuario}.get)
    monkeypatch.setattr(security, "buscar_colaborador_por_id", lambda _: {"ativo": True})
    supabase = Mock()
    leitura = supabase.table.return_value.select.return_value.eq.return_value.limit.return_value.execute
    leitura.return_value.data = [registro]
    rpc = supabase.rpc.return_value.execute
    rpc.return_value.data = {"sucesso": True, "agendamento": {**registro, "status": "CANCELADO"}}
    monkeypatch.setattr(agendamentos, "get_supabase_client", lambda: supabase)

    token = security.criar_access_token(usuario_id, UsuarioRole.COLABORADOR)
    with TestClient(app) as client:
        yield client, f"/agendamentos/{agendamento_id}/cancelar", {"Authorization": f"Bearer {token}"}, usuario, registro, supabase, leitura, rpc


def test_cancela_proprio_agendamento_e_reenvio_usa_a_mesma_transacao(contexto):
    client, url, headers, _, registro, supabase, _, _ = contexto
    primeira = client.post(url, headers=headers)
    repetida = client.post(url, headers=headers)

    assert primeira.status_code == repetida.status_code == 200
    assert primeira.json() == repetida.json()
    assert primeira.json()["id"] == registro["id"]
    assert primeira.json()["colaborador_id"] == registro["colaborador_id"]
    assert primeira.json()["horario_id"] == registro["horario_id"]
    assert primeira.json()["status"] == "CANCELADO"
    assert supabase.rpc.call_args_list == [
        call("atualizar_status_agendamento", {"p_agendamento_id": registro["id"], "p_status": "CANCELADO"}),
    ] * 2


@pytest.mark.parametrize("credencial", ["ausente", "invalida", "expirada"])
def test_recusa_sem_jwt_valido(contexto, credencial):
    client, url, _, usuario, _, supabase, _, _ = contexto
    headers = {}
    if credencial == "invalida":
        headers["Authorization"] = "Bearer invalido"
    elif credencial == "expirada":
        token = security.criar_access_token(usuario["id"], UsuarioRole.COLABORADOR, timedelta(seconds=-1))
        headers["Authorization"] = f"Bearer {token}"

    response = client.post(url, headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    supabase.table.assert_not_called()
    supabase.rpc.assert_not_called()


def test_admin_continua_usando_a_rota_de_status(contexto):
    client, url, _, usuario, _, supabase, _, _ = contexto
    usuario["role"] = "admin"
    token = security.criar_access_token(usuario["id"], UsuarioRole.ADMIN)
    headers = {"Authorization": f"Bearer {token}"}

    assert client.post(url, headers=headers).status_code == 403
    supabase.table.assert_not_called()
    supabase.rpc.assert_not_called()
    response = client.patch(url.removesuffix("cancelar") + "status", headers=headers, json={"status": "CANCELADO"})
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELADO"


def test_agendamento_alheio_e_inexistente_tem_a_mesma_resposta_sem_escrita(contexto):
    client, url, headers, _, registro, supabase, leitura, _ = contexto
    registro["colaborador_id"] = str(uuid4())
    alheio = client.post(url, headers=headers)
    leitura.return_value.data = []
    inexistente = client.post(url, headers=headers)

    assert alheio.status_code == inexistente.status_code == 404
    assert alheio.json() == inexistente.json() == {"detail": "Agendamento não encontrado."}
    supabase.rpc.assert_not_called()


@pytest.mark.parametrize(("erro", "status"), [
    ("transicao_invalida", 409),
    ("conflito_concorrente", 409),
    ("agendamento_nao_encontrado", 404),
])
def test_preserva_as_regras_transacionais(contexto, erro, status):
    client, url, headers, _, _, _, _, rpc = contexto
    rpc.return_value.data = {"sucesso": False, "erro": erro}
    assert client.post(url, headers=headers).status_code == status


def test_indisponibilidade_e_falha_interna_nao_expoem_detalhes(contexto):
    client, url, headers, _, _, _, leitura, rpc = contexto
    rpc.side_effect = RuntimeError("diagnóstico interno de teste")
    response = client.post(url, headers=headers)
    assert response.status_code == 500
    assert "diagnóstico interno" not in response.text

    leitura.side_effect = SupabaseConfigurationError("diagnóstico interno de teste")
    response = client.post(url, headers=headers)
    assert response.status_code == 503
    assert "diagnóstico interno" not in response.text


def test_swagger_documenta_bearer_uuid_e_conflito(contexto):
    client, _, headers, _, _, supabase, _, _ = contexto
    response = client.post("/agendamentos/id-invalido/cancelar", headers=headers)
    assert response.status_code == 422
    supabase.rpc.assert_not_called()

    contrato = client.get("/openapi.json").json()["paths"]["/agendamentos/{agendamento_id}/cancelar"]["post"]
    assert contrato["security"] == [{"HTTPBearer": []}]
    assert "requestBody" not in contrato
    assert {"200", "401", "403", "404", "409", "422", "500", "503"} <= contrato["responses"].keys()
