"""Assistente de políticas: corpus lido do S3 e resposta gerada no Amazon Bedrock."""

import io
import re
import time

import boto3
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BUCKET = "horizonte-tech-pedrohenriquesousarodrigues-sep26"
MODELO = "amazon.nova-micro-v1:0"
PRECO_ENTRADA_POR_MILHAO = 0.035
PRECO_SAIDA_POR_MILHAO = 0.14
THRESHOLD = 0.29
MENSAGEM_PADRAO = ("Não encontrei essa informação nas políticas vigentes. "
                   "Procure a área de Pessoas e Cultura.")
INSTRUCAO = (
    "Você responde perguntas sobre políticas internas. Use somente o trecho "
    "fornecido, sem acrescentar informações. Responda em português, em texto "
    "puro, em até duas frases, sem emojis. Se o trecho não responder à "
    "pergunta, diga que o trecho não informa."
)

s3 = boto3.client("s3")
bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")


def ler_texto(chave):
    return s3.get_object(Bucket=BUCKET, Key=chave)["Body"].read().decode("utf-8")


def carregar_chunks():
    metadados = pd.read_csv(io.StringIO(ler_texto("raw/metadados.csv")))
    chunks = []
    for _, doc in metadados.iterrows():
        _, *secoes = re.split(r"\n## ", ler_texto("raw/" + doc["arquivo"]))
        for secao_bruta in secoes:
            nome, _, texto = secao_bruta.partition("\n")
            chunks.append({
                "doc_id": doc["doc_id"], "titulo": doc["titulo"],
                "secao": nome.strip(), "status": doc["status"],
                "texto": texto.strip(),
            })
    return pd.DataFrame(chunks)


df_chunks = carregar_chunks()
vetorizador = TfidfVectorizer(lowercase=True)
matriz_chunks = vetorizador.fit_transform(df_chunks["texto"])


def calcular_similaridades(pergunta, vetorizador, matriz_chunks):
    vetor_pergunta = vetorizador.transform([pergunta])
    return cosine_similarity(vetor_pergunta, matriz_chunks)[0]


def buscar(pergunta, k=3):
    """Busca os k chunks mais parecidos com a pergunta, ignorando documentos revogados."""
    scores = calcular_similaridades(pergunta, vetorizador, matriz_chunks)

    resultados = df_chunks.copy()
    resultados["score_bruto"] = scores

    resultados_vigentes = resultados[resultados["status"] == "vigente"]
    top_k = resultados_vigentes.sort_values("score_bruto", ascending=False).head(k).copy()

    top_k["score"] = top_k["score_bruto"].round(2)

    return top_k[["doc_id", "titulo", "secao", "status", "texto", "score"]]


def gerar_texto(pergunta, trecho):
    retorno = bedrock.converse(
        modelId=MODELO,
        system=[{"text": INSTRUCAO}],
        messages=[{"role": "user", "content": [
            {"text": f"Trecho: {trecho}\n\nPergunta: {pergunta}"}]}],
        inferenceConfig={"maxTokens": 200, "temperature": 0},
    )
    texto = retorno["output"]["message"]["content"][0]["text"].strip()
    uso = retorno["usage"]
    custo = (uso["inputTokens"] * PRECO_ENTRADA_POR_MILHAO
             + uso["outputTokens"] * PRECO_SAIDA_POR_MILHAO) / 1_000_000
    return texto, custo


def responder(pergunta, gerada=True):
    """Devolve a saída acessível, o custo em US$ e a latência em milissegundos."""
    inicio = time.perf_counter()
    melhor = buscar(pergunta).iloc[0]
    custo = 0.0

    if melhor["score"] < THRESHOLD:  # abaixo do limiar o modelo não é chamado
        resposta, fonte, status = MENSAGEM_PADRAO, "nenhuma", "nao_encontrado"
    else:
        fonte = f"{melhor['doc_id']} | {melhor['titulo']} | Seção: {melhor['secao']}"
        status = "encontrado"
        if gerada:
            resposta, custo = gerar_texto(pergunta, melhor["texto"])
        else:
            resposta = melhor["texto"]

    latencia = (time.perf_counter() - inicio) * 1000
    saida = (f"PERGUNTA: {pergunta}\nRESPOSTA: {resposta}\nFONTE: {fonte}\n"
             f"SCORE: {melhor['score']:.2f}\nSTATUS: {status}")
    return saida, custo, latencia


def main():
    gabarito = pd.read_csv("perguntas_gabarito.csv")
    linhas = ["| pergunta | custo gerada (US$) | latência extrativa (ms) | latência gerada (ms) |",
              "|---|---|---|---|"]
    custo_total = 0.0

    for _, item in gabarito.iterrows():
        extrativa, _, ms_extrativa = responder(item["pergunta"], gerada=False)
        gerada, custo, ms_gerada = responder(item["pergunta"], gerada=True)
        custo_total += custo
        print(f"=== {item['pergunta_id']} | EXTRATIVA ===\n{extrativa}")
        print(f"=== {item['pergunta_id']} | GERADA ===\n{gerada}\n")
        linhas.append(f"| {item['pergunta_id']} | {custo:.7f} | "
                      f"{ms_extrativa:.0f} | {ms_gerada:.0f} |")

    print("\n".join(linhas))
    print(f"Custo total da versão gerada: US$ {custo_total:.6f} (extrativa: US$ 0)")


if __name__ == "__main__":
    main()
