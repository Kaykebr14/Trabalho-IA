from flask import Flask, render_template, request
from agentes import agente_estrutura, agente_codigo

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        descricao = request.form["descricao"]

        # AGENTE 1
        estrutura = agente_estrutura(descricao)

        print("\n===== ESTRUTURA =====")
        print(estrutura)

        # AGENTE 2
        html_gerado = agente_codigo(descricao, estrutura)

        # Salvar HTML gerado
        with open("templates/site.html", "w", encoding="utf-8") as arquivo:
            arquivo.write(html_gerado)

        return render_template("site.html")

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)