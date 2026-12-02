import pytest

from app import app


@pytest.fixture
def client():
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


ROTAS_POST = [
    "/impressoras/cadastrar",
    "/diagnosticos/cadastrar",
    "/diagnosticos/atualizar-status"
]


@pytest.mark.parametrize("rota", ROTAS_POST)
def test_post_sem_token_csrf(client, rota):
    response = client.post(rota)

    assert response.status_code == 400


@pytest.mark.parametrize("rota", ROTAS_POST)
def test_post_com_token_csrf_invalido(client, rota):
    response = client.post(
        rota,
        data={
            "csrf_token": "token-invalido"
        }
    )

    assert response.status_code == 400
