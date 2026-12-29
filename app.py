
from flask import Flask, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "troque-por-uma-chave-secreta-forte"

USERS = {
    "919": generate_password_hash("919@123")
}

def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect("/")
        return func(*args, **kwargs)
    return wrapper

@app.route("/", methods=["GET", "POST"])
def login():
    erro = ""
    if request.method == "POST":
        user = request.form.get("user", "")
        password = request.form.get("password", "")
        if user in USERS and check_password_hash(USERS[user], password):
            session["user"] = user
            return redirect("/painel")
        erro = "Login ou senha incorretos"

    return f"""
    <h1>919 - LOGIN</h1>
    <form method="post">
      <input name="user" placeholder="Usuário" required>
      <input name="password" type="password"
      placeholder="Senha" required>
      <button>Entrar</button>
    </form>
    <p>{erro}</p>
    """

@app.route("/painel")
@login_required
def painel():
    return """
    <h1>PAINEL 919</h1>
    <h3>Bem-vindo ao sistema!</h3>
    <a href="/consulta">Consultas demonstrativas</a><br>
    <a href="/sair">Sair</a>
    """

@app.route("/consulta")
@login_required
def consulta():
    return """
    <h1>919 - CONSULTA</h1>
    <p>Área de demonstração com dados fictícios.</p>
    <a href="/painel">Voltar</a>
    """

@app.route("/sair")
def sair():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
