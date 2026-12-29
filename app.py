
import os
import sqlite3
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, request, redirect, session, url_for, render_template_string, send_from_directory

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "troque-esta-chave-no-render")

IMAGEM = "6549A8A8-0934-4D66-B289-2C8C342C0BAE.png"
DB = Path("instance/painel.db")
DB.parent.mkdir(exist_ok=True)

LOGIN_USER = os.environ.get("LOGIN_USER", "")
LOGIN_PASSWORD = os.environ.get("LOGIN_PASSWORD", "")
ADMIN_USER = os.environ.get("ADMIN_USER", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

def conectar():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def iniciar_banco():
    with conectar() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token_hash TEXT NOT NULL,
                criado TEXT NOT NULL,
                expira TEXT NOT NULL,
                revogado INTEGER DEFAULT 0
            )
        """)

iniciar_banco()

def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()

def token_valido(token):
    if not token:
        return False

    with conectar() as con:
        registro = con.execute(
            "SELECT * FROM tokens WHERE token_hash = ? AND revogado = 0",
            (hash_token(token),)
        ).fetchone()

    if not registro:
        return False

    expira = datetime.fromisoformat(registro["expira"])
    return datetime.now(timezone.utc) < expira

ESTILO = """
<style>
* { box-sizing:border-box; }
body {
 margin:0; min-height:100vh; font-family:Arial,sans-serif;
 color:white; display:flex; align-items:center; justify-content:center;
 background:linear-gradient(#08001455,#08001499),
 url('/fundo') center center/cover no-repeat fixed;
 padding:16px;
}
.card {
 width:min(90%,310px); padding:22px 20px;
 background:#10001bd9; border:1px solid #bd65ff;
 border-radius:18px; text-align:center;
 box-shadow:0 0 22px #9b22ff; backdrop-filter:blur(7px);
}
h1 { color:#e7baff; font-size:25px; margin:0 0 8px; }
p { color:#e0c5f4; font-size:13px; }
input,select {
 width:100%; padding:12px; margin:7px 0;
 border:1px solid #a83cff; border-radius:9px;
 background:#210b32; color:white;
}
button {
 width:100%; padding:12px; margin-top:10px;
 border:0; border-radius:9px; color:white;
 background:linear-gradient(90deg,#6900b8,#bd36ff);
 font-weight:bold;
}
.error { color:#ff8aab; }
.success { color:#a8ffca; }
a { color:#dcb0ff; }
@media(max-height:650px) {
 .card { padding:14px; }
 h1 { font-size:21px; }
}
</style>
"""

@app.route("/fundo")
def fundo():
    return send_from_directory(app.root_path, IMAGEM)

@app.route("/", methods=["GET", "POST"])
def login():
    erro = ""

    if request.method == "POST":
        usuario = request.form.get("usuario", "")
        senha = request.form.get("senha", "")
        token = request.form.get("token", "").strip()

        if (LOGIN_USER and LOGIN_PASSWORD
            and usuario == LOGIN_USER
            and senha == LOGIN_PASSWORD
            and token_valido(token)):
            session.clear()
            session["logado"] = True
            return redirect(url_for("painel"))

        erro = "Usuário, senha ou token incorreto!"

    return render_template_string("""
    <!doctype html><html lang="pt-br"><head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Painel 919</title>
    """ + ESTILO + """
    </head><body><div class="card">
      <h1>PAINEL 919</h1>
      <p>OS DEZ MANDAMENTOS</p>
      <form method="POST">
        <input name="usuario" placeholder="Usuário" required>
        <input name="senha" type="password" placeholder="Senha" required>
        <input name="token" placeholder="Token de acesso" required>
        <button>ENTRAR</button>
      </form>
      <p class="error">{{ erro }}</p>
    </div></body></html>
    """, erro=erro)

@app.route("/painel")
def painel():
    if not session.get("logado"):
        return redirect(url_for("login"))

    return render_template_string("""
    <!doctype html><html lang="pt-br"><head>
    <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    """ + ESTILO + """
    </head><body><div class="card">
      <h1>PAINEL 919</h1>
      <p>Bem-vindo ao painel!</p>
      <a href="/sair">Sair da conta</a>
    </div></body></html>
    """)

@app.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("login"))

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    erro = ""

    if request.method == "POST":
        if (ADMIN_USER and ADMIN_PASSWORD
            and request.form.get("usuario") == ADMIN_USER
            and request.form.get("senha") == ADMIN_PASSWORD):
            session["admin"] = True
            return redirect(url_for("admin"))

        erro = "Acesso administrativo incorreto!"

    return render_template_string("""
    <!doctype html><html lang="pt-br"><head>
    <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    """ + ESTILO + """
    </head><body><div class="card">
      <h1>ADMIN 919</h1>
      <form method="POST">
        <input name="usuario" placeholder="Usuário administrador" required>
        <input name="senha" type="password" placeholder="Senha administrativa" required>
        <button>ENTRAR</button>
      </form>
      <p class="error">{{ erro }}</p>
    </div></body></html>
    """, erro=erro)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    mensagem = ""
    novo_token = session.pop("novo_token", None)

    if request.method == "POST":
        acao = request.form.get("acao")

        if acao == "gerar":
            try:
                dias = int(request.form.get("dias", "30"))
                if not 1 <= dias <= 365:
                    raise ValueError()

                token = secrets.token_urlsafe(24)
                agora = datetime.now(timezone.utc)
                expira = agora + timedelta(days=dias)

                with conectar() as con:
                    con.execute(
                        "INSERT INTO tokens (token_hash, criado, expira) VALUES (?, ?, ?)",
                        (hash_token(token), agora.isoformat(), expira.isoformat())
                    )

                session["novo_token"] = token
                return redirect(url_for("admin"))

            except ValueError:
                mensagem = "Escolha uma validade entre 1 e 365 dias."

        elif acao == "revogar":
            token_id = request.form.get("id")
            with conectar() as con:
                con.execute(
                    "UPDATE tokens SET revogado = 1 WHERE id = ?",
                    (token_id,)
                )
            mensagem = "Token revogado."

    with conectar() as con:
        tokens = con.execute(
            "SELECT id, criado, expira, revogado FROM tokens ORDER BY id DESC"
        ).fetchall()

    return render_template_string("""
    <!doctype html><html lang="pt-br"><head>
    <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    """ + ESTILO + """
    </head><body><div class="card" style="width:min(95%,430px)">
      <h1>ADMINISTRAÇÃO 919</h1>
      <p>Gerenciar tokens de acesso</p>

      <form method="POST">
        <input type="hidden" name="acao" value="gerar">
        <input type="number" name="dias" min="1" max="365" value="30" required>
        <button>GERAR TOKEN</button>
      </form>

      {% if novo_token %}
      <p class="success">NOVO TOKEN — copie agora:</p>
      <input readonly value="{{ novo_token }}" onclick="this.select()">
      <p>Ele não será exibido novamente.</p>
      {% endif %}

      <p class="error">{{ mensagem }}</p>
      <hr>
      {% for t in tokens %}
        <p>
          Token #{{ t.id }} —
          {% if t.revogado %}Revogado
          {% elif t.expira < agora %}Expirado
          {% else %}Ativo{% endif %}
        </p>
        <small>Expira: {{ t.expira }}</small>
        {% if not t.revogado and t.expira >= agora %}
        <form method="POST">
          <input type="hidden" name="acao" value="revogar">
          <input type="hidden" name="id" value="{{ t.id }}">
          <button>REVOGAR</button>
        </form>
        {% endif %}
      {% endfor %}
      <p><a href="/admin/sair">Sair da administração</a></p>
    </div></body></html>
    """, tokens=tokens, mensagem=mensagem,
       novo_token=novo_token, agora=datetime.now(timezone.utc).isoformat())

@app.route("/admin/sair")
def admin_sair():
    session.pop("admin", None)
    return redirect(url_for("admin_login"))


