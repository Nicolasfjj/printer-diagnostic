import pytest

from app import app, LIMITES_IMPRESSORA, LIMITE_OBSERVACOES


@pytest.fixture
def client(monkeypatch):
    config_anterior = {
        "TESTING": app.config["TESTING"],
        "WTF_CSRF_ENABLED": app.config["WTF_CSRF_ENABLED"]
    }

    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False
    )

    def conexao_nao_esperada():
        raise AssertionError(
            "A validação tentou acessar o banco de dados."
        )

    monkeypatch.setattr(
        "app.conectar_banco",
        conexao_nao_esperada
    )

    try:
        with app.test_client() as client:
            yield client
    finally:
        app.config.update(config_anterior)


def verificar_redirecionamento(response):
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


IMPRESSORA_VALIDA = {
    "marca": "HP",
    "modelo": "LaserJet Pro",
    "tipo": "Laser",
    "patrimonio": "PAT-001",
    "setor": "TI"
}


def test_cadastro_impressora_com_campos_obrigatorios_ausentes(client):
    response = client.post(
        "/impressoras/cadastrar",
        data={}
    )

    verificar_redirecionamento(response)


@pytest.mark.parametrize(
    "campo,limite",
    LIMITES_IMPRESSORA.items()
)
def test_cadastro_impressora_rejeita_limite_excedido(
    client,
    campo,
    limite
):
    dados = IMPRESSORA_VALIDA.copy()
    dados[campo] = "A" * (limite + 1)

    response = client.post(
        "/impressoras/cadastrar",
        data=dados
    )

    verificar_redirecionamento(response)


def test_cadastro_diagnostico_rejeita_campos_ausentes(client):
    response = client.post(
        "/diagnosticos/cadastrar",
        data={}
    )

    verificar_redirecionamento(response)


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("impressora_id", "abc"),
        ("impressora_id", "0"),
        ("impressora_id", "-1"),
        ("problema_id", "abc"),
        ("problema_id", "0"),
        ("problema_id", "-1")
    ]
)
def test_cadastro_diagnostico_rejeita_ids_invalidos(
    client,
    campo,
    valor
):
    dados = {
        "impressora_id": "1",
        "problema_id": "1",
        "observacoes": ""
    }

    dados[campo] = valor

    response = client.post(
        "/diagnosticos/cadastrar",
        data=dados
    )

    verificar_redirecionamento(response)


def test_cadastro_diagnostico_rejeita_observacoes_excedidas(client):
    response = client.post(
        "/diagnosticos/cadastrar",
        data={
            "impressora_id": "1",
            "problema_id": "1",
            "observacoes": "A" * (LIMITE_OBSERVACOES + 1)
        }
    )

    verificar_redirecionamento(response)


@pytest.mark.parametrize(
    "valor",
    ["abc", "0", "-1"]
)
def test_atualizacao_status_rejeita_ids_invalidos(client, valor):
    response = client.post(
        "/diagnosticos/atualizar-status",
        data={
            "diagnostico_id": valor,
            "status": "aberto"
        }
    )

    verificar_redirecionamento(response)


@pytest.mark.parametrize(
    "status",
    ["invalido", "", "pendente", "ABERTO"]
)
def test_atualizacao_status_rejeita_status_invalidos(client, status):
    response = client.post(
        "/diagnosticos/atualizar-status",
        data={
            "diagnostico_id": "1",
            "status": status
        }
    )

    verificar_redirecionamento(response)
