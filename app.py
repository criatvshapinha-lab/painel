
from flask import Flask, render_template_string, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "chave-local-de-desenvolvimento")

USERS = {
    "919": generate_password_hash("919@123")
}

HTML = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Painel 919</title>
<style>
* { box-sizing: border-box; }
body {
 margin:0; min-height:100vh; display:grid; place-items:center;
 font-family:Arial,sans-serif; color:white; overflow:hidden;
 background:radial-gradient(circle at 50% 40%,#42106b,#100719 65%,#050208);
}
body:before {
 content:""; position:fixed; inset:-50%;
 background:repeating-radial-gradient(circle,transparent 0 70px,#a020f022 72px 74px);
 animation:move 18s linear infinite;
}
@keyframes move { to { transform:rotate(360deg); } }
.card {
 position:relative; width:min(90%,390px); padding:35px 28px;
 background:#100b19dd; border:1px solid #a855f7;
 border-radius:22px; text-align:center;
 box-shadow:0 0 35px #8b24d988;
 animation:appear 1s ease both;
}
@keyframes appear {
 from { opacity:0; transform:translateY(30px); }
 to { opacity:1; transform:translateY(0); }
}
.logo {
 font-size:38px; font-weight:900; letter-spacing:5px;
 color:#d8a5ff; text-shadow:0 0 18px #a020f0;
 animation:pulse 2s infinite alternate;
}
@keyframes pulse { to { text-shadow:0 0 30px #d580ff; } }
.subtitle { color:#c8a9dc; margin:10px 0 28px; }
input {
 width:100%; padding:15px; margin:9px 0;
 color:white; background:#21152e; border:1px solid #63358a;
 border-radius:10px; outline:none; font-size:16px;
}
input:focus { border-color:#d18aff; box-shadow:0 0 12px #9829d9; }
button {
 width:100%; padding:15px; margin-top:17px;
 border:0; border-radius:10px; color:white;
 font-size:16px; font-weight:bold; cursor:pointer;
 background:linear-gradient(90deg,#7020a8,#bd52ed,#7020a8);
 background-size:200%; animation:shine 3s linear infinite;
}
@keyframes shine { to { background-position:200%; } }
.error { color:#ff8dba; margin-top:15px; }
footer { margin-top:25px; color:#9479a8; font-size:12px; }
</style>
</head>
<body>
<div class="card">
 <div class="logo">919</div>
 <h2>PAINEL 919</h2>
 <div class="subtitle">OS DEZ MANDAMENTOS • ACESSO RESTRITO</div>
 <form method="POST">
  <input name="username" placeholder="Usuário" required>
  <input name="password" type="password" placeholder="Senha" required>
  <button type="submit">ENTRAR</button>
 </form>
 {% if error %}<div class="error">{{ error }}</div>{% endif %}
 <footer>PAINEL 919 • ÁREA PRIVADA</footer>
</div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username in USERS and check_password_hash(USERS[username], password):
            session["user"] = username
            return redirect("/painel")
        error = "Usuário ou senha incorretos."
    return render_template_string(HTML, error=error)

@app.route("/painel")
def painel():
    if "user" not in session:
        return redirect("/")
    return """
    <body style="background:#100719;color:white;font-family:Arial;text-align:center;padding:50px">
    <h1>PAINEL 919</h1>
    <p>Bem-vindo ao painel!</p>
    <a style="color:#d8a5ff" href="/sair">Sair</a>
    </body>
    """

@app.route("/sair")
def sair():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)

