import os

from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector


app = Flask(__name__)

app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "chave-local-nicolasti"
)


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

        if conexao:
            conexao.rollback()

        app.logger.exception(
            "Erro ao registrar diagnóstico."
        )

        flash(
            "Erro ao registrar o diagnóstico no banco de dados.",
            "erro"
        )

    finally:

        if cursor:
            cursor.close()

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

    status_permitidos = {
        "aberto",
        "em_andamento",
        "concluido",
        "cancelado"
    }

    # Validar identificador
    try:
        diagnostico_id = int(diagnostico_id)

        if diagnostico_id <= 0:
            raise ValueError

    except ValueError:
        flash("Identificador de diagnóstico inválido.", "erro")
        return redirect(url_for("index"))

    # Validar status
    if novo_status not in status_permitidos:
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

        if conexao:
            conexao.rollback()

        app.logger.exception(
            "Erro ao atualizar status do diagnóstico."
        )

        flash(
            "Erro ao atualizar o status no banco de dados.",
            "erro"
        )

    finally:

        if cursor:
            cursor.close()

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

        if conexao:
            conexao.rollback()

        app.logger.exception(
            "Erro ao cadastrar impressora."
        )

        flash(
            "Erro ao cadastrar a impressora.",
            "erro"
        )

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    return redirect(url_for("index"))


# ==========================================
# PÁGINA PRINCIPAL E HISTÓRICO
# ==========================================

@app.route("/")
def index():

    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:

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

    finally:

        cursor.close()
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

    app.run(host="0.0.0.0", port=5001, debug=False)
