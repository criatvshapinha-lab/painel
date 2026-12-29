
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
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ZELDRYS</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#090909;color:#eee;font-family:Arial,sans-serif}
.sidebar{position:fixed;left:0;top:0;bottom:0;width:235px;background:#111;border-right:1px solid #333;padding:24px 14px;overflow:auto;z-index:5}
.logo{font-size:25px;font-weight:900;letter-spacing:4px;margin:10px 8px 35px}
.logo span{color:#777}
.group{font-size:10px;letter-spacing:2px;color:#666;margin:22px 10px 9px}
.nav{display:block;width:100%;padding:13px 12px;margin:4px 0;border:1px solid transparent;border-radius:8px;background:none;color:#aaa;text-align:left;cursor:pointer;font-size:14px}
.nav:hover,.nav.active{background:#242424;color:white;border-color:#444}
.main{margin-left:235px;padding:28px;min-height:100vh}
.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:30px}
.profile{border:1px solid #333;background:#171717;border-radius:30px;padding:10px 14px;font-size:13px}
.page{display:none;animation:show .25s}
.page.active{display:block}
@keyframes show{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
h1{font-size:27px;margin-bottom:9px}
.sub{color:#888;margin-bottom:25px;font-size:14px}
.hero{padding:35px;border:1px solid #444;border-radius:14px;background:linear-gradient(90deg,#080808ed,#080808a0),url('/fundo') center/cover;min-height:210px;display:flex;flex-direction:column;justify-content:center}
.hero h1{font-size:36px;letter-spacing:4px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:15px;margin-top:22px}
.card,.panel{background:#141414;border:1px solid #303030;border-radius:12px;padding:20px}
.card{cursor:pointer;transition:.2s}
.card:hover{transform:translateY(-4px);border-color:#999}
.card .symbol{font-size:24px;margin-bottom:15px}
.card h3{font-size:15px;margin-bottom:9px}
.card p,.muted{color:#888;font-size:13px;line-height:1.6}
button,.btn{cursor:pointer}
.action{background:#eee;color:#111;border:0;border-radius:7px;padding:11px 15px;font-weight:bold;margin-top:12px}
.secondary{background:#242424;color:white;border:1px solid #444;border-radius:7px;padding:10px 14px;margin-top:10px}
.field{width:100%;background:#080808;color:white;border:1px solid #444;border-radius:7px;padding:13px;margin:9px 0;outline:none}
.field:focus{border-color:#aaa}
.row{display:flex;gap:8px;align-items:center}
.row .field{flex:1}
.chat{height:340px;overflow:auto;background:#0d0d0d;border:1px solid #333;border-radius:10px;padding:13px;margin-bottom:12px}
.msg{white-space:pre-wrap;overflow-wrap:anywhere;padding:12px;margin:9px 0;border-radius:8px;line-height:1.5}
.user{background:#292929;margin-left:20px}
.bot{background:#191919;border:1px solid #333;margin-right:20px}
.avatar-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:12px;margin-top:15px}
.avatar{border:1px solid #444;border-radius:10px;padding:10px;text-align:center;background:#171717;cursor:pointer}
.avatar img{width:75px;height:75px;object-fit:cover;border-radius:50%;display:block;margin:auto auto 8px}
.avatar.selected{border-color:white}
.small{font-size:12px;color:#888}
#clock{font-size:30px;margin-top:10px}
.mobile{display:none;background:#222;color:white;border:1px solid #444;padding:9px;border-radius:7px}
@media(max-width:750px){
.sidebar{transform:translateX(-100%);transition:.25s}
.sidebar.open{transform:translateX(0);box-shadow:10px 0 30px #000}
.main{margin-left:0;padding:17px}
.mobile{display:block}
.hero{padding:22px}
.hero h1{font-size:27px}
}
</style>
</head>
<body>

<aside class="sidebar" id="sidebar">
<div class="logo">ZELD<span>RYS</span></div>

<div class="group">PRINCIPAL</div>
<button class="nav active" onclick="alert('O painel está respondendo!')">◈ Início</button>
<button class="nav" onclick="go('perfil',this)">♙ Meu perfil</button>
<button class="nav" onclick="go('notificacoes',this)">♧ Notificações</button>
<button class="nav" onclick="go('atividades',this)">▤ Atividades</button>

<div class="group">INTELIGÊNCIA</div>
<button class="nav" onclick="go('ia',this)">✧ ZELDRYS AI</button>
<button class="nav" onclick="go('historico',this)">▤ Histórico da IA</button>

<div class="group">FERRAMENTAS</div>
<button class="nav" onclick="go('calculadora',this)">＋ Calculadora</button>
<button class="nav" onclick="go('notas',this)">▧ Bloco de notas</button>
<button class="nav" onclick="go('senhas',this)">⚿ Gerador de senhas</button>
<button class="nav" onclick="go('conversor',this)">⇄ Conversor</button>

<div class="group">PERSONALIZAÇÃO</div>
<button class="nav" onclick="go('avatares',this)">◉ Avatares</button>
<button class="nav" onclick="go('aparencia',this)">◐ Aparência</button>

<div class="group">SEGURANÇA</div>
<button class="nav" onclick="go('seguranca',this)">⬡ Minha segurança</button>

<div class="group">CONTA</div>
<button class="nav" onclick="location.href='/sair'">↪ Sair</button>
</aside>

<main class="main">
<header class="top">
<div class="row">
<button class="mobile" onclick="document.getElementById('sidebar').classList.toggle('open')">☰</button>
<h2 id="titulo">Início</h2>
</div>
<div class="profile">● {{ session.get('usuario','Membro') }}</div>
</header>

<section class="page active" id="inicio">
<div class="hero">
<h1>ZELDRYS</h1>
<p>Seu espaço. Seu controle. Seu domínio.</p>
<p class="small" style="margin-top:12px">PAINEL DE CONTROLE</p>
</div>
<div class="grid">
<div class="card" onclick="go('ia')"><div class="symbol">✧</div><h3>ZELDRYS AI</h3><p>Inteligência artificial.</p></div>
<div class="card" onclick="go('calculadora')"><div class="symbol">＋</div><h3>Calculadora</h3><p>Faça seus cálculos.</p></div>
<div class="card" onclick="go('perfil')"><div class="symbol">♙</div><h3>Meu perfil</h3><p>Suas informações pessoais.</p></div>
<div class="card" onclick="go('avatares')"><div class="symbol">◉</div><h3>Avatares</h3><p>Escolha sua imagem.</p></div>
</div>
<div class="panel" style="margin-top:20px"><h3>HORÁRIO</h3><div id="clock">--:--:--</div><p id="date" class="muted"></p></div>
</section>

<section class="page" id="perfil">
<h1>Meu perfil</h1><p class="sub">Sua área pessoal.</p>
<div class="panel">
<div id="perfilAvatar" style="font-size:50px">◉</div>
<h3>{{ session.get('usuario','Membro') }}</h3>
<p class="muted">Conta conectada ao ZELDRYS.</p>
<button class="action" onclick="go('avatares')">Escolher avatar</button>
</div>
</section>

<section class="page" id="notificacoes">
<h1>Notificações</h1><p class="sub">Avisos do painel.</p>
<div class="panel"><p>Nenhuma notificação nova.</p></div>
</section>

<section class="page" id="atividades">
<h1>Atividades</h1><p class="sub">Atividades desta sessão.</p>
<div class="panel" id="activity">Você entrou no painel ZELDRYS.</div>
</section>

<section class="page" id="ia">
<h1>ZELDRYS AI</h1><p class="sub">Sua inteligência artificial.</p>
<div class="chat" id="chat"><div class="msg bot">Olá! Sou a ZELDRYS AI. Como posso ajudar?</div></div>
<form class="row" onsubmit="enviarIA(event)">
<input class="field" id="pergunta" placeholder="Digite sua mensagem..." required>
<button class="action" style="margin:0">Enviar</button>
</form>
<p class="small" id="iaStatus"></p>
</section>

<section class="page" id="historico">
<h1>Histórico da IA</h1><p class="sub">Conversas desta sessão.</p>
<div class="panel" id="historicoLista">Suas conversas aparecerão aqui.</div>
</section>

<section class="page" id="calculadora">
<h1>Calculadora</h1><p class="sub">Calculadora simples.</p>
<div class="panel">
<input class="field" id="calc" placeholder="Ex: 10+5*2">
<button class="action" onclick="calcular()">Calcular</button>
<h2 id="resultado" style="margin-top:20px">Resultado: —</h2>
</div>
</section>

<section class="page" id="notas">
<h1>Bloco de notas</h1><p class="sub">Anotações salvas neste navegador.</p>
<textarea class="field" id="nota" rows="10" placeholder="Escreva suas anotações..."></textarea>
<button class="action" onclick="salvarNota()">Salvar nota</button>
<p class="small" id="notaStatus"></p>
</section>

<section class="page" id="senhas">
<h1>Gerador de senhas</h1><p class="sub">Gere uma senha aleatória.</p>
<div class="panel">
<input class="field" id="senhaGerada" readonly placeholder="Sua senha aparecerá aqui">
<button class="action" onclick="gerarSenha()">Gerar senha</button>
<button class="secondary" onclick="copiarSenha()">Copiar</button>
</div>
</section>

<section class="page" id="conversor">
<h1>Conversor</h1><p class="sub">Conversor de temperatura Celsius e Fahrenheit.</p>
<div class="panel">
<input class="field" type="number" id="temp" placeholder="Temperatura em Celsius">
<button class="action" onclick="converter()">Converter para Fahrenheit</button>
<h3 id="tempResultado" style="margin-top:15px"></h3>
</div>
</section>

<section class="page" id="avatares">
<h1>Avatares</h1><p class="sub">Escolha um avatar de anime ou uma imagem do seu celular.</p>
<div class="panel">
<label class="small">Enviar imagem do celular</label>
<input class="field" type="file" accept="image/*" onchange="imagemPropria(event)">
<p class="small">A imagem escolhida fica nesta sessão do navegador; ainda não é salva permanentemente na conta.</p>
</div>
<div class="avatar-grid" id="avatarGrid">
<div class="avatar" onclick="escolherAvatar('⚔️')">⚔️<p class="small">Guerreiro</p></div>
<div class="avatar" onclick="escolherAvatar('👑')">👑<p class="small">Rei</p></div>
<div class="avatar" onclick="escolherAvatar('🌑')">🌑<p class="small">Sombrio</p></div>
<div class="avatar" onclick="escolherAvatar('🔥')">🔥<p class="small">Fogo</p></div>
<div class="avatar" onclick="escolherAvatar('🐉')">🐉<p class="small">Dragão</p></div>
<div class="avatar" onclick="escolherAvatar('🪽')">🪽<p class="small">Anjo</p></div>
</div>
<p id="avatarStatus" class="small" style="margin-top:15px"></p>
</section>

<section class="page" id="aparencia">
<h1>Aparência</h1><p class="sub">Personalização visual.</p>
<div class="panel">
<h3>Tema</h3><p class="muted">Tema preto e branco ativo.</p>
<button class="secondary" onclick="document.body.style.background='#090909'">Escuro</button>
<button class="secondary" onclick="document.body.style.background='#202020'">Cinza</button>
</div>
</section>

<section class="page" id="seguranca">
<h1>Minha segurança</h1><p class="sub">Informações da sessão atual.</p>
<div class="panel">
<h3>● Sessão conectada</h3>
<p class="muted">Seu acesso continua protegido pelo login e sistema de tokens.</p>
<button class="secondary" onclick="location.href='/sair'">Encerrar sessão</button>
</div>
</section>

<footer class="small" style="text-align:center;margin-top:35px">ZELDRYS SYSTEM © 2026</footer>
</main>
<script>
window.onerror = function(msg, arquivo, linha, coluna){
 alert('ERRO JS: ' + msg + ' | Linha: ' + linha);
};
</script>
<script>
alert('JavaScript carregou!');
const nomes={
inicio:'Início',perfil:'Meu perfil',notificacoes:'Notificações',
atividades:'Atividades',ia:'ZELDRYS AI',historico:'Histórico da IA',
calculadora:'Calculadora',notas:'Bloco de notas',senhas:'Gerador de senhas',
conversor:'Conversor',avatares:'Avatares',aparencia:'Aparência',
seguranca:'Minha segurança'
};

function go(id,btn){
 const pagina = document.getElementById(id);

 if(!pagina){
  console.error('Página não encontrada:',id);
  return;
 }

 document.querySelectorAll('.page').forEach(p=>{
  p.classList.remove('active');
 });

 pagina.classList.add('active');

 document.querySelectorAll('.nav').forEach(b=>{
  b.classList.remove('active');
 });

 if(btn){
  btn.classList.add('active');
 }else{
  document.querySelectorAll('.nav').forEach(b=>{
   const acao = b.getAttribute('onclick') || '';
if(acao.includes("'"+id+"'")){
    b.classList.add('active');
   }
  });
 }

 const titulo = document.getElementById('titulo');
 if(titulo) titulo.textContent = nomes[id] || id;

 const sidebar = document.getElementById('sidebar');
 if(sidebar) sidebar.classList.remove('open');
}

function atualizarHora(){
 const d=new Date();
 document.getElementById('clock').textContent=d.toLocaleTimeString('pt-BR');
 document.getElementById('date').textContent=d.toLocaleDateString('pt-BR',{dateStyle:'full'});
}
atualizarHora();setInterval(atualizarHora,1000);

function calcular(){
 const s=document.getElementById('calc').value;

 if(!/^[0-9+*\/().\s-]+$/.test(s)){
  document.getElementById('resultado').textContent='Expressão inválida';
  return;
 }

 try{
  const resultado=Function('"use strict";return ('+s+')')();
  document.getElementById('resultado').textContent=
   'Resultado: '+(Number.isFinite(resultado)?resultado:'Inválido');
 }catch(e){
  document.getElementById('resultado').textContent='Expressão inválida';
 }
}
function salvarNota(){
 localStorage.setItem('zeldrys_nota',document.getElementById('nota').value);
 document.getElementById('notaStatus').textContent='Nota salva neste navegador.';
}
document.getElementById('nota').value=localStorage.getItem('zeldrys_nota')||'';

function gerarSenha(){
 const chars='ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%&*';
 let s='';
 const bytes=new Uint32Array(20);crypto.getRandomValues(bytes);
 bytes.forEach(b=>s+=chars[b%chars.length]);
 document.getElementById('senhaGerada').value=s;
}
function copiarSenha(){
 const s=document.getElementById('senhaGerada').value;
 if(s)navigator.clipboard.writeText(s).then(()=>alert('Senha copiada.'));
}
function converter(){
 const c=Number(document.getElementById('temp').value);
 document.getElementById('tempResultado').textContent=Number.isFinite(c)?((c*9/5)+32).toFixed(2)+' °F':'Digite uma temperatura válida.';
}

function escolherAvatar(avatar){
 document.getElementById('perfilAvatar').textContent=avatar;
 document.getElementById('avatarStatus').textContent='Avatar escolhido nesta sessão.';
}
function imagemPropria(event){
 const file=event.target.files[0];
 if(!file)return;
 if(!file.type.startsWith('image/')){alert('Escolha uma imagem.');return;}
 const url=URL.createObjectURL(file);
 document.getElementById('perfilAvatar').innerHTML='';
 const img=document.createElement('img');
 img.src=url;img.style.width='85px';img.style.height='85px';img.style.borderRadius='50%';
 document.getElementById('perfilAvatar').appendChild(img);
 document.getElementById('avatarStatus').textContent='Imagem carregada nesta sessão.';
}

let mensagens=[];
function addMsg(t,tipo){
 const d=document.createElement('div');d.className='msg '+tipo;d.textContent=t;
 document.getElementById('chat').appendChild(d);
 document.getElementById('chat').scrollTop=999999;
}
async function enviarIA(e){
 e.preventDefault();
 const campo=document.getElementById('pergunta');
 const texto=campo.value.trim();if(!texto)return;
 campo.value='';addMsg(texto,'user');
 mensagens.push({role:'user',content:texto});
 document.getElementById('iaStatus').textContent='A IA está pensando...';
 try{
  const r=await fetch('/api/ia',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mensagens:mensagens.slice(-10)})});
  const d=await r.json();
  if(!r.ok)throw new Error(d.erro||'Erro ao consultar IA');
  const resposta=d.resposta||'Sem resposta.';
  addMsg(resposta,'bot');mensagens.push({role:'assistant',content:resposta});
  document.getElementById('historicoLista').textContent=mensagens.map(m=>(m.role==='user'?'Você: ':'IA: ')+m.content).join('\n\n');
  document.getElementById('iaStatus').textContent='Conectada.';
 }catch(err){
  addMsg(err.message,'bot');document.getElementById('iaStatus').textContent='Falha na conexão.';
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