import pytest
import mysql.connector

from unittest.mock import MagicMock

from app import app


@pytest.fixture
def client():
    config_anterior = {
        "TESTING": app.config["TESTING"],
        "WTF_CSRF_ENABLED": app.config["WTF_CSRF_ENABLED"]
    }

    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False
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


def verificar_redirecionamento(response):
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


# ==========================================
# CADASTRO DE IMPRESSORA
# ==========================================

def test_cadastro_impressora_com_sucesso(client, banco_mock):
    conexao, cursor = banco_mock

    response = client.post(
        "/impressoras/cadastrar",
        data={
            "marca": "HP",
            "modelo": "LaserJet Pro",
            "tipo": "Laser",
            "patrimonio": "PAT-001",
            "setor": "TI"
        }
    )

    verificar_redirecionamento(response)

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

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


# ==========================================
# CADASTRO DE DIAGNÓSTICO
# ==========================================

def test_cadastro_diagnostico_com_sucesso(client, banco_mock):
    conexao, cursor = banco_mock

    cursor.fetchone.side_effect = [
        (1,),
        (2,)
    ]

    response = client.post(
        "/diagnosticos/cadastrar",
        data={
            "impressora_id": "1",
            "problema_id": "2",
            "observacoes": "Papel atolando"
        }
    )

    verificar_redirecionamento(response)

    assert cursor.execute.call_count == 3

    sql, parametros = cursor.execute.call_args_list[2].args

    assert "INSERT INTO diagnosticos" in sql
    assert parametros == (
        1,
        2,
        "Papel atolando"
    )

    conexao.commit.assert_called_once()
    conexao.rollback.assert_not_called()

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


def test_cadastro_diagnostico_sem_impressora(client, banco_mock):
    conexao, cursor = banco_mock

    cursor.fetchone.return_value = None

    response = client.post(
        "/diagnosticos/cadastrar",
        data={
            "impressora_id": "1",
            "problema_id": "2",
            "observacoes": "Teste"
        }
    )

    verificar_redirecionamento(response)

    cursor.execute.assert_called_once()

    assert "SELECT id FROM impressoras" in cursor.execute.call_args.args[0]

    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


def test_cadastro_diagnostico_sem_problema(client, banco_mock):
    conexao, cursor = banco_mock

    cursor.fetchone.side_effect = [
        (1,),
        None
    ]

    response = client.post(
        "/diagnosticos/cadastrar",
        data={
            "impressora_id": "1",
            "problema_id": "2",
            "observacoes": "Teste"
        }
    )

    verificar_redirecionamento(response)

    assert cursor.execute.call_count == 2

    assert "SELECT id FROM problemas" in cursor.execute.call_args_list[1].args[0]

    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


# ==========================================
# ATUALIZAÇÃO DE STATUS
# ==========================================

def test_atualizacao_status_com_sucesso(client, banco_mock):
    conexao, cursor = banco_mock

    cursor.fetchone.return_value = (1,)

    response = client.post(
        "/diagnosticos/atualizar-status",
        data={
            "diagnostico_id": "1",
            "status": "concluido"
        }
    )

    verificar_redirecionamento(response)

    assert cursor.execute.call_count == 2

    sql, parametros = cursor.execute.call_args_list[1].args

    assert "UPDATE diagnosticos" in sql
    assert parametros == (
        "concluido",
        1
    )

    conexao.commit.assert_called_once()
    conexao.rollback.assert_not_called()

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


def test_atualizacao_status_diagnostico_inexistente(client, banco_mock):
    conexao, cursor = banco_mock

    cursor.fetchone.return_value = None

    response = client.post(
        "/diagnosticos/atualizar-status",
        data={
            "diagnostico_id": "999",
            "status": "concluido"
        }
    )

    verificar_redirecionamento(response)

    cursor.execute.assert_called_once()

    assert "SELECT id FROM diagnosticos" in cursor.execute.call_args.args[0]

    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


# ==========================================
# TRATAMENTO DE ERROS MYSQL
# ==========================================

@pytest.mark.parametrize(
    "rota,dados",
    [
        (
            "/impressoras/cadastrar",
            {
                "marca": "HP",
                "modelo": "LaserJet Pro",
                "tipo": "Laser",
                "patrimonio": "PAT-001",
                "setor": "TI"
            }
        ),
        (
            "/diagnosticos/cadastrar",
            {
                "impressora_id": "1",
                "problema_id": "2",
                "observacoes": "Teste"
            }
        ),
        (
            "/diagnosticos/atualizar-status",
            {
                "diagnostico_id": "1",
                "status": "concluido"
            }
        )
    ]
)
def test_erro_mysql_executa_rollback(
    client,
    banco_mock,
    rota,
    dados
):
    conexao, cursor = banco_mock

    cursor.execute.side_effect = mysql.connector.Error(
        "Erro MySQL simulado para teste"
    )

    response = client.post(
        rota,
        data=dados
    )

    verificar_redirecionamento(response)

    conexao.commit.assert_not_called()
    conexao.rollback.assert_called_once()

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()
