
import os
import sqlite3
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import Flask, request, redirect, session, url_for, render_template_string, send_from_directory, jsonify
from groq import Groq
app = Flask(__name__)
@app.route("/fundo")
def fundo():
    return send_from_directory(".", IMAGEM)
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


@app.route("/painel")
def painel():
    if not session.get("logado"):
        return redirect(url_for("login"))

    return render_template_string("""
    <!doctype html>
    <html lang="pt-br">
    <head>
      <meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>ZELDRYS</title>
      """ + ESTILO + """
      <style>
        body {
          display:block;
          min-height:100vh;
          padding:0;
          background-attachment:fixed;
        }
        .app { min-height:100vh; padding:22px; padding-left:90px; }
        .topbar {
          display:flex; justify-content:space-between;
          align-items:center; gap:12px; margin-bottom:30px;
        }
        .brand { color:#e7baff; font-size:27px; font-weight:bold; letter-spacing:3px; }
        .brand small { display:block; font-size:10px; letter-spacing:4px; color:#c58aff; margin-top:4px; }
        .dot {
          position:fixed; left:18px; top:22px; z-index:10;
          width:48px; height:48px; border-radius:50%;
          border:1px solid #d28aff; background:#31094d;
          color:white; font-size:23px; cursor:pointer;
          box-shadow:0 0 18px #a52cff;
        }
        .sidebar {
          position:fixed; z-index:9; left:0; top:0; bottom:0;
          width:250px; padding:90px 18px 25px;
          background:#10001bf2; border-right:1px solid #9d36d5;
          transform:translateX(-105%); transition:.3s;
          backdrop-filter:blur(15px);
        }
        .sidebar.open { transform:translateX(0); }
        .navbtn {
          display:block; width:100%; text-align:left;
          padding:14px; margin:8px 0; border:1px solid #542078;
          border-radius:10px; background:#210b32; color:white;
          cursor:pointer; font-size:14px;
        }
        .navbtn:hover, .navbtn.active { background:#7020a0; }
        .content { max-width:950px; margin:auto; }
        .welcome {
          padding:28px; border:1px solid #a83cff;
          border-radius:18px; background:#10001bdc;
          box-shadow:0 0 22px #6d1ba4;
          margin-bottom:20px;
        }
        .welcome h1 { font-size:28px; }
        .grid {
          display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr));
          gap:14px; margin-top:18px;
        }
        .tile {
          padding:20px; background:#160524eF;
          border:1px solid #7331a0; border-radius:15px;
          text-align:left; min-height:110px;
        }
        .tile h3 { color:#e7baff; margin-top:0; }
        .tile p { line-height:1.5; }
        .page { display:none; animation:appear .3s ease; }
        .page.active { display:block; }
        .action {
          padding:11px 16px; border:0; border-radius:9px;
          background:linear-gradient(90deg,#6900b8,#bd36ff);
          color:white; font-weight:bold; cursor:pointer;
        }
        .muted { color:#c9a8dc; font-size:12px; }
        .settings-row {
          display:flex; align-items:center; justify-content:space-between;
          gap:15px; padding:14px 0; border-bottom:1px solid #542078;
        }
        body.soft .welcome, body.soft .tile { box-shadow:none; }
        @keyframes appear {
          from { opacity:0; transform:translateY(8px); }
          to { opacity:1; transform:translateY(0); }
        }
        @media(max-width:600px) {
          .app { padding:18px; padding-left:18px; padding-top:85px; }
          .brand { font-size:23px; }
          .welcome { padding:20px; }
        }
      </style>
    </head>
    <body>
      <button class="dot" onclick="menu()" aria-label="Abrir menu">☰</button>

      <aside class="sidebar" id="sidebar">
        <div class="brand">ZELDRYS</div>
        <p class="muted">MENU PRINCIPAL</p>
        <button class="navbtn active" onclick="showPage('inicio',this)">⌂ Início</button>
        <button class="navbtn" onclick="showPage('ferramentas',this)">⚙ Ferramentas</button>
        <button class="navbtn" onclick="showPage('config',this)">◉ Configurações</button>
        <button class="navbtn" onclick="showPage('seguranca',this)">♢ Segurança</button>
        <a href="/sair"><button class="navbtn">↪ Sair da conta</button></a>
      </aside>

      <main class="app">
        <header class="topbar">
          <div class="brand">ZELDRYS<small>CONTROL CENTER</small></div>
          <span class="muted">PAINEL 919</span>
        </header>

        <div class="content">
          <section class="page active" id="inicio">
            <div class="welcome">
              <p>PAINEL DE CONTROLE</p>
              <h1>Bem-vindo ao ZELDRYS</h1>
              <p>Seu espaço de controle está pronto.</p>
              <button class="action" onclick="showPage('ferramentas')">Explorar ferramentas</button>
            </div>
            <div class="grid">
              <div class="tile"><h3>⌂ Início</h3><p>Visão geral do seu painel.</p></div>
              <div class="tile"><h3>⚙ Ferramentas</h3><p>Acesse a área de ferramentas.</p></div>
              <div class="tile"><h3>◉ Configurações</h3><p>Personalize a aparência.</p></div>
            </div>
          </section>

      <section class="page" id="ferramentas">

  <div id="ferramentas-home">
    <div class="welcome">
      <h1>Ferramentas</h1>
      <p>Explore as ferramentas do ZELDRYS.</p>
    </div>

    <div class="grid">
      <div class="tile">
        <h3>✦ ZELDRYS AI</h3>
        <p>Sua inteligência artificial pessoal.</p>
        <button onclick="abrirIA()">Abrir inteligência artificial</button>
      </div>

      <div class="tile">
        <h3>Gerenciamento</h3>
        <p>Gerencie suas ferramentas.</p>
      </div>

      <div class="tile">
        <h3>Utilidades</h3>
        <p>Novas funções em breve.</p>
      </div>
    </div>
  </div>

  <div id="tela-ia" style="display:none;">
    <button onclick="fecharIA()">← Voltar</button>

    <div class="welcome">
      <h1>✦ ZELDRYS AI</h1>
      <p>Como posso ajudar você hoje?</p>
    </div>

    <div id="chat-mensagens"
         style="height:350px; overflow-y:auto; padding:15px; border-radius:12px; background:#171720; margin:15px 0;">
    </div>

    <form onsubmit="enviarMensagem(event)">
      <textarea id="mensagem-ia"
        placeholder="Digite sua mensagem..."
        required
        style="width:100%; min-height:65px; padding:12px; border-radius:10px;">
      </textarea>

      <button type="submit">Enviar mensagem ➤</button>
    </form>
  </div>

</section>
          <section class="page" id="config">
            <div class="welcome">
              <h1>Configurações</h1>
              <p>Personalize a aparência do painel.</p>
              <div class="settings-row">
                <span>Reduzir efeitos de brilho</span>
                <button class="action" onclick="document.body.classList.toggle('soft')">Alternar</button>
              </div>
              <div class="settings-row">
                <span>Fechar menu lateral</span>
                <button class="action" onclick="menu()">Fechar</button>
              </div>
            </div>
          </section>

          <section class="page" id="seguranca">
            <div class="welcome">
              <h1>Segurança</h1>
              <p>Área de informações sobre seu acesso.</p>
              <div class="tile">
                <h3>Autenticação</h3>
                <p class="success">Sessão autenticada.</p>
                <p class="muted">Seu acesso foi validado pelo sistema de login e token.</p>
              </div>
              <p><a href="/sair">Encerrar sessão</a></p>
            </div>
          </section>
        </div>
      </main>

      <script>
        function menu() {
          document.getElementById('sidebar').classList.toggle('open');
        }

        function showPage(id, btn) { 
        function abrirIA() {
  document.getElementById("ferramentas-home").style.display = "none";
  document.getElementById("tela-ia").style.display = "block";
}

function fecharIA() {
  document.getElementById("tela-ia").style.display = "none";
  document.getElementById("ferramentas-home").style.display = "block";
}

let historicoIA = [];

async function enviarMensagem(event) {
  event.preventDefault();

  const campo = document.getElementById("mensagem-ia");
  const chat = document.getElementById("chat-mensagens");
  const mensagem = campo.value.trim();

  if (!mensagem) return;

  historicoIA.push({ role: "user", content: mensagem });

  chat.innerHTML += `<p><b>Você:</b> ${mensagem.replace(/</g, "&lt;").replace(/>/g, "&gt;")}</p>`;
  campo.value = "";

  const carregando = document.createElement("p");
  carregando.textContent = "ZELDRYS AI está pensando...";
  chat.appendChild(carregando);

  try {
    const resposta = await fetch("/api/ia", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mensagens: historicoIA })
    });

    const dados = await resposta.json();
    carregando.remove();

    if (!resposta.ok) {
      throw new Error(dados.erro || "Erro ao consultar a IA.");
    }

    historicoIA.push({ role: "assistant", content: dados.resposta });

    const mensagemIA = document.createElement("p");
    mensagemIA.textContent = "ZELDRYS AI: " + dados.resposta;
    chat.appendChild(mensagemIA);
    chat.scrollTop = chat.scrollHeight;

  } catch (erro) {
    carregando.textContent = erro.message;
  }
}
          document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
          document.getElementById(id).classList.add('active');
          document.querySelectorAll('.navbtn').forEach(b => b.classList.remove('active'));
          if (btn) btn.classList.add('active');
          document.getElementById('sidebar').classList.remove('open');
        }
        function abrirIA() {
  document.getElementById("ferramentas-home").style.display = "none";
  document.getElementById("tela-ia").style.display = "block";
}

function fecharIA() {
  document.getElementById("tela-ia").style.display = "none";
  document.getElementById("ferramentas-home").style.display = "block";
}

let historicoIA = [];

async function enviarMensagem(event) {
  event.preventDefault();

  const campo = document.getElementById("mensagem-ia");
  const chat = document.getElementById("chat-mensagens");
  const mensagem = campo.value.trim();

  if (!mensagem) return;

  historicoIA.push({ role: "user", content: mensagem });

  const textoUsuario = document.createElement("p");
  textoUsuario.textContent = "Você: " + mensagem;
  chat.appendChild(textoUsuario);

  campo.value = "";

  const carregando = document.createElement("p");
  carregando.textContent = "ZELDRYS AI está pensando...";
  chat.appendChild(carregando);

  try {
    const resposta = await fetch("/api/ia", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mensagens: historicoIA })
    });

    const dados = await resposta.json();
    carregando.remove();

    if (!resposta.ok) {
      throw new Error(dados.erro || "Erro ao consultar a IA.");
    }

    historicoIA.push({ role: "assistant", content: dados.resposta });

    const mensagemIA = document.createElement("p");
    mensagemIA.textContent = "ZELDRYS AI: " + dados.resposta;
    chat.appendChild(mensagemIA);

    chat.scrollTop = chat.scrollHeight;

  } catch (erro) {
    carregando.textContent = erro.message;
  }
}
      </script>
    </body>
    </html>
    """)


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
@app.route("/api/ia", methods=["POST"])
def api_ia():
    if not session.get("logado"):
        return jsonify({"erro": "Faça login novamente."}), 401

    chave = os.environ.get("GROQ_API_KEY")

    if not chave:
        return jsonify({"erro": "IA não configurada no servidor."}), 500

    dados = request.get_json(silent=True) or {}
    mensagens = dados.get("mensagens", [])

    if not isinstance(mensagens, list) or not mensagens:
        return jsonify({"erro": "Digite uma mensagem."}), 400

    entrada = []

    for msg in mensagens[-10:]:
        if not isinstance(msg, dict):
            continue

        papel = msg.get("role")
        conteudo = msg.get("content")

        if papel not in ("user", "assistant"):
            continue

        if not isinstance(conteudo, str) or not conteudo.strip():
            continue

        if len(conteudo) > 4000:
            return jsonify({"erro": "Mensagem muito longa."}), 400

        entrada.append({
            "role": papel,
            "content": conteudo.strip()
        })

    if not entrada or entrada[-1]["role"] != "user":
        return jsonify({"erro": "Mensagem inválida."}), 400

    try:
        cliente = Groq(api_key=chave)

        resposta = cliente.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Você é a ZELDRYS AI, uma ferramenta do painel ZELDRYS. "
                        "Ajude com programação, tecnologia, estudos e assuntos gerais. "
                        "Responda em português quando apropriado."
                    )
                },
                *entrada
            ],
            max_completion_tokens=700
        )

        return jsonify({
            "resposta": resposta.choices[0].message.content
        })

    except Exception:
        app.logger.exception("Erro na ZELDRYS AI")
        return jsonify({
            "erro": "Erro ao consultar a inteligência artificial."
        }), 500