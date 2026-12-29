import os
import re
import sqlite3
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from functools import wraps

from flask import (
    Flask, request, redirect, session, url_for,
    render_template_string, send_from_directory, jsonify, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from groq import Groq

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "MUDE-SECRET_KEY-NO-RENDER")
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024

IMAGEM = "6549A8A8-0934-4D66-B289-2C8C342C0BAE.png"
DB = Path("instance/painel.db")
UPLOADS = Path("instance/avatars")
DB.parent.mkdir(parents=True, exist_ok=True)
UPLOADS.mkdir(parents=True, exist_ok=True)

ADMIN_USER = os.environ.get("ADMIN_USER", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
LOGIN_USER = os.environ.get("LOGIN_USER", "")
LOGIN_PASSWORD = os.environ.get("LOGIN_PASSWORD", "")

def conectar():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def agora():
    return datetime.now(timezone.utc)

def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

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
        # Migração segura: mantém os tokens que já existiam.
        colunas = [r["name"] for r in con.execute("PRAGMA table_info(tokens)")]
        if "usado_por" not in colunas:
            con.execute("ALTER TABLE tokens ADD COLUMN usado_por INTEGER")
        if "usado_em" not in colunas:
            con.execute("ALTER TABLE tokens ADD COLUMN usado_em TEXT")

        con.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT NOT NULL COLLATE NOCASE UNIQUE,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                senha_hash TEXT NOT NULL,
                avatar TEXT DEFAULT '⚔️',
                criado TEXT NOT NULL,
                ativo INTEGER DEFAULT 1
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS notas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                conteudo TEXT NOT NULL DEFAULT '',
                atualizado TEXT NOT NULL,
                FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS conversas_ia (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                papel TEXT NOT NULL,
                conteudo TEXT NOT NULL,
                criado TEXT NOT NULL,
                FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS atividades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                descricao TEXT NOT NULL,
                criado TEXT NOT NULL,
                FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
            )
        """)

iniciar_banco()

def usuario_atual():
    uid = session.get("usuario_id")
    if not uid:
        return None
    with conectar() as con:
        return con.execute(
            "SELECT id, usuario, email, avatar, ativo FROM usuarios WHERE id=?",
            (uid,)
        ).fetchone()

def login_obrigatorio(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = usuario_atual()
        if not user or not user["ativo"]:
            session.clear()
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_obrigatorio(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

def registrar_atividade(uid, descricao):
    with conectar() as con:
        con.execute(
            "INSERT INTO atividades (usuario_id, descricao, criado) VALUES (?, ?, ?)",
            (uid, descricao[:180], agora().isoformat())
        )

def token_valido_para_cadastro(token):
    if not token:
        return None
    with conectar() as con:
        registro = con.execute(
            """SELECT * FROM tokens
               WHERE token_hash=? AND revogado=0 AND usado_por IS NULL""",
            (hash_token(token),)
        ).fetchone()
    if not registro:
        return None
    try:
        if agora() >= datetime.fromisoformat(registro["expira"]):
            return None
    except (TypeError, ValueError):
        return None
    return registro

ESTILO = """
<style>
*{box-sizing:border-box}
body{margin:0;min-height:100vh;background:#080808;color:#f4f4f4;font-family:Arial,sans-serif;display:flex;align-items:center;justify-content:center;padding:18px}
.card{width:min(100%,420px);background:#141414;border:1px solid #393939;border-radius:18px;padding:25px;box-shadow:0 18px 60px #000;text-align:center}
h1{letter-spacing:3px;margin:0 0 8px;font-size:27px}
p{color:#aaa;line-height:1.5;font-size:14px}
input,textarea{width:100%;padding:13px;margin:7px 0;background:#090909;color:white;border:1px solid #444;border-radius:9px}
button,.btn{display:inline-block;padding:12px 16px;margin-top:10px;border:0;border-radius:9px;background:#eee;color:#111;font-weight:bold;text-decoration:none;cursor:pointer}
button.full,.full{width:100%}
a{color:#ddd}
.error{color:#ff9292}.success{color:#9fe6b0}
</style>
"""

@app.route("/fundo")
def fundo():
    if Path(IMAGEM).is_file():
        return send_from_directory(".", IMAGEM)
    return "", 404

@app.route("/", methods=["GET", "POST"])
def login():
    erro = ""
    sucesso = request.args.get("entrada") == "ok"

    if request.method == "POST":
        nome = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")

        with conectar() as con:
            user = con.execute(
                "SELECT * FROM usuarios WHERE usuario=? COLLATE NOCASE",
                (nome,)
            ).fetchone()

        if user and user["ativo"] and check_password_hash(user["senha_hash"], senha):
            session.clear()
            session["usuario_id"] = user["id"]
            registrar_atividade(user["id"], "Entrou na conta")
            return redirect(url_for("login", entrada="ok"))

        erro = "Usuário ou senha incorretos, ou conta bloqueada."

    if sucesso:
        return render_template_string("""
        <!doctype html>
        <html lang="pt-br">
        <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>ZELDRYS SECURITY</title>
        """ + ESTILO + """
        <style>
        body {background:#050505;color:white;display:grid;place-items:center;min-height:100vh}
        .success {text-align:center;padding:40px;animation:brilho 1s infinite alternate}
        @keyframes brilho {
          from {text-shadow:0 0 5px white;transform:scale(1)}
          to {text-shadow:0 0 35px white;transform:scale(1.04)}
        }
        </style>
        </head>
        <body>
        <div class="success">
          <h1>ZELDRYS</h1>
          <h2>ACESSO AUTORIZADO</h2>
          <p>Bem-vindo de volta.</p>
        </div>
        <script>
        try {
          const a = new AudioContext();
          a.resume().then(() => {
            const o=a.createOscillator(), g=a.createGain();
            o.connect(g);g.connect(a.destination);
            o.frequency.value=880;
            g.gain.setValueAtTime(0.08,a.currentTime);
            g.gain.exponentialRampToValueAtTime(0.001,a.currentTime+0.5);
            o.start();o.stop(a.currentTime+0.5);
          });
        } catch(e) {}
        setTimeout(()=>location.href="{{ url_for('painel') }}",950);
        </script>
        </body>
        </html>
        """)

    return render_template_string("""
    <!doctype html>
    <html lang="pt-br">
    <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>ZELDRYS SECURITY — Entrar</title>
    """ + ESTILO + """
    <style>
    body.login-page {
      background:#050505 url('/fundo') center/cover fixed no-repeat;
      min-height:100vh;
      display:grid;
      place-items:center;
      overflow:hidden;
      position:relative;
    }
    body.login-page:before {
      content:"";position:fixed;inset:0;
      background:rgba(0,0,0,.62);z-index:0;
    }
    #particulas {
      position:fixed;inset:0;width:100%;height:100%;
      pointer-events:none;z-index:1;
    }
    .login-card {
      position:relative;z-index:2;
      width:min(90%,390px);
      padding:30px;
      border:1px solid #777;
      border-radius:18px;
      background:rgba(0,0,0,.78);
      box-shadow:0 0 30px #000;
      backdrop-filter:blur(9px);
      text-align:center;
    }
    .login-card h1 {letter-spacing:7px;color:white}
    .login-card input {
      width:100%;box-sizing:border-box;margin:9px 0;
      padding:14px;background:#111;color:white;
      border:1px solid #555;border-radius:9px;
    }
    .login-card button {
      width:100%;padding:14px;margin-top:12px;
      background:white;color:black;border:0;
      border-radius:9px;font-weight:bold;
    }
    .login-card a {color:#ddd}
    .error {color:#ff5555}
    .shake {animation:shake .35s}
    @keyframes shake {
      0%,100%{transform:translateX(0)}
      20%,60%{transform:translateX(-9px)}
      40%,80%{transform:translateX(9px)}
    }
    .danger {border-color:#f33!important;box-shadow:0 0 25px #f22!important}
    @media(prefers-reduced-motion:reduce) {
      #particulas {display:none}
    }
    </style>
    </head>
    <body class="login-page">
    <canvas id="particulas"></canvas>
    <div class="login-card {{ 'shake danger' if erro else '' }}">
      <h1>ZELDRYS</h1>
      <p>SECURITY PLATFORM</p>
      <form method="POST">
        <input name="usuario" autocomplete="username" placeholder="Usuário" required>
        <input name="senha" type="password" autocomplete="current-password" placeholder="Senha" required>
        <button type="submit">ENTRAR</button>
      </form>
      <p class="error">{{ erro }}</p>
      <p>Não tem conta? <a href="{{ url_for('cadastro') }}">Criar conta</a></p>
      <p><a href="{{ url_for('admin_login') }}">Acesso administrativo</a></p>
    </div>
    <script>
    const canvas=document.getElementById("particulas");
    const ctx=canvas.getContext("2d");
    let w,h,p=[];
    function tamanho(){
      w=canvas.width=innerWidth;
      h=canvas.height=innerHeight;
      p=Array.from({length:65},()=>({
        x:Math.random()*w,y:Math.random()*h,
        r:Math.random()*2+0.5,
        v:Math.random()*0.5+0.15
      }));
    }
    function animar(){
      ctx.clearRect(0,0,w,h);
      p.forEach(a=>{
        a.y-=a.v;
        if(a.y<0){a.y=h;a.x=Math.random()*w}
        ctx.beginPath();
        ctx.arc(a.x,a.y,a.r,0,Math.PI*2);
        ctx.fillStyle="rgba(210,210,210,.65)";
        ctx.fill();
      });
      requestAnimationFrame(animar);
    }
    tamanho();animar();
    addEventListener("resize",tamanho);

    {% if erro %}
    try {
      const a=new AudioContext();
      a.resume().then(()=>{
        const o=a.createOscillator(),g=a.createGain();
        o.connect(g);g.connect(a.destination);
        o.frequency.value=180;
        g.gain.value=.08;
        o.start();o.stop(a.currentTime+.22);
      });
    } catch(e) {}
    {% endif %}
    </script>
    </body>
    </html>
    """, erro=erro)

@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    erro = ""
    if request.method == "POST":
        nome = request.form.get("usuario", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        key = request.form.get("key", "").strip()

        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}", nome):
            erro = "O usuário deve ter de 3 a 24 caracteres (letras, números, ponto, _ ou -)."
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            erro = "Digite um e-mail válido."
        elif len(senha) < 8:
            erro = "A senha precisa ter pelo menos 8 caracteres."
        else:
            token = token_valido_para_cadastro(key)
            if not token:
                erro = "KEY inválida, expirada, revogada ou já utilizada."
            else:
                try:
                    with conectar() as con:
                        cur = con.execute(
                            """INSERT INTO usuarios (usuario,email,senha_hash,criado)
                               VALUES (?,?,?,?)""",
                            (nome, email, generate_password_hash(senha), agora().isoformat())
                        )
                        uid = cur.lastrowid
                        con.execute(
                            "UPDATE tokens SET usado_por=?, usado_em=? WHERE id=? AND usado_por IS NULL",
                            (uid, agora().isoformat(), token["id"])
                        )
                    session.clear()
                    session["usuario_id"] = uid
                    registrar_atividade(uid, "Criou uma conta")
                    return redirect(url_for("painel"))
                except sqlite3.IntegrityError:
                    erro = "Esse usuário ou e-mail já está cadastrado."

    return render_template_string("""
    <!doctype html><html lang="pt-br"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>ZELDRYS — Criar conta</title>""" + ESTILO + """</head><body>
    <div class="card"><h1>CRIAR CONTA</h1><p>Sua conta individual ZELDRYS</p>
    <form method="POST">
      <input name="usuario" placeholder="Nome de usuário" maxlength="24" required>
      <input name="email" type="email" placeholder="Seu e-mail" required>
      <input name="senha" type="password" minlength="8" placeholder="Crie uma senha (mín. 8 caracteres)" required>
      <input name="key" placeholder="KEY de acesso" required>
      <button class="full">CRIAR MINHA CONTA</button>
    </form>
    <p class="error">{{ erro }}</p><p><a href="{{ url_for('login') }}">Voltar ao login</a></p>
    </div></body></html>""", erro=erro)

@app.route("/painel")
@login_obrigatorio
def painel():
    user = usuario_atual()
    with conectar() as con:
        nota = con.execute(
            "SELECT conteudo FROM notas WHERE usuario_id=? ORDER BY id DESC LIMIT 1",
            (user["id"],)
        ).fetchone()
    return render_template_string(PAINEL_HTML, user=user, nota=nota["conteudo"] if nota else "")

@app.route("/api/perfil", methods=["GET", "POST"])
@login_obrigatorio
def api_perfil():
    user = usuario_atual()
    if request.method == "GET":
        return jsonify({"usuario": user["usuario"], "email": user["email"], "avatar": user["avatar"]})
    dados = request.get_json(silent=True) or {}
    avatar = str(dados.get("avatar", ""))[:20]
    if not avatar:
        return jsonify({"erro": "Avatar inválido."}), 400
    with conectar() as con:
        con.execute("UPDATE usuarios SET avatar=? WHERE id=?", (avatar, user["id"]))
    registrar_atividade(user["id"], "Alterou o avatar")
    return jsonify({"ok": True})

@app.route("/api/avatar", methods=["POST"])
@login_obrigatorio
def api_avatar():
    user = usuario_atual()
    arquivo = request.files.get("imagem")
    if not arquivo or not arquivo.filename:
        return jsonify({"erro": "Selecione uma imagem."}), 400
    extensao = Path(secure_filename(arquivo.filename)).suffix.lower()
    if extensao not in {".png", ".jpg", ".jpeg", ".webp"}:
        return jsonify({"erro": "Use PNG, JPG ou WEBP."}), 400
    nome = f"user_{user['id']}{extensao}"
    arquivo.save(UPLOADS / nome)
    with conectar() as con:
        con.execute("UPDATE usuarios SET avatar=? WHERE id=?", ("/avatar/" + nome, user["id"]))
    registrar_atividade(user["id"], "Atualizou a foto do perfil")
    return jsonify({"ok": True, "avatar": "/avatar/" + nome})

@app.route("/avatar/<path:nome>")
@login_obrigatorio
def servir_avatar(nome):
    user = usuario_atual()
    if nome not in {f"user_{user['id']}.png", f"user_{user['id']}.jpg",
                    f"user_{user['id']}.jpeg", f"user_{user['id']}.webp"}:
        return "", 404
    return send_from_directory(UPLOADS, nome)

@app.route("/api/nota", methods=["GET", "POST"])
@login_obrigatorio
def api_nota():
    uid = usuario_atual()["id"]
    if request.method == "GET":
        with conectar() as con:
            row = con.execute("SELECT conteudo FROM notas WHERE usuario_id=? ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
        return jsonify({"conteudo": row["conteudo"] if row else ""})
    dados = request.get_json(silent=True) or {}
    conteudo = str(dados.get("conteudo", ""))[:20000]
    with conectar() as con:
        row = con.execute("SELECT id FROM notas WHERE usuario_id=? ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
        if row:
            con.execute("UPDATE notas SET conteudo=?, atualizado=? WHERE id=?", (conteudo, agora().isoformat(), row["id"]))
        else:
            con.execute("INSERT INTO notas (usuario_id,conteudo,atualizado) VALUES (?,?,?)", (uid, conteudo, agora().isoformat()))
    return jsonify({"ok": True})

@app.route("/api/atividades")
@login_obrigatorio
def api_atividades():
    uid = usuario_atual()["id"]
    with conectar() as con:
        rows = con.execute("SELECT descricao,criado FROM atividades WHERE usuario_id=? ORDER BY id DESC LIMIT 30", (uid,)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route("/api/ia", methods=["POST"])
@login_obrigatorio
def api_ia():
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
        papel, conteudo = msg.get("role"), msg.get("content")
        if papel not in ("user", "assistant") or not isinstance(conteudo, str) or not conteudo.strip():
            continue
        if len(conteudo) > 4000:
            return jsonify({"erro": "Mensagem muito longa."}), 400
        entrada.append({"role": papel, "content": conteudo.strip()})
    if not entrada or entrada[-1]["role"] != "user":
        return jsonify({"erro": "Mensagem inválida."}), 400
    uid = usuario_atual()["id"]
    try:
        cliente = Groq(api_key=chave)
        resposta = cliente.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[{"role": "system", "content": "Você é a ZELDRYS AI, assistente do painel ZELDRYS. Responda em português quando apropriado."}, *entrada],
            max_completion_tokens=700
        ).choices[0].message.content
        with conectar() as con:
            for msg in entrada:
                con.execute("INSERT INTO conversas_ia (usuario_id,papel,conteudo,criado) VALUES (?,?,?,?)",
                            (uid, msg["role"], msg["content"], agora().isoformat()))
            con.execute("INSERT INTO conversas_ia (usuario_id,papel,conteudo,criado) VALUES (?,?,?,?)",
                        (uid, "assistant", resposta or "", agora().isoformat()))
        return jsonify({"resposta": resposta})
    except Exception:
        app.logger.exception("Erro na ZELDRYS AI")
        return jsonify({"erro": "Erro ao consultar a inteligência artificial."}), 500

@app.route("/api/alterar-senha", methods=["POST"])
@login_obrigatorio
def alterar_senha():
    user = usuario_atual()
    dados = request.get_json(silent=True) or {}
    atual, nova = dados.get("atual", ""), dados.get("nova", "")
    with conectar() as con:
        row = con.execute("SELECT senha_hash FROM usuarios WHERE id=?", (user["id"],)).fetchone()
        if not check_password_hash(row["senha_hash"], atual):
            return jsonify({"erro": "Senha atual incorreta."}), 400
        if not isinstance(nova, str) or len(nova) < 8:
            return jsonify({"erro": "A nova senha precisa ter pelo menos 8 caracteres."}), 400
        con.execute("UPDATE usuarios SET senha_hash=? WHERE id=?", (generate_password_hash(nova), user["id"]))
    registrar_atividade(user["id"], "Alterou a senha")
    return jsonify({"ok": True})

@app.route("/sair")
def sair():
    uid = session.get("usuario_id")
    if uid:
        registrar_atividade(uid, "Saiu da conta")
    session.clear()
    return redirect(url_for("login"))

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    erro = ""
    if request.method == "POST":
        if ADMIN_USER and ADMIN_PASSWORD and request.form.get("usuario") == ADMIN_USER and request.form.get("senha") == ADMIN_PASSWORD:
            session.clear()
            session["admin"] = True
            return redirect(url_for("admin"))
        erro = "Acesso administrativo incorreto."
    return render_template_string("""
    <!doctype html><html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>ZELDRYS ADMIN</title>""" + ESTILO + """</head><body><div class="card">
    <h1>ADMIN CONTROL</h1><p>Área administrativa separada</p>
    <form method="POST"><input name="usuario" placeholder="Usuário administrador" required>
    <input name="senha" type="password" placeholder="Senha administrativa" required>
    <button class="full">ENTRAR</button></form><p class="error">{{ erro }}</p>
    </div></body></html>""", erro=erro)

@app.route("/admin", methods=["GET", "POST"])
@admin_obrigatorio
def admin():
    mensagem = ""
    novo_token = session.pop("novo_token", None)
    if request.method == "POST":
        acao = request.form.get("acao")
        if acao == "gerar":
            try:
                dias = int(request.form.get("dias", "30"))
                quantidade = int(request.form.get("quantidade", "1"))
                if not 1 <= dias <= 365 or not 1 <= quantidade <= 25:
                    raise ValueError
                chaves = []
                with conectar() as con:
                    for _ in range(quantidade):
                        token = secrets.token_urlsafe(24)
                        expira = agora() + timedelta(days=dias)
                        con.execute("INSERT INTO tokens (token_hash,criado,expira) VALUES (?,?,?)",
                                    (hash_token(token), agora().isoformat(), expira.isoformat()))
                        chaves.append(token)
                session["novas_chaves"] = chaves
                return redirect(url_for("admin"))
            except ValueError:
                mensagem = "Validade: 1 a 365 dias. Quantidade: 1 a 25."
        elif acao == "revogar":
            try:
                token_id = int(request.form.get("id", "0"))
                with conectar() as con:
                    con.execute("UPDATE tokens SET revogado=1 WHERE id=?", (token_id,))
                mensagem = "KEY revogada."
            except ValueError:
                mensagem = "KEY inválida."
        elif acao == "bloquear":
            try:
                uid = int(request.form.get("id", "0"))
                with conectar() as con:
                    con.execute("UPDATE usuarios SET ativo=0 WHERE id=?", (uid,))
                mensagem = "Conta bloqueada."
            except ValueError:
                mensagem = "Usuário inválido."
        elif acao == "ativar":
            try:
                uid = int(request.form.get("id", "0"))
                with conectar() as con:
                    con.execute("UPDATE usuarios SET ativo=1 WHERE id=?", (uid,))
                mensagem = "Conta reativada."
            except ValueError:
                mensagem = "Usuário inválido."

    novas_chaves = session.pop("novas_chaves", [])
    with conectar() as con:
        tokens = con.execute("""SELECT t.*,u.usuario AS nome_usuario
            FROM tokens t LEFT JOIN usuarios u ON u.id=t.usado_por ORDER BY t.id DESC""").fetchall()
        usuarios = con.execute("SELECT id,usuario,email,criado,ativo FROM usuarios ORDER BY id DESC").fetchall()
    return render_template_string(ADMIN_HTML, tokens=tokens, usuarios=usuarios,
        novas_chaves=novas_chaves, mensagem=mensagem, agora=agora().isoformat())

@app.route("/admin/sair")
def admin_sair():
    session.clear()
    return redirect(url_for("admin_login"))

PAINEL_HTML = r"""
<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ZELDRYS SECURITY</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}body{background:#090909;color:#eee;font-family:Arial,sans-serif}
.sidebar{position:fixed;left:0;top:0;bottom:0;width:245px;background:#111;border-right:1px solid #333;padding:22px 14px;overflow:auto;z-index:5}
.logo{font-size:25px;font-weight:900;letter-spacing:4px;margin:10px 8px 30px}.logo span{color:#888}
.group{font-size:10px;letter-spacing:2px;color:#777;margin:20px 10px 8px}
.nav{display:block;width:100%;padding:12px;margin:4px 0;border:1px solid transparent;border-radius:8px;background:none;color:#aaa;text-align:left;cursor:pointer;font-size:14px}
.nav:hover,.nav.active{background:#242424;color:white;border-color:#555}
.main{margin-left:245px;padding:26px;min-height:100vh}.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:28px}
.profile{display:flex;align-items:center;gap:9px;border:1px solid #333;background:#171717;border-radius:30px;padding:7px 12px;font-size:13px}
.profile img,.profile .emoji{width:32px;height:32px;border-radius:50%;object-fit:cover;display:grid;place-items:center;background:#333;font-size:20px}
.page{display:none;animation:show .2s}.page.active{display:block}@keyframes show{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
h1{font-size:27px;margin-bottom:9px}.sub,.muted{color:#888;font-size:14px;line-height:1.6;margin-bottom:22px}
.hero{padding:34px;border:1px solid #444;border-radius:14px;background:linear-gradient(90deg,#080808ed,#080808a0),url('/fundo') center/cover;min-height:190px;display:flex;flex-direction:column;justify-content:center}
.hero h1{font-size:36px;letter-spacing:4px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:14px;margin-top:20px}
.card,.panel{background:#141414;border:1px solid #303030;border-radius:12px;padding:19px}.card{cursor:pointer;transition:.2s}.card:hover{transform:translateY(-3px);border-color:#888}
.symbol{font-size:25px;margin-bottom:12px}.card h3{font-size:15px;margin-bottom:8px}.card p{color:#888;font-size:13px;line-height:1.5}
.action,.secondary{cursor:pointer;border:0;border-radius:8px;padding:11px 14px;margin-top:10px;font-weight:bold}.action{background:#eee;color:#111}.secondary{background:#252525;color:#eee;border:1px solid #444}
.field{width:100%;background:#080808;color:white;border:1px solid #444;border-radius:8px;padding:12px;margin:8px 0}
.row{display:flex;gap:8px;align-items:center}.row .field{flex:1}.chat{height:310px;overflow:auto;background:#0d0d0d;border:1px solid #333;border-radius:10px;padding:12px;margin-bottom:10px}
.msg{white-space:pre-wrap;overflow-wrap:anywhere;padding:11px;margin:8px 0;border-radius:8px;line-height:1.5}.user{background:#292929;margin-left:20px}.bot{background:#191919;border:1px solid #333;margin-right:20px}
.avatar-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(105px,1fr));gap:10px;margin-top:15px}.avatar{border:1px solid #444;border-radius:10px;padding:12px;text-align:center;background:#171717;cursor:pointer;font-size:28px}.avatar.selected{border-color:white}
.small{font-size:12px;color:#888}.mobile{display:none;background:#222;color:white;border:1px solid #444;padding:9px;border-radius:7px}
@media(max-width:760px){.sidebar{transform:translateX(-100%);transition:.25s}.sidebar.open{transform:translateX(0);box-shadow:10px 0 30px #000}.main{margin-left:0;padding:16px}.mobile{display:block}.hero{padding:22px}.hero h1{font-size:27px}.top h2{font-size:18px}}
</style></head><body>
<aside class="sidebar" id="sidebar"><div class="logo">ZELD<span>RYS</span></div>
<div class="group">PRINCIPAL</div>
<button class="nav active" onclick="go('inicio',this)">⌂ Início</button>
<button class="nav" onclick="go('perfil',this)">♙ Meu perfil</button>
<button class="nav" onclick="go('atividades',this)">▤ Minhas atividades</button>
<div class="group">PLATAFORMA</div>
<button class="nav" onclick="go('jogos',this)">🎮 Jogos</button>
<button class="nav" onclick="go('ia',this)">✧ ZELDRYS AI</button>
<button class="nav" onclick="go('utilitarios',this)">▦ Utilitários</button>
<div class="group">CONTA</div>
<button class="nav" onclick="go('seguranca',this)">⬡ Segurança</button>
<button class="nav" onclick="location.href='/sair'">↪ Sair</button>
</aside>
<main class="main"><header class="top"><div class="row"><button class="mobile" onclick="document.getElementById('sidebar').classList.toggle('open')">☰</button><h2 id="titulo">Início</h2></div>
<div class="profile"><span class="emoji" id="topAvatar">{{ user['avatar'] if not user['avatar'].startswith('/') else '◉' }}</span><span>{{ user['usuario'] }}</span></div></header>

<section class="page active" id="inicio"><div class="hero"><h1>ZELDRYS</h1><p>Seu espaço. Seu controle. Seu domínio.</p><p class="small" style="margin-top:10px">SECURITY PLATFORM</p></div>
<div class="grid">
<div class="card" onclick="go('jogos')"><div class="symbol">🎮</div><h3>Jogos</h3><p>Área gamer e ferramentas de apoio.</p></div>
<div class="card" onclick="go('ia')"><div class="symbol">✧</div><h3>ZELDRYS AI</h3><p>Assistente inteligente integrado.</p></div>
<div class="card" onclick="go('utilitarios')"><div class="symbol">▦</div><h3>Utilitários</h3><p>Ferramentas úteis em um só lugar.</p></div>
<div class="card" onclick="go('perfil')"><div class="symbol">♙</div><h3>Meu perfil</h3><p>Seus dados e personalização.</p></div>
</div></section>

<section class="page" id="jogos"><h1>Jogos</h1><p class="sub">Ferramentas de apoio e informações de jogos.</p>
<div class="grid"><div class="card" onclick="go('freefire')"><div class="symbol">🔥</div><h3>Free Fire</h3><p>Área dedicada ao Free Fire.</p></div><div class="card"><div class="symbol">🎯</div><h3>Treino de precisão</h3><p>Exercícios em ambiente separado do jogo.</p></div><div class="card"><div class="symbol">📊</div><h3>Desempenho</h3><p>Organize e acompanhe seus resultados.</p></div></div></section>
<section class="page" id="freefire"><h1>Free Fire</h1><p class="sub">Assistente complementar. O iOS não permite sobreposição livre de uma bolha sobre outros jogos.</p>
<div class="grid"><div class="card"><div class="symbol">🎚️</div><h3>Sensibilidade</h3><p>Registre e compare suas configurações.</p></div><div class="card"><div class="symbol">▦</div><h3>HUD</h3><p>Planeje sua configuração de controles.</p></div><div class="card"><div class="symbol">🎯</div><h3>Treino de mira</h3><p>Treinamento independente, sem interferir no jogo.</p></div><div class="card"><div class="symbol">📈</div><h3>Análise</h3><p>Registre estatísticas e evolução.</p></div></div></section>

<section class="page" id="utilitarios"><h1>Utilitários</h1><p class="sub">Ferramentas independentes para sua conta.</p>
<div class="grid"><div class="card" onclick="go('cpf')"><div class="symbol">▤</div><h3>Validador de CPF</h3><p>Verifica os dígitos do documento, sem revelar dados pessoais.</p></div><div class="card" onclick="go('calculadora')"><div class="symbol">＋</div><h3>Calculadora</h3><p>Cálculos matemáticos.</p></div><div class="card" onclick="go('senhas')"><div class="symbol">⚿</div><h3>Gerador de senhas</h3><p>Crie senhas aleatórias.</p></div><div class="card" onclick="go('notas')"><div class="symbol">▧</div><h3>Bloco de notas</h3><p>Notas privadas desta conta.</p></div></div></section>
<section class="page" id="cpf"><h1>Validador de CPF</h1><p class="sub">Validação matemática do número informado. Não consulta dados pessoais.</p><div class="panel"><input class="field" id="cpfInput" placeholder="Digite os 11 números do CPF" inputmode="numeric" maxlength="14"><button class="action" onclick="validarCPF()">Validar CPF</button><p id="cpfResultado" class="muted"></p></div></section>
<section class="page" id="calculadora"><h1>Calculadora</h1><p class="sub">Cálculos rápidos.</p><div class="panel"><input class="field" id="calc" placeholder="Ex.: 10+5*2"><button class="action" onclick="calcular()">Calcular</button><h2 id="resultado" style="margin-top:18px">Resultado: —</h2></div></section>
<section class="page" id="senhas"><h1>Gerador de senhas</h1><p class="sub">Gere uma senha forte.</p><div class="panel"><input class="field" id="senhaGerada" readonly><button class="action" onclick="gerarSenha()">Gerar senha</button><button class="secondary" onclick="copiarSenha()">Copiar</button></div></section>
<section class="page" id="notas"><h1>Bloco de notas</h1><p class="sub">Notas privadas salvas na sua conta.</p><textarea class="field" id="nota" rows="9" placeholder="Escreva suas anotações..."></textarea><button class="action" onclick="salvarNota()">Salvar na minha conta</button><p id="notaStatus" class="small"></p></section>
<section class="page" id="perfil"><h1>Meu perfil</h1><p class="sub">Seus dados individuais.</p><div class="panel"><div id="perfilAvatar" style="font-size:48px;margin-bottom:10px">{{ user['avatar'] if not user['avatar'].startswith('/') else '◉' }}</div><h3>{{ user['usuario'] }}</h3><p class="muted">{{ user['email'] }}</p><h3 style="margin-top:20px">Escolher avatar</h3><div class="avatar-grid"><div class="avatar" onclick="escolherAvatar('⚔️')">⚔️</div><div class="avatar" onclick="escolherAvatar('👑')">👑</div><div class="avatar" onclick="escolherAvatar('🌑')">🌑</div><div class="avatar" onclick="escolherAvatar('🔥')">🔥</div><div class="avatar" onclick="escolherAvatar('🐉')">🐉</div><div class="avatar" onclick="escolherAvatar('🪽')">🪽</div></div><label class="small">Enviar foto do iPhone</label><input class="field" type="file" id="fotoAvatar" accept="image/png,image/jpeg,image/webp"><button class="action" onclick="enviarAvatar()">Salvar minha foto</button><p id="avatarStatus" class="small"></p></div></section>
<section class="page" id="seguranca"><h1>Segurança</h1><p class="sub">Proteja sua conta.</p><div class="panel"><h3>Alterar senha</h3><input class="field" id="senhaAtual" type="password" placeholder="Senha atual"><input class="field" id="senhaNova" type="password" placeholder="Nova senha (mínimo 8 caracteres)"><button class="action" onclick="alterarSenha()">Atualizar senha</button><p id="segStatus" class="small"></p><p class="muted" style="margin-top:20px">A recuperação por e-mail e a alteração de e-mail serão ativadas na próxima etapa, após configurar o serviço de envio.</p></div></section>
<section class="page" id="atividades"><h1>Minhas atividades</h1><p class="sub">Somente atividades da sua conta.</p><div class="panel" id="atividadeLista">Carregando...</div></section>
<section class="page" id="ia"><h1>ZELDRYS AI</h1><p class="sub">Assistente inteligente.</p><div class="chat" id="chat"><div class="msg bot">Olá! Sou a ZELDRYS AI. Como posso ajudar?</div></div><form class="row" onsubmit="enviarIA(event)"><input class="field" id="pergunta" placeholder="Digite sua mensagem..." required><button class="action" style="margin:0">Enviar</button></form><p class="small" id="iaStatus"></p></section>
<footer class="small" style="text-align:center;margin-top:35px">ZELDRYS SECURITY © 2026</footer></main>

<script>
const nomes={inicio:'Início',jogos:'Jogos',freefire:'Free Fire',utilitarios:'Utilitários',cpf:'Validador de CPF',calculadora:'Calculadora',senhas:'Gerador de senhas',notas:'Bloco de notas',perfil:'Meu perfil',seguranca:'Segurança',atividades:'Minhas atividades',ia:'ZELDRYS AI'};
function go(id,btn){const p=document.getElementById(id);if(!p)return;document.querySelectorAll('.page').forEach(x=>x.classList.remove('active'));p.classList.add('active');document.querySelectorAll('.nav').forEach(x=>x.classList.remove('active'));if(btn)btn.classList.add('active');else document.querySelectorAll('.nav').forEach(x=>{if((x.getAttribute('onclick')||'').includes("'"+id+"'"))x.classList.add('active')});document.getElementById('titulo').textContent=nomes[id]||id;document.getElementById('sidebar').classList.remove('open');if(id==='atividades')carregarAtividades();if(id==='notas')carregarNota();}
async function escolherAvatar(a){const r=await fetch('/api/perfil',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({avatar:a})});if(r.ok){document.getElementById('perfilAvatar').textContent=a;document.getElementById('topAvatar').textContent=a;document.getElementById('avatarStatus').textContent='Avatar salvo na sua conta.'}}
async function enviarAvatar(){const f=document.getElementById('fotoAvatar').files[0];if(!f){alert('Escolha uma foto primeiro.');return}const fd=new FormData();fd.append('imagem',f);const r=await fetch('/api/avatar',{method:'POST',body:fd});const d=await r.json();if(!r.ok){alert(d.erro||'Falha ao enviar.');return}document.getElementById('perfilAvatar').innerHTML='<img src="'+d.avatar+'" style="width:90px;height:90px;border-radius:50%;object-fit:cover">';document.getElementById('topAvatar').innerHTML='<img src="'+d.avatar+'" style="width:32px;height:32px;border-radius:50%;object-fit:cover">';document.getElementById('avatarStatus').textContent='Foto salva na sua conta.'}
async function carregarNota(){const r=await fetch('/api/nota');const d=await r.json();document.getElementById('nota').value=d.conteudo||''}
async function salvarNota(){const r=await fetch('/api/nota',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({conteudo:document.getElementById('nota').value})});document.getElementById('notaStatus').textContent=r.ok?'Nota salva na sua conta.':'Não foi possível salvar.'}
async function carregarAtividades(){const r=await fetch('/api/atividades');const d=await r.json();document.getElementById('atividadeLista').innerHTML=d.length?d.map(x=>'<p class="muted">'+seguro(x.descricao)+' — '+new Date(x.criado).toLocaleString('pt-BR')+'</p>').join(''):'Nenhuma atividade registrada.'}
function seguro(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function calcular(){const s=document.getElementById('calc').value;if(!/^[0-9+*\/().\s-]+$/.test(s)){document.getElementById('resultado').textContent='Expressão inválida';return}try{const n=Function('"use strict";return ('+s+')')();document.getElementById('resultado').textContent='Resultado: '+(Number.isFinite(n)?n:'Inválido')}catch(e){document.getElementById('resultado').textContent='Expressão inválida'}}
function gerarSenha(){const c='ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%&*';const b=new Uint32Array(20);crypto.getRandomValues(b);document.getElementById('senhaGerada').value=Array.from(b,x=>c[x%c.length]).join('')}
async function copiarSenha(){const s=document.getElementById('senhaGerada').value;if(s)await navigator.clipboard.writeText(s)}
async function alterarSenha(){const r=await fetch('/api/alterar-senha',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({atual:document.getElementById('senhaAtual').value,nova:document.getElementById('senhaNova').value})});const d=await r.json();document.getElementById('segStatus').textContent=r.ok?'Senha alterada.':(d.erro||'Erro');}
function validarCPF(){let c=document.getElementById('cpfInput').value.replace(/\D/g,'');let out=document.getElementById('cpfResultado');if(c.length!==11||/^(\d)\1{10}$/.test(c)){out.textContent='CPF inválido.';return}let soma=0;for(let i=0;i<9;i++)soma+=Number(c[i])*(10-i);let d1=(soma*10)%11;if(d1===10)d1=0;soma=0;for(let i=0;i<10;i++)soma+=Number(c[i])*(11-i);let d2=(soma*10)%11;if(d2===10)d2=0;out.textContent=(d1===Number(c[9])&&d2===Number(c[10]))?'Dígitos verificadores válidos.':'CPF inválido.'}
let mensagens=[];
function addMsg(t,tipo){const d=document.createElement('div');d.className='msg '+tipo;d.textContent=t;document.getElementById('chat').appendChild(d);document.getElementById('chat').scrollTop=999999}
async function enviarIA(e){e.preventDefault();const f=document.getElementById('pergunta');const t=f.value.trim();if(!t)return;f.value='';addMsg(t,'user');mensagens.push({role:'user',content:t});document.getElementById('iaStatus').textContent='A IA está pensando...';try{const r=await fetch('/api/ia',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mensagens:mensagens.slice(-10)})});const d=await r.json();if(!r.ok)throw new Error(d.erro||'Erro na IA');addMsg(d.resposta||'Sem resposta.','bot');mensagens.push({role:'assistant',content:d.resposta||''});document.getElementById('iaStatus').textContent='Conectada.'}catch(err){addMsg(err.message,'bot');document.getElementById('iaStatus').textContent='Falha na conexão.'}}
</script></body></html>
"""

ADMIN_HTML = r"""
<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ZELDRYS ADMIN CONTROL</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#090909;color:#eee;font-family:Arial;padding:20px}
.wrap{max-width:1050px;margin:auto}.head,.box{background:#141414;border:1px solid #333;border-radius:13px;padding:20px;margin-bottom:16px}
h1{letter-spacing:3px}h2{margin-bottom:12px}p,small{color:#aaa}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
input{background:#080808;color:white;border:1px solid #444;padding:11px;border-radius:7px;margin:5px;width:100%}
button{background:#eee;color:#111;border:0;border-radius:7px;padding:10px 13px;font-weight:bold;cursor:pointer;margin:4px 0}
.danger{background:#8e2525;color:white}.ok{color:#9fe6b0}.item{border-top:1px solid #333;padding:12px 0;overflow-wrap:anywhere}
a{color:#ddd}.message{color:#f0d38a}
</style></head><body><div class="wrap">
<div class="head"><h1>ZELDRYS ADMIN</h1><p>Central administrativa — acesso separado das contas de usuários.</p><p><a href="/admin/sair">Sair da administração</a></p></div>
<div class="box"><h2>Gerar KEYs</h2><form method="POST"><input type="hidden" name="acao" value="gerar">
<div class="grid"><label>Validade em dias<input type="number" name="dias" min="1" max="365" value="30"></label>
<label>Quantidade (1 a 25)<input type="number" name="quantidade" min="1" max="25" value="1"></label></div><button>GERAR KEYs</button></form>
{% if novas_chaves %}<p class="ok">Copie e entregue estas KEYs. Elas só aparecem agora:</p>{% for k in novas_chaves %}<input readonly value="{{ k }}" onclick="this.select()">{% endfor %}{% endif %}
<p class="message">{{ mensagem }}</p></div>
<div class="box"><h2>Usuários cadastrados ({{ usuarios|length }})</h2>
{% for u in usuarios %}<div class="item"><b>{{ u.usuario }}</b> — {{ u.email }}<br><small>Criado: {{ u.criado }} | {% if u.ativo %}Ativo{% else %}Bloqueado{% endif %}</small>
<form method="POST"><input type="hidden" name="id" value="{{ u.id }}"><input type="hidden" name="acao" value="{% if u.ativo %}bloquear{% else %}ativar{% endif %}"><button class="{% if u.ativo %}danger{% endif %}">{% if u.ativo %}Bloquear conta{% else %}Reativar conta{% endif %}</button></form></div>{% else %}<p>Nenhum usuário cadastrado.</p>{% endfor %}</div>
<div class="box"><h2>KEYs emitidas ({{ tokens|length }})</h2>
{% for t in tokens %}<div class="item"><b>KEY #{{ t.id }}</b> — {% if t.revogado %}Revogada{% elif t.expira < agora %}Expirada{% elif t.usado_por %}Utilizada por {{ t.nome_usuario }}{% else %}Disponível{% endif %}<br><small>Criada: {{ t.criado }} | Expira: {{ t.expira }}</small>
{% if not t.revogado and not t.usado_por and t.expira >= agora %}<form method="POST"><input type="hidden" name="acao" value="revogar"><input type="hidden" name="id" value="{{ t.id }}"><button class="danger">Revogar KEY</button></form>{% endif %}</div>{% else %}<p>Nenhuma KEY emitida.</p>{% endfor %}</div>
</div></body></html>
"""

if __name__ == "__main__":
    app.run(debug=True)