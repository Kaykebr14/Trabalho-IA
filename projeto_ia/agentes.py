import json
import re
import unicodedata
from html import escape

import ollama


MODELO = "qwen2.5:1.5b"

def agente_estrutura(descricao):
    prompt = (
        f"Usuario pediu: {descricao}. "
        "Gere titulo, secoes principais e estilo visual de forma ultra-objetiva."
    )

    resposta = ollama.chat(
        model=MODELO,
        messages=[{"role": "user", "content": prompt}],
    )
    return resposta["message"]["content"]



TERMOS_IMAGEM_LOREMFLICKR = [
    (["carro esportivo", "esportivo", "supercarro"], "car,sports"),
    (["carro", "automovel", "veiculo"], "car"),
    (["bolo", "doce", "doces", "sobremesa", "confeito"], "cake,candy"),
    (["tenis", "sapato esportivo"], "sneakers"),
    (["sapato", "calcado", "bota"], "shoes"),
    (["camisa", "camiseta"], "shirt"),
    (["vestido"], "dress"),
    (["roupa", "moda", "jaqueta", "calca"], "clothes,fashion"),
    (["celular", "smartphone"], "smartphone"),
    (["notebook", "laptop"], "laptop"),
    (["fone", "headphone", "audio"], "headphones"),
    (["eletronico", "tecnologia"], "electronics"),
    (["pizza"], "pizza"),
    (["hamburguer", "lanche"], "burger"),
    (["comida", "restaurante"], "food"),
    (["perfume"], "perfume"),
    (["maquiagem"], "makeup"),
    (["cosmetico", "beleza"], "cosmetics,beauty"),
]

STOPWORDS_IMAGEM = {
    "de",
    "da",
    "do",
    "das",
    "dos",
    "para",
    "com",
    "em",
    "e",
    "a",
    "o",
    "um",
    "uma",
    "produto",
    "premium",
    "essencial",
    "exclusivo",
}


def normalizar_texto(texto):
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return texto.lower()


def palavras_loremflickr(produto, descricao):
    nome = normalizar_texto(produto["nome"])
    texto = f"{nome} {normalizar_texto(descricao)}"

    for termos, palavras_ingles in TERMOS_IMAGEM_LOREMFLICKR:
        if any(termo in texto for termo in termos):
            return palavras_ingles

    palavras_nome = [
        palavra
        for palavra in re.findall(r"[a-z0-9]+", nome)
        if palavra not in STOPWORDS_IMAGEM
    ]

    if palavras_nome:
        return ",".join(palavras_nome[:2])

    return "product"


def escolher_imagens(produtos, descricao):
    imagens = []

    for produto in produtos:
        palavras = palavras_loremflickr(produto, descricao)
        imagens.append(f"https://loremflickr.com/400/300/{palavras}")

    return imagens


def extrair_produtos(texto):
    try:
        inicio = texto.index("[")
        fim = texto.rindex("]") + 1
        produtos = json.loads(texto[inicio:fim])
    except (ValueError, json.JSONDecodeError):
        produtos = []

    produtos_validos = []
    for produto in produtos:
        if not isinstance(produto, dict):
            continue

        nome = str(produto.get("nome", "")).strip()
        preco = str(produto.get("preco", "")).strip()

        if nome and preco:
            produtos_validos.append({"nome": nome, "preco": preco})

    if len(produtos_validos) >= 3:
        return produtos_validos[:3]

    return [
        {"nome": "Produto Essencial", "preco": "R$ 99,90"},
        {"nome": "Produto Premium", "preco": "R$ 149,90"},
        {"nome": "Produto Exclusivo", "preco": "R$ 199,90"},
    ]


def montar_cards(produtos, imagens):
    cards = []

    for indice, produto in enumerate(produtos):
        imagem = imagens[indice % len(imagens)]
        nome = escape(produto["nome"])
        preco = escape(produto["preco"])

        cards.append(f"""
            <div class="bg-slate-800 border border-slate-700 p-4 rounded-xl shadow">
                <img src="{imagem}" class="w-full h-40 object-cover rounded-lg mb-4 bg-slate-900" alt="{nome}" loading="lazy">
                <h3 class="text-lg font-bold text-white">{nome}</h3>
                <p class="text-slate-400 text-xs my-1">Modelo exclusivo</p>
                <div class="flex justify-between items-center mt-4">
                    <span class="text-indigo-400 font-extrabold text-lg">{preco}</span>
                    <button class="bg-indigo-600 text-white text-xs px-3 py-2 rounded-lg font-medium">Comprar</button>
                </div>
            </div>
        """)

    return "\n".join(cards)


def agente_codigo(descricao, estrutura):
    prompt = f"""
    Voce e um gerador de dados para e-commerce.
    O usuario quer uma loja de: "{descricao}".

    Regras:
    - Responda apenas um JSON valido.
    - O JSON deve ser uma lista com exatamente 3 objetos.
    - Cada objeto deve ter apenas as chaves "nome" e "preco".
    - O nome deve ser um produto especifico e concreto, nao generico.
    - Nao use markdown.

    Exemplo:
    [
      {{"nome": "Produto 1", "preco": "R$ 99,90"}},
      {{"nome": "Produto 2", "preco": "R$ 149,90"}},
      {{"nome": "Produto 3", "preco": "R$ 199,90"}}
    ]
    """

    resposta = ollama.chat(
        model=MODELO,
        messages=[{"role": "user", "content": prompt}],
    )

    produtos = extrair_produtos(resposta["message"]["content"].strip())
    imagens = escolher_imagens(produtos, descricao)
    cards = montar_cards(produtos, imagens)

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vitrine de Loja</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-100 font-sans min-h-screen p-6 md:p-12">

    <div class="max-w-5xl mx-auto">
        <header class="mb-10 border-b border-slate-800 pb-6 flex justify-between items-center">
            <h1 class="text-2xl font-black tracking-tight text-indigo-400 uppercase">
                Vitrine de Produtos
            </h1>
            <span class="text-xs bg-slate-800 text-slate-400 px-3 py-1 rounded-full">Destaques</span>
        </header>

        <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-6">
            {cards}
        </div>
    </div>

</body>
</html>"""