from unittest.mock import MagicMock

import app as modulo_app


def test_conectar_banco_com_variaveis_ambiente(monkeypatch):
    conectar_mock = MagicMock()

    monkeypatch.setattr(
        modulo_app.mysql.connector,
        "connect",
        conectar_mock
    )

    variaveis = {
        "DB_HOST": "localhost",
        "DB_PORT": "3307",
        "DB_USER": "printer_user",
        "DB_PASSWORD": "senha_teste",
        "DB_NAME": "printer_diagnostic"
    }

    for nome, valor in variaveis.items():
        monkeypatch.setenv(nome, valor)

    modulo_app.conectar_banco()

    conectar_mock.assert_called_once_with(
        host="localhost",
        port=3307,
        user="printer_user",
        password="senha_teste",
        database="printer_diagnostic",
        charset="utf8mb4"
    )


def test_conectar_banco_com_valores_padrao(monkeypatch):
    conectar_mock = MagicMock()

    monkeypatch.setattr(
        modulo_app.mysql.connector,
        "connect",
        conectar_mock
    )

    for nome in [
        "DB_HOST",
        "DB_PORT",
        "DB_USER",
        "DB_NAME"
    ]:
        monkeypatch.delenv(nome, raising=False)

    monkeypatch.setenv("DB_PASSWORD", "senha_teste")

    modulo_app.conectar_banco()

    conectar_mock.assert_called_once_with(
        host="127.0.0.1",
        port=3307,
        user="printer_user",
        password="senha_teste",
        database="printer_diagnostic",
        charset="utf8mb4"
    )
