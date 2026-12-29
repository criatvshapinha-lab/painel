

from flask import Flask, request, redirect, session, url_for, send_from_directory, render_template_string

app = Flask(__name__)
app.secret_key = "919-chave-demo"

USUARIO = "919"
SENHA = "919@123"

IMAGEM = "6549A8A8-0934-4D66-B289-2C8C342C0BAE.png"

@app.route("/fundo")
def fundo():
    return send_from_directory(app.root_path, IMAGEM)

@app.route("/", methods=["GET", "POST"])
def login():
    erro = ""

    if request.method == "POST":
        usuario = request.form.get("usuario")
        senha = request.form.get("senha")

        if usuario == USUARIO and senha == SENHA:
            session["logado"] = True
            return redirect(url_for("painel"))
        erro = "Usuário ou senha incorretos!"

    return render_template_string("""
<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Painel 919</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    min-height: 100vh;
    font-family: Arial, sans-serif;
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
    background:
      linear-gradient(rgba(12,0,25,.55),rgba(12,0,25,.78)),
      url('/fundo') center/cover fixed;
    overflow: hidden;
}
body::before {
    content: "";
    position: fixed;
    inset: -50%;
    background: radial-gradient(circle, rgba(174,0,255,.22), transparent 55%);
    animation: energia 5s infinite alternate;
    pointer-events: none;
}
.login {
    position: relative;
    width: min(88%, 370px);
    padding: 38px 28px;
    text-align: center;
    border: 1px solid #c15aff;
    border-radius: 22px;
    background: rgba(15,0,28,.78);
    backdrop-filter: blur(12px);
    box-shadow: 0 0 25px #8b00ff, inset 0 0 20px #57008a;
    animation: surgir 1s ease;
}
h1 {
    font-size: 34px;
    margin: 0 0 8px;
    color: #e6b5ff;
    text-shadow: 0 0 15px #b000ff;
}
p { color: #d9b5ee; }
input {
    width: 100%;
    padding: 14px;
    margin: 10px 0;
    border: 1px solid #a83cff;
    border-radius: 10px;
    background: rgba(30,0,50,.8);
    color: white;
    outline: none;
}
input::placeholder { color: #d1a6e8; }
button {
    width: 100%;
    padding: 14px;
    margin-top: 14px;
    border: 0;
    border-radius: 10px;
    color: white;
    font-size: 16px;
    font-weight: bold;
    background: linear-gradient(90deg,#6500b8,#bd36ff);
    box-shadow: 0 0 15px #a000ff;
    cursor: pointer;
    transition: .3s;
}
button:hover {
    transform: scale(1.04);
    box-shadow: 0 0 28px #d000ff;
}
.erro { color: #ff8bba; }
@keyframes energia {
    from { transform: translate(-5%, -5%) scale(1); }
    to { transform: translate(5%, 5%) scale(1.3); }
}
@keyframes surgir {
    from { opacity: 0; transform: translateY(25px); }
    to { opacity: 1; transform: translateY(0); }
}
</style>
</head>
<body>
<div class="login">
    <h1>PAINEL 919</h1>
    <p>Os Dez Mandamentos</p>
    <form method="POST">
        <input name="usuario" placeholder="Nome de usuário" required>
        <input name="senha" type="password" placeholder="Senha" required>
        <button type="submit">ENTRAR</button>
    </form>
    <p class="erro">{{ erro }}</p>
</div>
</body>
</html>
""", erro=erro)

@app.route("/painel")
def painel():
    if not session.get("logado"):
        return redirect(url_for("login"))

    return """
    <body style="background:#160022;color:white;text-align:center;font-family:Arial;padding:50px">
      <h1>PAINEL 919</h1>
      <h2>Bem-vindo!</h2>
      <a href="/sair" style="color:#d9aaff">Sair</a>
    </body>
    """

@app.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("login"))
