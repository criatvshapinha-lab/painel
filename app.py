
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
<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ZELDRYS | Painel</title>

<style>
* {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

body {
    background: #080808;
    color: #f5f5f5;
    font-family: Arial, sans-serif;
    min-height: 100vh;
}

.layout {
    display: flex;
    min-height: 100vh;
}

.sidebar {
    width: 245px;
    background: #101010;
    border-right: 1px solid #292929;
    padding: 25px 16px;
    position: fixed;
    height: 100vh;
    z-index: 10;
    transition: .3s;
}

.logo {
    font-size: 25px;
    font-weight: 900;
    letter-spacing: 4px;
    padding: 10px;
    margin-bottom: 35px;
}

.logo span {
    color: #888;
}

.menu-title {
    color: #666;
    font-size: 10px;
    letter-spacing: 2px;
    margin: 22px 10px 12px;
}

.menu-btn {
    width: 100%;
    padding: 13px;
    margin: 4px 0;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 9px;
    color: #aaa;
    text-align: left;
    cursor: pointer;
    font-size: 14px;
    transition: .25s;
}

.menu-btn:hover,
.menu-btn.active {
    color: white;
    background: #202020;
    border-color: #444;
    transform: translateX(3px);
}

.main {
    width: calc(100% - 245px);
    margin-left: 245px;
    padding: 30px;
}

.topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 35px;
    gap: 15px;
}

.topbar h2 {
    font-size: 20px;
}

.profile {
    background: #171717;
    border: 1px solid #333;
    padding: 10px 15px;
    border-radius: 30px;
    color: #ddd;
    font-size: 13px;
}

.page {
    display: none;
    animation: aparecer .35s ease;
}

.page.active {
    display: block;
}

@keyframes aparecer {
    from { opacity: 0; transform: translateY(12px); }
    to { opacity: 1; transform: translateY(0); }
}

.hero {
    padding: 35px;
    border-radius: 16px;
    border: 1px solid #383838;
    background:
    linear-gradient(90deg, rgba(0,0,0,.95), rgba(0,0,0,.65)),
    url('/fundo') center/cover;
    min-height: 220px;
    display: flex;
    flex-direction: column;
    justify-content: center;
}

.hero h1 {
    font-size: 35px;
    letter-spacing: 3px;
    margin-bottom: 12px;
}

.hero p {
    color: #aaa;
    line-height: 1.6;
}

.cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 17px;
    margin-top: 25px;
}

.card {
    background: #141414;
    border: 1px solid #303030;
    padding: 23px;
    border-radius: 13px;
    transition: .25s;
}

.card:hover {
    border-color: #888;
    transform: translateY(-5px);
    box-shadow: 0 10px 30px #000;
}

.card .symbol {
    font-size: 25px;
    margin-bottom: 17px;
}

.card h3 {
    font-size: 16px;
    margin-bottom: 9px;
}

.card p {
    color: #888;
    font-size: 13px;
    line-height: 1.5;
}

.section-title {
    font-size: 25px;
    margin-bottom: 10px;
}

.subtitle {
    color: #888;
    margin-bottom: 25px;
    font-size: 14px;
}

.action {
    background: white;
    color: black;
    border: 0;
    padding: 11px 17px;
    border-radius: 7px;
    font-weight: bold;
    cursor: pointer;
    margin-top: 16px;
}

.action:hover {
    background: #ccc;
}

.dark-action {
    background: #222;
    color: white;
    border: 1px solid #444;
    padding: 11px 16px;
    border-radius: 7px;
    cursor: pointer;
}

.input {
    width: 100%;
    background: #090909;
    color: white;
    border: 1px solid #383838;
    padding: 13px;
    border-radius: 8px;
    margin-top: 10px;
    outline: none;
}

.input:focus {
    border-color: #aaa;
}

.chat-box {
    background: #111;
    border: 1px solid #333;
    border-radius: 12px;
    padding: 17px;
    min-height: 280px;
    max-height: 430px;
    overflow-y: auto;
    margin-bottom: 15px;
}

.msg {
    padding: 13px;
    margin: 10px 0;
    border-radius: 9px;
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.msg.user {
    background: #252525;
    margin-left: 25px;
}

.msg.bot {
    background: #181818;
    border: 1px solid #333;
    margin-right: 25px;
}

.chat-form {
    display: flex;
    gap: 9px;
}

.chat-form .input {
    margin: 0;
}

.status {
    color: #999;
    font-size: 12px;
    margin-top: 12px;
}

.setting {
    background: #141414;
    border: 1px solid #333;
    border-radius: 10px;
    padding: 18px;
    margin: 12px 0;
}

.mobile-menu {
    display: none;
    background: #222;
    border: 1px solid #444;
    color: white;
    padding: 9px 13px;
    border-radius: 7px;
}

.footer {
    color: #555;
    font-size: 11px;
    margin-top: 40px;
    text-align: center;
}

@media(max-width: 750px) {
    .sidebar {
        transform: translateX(-100%);
    }

    .sidebar.open {
        transform: translateX(0);
        box-shadow: 10px 0 40px #000;
    }

    .main {
        width: 100%;
        margin-left: 0;
        padding: 18px;
    }

    .mobile-menu {
        display: block;
    }

    .hero {
        padding: 23px;
        min-height: 190px;
    }

    .hero h1 {
        font-size: 25px;
    }

    .topbar {
        margin-bottom: 25px;
    }
}
</style>
</head>

<body>
<div class="layout">

<aside class="sidebar" id="sidebar">
    <div class="logo">ZELD<span>RYS</span></div>

    <div class="menu-title">PRINCIPAL</div>
    <button class="menu-btn active" onclick="showPage('inicio',this)">◈ Início</button>
    <button class="menu-btn" onclick="showPage('ferramentas',this)">⚙ Ferramentas</button>

    <div class="menu-title">INTELIGÊNCIA</div>
    <button class="menu-btn" onclick="showPage('ia',this)">✧ ZELDRYS AI</button>

    <div class="menu-title">SISTEMA</div>
    <button class="menu-btn" onclick="showPage('personalizacao',this)">◐ Personalização</button>
    <button class="menu-btn" onclick="showPage('seguranca',this)">⬡ Segurança</button>
    <button class="menu-btn" onclick="showPage('configuracoes',this)">⚙ Configurações</button>

    <div class="menu-title">CONTA</div>
    <button class="menu-btn" onclick="location.href='/sair'">↪ Sair da conta</button>
</aside>

<main class="main">

    <header class="topbar">
        <div style="display:flex;align-items:center;gap:13px">
            <button class="mobile-menu" onclick="toggleMenu()">☰</button>
            <h2 id="pageTitle">Início</h2>
        </div>
        <div class="profile">● {{ session.get('usuario', 'Membro') }}</div>
    </header>

    <section class="page active" id="inicio">
        <div class="hero">
            <h1>ZELDRYS</h1>
            <p>O seu espaço. O seu controle. O seu domínio.</p>
            <p style="margin-top:10px">Bem-vindo ao seu painel.</p>
        </div>

        <div class="cards">
            <div class="card">
                <div class="symbol">◈</div>
                <h3>Painel principal</h3>
                <p>Central de controle do ZELDRYS.</p>
            </div>

            <div class="card">
                <div class="symbol">✧</div>
                <h3>Inteligência artificial</h3>
                <p>Converse com a ZELDRYS AI.</p>
                <button class="action" onclick="showPage('ia')">Abrir IA</button>
            </div>

            <div class="card">
                <div class="symbol">⚙</div>
                <h3>Ferramentas</h3>
                <p>Acesse as ferramentas disponíveis.</p>
                <button class="dark-action" onclick="showPage('ferramentas')">Acessar</button>
            </div>

            <div class="card">
                <div class="symbol">⬡</div>
                <h3>Segurança</h3>
                <p>Área de segurança da sua conta.</p>
                <button class="dark-action" onclick="showPage('seguranca')">Acessar</button>
            </div>
        </div>

        <div class="setting" style="margin-top:25px">
            <h3>HORÁRIO DO SISTEMA</h3>
            <p id="clock" style="font-size:30px;margin-top:12px">--:--:--</p>
            <p id="date" class="status"></p>
        </div>
    </section>

    <section class="page" id="ferramentas">
        <h2 class="section-title">Ferramentas</h2>
        <p class="subtitle">Central de recursos do ZELDRYS.</p>

        <div class="cards">
            <div class="card">
                <div class="symbol">✧</div>
                <h3>ZELDRYS AI</h3>
                <p>Assistente de inteligência artificial.</p>
                <button class="action" onclick="showPage('ia')">Abrir ferramenta</button>
            </div>

            <div class="card">
                <div class="symbol">◈</div>
                <h3>Central de controle</h3>
                <p>Área principal de gerenciamento.</p>
            </div>

            <div class="card">
                <div class="symbol">⌘</div>
                <h3>Utilitários</h3>
                <p>Espaço reservado para novas ferramentas.</p>
            </div>
        </div>
    </section>

    <section class="page" id="ia">
        <h2 class="section-title">ZELDRYS AI</h2>
        <p class="subtitle">Sua inteligência artificial integrada.</p>

        <div class="chat-box" id="chat">
            <div class="msg bot">Olá! Eu sou a ZELDRYS AI. Como posso ajudar?</div>
        </div>

        <form class="chat-form" onsubmit="enviarMensagem(event)">
            <input class="input" id="mensagem" placeholder="Digite sua mensagem..." autocomplete="off">
            <button class="action" type="submit" style="margin:0">Enviar</button>
        </form>
        <p class="status" id="iaStatus">Conecte-se e envie uma mensagem.</p>
    </section>

    <section class="page" id="personalizacao">
        <h2 class="section-title">Personalização</h2>
        <p class="subtitle">Personalize a experiência do seu painel.</p>

        <div class="setting">
            <h3>Tema visual</h3>
            <p class="status">Tema atual: Preto e branco.</p>
            <button class="dark-action" onclick="alert('O tema preto e branco está ativo.')">Tema atual</button>
        </div>

        <div class="setting">
            <h3>Imagem de fundo</h3>
            <p class="status">Imagem de fundo atual do painel.</p>
            <button class="dark-action" onclick="window.open('/fundo','_blank')">Ver imagem atual</button>
        </div>

        <div class="setting">
            <h3>Perfil</h3>
            <p class="status">Personalização de avatar e perfil poderá ser adicionada.</p>
        </div>
    </section>

    <section class="page" id="seguranca">
        <h2 class="section-title">Segurança</h2>
        <p class="subtitle">Área de proteção e informações da conta.</p>

        <div class="setting">
            <h3>● Sessão atual</h3>
            <p class="status">Você está conectado ao painel.</p>
        </div>

        <div class="setting">
            <h3>Proteção de acesso</h3>
            <p class="status">O acesso continua protegido pelo sistema de login e tokens.</p>
        </div>

        <div class="setting">
            <h3>Encerrar sessão</h3>
            <p class="status">Saia da sua conta neste dispositivo.</p>
            <button class="dark-action" onclick="location.href='/sair'">Sair da conta</button>
        </div>
    </section>

    <section class="page" id="configuracoes">
        <h2 class="section-title">Configurações</h2>
        <p class="subtitle">Configurações gerais do painel.</p>

        <div class="setting">
            <h3>Identidade</h3>
            <p class="status">ZELDRYS — Painel de controle.</p>
        </div>

        <div class="setting">
            <h3>Versão</h3>
            <p class="status">Interface ZELDRYS — versão inicial.</p>
        </div>
    </section>

    <div class="footer">ZELDRYS SYSTEM © 2026</div>
</main>
</div>

<script>
function showPage(id, btn) {
    document.querySelectorAll('.page').forEach(function(page) {
        page.classList.remove('active');
    });

    const destino = document.getElementById(id);
    if (destino) destino.classList.add('active');

    document.querySelectorAll('.menu-btn').forEach(function(botao) {
        botao.classList.remove('active');
    });

    if (btn) btn.classList.add('active');

    const nomes = {
        inicio: 'Início',
        ferramentas: 'Ferramentas',
        ia: 'ZELDRYS AI',
        personalizacao: 'Personalização',
        seguranca: 'Segurança',
        configuracoes: 'Configurações'
    };

    document.getElementById('pageTitle').textContent = nomes[id] || 'ZELDRYS';

    document.getElementById('sidebar').classList.remove('open');
}

function toggleMenu() {
    document.getElementById('sidebar').classList.toggle('open');
}

function atualizarRelogio() {
    const agora = new Date();

    document.getElementById('clock').textContent =
        agora.toLocaleTimeString('pt-BR');

    document.getElementById('date').textContent =
        agora.toLocaleDateString('pt-BR', {
            weekday: 'long',
            day: 'numeric',
            month: 'long',
            year: 'numeric'
        });
}

atualizarRelogio();
setInterval(atualizarRelogio, 1000);

let mensagensIA = [];

function adicionarMensagem(texto, tipo) {
    const chat = document.getElementById('chat');
    const mensagem = document.createElement('div');

    mensagem.className = 'msg ' + tipo;
    mensagem.textContent = texto;

    chat.appendChild(mensagem);
    chat.scrollTop = chat.scrollHeight;

    return mensagem;
}

async function enviarMensagem(event) {
    event.preventDefault();

    const campo = document.getElementById('mensagem');
    const status = document.getElementById('iaStatus');
    const texto = campo.value.trim();

    if (!texto) return;

    campo.value = '';
    adicionarMensagem(texto, 'user');

    mensagensIA.push({
        role: 'user',
        content: texto
    });

    status.textContent = 'ZELDRYS AI está pensando...';

    try {
        const resposta = await fetch('/api/ia', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                mensagens: mensagensIA.slice(-10)
            })
        });

        const dados = await resposta.json();

        if (!resposta.ok) {
            throw new Error(dados.erro || 'Não foi possível consultar a IA.');
        }

        const textoResposta = dados.resposta || 'Não recebi uma resposta.';

        adicionarMensagem(textoResposta, 'bot');

        mensagensIA.push({
            role: 'assistant',
            content: textoResposta
        });

        status.textContent = 'ZELDRYS AI conectada.';
    } catch (erro) {
        adicionarMensagem('Erro: ' + erro.message, 'bot');
        status.textContent = 'Não foi possível conectar à IA.';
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