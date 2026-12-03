import hmac
import os

from contextlib import contextmanager
from datetime import date, datetime

import mysql.connector

from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import HTTPException


def criar_blueprint_api(conectar_banco):

    api = Blueprint(
        "api",
        __name__,
        url_prefix="/api/v1"
    )

    LIMITES_IMPRESSORA = {
        "marca": 50,
        "modelo": 100,
        "tipo": 50,
        "patrimonio": 50,
        "setor": 100
    }

    LIMITE_OBSERVACOES = 5000

    STATUS_PERMITIDOS = {
        "aberto",
        "em_andamento",
        "concluido",
        "cancelado"
    }

    # ==========================================
    # RESPOSTAS JSON
    # ==========================================

    def erro_json(status, codigo, mensagem):

        return jsonify({
            "error": {
                "code": codigo,
                "message": mensagem
            }
        }), status

    # ==========================================
    # TRATAMENTO DE ERROS HTTP
    # ==========================================

    @api.app_errorhandler(HTTPException)
    def tratar_erro_http(erro):

        if (
            request.path != "/api/v1"
            and not request.path.startswith("/api/v1/")
        ):
            return erro

        status = erro.code or 500

        if status == 404:
            codigo = "not_found"
            mensagem = "Endpoint não encontrado."

        elif status == 405:
            codigo = "method_not_allowed"
            mensagem = "Método HTTP não permitido."

        else:
            codigo = "http_error"
            mensagem = "Erro na solicitação HTTP."

        resposta, status = erro_json(
            status,
            codigo,
            mensagem
        )

        if status == 405 and erro.valid_methods:
            resposta.headers["Allow"] = ", ".join(
                erro.valid_methods
            )

        return resposta, status


    def sucesso_json(dados, status=200):

        return jsonify({
            "data": dados
        }), status

    def serializar_registro(registro):

        if registro is None:
            return None

        resultado = {}

        for campo, valor in registro.items():

            if isinstance(valor, (datetime, date)):
                resultado[campo] = valor.isoformat()
            else:
                resultado[campo] = valor

        return resultado

    # ==========================================
    # CONEXÃO COM MYSQL
    # ==========================================

    @contextmanager
    def banco(dictionary=False):

        conexao = None
        cursor = None

        try:

            conexao = conectar_banco()

            cursor = conexao.cursor(
                dictionary=dictionary
            )

            yield conexao, cursor

        except Exception:

            if conexao and conexao.is_connected():
                conexao.rollback()

            raise

        finally:

            try:

                if cursor:
                    cursor.close()

            finally:

                if conexao and conexao.is_connected():
                    conexao.close()

    # ==========================================
    # AUTENTICAÇÃO DA API
    # ==========================================

    @api.before_request
    def autenticar_api():

        chave_configurada = os.getenv("API_KEY", "")

        if not chave_configurada:

            current_app.logger.error(
                "API_KEY não configurada."
            )

            return erro_json(
                503,
                "api_not_configured",
                "A API não está configurada."
            )

        autorizacao = request.headers.get(
            "Authorization",
            ""
        )

        esquema, separador, chave_recebida = autorizacao.partition(" ")

        if (
            esquema.lower() != "bearer"
            or not separador
            or not chave_recebida
            or not hmac.compare_digest(
                chave_recebida.encode("utf-8"),
                chave_configurada.encode("utf-8")
            )
        ):

            resposta, status = erro_json(
                401,
                "unauthorized",
                "Autenticação necessária."
            )

            resposta.headers["WWW-Authenticate"] = "Bearer"

            return resposta, status

    # ==========================================
    # TRATAMENTO DE ERROS DO BANCO
    # ==========================================

    @api.errorhandler(mysql.connector.Error)
    def tratar_erro_banco(erro):

        current_app.logger.exception(
            "Erro de banco de dados na API."
        )

        return erro_json(
            500,
            "database_error",
            "Não foi possível processar a solicitação."
        )

    # ==========================================
    # TRATAMENTO DE ERROS INESPERADOS
    # ==========================================

    @api.errorhandler(Exception)
    def tratar_erro_interno(erro):

        current_app.logger.exception(
            "Erro interno inesperado na API."
        )

        return erro_json(
            500,
            "internal_server_error",
            "Não foi possível processar a solicitação."
        )

    # ==========================================
    # VALIDAÇÃO DO JSON
    # ==========================================

    def obter_payload():

        if not request.is_json:
            return None

        payload = request.get_json(silent=True)

        if not isinstance(payload, dict):
            return None

        return payload

    # ==========================================
    # IMPRESSORAS
    # ==========================================

    @api.route("/impressoras", methods=["GET"])
    def listar_impressoras():

        with banco(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT
                    id,
                    marca,
                    modelo,
                    tipo,
                    patrimonio,
                    setor,
                    created_at
                FROM impressoras
                ORDER BY id DESC
                """
            )

            impressoras = cursor.fetchall()

        dados = [
            serializar_registro(impressora)
            for impressora in impressoras
        ]

        return jsonify({
            "data": dados,
            "count": len(dados)
        })

    @api.route("/impressoras/<int:impressora_id>", methods=["GET"])
    def consultar_impressora(impressora_id):

        with banco(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT
                    id,
                    marca,
                    modelo,
                    tipo,
                    patrimonio,
                    setor,
                    created_at
                FROM impressoras
                WHERE id = %s
                """,
                (impressora_id,)
            )

            impressora = cursor.fetchone()

        if impressora is None:

            return erro_json(
                404,
                "printer_not_found",
                "Impressora não encontrada."
            )

        return sucesso_json(
            serializar_registro(impressora)
        )

    @api.route("/impressoras", methods=["POST"])
    def cadastrar_impressora():

        payload = obter_payload()

        if payload is None:

            return erro_json(
                400,
                "invalid_json",
                "Envie um objeto JSON válido."
            )

        campos = {}

        for campo, limite in LIMITES_IMPRESSORA.items():

            valor = payload.get(campo)

            if not isinstance(valor, str):

                return erro_json(
                    422,
                    "validation_error",
                    f"O campo '{campo}' é obrigatório e deve ser texto."
                )

            valor = valor.strip()

            if not valor:

                return erro_json(
                    422,
                    "validation_error",
                    f"O campo '{campo}' não pode ficar vazio."
                )

            if len(valor) > limite:

                return erro_json(
                    422,
                    "validation_error",
                    f"O campo '{campo}' ultrapassou o limite de {limite} caracteres."
                )

            campos[campo] = valor

        with banco() as (conexao, cursor):

            cursor.execute(
                """
                INSERT INTO impressoras
                (marca, modelo, tipo, patrimonio, setor)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    campos["marca"],
                    campos["modelo"],
                    campos["tipo"],
                    campos["patrimonio"],
                    campos["setor"]
                )
            )

            impressora_id = cursor.lastrowid

            conexao.commit()

        return sucesso_json(
            {
                "id": impressora_id,
                **campos
            },
            201
        )

    # ==========================================
    # DIAGNÓSTICOS
    # ==========================================

    @api.route("/diagnosticos", methods=["GET"])
    def listar_diagnosticos():

        with banco(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT
                    d.id,
                    d.impressora_id,
                    d.problema_id,
                    i.marca,
                    i.modelo,
                    p.nome AS problema,
                    d.observacoes,
                    d.status,
                    d.created_at

                FROM diagnosticos d

                INNER JOIN impressoras i
                    ON i.id = d.impressora_id

                INNER JOIN problemas p
                    ON p.id = d.problema_id

                ORDER BY
                    d.created_at DESC,
                    d.id DESC
                """
            )

            diagnosticos = cursor.fetchall()

        dados = [
            serializar_registro(diagnostico)
            for diagnostico in diagnosticos
        ]

        return jsonify({
            "data": dados,
            "count": len(dados)
        })

    @api.route("/diagnosticos/<int:diagnostico_id>", methods=["GET"])
    def consultar_diagnostico(diagnostico_id):

        with banco(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT
                    d.id,
                    d.impressora_id,
                    d.problema_id,
                    i.marca,
                    i.modelo,
                    p.nome AS problema,
                    d.observacoes,
                    d.status,
                    d.created_at

                FROM diagnosticos d

                INNER JOIN impressoras i
                    ON i.id = d.impressora_id

                INNER JOIN problemas p
                    ON p.id = d.problema_id

                WHERE d.id = %s
                """,
                (diagnostico_id,)
            )

            diagnostico = cursor.fetchone()

        if diagnostico is None:

            return erro_json(
                404,
                "diagnostic_not_found",
                "Diagnóstico não encontrado."
            )

        return sucesso_json(
            serializar_registro(diagnostico)
        )

    @api.route("/diagnosticos", methods=["POST"])
    def cadastrar_diagnostico():

        payload = obter_payload()

        if payload is None:

            return erro_json(
                400,
                "invalid_json",
                "Envie um objeto JSON válido."
            )

        impressora_id = payload.get("impressora_id")
        problema_id = payload.get("problema_id")
        observacoes = payload.get("observacoes", "")

        if (
            type(impressora_id) is not int
            or impressora_id <= 0
        ):

            return erro_json(
                422,
                "validation_error",
                "O identificador da impressora deve ser um número inteiro positivo."
            )

        if (
            type(problema_id) is not int
            or problema_id <= 0
        ):

            return erro_json(
                422,
                "validation_error",
                "O identificador do problema deve ser um número inteiro positivo."
            )

        if observacoes is None:
            observacoes = ""

        if not isinstance(observacoes, str):

            return erro_json(
                422,
                "validation_error",
                "As observações devem ser texto."
            )

        observacoes = observacoes.strip()

        if len(observacoes) > LIMITE_OBSERVACOES:

            return erro_json(
                422,
                "validation_error",
                f"As observações não podem ultrapassar {LIMITE_OBSERVACOES} caracteres."
            )

        with banco() as (conexao, cursor):

            cursor.execute(
                "SELECT id FROM impressoras WHERE id = %s",
                (impressora_id,)
            )

            if cursor.fetchone() is None:

                return erro_json(
                    404,
                    "printer_not_found",
                    "Impressora não encontrada."
                )

            cursor.execute(
                "SELECT id FROM problemas WHERE id = %s",
                (problema_id,)
            )

            if cursor.fetchone() is None:

                return erro_json(
                    404,
                    "problem_not_found",
                    "Problema não encontrado."
                )

            cursor.execute(
                """
                INSERT INTO diagnosticos
                (impressora_id, problema_id, observacoes)
                VALUES (%s, %s, %s)
                """,
                (
                    impressora_id,
                    problema_id,
                    observacoes or None
                )
            )

            diagnostico_id = cursor.lastrowid

            conexao.commit()

        return sucesso_json(
            {
                "id": diagnostico_id,
                "impressora_id": impressora_id,
                "problema_id": problema_id,
                "observacoes": observacoes or None,
                "status": "aberto"
            },
            201
        )

    @api.route(
        "/diagnosticos/<int:diagnostico_id>/status",
        methods=["PATCH"]
    )
    def atualizar_status_diagnostico(diagnostico_id):

        payload = obter_payload()

        if payload is None:

            return erro_json(
                400,
                "invalid_json",
                "Envie um objeto JSON válido."
            )

        novo_status = payload.get("status")

        if (
            not isinstance(novo_status, str)
            or novo_status not in STATUS_PERMITIDOS
        ):

            return erro_json(
                422,
                "validation_error",
                "Status inválido."
            )

        with banco() as (conexao, cursor):

            cursor.execute(
                "SELECT id FROM diagnosticos WHERE id = %s",
                (diagnostico_id,)
            )

            if cursor.fetchone() is None:

                return erro_json(
                    404,
                    "diagnostic_not_found",
                    "Diagnóstico não encontrado."
                )

            cursor.execute(
                """
                UPDATE diagnosticos
                SET status = %s
                WHERE id = %s
                """,
                (novo_status, diagnostico_id)
            )

            conexao.commit()

        return sucesso_json({
            "id": diagnostico_id,
            "status": novo_status
        })

    # ==========================================
    # PROBLEMAS
    # ==========================================

    @api.route("/problemas", methods=["GET"])
    def listar_problemas():

        with banco(dictionary=True) as (_, cursor):

            cursor.execute(
                """
                SELECT
                    id,
                    nome,
                    descricao
                FROM problemas
                ORDER BY id
                """
            )

            problemas = cursor.fetchall()

        dados = [
            serializar_registro(problema)
            for problema in problemas
        ]

        return jsonify({
            "data": dados,
            "count": len(dados)
        })

    return api
