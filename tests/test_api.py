import pytest
import mysql.connector

from datetime import datetime
from unittest.mock import MagicMock

from app import app


API_KEY_TESTE = "chave-api-teste-123456789"

HEADERS_API = {
    "Authorization": f"Bearer {API_KEY_TESTE}"
}


@pytest.fixture
def client(monkeypatch):

    monkeypatch.setenv("API_KEY", API_KEY_TESTE)

    config_anterior = {
        "TESTING": app.config["TESTING"],
        "WTF_CSRF_ENABLED": app.config["WTF_CSRF_ENABLED"]
    }

    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=True
    )

    try:

        with app.test_client() as client:
            yield client

    finally:

        app.config.update(config_anterior)


@pytest.fixture
def banco_mock(monkeypatch):

    conexao = MagicMock()
    cursor = MagicMock()

    conexao.cursor.return_value = cursor
    conexao.is_connected.return_value = True

    monkeypatch.setattr(
        "app.conectar_banco",
        lambda: conexao
    )

    return conexao, cursor


# ==========================================
# AUTENTICAÇÃO
# ==========================================

def test_api_sem_token_retorna_401(client, monkeypatch):

    monkeypatch.setattr(
        "app.conectar_banco",
        lambda: pytest.fail("O banco não deveria ser acessado.")
    )

    response = client.get("/api/v1/impressoras")

    assert response.status_code == 401

    dados = response.get_json()

    assert dados["error"]["code"] == "unauthorized"
    assert "WWW-Authenticate" in response.headers


def test_api_com_token_invalido_retorna_401(client):

    response = client.get(
        "/api/v1/impressoras",
        headers={
            "Authorization": "Bearer token-invalido"
        }
    )

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "unauthorized"


def test_api_sem_chave_configurada_retorna_503(client, monkeypatch):

    monkeypatch.delenv("API_KEY", raising=False)

    response = client.get(
        "/api/v1/impressoras",
        headers=HEADERS_API
    )

    assert response.status_code == 503

    dados = response.get_json()

    assert dados["error"]["code"] == "api_not_configured"


# ==========================================
# VALIDAÇÃO DO JSON
# ==========================================

def test_api_sem_json_retorna_400(client, banco_mock):

    response = client.post(
        "/api/v1/impressoras",
        headers=HEADERS_API,
        data="dados inválidos"
    )

    assert response.status_code == 400

    dados = response.get_json()

    assert dados["error"]["code"] == "invalid_json"


def test_api_com_json_invalido_retorna_400(client):

    response = client.post(
        "/api/v1/impressoras",
        headers={
            **HEADERS_API,
            "Content-Type": "application/json"
        },
        data="{json inválido"
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_json"


def test_api_cadastro_impressora_sem_campo_obrigatorio(client, banco_mock):

    response = client.post(
        "/api/v1/impressoras",
        headers=HEADERS_API,
        json={
            "marca": "HP",
            "modelo": "LaserJet Pro"
        }
    )

    assert response.status_code == 422

    dados = response.get_json()

    assert dados["error"]["code"] == "validation_error"

    conexao, cursor = banco_mock

    cursor.execute.assert_not_called()
    conexao.commit.assert_not_called()


def test_api_cadastro_diagnostico_com_id_invalido(client, banco_mock):

    response = client.post(
        "/api/v1/diagnosticos",
        headers=HEADERS_API,
        json={
            "impressora_id": True,
            "problema_id": 1,
            "observacoes": "Teste"
        }
    )

    assert response.status_code == 422

    dados = response.get_json()

    assert dados["error"]["code"] == "validation_error"

    conexao, cursor = banco_mock

    cursor.execute.assert_not_called()


def test_api_atualizacao_com_status_invalido(client, banco_mock):

    response = client.patch(
        "/api/v1/diagnosticos/1/status",
        headers=HEADERS_API,
        json={
            "status": "invalido"
        }
    )

    assert response.status_code == 422

    dados = response.get_json()

    assert dados["error"]["code"] == "validation_error"

    conexao, cursor = banco_mock

    cursor.execute.assert_not_called()


# ==========================================
# IMPRESSORAS
# ==========================================

def test_api_listar_impressoras_com_sucesso(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchall.return_value = [
        {
            "id": 1,
            "marca": "HP",
            "modelo": "LaserJet Pro",
            "tipo": "Laser",
            "patrimonio": "PAT-001",
            "setor": "TI",
            "created_at": datetime(2026, 12, 2, 10, 30)
        }
    ]

    response = client.get(
        "/api/v1/impressoras",
        headers=HEADERS_API
    )

    assert response.status_code == 200

    dados = response.get_json()

    assert dados["count"] == 1
    assert dados["data"][0]["marca"] == "HP"
    assert dados["data"][0]["created_at"] == "2026-12-02T10:30:00"

    cursor.execute.assert_called_once()
    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


def test_api_consultar_impressora_inexistente(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.return_value = None

    response = client.get(
        "/api/v1/impressoras/999",
        headers=HEADERS_API
    )

    assert response.status_code == 404

    dados = response.get_json()

    assert dados["error"]["code"] == "printer_not_found"


def test_api_cadastrar_impressora_com_sucesso(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.lastrowid = 10

    response = client.post(
        "/api/v1/impressoras",
        headers=HEADERS_API,
        json={
            "marca": "HP",
            "modelo": "LaserJet Pro",
            "tipo": "Laser",
            "patrimonio": "PAT-001",
            "setor": "TI"
        }
    )

    assert response.status_code == 201

    dados = response.get_json()["data"]

    assert dados["id"] == 10
    assert dados["marca"] == "HP"
    assert dados["modelo"] == "LaserJet Pro"

    cursor.execute.assert_called_once()

    sql, parametros = cursor.execute.call_args.args

    assert "INSERT INTO impressoras" in sql

    assert parametros == (
        "HP",
        "LaserJet Pro",
        "Laser",
        "PAT-001",
        "TI"
    )

    conexao.commit.assert_called_once()
    conexao.rollback.assert_not_called()


# ==========================================
# DIAGNÓSTICOS
# ==========================================

def test_api_cadastrar_diagnostico_com_sucesso(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.side_effect = [
        (1,),
        (2,)
    ]

    cursor.lastrowid = 5

    response = client.post(
        "/api/v1/diagnosticos",
        headers=HEADERS_API,
        json={
            "impressora_id": 1,
            "problema_id": 2,
            "observacoes": "Papel atolando"
        }
    )

    assert response.status_code == 201

    dados = response.get_json()["data"]

    assert dados["id"] == 5
    assert dados["impressora_id"] == 1
    assert dados["problema_id"] == 2
    assert dados["observacoes"] == "Papel atolando"
    assert dados["status"] == "aberto"

    assert cursor.execute.call_count == 3

    sql, parametros = cursor.execute.call_args_list[2].args

    assert "INSERT INTO diagnosticos" in sql

    assert parametros == (
        1,
        2,
        "Papel atolando"
    )

    conexao.commit.assert_called_once()


def test_api_cadastrar_diagnostico_sem_impressora(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.return_value = None

    response = client.post(
        "/api/v1/diagnosticos",
        headers=HEADERS_API,
        json={
            "impressora_id": 999,
            "problema_id": 1,
            "observacoes": "Teste"
        }
    )

    assert response.status_code == 404

    dados = response.get_json()

    assert dados["error"]["code"] == "printer_not_found"

    conexao.commit.assert_not_called()


def test_api_atualizar_status_com_sucesso(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.return_value = (1,)

    response = client.patch(
        "/api/v1/diagnosticos/1/status",
        headers=HEADERS_API,
        json={
            "status": "concluido"
        }
    )

    assert response.status_code == 200

    dados = response.get_json()["data"]

    assert dados["id"] == 1
    assert dados["status"] == "concluido"

    assert cursor.execute.call_count == 2

    sql, parametros = cursor.execute.call_args_list[1].args

    assert "UPDATE diagnosticos" in sql

    assert parametros == (
        "concluido",
        1
    )

    conexao.commit.assert_called_once()


def test_api_atualizar_status_diagnostico_inexistente(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.return_value = None

    response = client.patch(
        "/api/v1/diagnosticos/999/status",
        headers=HEADERS_API,
        json={
            "status": "concluido"
        }
    )

    assert response.status_code == 404

    dados = response.get_json()

    assert dados["error"]["code"] == "diagnostic_not_found"

    conexao.commit.assert_not_called()


# ==========================================
# PROBLEMAS
# ==========================================

def test_api_listar_problemas_com_sucesso(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchall.return_value = [
        {
            "id": 1,
            "nome": "Papel atolando",
            "descricao": "Papel preso na impressora."
        },
        {
            "id": 2,
            "nome": "Falha de impressão",
            "descricao": "Impressão não realizada."
        }
    ]

    response = client.get(
        "/api/v1/problemas",
        headers=HEADERS_API
    )

    assert response.status_code == 200

    dados = response.get_json()

    assert dados["count"] == 2
    assert dados["data"][0]["nome"] == "Papel atolando"
    assert dados["data"][1]["nome"] == "Falha de impressão"


# ==========================================
# TRATAMENTO DE ERROS
# ==========================================

def test_api_erro_mysql_retorna_500(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.execute.side_effect = mysql.connector.Error(
        "Erro simulado de banco de dados."
    )

    response = client.get(
        "/api/v1/impressoras",
        headers=HEADERS_API
    )

    assert response.status_code == 500

    dados = response.get_json()

    assert dados["error"]["code"] == "database_error"

    conexao.rollback.assert_called_once()
    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


# ==========================================
# PROTEÇÃO CSRF
# ==========================================

def test_api_post_sem_token_csrf_e_permitido(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.lastrowid = 20

    response = client.post(
        "/api/v1/impressoras",
        headers=HEADERS_API,
        json={
            "marca": "Brother",
            "modelo": "DCP-L2540DW",
            "tipo": "Laser",
            "patrimonio": "PAT-020",
            "setor": "TI"
        }
    )

    assert response.status_code == 201

    conexao.commit.assert_called_once()


# ==========================================
# COBERTURA ADICIONAL DA API
# ==========================================

def test_api_consultar_impressora_com_sucesso(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.return_value = {
        "id": 1,
        "marca": "Brother",
        "modelo": "DCP-L2540DW",
        "tipo": "Laser",
        "patrimonio": "PAT-001",
        "setor": "TI",
        "created_at": datetime(2026, 12, 3, 9, 0)
    }

    response = client.get(
        "/api/v1/impressoras/1",
        headers=HEADERS_API
    )

    assert response.status_code == 200

    dados = response.get_json()["data"]

    assert dados["id"] == 1
    assert dados["marca"] == "Brother"
    assert dados["created_at"] == "2026-12-03T09:00:00"


def test_api_cadastro_impressora_com_campo_vazio(client, banco_mock):

    conexao, cursor = banco_mock

    response = client.post(
        "/api/v1/impressoras",
        headers=HEADERS_API,
        json={
            "marca": "   ",
            "modelo": "LaserJet",
            "tipo": "Laser",
            "patrimonio": "PAT-001",
            "setor": "TI"
        }
    )

    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"

    cursor.execute.assert_not_called()


def test_api_cadastro_impressora_com_limite_excedido(client, banco_mock):

    conexao, cursor = banco_mock

    response = client.post(
        "/api/v1/impressoras",
        headers=HEADERS_API,
        json={
            "marca": "A" * 51,
            "modelo": "LaserJet",
            "tipo": "Laser",
            "patrimonio": "PAT-001",
            "setor": "TI"
        }
    )

    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"

    cursor.execute.assert_not_called()


def test_api_listar_diagnosticos_com_sucesso(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchall.return_value = [
        {
            "id": 1,
            "impressora_id": 1,
            "problema_id": 2,
            "marca": "Brother",
            "modelo": "DCP-L2540DW",
            "problema": "Papel atolando",
            "observacoes": "Verificar bandeja",
            "status": "aberto",
            "created_at": datetime(2026, 12, 3, 9, 0)
        }
    ]

    response = client.get(
        "/api/v1/diagnosticos",
        headers=HEADERS_API
    )

    assert response.status_code == 200

    dados = response.get_json()

    assert dados["count"] == 1
    assert dados["data"][0]["problema"] == "Papel atolando"
    assert dados["data"][0]["created_at"] == "2026-12-03T09:00:00"


def test_api_consultar_diagnostico_com_sucesso(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.return_value = {
        "id": 1,
        "impressora_id": 1,
        "problema_id": 2,
        "marca": "Brother",
        "modelo": "DCP-L2540DW",
        "problema": "Papel atolando",
        "observacoes": "Verificar bandeja",
        "status": "aberto",
        "created_at": datetime(2026, 12, 3, 9, 0)
    }

    response = client.get(
        "/api/v1/diagnosticos/1",
        headers=HEADERS_API
    )

    assert response.status_code == 200

    dados = response.get_json()["data"]

    assert dados["id"] == 1
    assert dados["status"] == "aberto"
    assert dados["problema"] == "Papel atolando"


def test_api_consultar_diagnostico_inexistente(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.return_value = None

    response = client.get(
        "/api/v1/diagnosticos/999",
        headers=HEADERS_API
    )

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "diagnostic_not_found"


def test_api_cadastro_diagnostico_com_problema_inexistente(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.side_effect = [
        (1,),
        None
    ]

    response = client.post(
        "/api/v1/diagnosticos",
        headers=HEADERS_API,
        json={
            "impressora_id": 1,
            "problema_id": 999,
            "observacoes": "Teste"
        }
    )

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "problem_not_found"

    conexao.commit.assert_not_called()


def test_api_cadastro_diagnostico_com_problema_id_invalido(client, banco_mock):

    conexao, cursor = banco_mock

    response = client.post(
        "/api/v1/diagnosticos",
        headers=HEADERS_API,
        json={
            "impressora_id": 1,
            "problema_id": 0,
            "observacoes": "Teste"
        }
    )

    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"

    cursor.execute.assert_not_called()


def test_api_cadastro_diagnostico_com_observacoes_invalidas(client, banco_mock):

    conexao, cursor = banco_mock

    response = client.post(
        "/api/v1/diagnosticos",
        headers=HEADERS_API,
        json={
            "impressora_id": 1,
            "problema_id": 2,
            "observacoes": 123
        }
    )

    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"

    cursor.execute.assert_not_called()


def test_api_cadastro_diagnostico_com_observacoes_excedidas(client, banco_mock):

    conexao, cursor = banco_mock

    response = client.post(
        "/api/v1/diagnosticos",
        headers=HEADERS_API,
        json={
            "impressora_id": 1,
            "problema_id": 2,
            "observacoes": "A" * 5001
        }
    )

    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"

    cursor.execute.assert_not_called()


def test_api_atualizar_status_com_json_invalido(client):

    response = client.patch(
        "/api/v1/diagnosticos/1/status",
        headers={
            **HEADERS_API,
            "Content-Type": "application/json"
        },
        data="{json inválido"
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_json"


def test_api_listar_problemas_sem_registros(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchall.return_value = []

    response = client.get(
        "/api/v1/problemas",
        headers=HEADERS_API
    )

    assert response.status_code == 200

    dados = response.get_json()

    assert dados["count"] == 0
    assert dados["data"] == []


# ==========================================
# TESTES ADICIONAIS DE VALIDAÇÃO
# ==========================================

def test_api_cadastrar_diagnostico_com_json_invalido(client):

    response = client.post(
        "/api/v1/diagnosticos",
        headers={
            **HEADERS_API,
            "Content-Type": "application/json"
        },
        data="{json inválido"
    )

    assert response.status_code == 400

    dados = response.get_json()

    assert dados["error"]["code"] == "invalid_json"


def test_api_cadastrar_diagnostico_com_observacoes_null(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.fetchone.side_effect = [
        (1,),
        (2,)
    ]

    cursor.lastrowid = 6

    response = client.post(
        "/api/v1/diagnosticos",
        headers=HEADERS_API,
        json={
            "impressora_id": 1,
            "problema_id": 2,
            "observacoes": None
        }
    )

    assert response.status_code == 201

    dados = response.get_json()["data"]

    assert dados["id"] == 6
    assert dados["observacoes"] is None
    assert dados["status"] == "aberto"

    sql, parametros = cursor.execute.call_args_list[2].args

    assert "INSERT INTO diagnosticos" in sql
    assert parametros == (1, 2, None)

    conexao.commit.assert_called_once()


# ==========================================
# TESTES ADICIONAIS DE AUTENTICAÇÃO
# ==========================================

def test_api_com_token_nao_ascii_retorna_401(client):

    response = client.get(
        "/api/v1/impressoras",
        headers={
            "Authorization": "Bearer çave-invalida"
        }
    )

    assert response.status_code == 401

    dados = response.get_json()

    assert dados["error"]["code"] == "unauthorized"


# ==========================================
# TESTES DE ERROS HTTP DA API
# ==========================================

def test_api_rota_inexistente_retorna_404_json(client):

    response = client.get(
        "/api/v1/rota-inexistente",
        headers=HEADERS_API
    )

    assert response.status_code == 404
    assert response.content_type == "application/json"

    dados = response.get_json()

    assert dados["error"]["code"] == "not_found"
    assert dados["error"]["message"]


def test_api_metodo_nao_permitido_retorna_405_json(client):

    response = client.put(
        "/api/v1/impressoras",
        headers=HEADERS_API
    )

    assert response.status_code == 405
    assert response.content_type == "application/json"

    dados = response.get_json()

    assert dados["error"]["code"] == "method_not_allowed"
    assert dados["error"]["message"]

    assert "Allow" in response.headers
    assert "GET" in response.headers["Allow"]
    assert "POST" in response.headers["Allow"]


# ==========================================
# TESTE DE ERRO INTERNO INESPERADO
# ==========================================

def test_api_erro_interno_inesperado_retorna_500_json(client, banco_mock):

    conexao, cursor = banco_mock

    cursor.execute.side_effect = RuntimeError(
        "Falha interna simulada."
    )

    response = client.get(
        "/api/v1/impressoras",
        headers=HEADERS_API
    )

    assert response.status_code == 500
    assert response.content_type == "application/json"

    dados = response.get_json()

    assert dados["error"]["code"] == "internal_server_error"

    assert dados["error"]["message"] == (
        "Não foi possível processar a solicitação."
    )

    assert "Falha interna simulada." not in response.get_data(as_text=True)

    conexao.rollback.assert_called_once()
    cursor.close.assert_called_once()
    conexao.close.assert_called_once()
