import os
from pathlib import Path
from datetime import timedelta
from api import criar_blueprint_api
from dotenv import load_dotenv

from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
from flask_wtf.csrf import CSRFProtect, CSRFError


# Carregar variáveis do arquivo .env
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env")


# ==========================================
# INICIALIZAÇÃO DA APLICAÇÃO
# ==========================================

app = Flask(__name__)

app.secret_key = os.environ["FLASK_SECRET_KEY"]


# ==========================================
# CONFIGURAÇÕES DE SEGURANÇA DA SESSÃO
# ==========================================

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=False,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=1)
)


# ==========================================
# PROTEÇÃO CONTRA ATAQUES CSRF
# ==========================================

csrf = CSRFProtect(app)


# ==========================================
# TRATAMENTO DE ERROS CSRF
# ==========================================

@app.errorhandler(CSRFError)
def tratar_erro_csrf(erro):

    app.logger.warning(
        "Requisição rejeitada pela proteção CSRF."
    )

    return """
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Solicitação inválida | Printer Diagnostic</title>

        <style>
            * {
                box-sizing: border-box;
            }

            body {
                margin: 0;
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                background: #0d1117;
                color: #e6edf3;
                font-family: Arial, sans-serif;
                padding: 20px;
            }

            .container {
                width: 100%;
                max-width: 480px;
                padding: 35px;
                text-align: center;
                background: #161b22;
                border: 1px solid #30363d;
                border-radius: 12px;
            }

            .codigo {
                font-size: 52px;
                font-weight: bold;
                color: #f85149;
                margin-bottom: 15px;
            }

            h1 {
                font-size: 23px;
                margin-bottom: 15px;
            }

            p {
                color: #8b949e;
                line-height: 1.6;
                margin-bottom: 25px;
            }

            a {
                display: inline-block;
                padding: 12px 20px;
                background: #238636;
                color: white;
                text-decoration: none;
                border-radius: 6px;
                font-weight: bold;
            }

            a:hover {
                background: #2ea043;
            }
        </style>
    </head>

    <body>
        <main class="container">

            <div class="codigo">400</div>

            <h1>Não foi possível validar sua solicitação</h1>

            <p>
                Sua solicitação foi rejeitada por uma verificação
                de segurança. Atualize a página e tente novamente.
            </p>

            <a href="/">Voltar ao painel</a>

        </main>
    </body>
    </html>
    """, 400


# ==========================================
# CONFIGURAÇÕES
# ==========================================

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
# CONEXÃO COM O BANCO DE DADOS
# ==========================================

def conectar_banco():

    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3307")),
        user=os.getenv("DB_USER", "printer_user"),
        password=os.environ["DB_PASSWORD"],
        database=os.getenv("DB_NAME", "printer_diagnostic"),
        charset="utf8mb4"
    )

# ==========================================
# REGISTRO DA API REST
# ==========================================

api_bp = criar_blueprint_api(lambda: conectar_banco())

csrf.exempt(api_bp)

app.register_blueprint(api_bp)


# ==========================================
# CADASTRAR DIAGNÓSTICO
# ==========================================

@app.route("/diagnosticos/cadastrar", methods=["POST"])
def cadastrar_diagnostico():

    impressora_id = request.form.get("impressora_id", "").strip()
    problema_id = request.form.get("problema_id", "").strip()
    observacoes = request.form.get("observacoes", "").strip()

    # Validar campos obrigatórios
    if not impressora_id or not problema_id:

        flash("Selecione uma impressora e um problema.", "erro")

        return redirect(url_for("index"))

    # Validar tamanho das observações
    if len(observacoes) > LIMITE_OBSERVACOES:

        flash(
            f"As observações não podem ultrapassar {LIMITE_OBSERVACOES} caracteres.",
            "erro"
        )

        return redirect(url_for("index"))

    # Validar identificadores
    try:

        impressora_id = int(impressora_id)
        problema_id = int(problema_id)

        if impressora_id <= 0 or problema_id <= 0:
            raise ValueError

    except ValueError:

        flash("Identificadores inválidos.", "erro")

        return redirect(url_for("index"))

    conexao = None
    cursor = None

    try:

        conexao = conectar_banco()
        cursor = conexao.cursor()

        # Verificar se a impressora existe
        cursor.execute(
            "SELECT id FROM impressoras WHERE id = %s",
            (impressora_id,)
        )

        if cursor.fetchone() is None:

            flash("Impressora não encontrada.", "erro")

            return redirect(url_for("index"))

        # Verificar se o problema existe
        cursor.execute(
            "SELECT id FROM problemas WHERE id = %s",
            (problema_id,)
        )

        if cursor.fetchone() is None:

            flash("Problema não encontrado.", "erro")

            return redirect(url_for("index"))

        # Registrar diagnóstico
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

        conexao.commit()

        flash(
            "Diagnóstico registrado com sucesso!",
            "sucesso"
        )

    except mysql.connector.Error:

        if conexao and conexao.is_connected():
            conexao.rollback()

        app.logger.exception(
            "Erro ao registrar diagnóstico."
        )

        flash(
            "Erro ao registrar o diagnóstico no banco de dados.",
            "erro"
        )

    finally:

        try:
            if cursor:
                cursor.close()

        finally:
            if conexao and conexao.is_connected():
                conexao.close()

    return redirect(url_for("index"))


# ==========================================
# ATUALIZAR STATUS DO DIAGNÓSTICO
# ==========================================

@app.route("/diagnosticos/atualizar-status", methods=["POST"])
def atualizar_status_diagnostico():

    diagnostico_id = request.form.get("diagnostico_id", "").strip()
    novo_status = request.form.get("status", "").strip()

    # Validar identificador
    try:

        diagnostico_id = int(diagnostico_id)

        if diagnostico_id <= 0:
            raise ValueError

    except ValueError:

        flash("Identificador de diagnóstico inválido.", "erro")

        return redirect(url_for("index"))

    # Validar status
    if novo_status not in STATUS_PERMITIDOS:

        flash("Status inválido.", "erro")

        return redirect(url_for("index"))

    conexao = None
    cursor = None

    try:

        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute(
            "SELECT id FROM diagnosticos WHERE id = %s",
            (diagnostico_id,)
        )

        if cursor.fetchone() is None:

            flash("Diagnóstico não encontrado.", "erro")

            return redirect(url_for("index"))

        cursor.execute(
            """
            UPDATE diagnosticos
            SET status = %s
            WHERE id = %s
            """,
            (novo_status, diagnostico_id)
        )

        conexao.commit()

        flash(
            "Status do diagnóstico atualizado com sucesso!",
            "sucesso"
        )

    except mysql.connector.Error:

        if conexao and conexao.is_connected():
            conexao.rollback()

        app.logger.exception(
            "Erro ao atualizar status do diagnóstico."
        )

        flash(
            "Erro ao atualizar o status no banco de dados.",
            "erro"
        )

    finally:

        try:
            if cursor:
                cursor.close()

        finally:
            if conexao and conexao.is_connected():
                conexao.close()

    return redirect(url_for("index"))


# ==========================================
# CADASTRAR IMPRESSORA
# ==========================================

@app.route("/impressoras/cadastrar", methods=["POST"])
def cadastrar_impressora():

    marca = request.form.get("marca", "").strip()
    modelo = request.form.get("modelo", "").strip()
    tipo = request.form.get("tipo", "").strip()
    patrimonio = request.form.get("patrimonio", "").strip()
    setor = request.form.get("setor", "").strip()

    # Validar campos obrigatórios
    if not all([marca, modelo, tipo, patrimonio, setor]):

        flash("Preencha todos os campos.", "erro")

        return redirect(url_for("index"))

    # Organizar os campos recebidos
    campos = {
        "marca": marca,
        "modelo": modelo,
        "tipo": tipo,
        "patrimonio": patrimonio,
        "setor": setor
    }

    # Validar tamanho máximo dos campos
    campos_excedidos = [
        campo
        for campo, valor in campos.items()
        if len(valor) > LIMITES_IMPRESSORA[campo]
    ]

    if campos_excedidos:

        flash(
            "Um ou mais campos ultrapassaram o limite permitido de caracteres.",
            "erro"
        )

        return redirect(url_for("index"))

    conexao = None
    cursor = None

    try:

        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute(
            """
            INSERT INTO impressoras
            (marca, modelo, tipo, patrimonio, setor)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                marca,
                modelo,
                tipo,
                patrimonio,
                setor
            )
        )

        conexao.commit()

        flash(
            "Impressora cadastrada com sucesso!",
            "sucesso"
        )

    except mysql.connector.Error:

        if conexao and conexao.is_connected():
            conexao.rollback()

        app.logger.exception(
            "Erro ao cadastrar impressora."
        )

        flash(
            "Erro ao cadastrar a impressora.",
            "erro"
        )

    finally:

        try:
            if cursor:
                cursor.close()

        finally:
            if conexao and conexao.is_connected():
                conexao.close()

    return redirect(url_for("index"))


# ==========================================
# PÁGINA PRINCIPAL E HISTÓRICO
# ==========================================

@app.route("/")
def index():

    conexao = None
    cursor = None

    try:

        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        # Consultar impressoras
        cursor.execute(
            "SELECT * FROM impressoras"
        )

        impressoras = cursor.fetchall()

        # Consultar problemas
        cursor.execute(
            "SELECT * FROM problemas"
        )

        problemas = cursor.fetchall()

        # Consultar histórico de diagnósticos
        cursor.execute(
            """
            SELECT
                d.id,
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

    except mysql.connector.Error:

        app.logger.exception(
            "Erro ao consultar o banco de dados."
        )

        flash(
            "Não foi possível carregar os dados.",
            "erro"
        )

        return "Erro ao consultar o banco de dados.", 500

    finally:

        try:
            if cursor:
                cursor.close()

        finally:
            if conexao and conexao.is_connected():
                conexao.close()

    return render_template(
        "index.html",
        impressoras=impressoras,
        problemas=problemas,
        diagnosticos=diagnosticos
    )


# ==========================================
# EXECUÇÃO LOCAL
# ==========================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5001,
        debug=False
    )
