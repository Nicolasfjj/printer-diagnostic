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


# ==========================================
# CARREGAMENTO DA PÁGINA PRINCIPAL
# ==========================================

def test_index_com_dados(client, banco_mock, monkeypatch):
    conexao, cursor = banco_mock

    impressoras = [
        {
            "id": 1,
            "marca": "HP",
            "modelo": "LaserJet Pro"
        }
    ]

    problemas = [
        {
            "id": 1,
            "nome": "Papel atolando"
        }
    ]

    diagnosticos = [
        {
            "id": 1,
            "marca": "HP",
            "modelo": "LaserJet Pro",
            "problema": "Papel atolando",
            "observacoes": "Papel preso na bandeja",
            "status": "aberto"
        }
    ]

    cursor.fetchall.side_effect = [
        impressoras,
        problemas,
        diagnosticos
    ]

    resultado_template = {}

    def renderizar_template(template, **contexto):
        resultado_template["template"] = template
        resultado_template.update(contexto)

        return "Página principal carregada"

    monkeypatch.setattr(
        "app.render_template",
        renderizar_template
    )

    response = client.get("/")

    assert response.status_code == 200
    assert response.get_data(as_text=True) == "Página principal carregada"

    assert resultado_template["template"] == "index.html"
    assert resultado_template["impressoras"] == impressoras
    assert resultado_template["problemas"] == problemas
    assert resultado_template["diagnosticos"] == diagnosticos

    assert cursor.execute.call_count == 3
    conexao.cursor.assert_called_once_with(dictionary=True)

    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


def test_index_sem_registros(client, banco_mock, monkeypatch):
    conexao, cursor = banco_mock

    cursor.fetchall.side_effect = [
        [],
        [],
        []
    ]

    resultado_template = {}

    def renderizar_template(template, **contexto):
        resultado_template.update(contexto)

        return "Página principal vazia"

    monkeypatch.setattr(
        "app.render_template",
        renderizar_template
    )

    response = client.get("/")

    assert response.status_code == 200

    assert resultado_template["impressoras"] == []
    assert resultado_template["problemas"] == []
    assert resultado_template["diagnosticos"] == []

    assert cursor.execute.call_count == 3

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()


# ==========================================
# TRATAMENTO DE ERROS MYSQL
# ==========================================

def test_index_erro_mysql(client, banco_mock):
    conexao, cursor = banco_mock

    cursor.execute.side_effect = mysql.connector.Error(
        "Erro simulado de banco de dados"
    )

    response = client.get("/")

    assert response.status_code == 500

    assert response.get_data(as_text=True) == (
        "Erro ao consultar o banco de dados."
    )

    cursor.close.assert_called_once()
    conexao.close.assert_called_once()

    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()
