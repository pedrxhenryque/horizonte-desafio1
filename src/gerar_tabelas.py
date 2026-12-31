"""Gera as tabelas documentos e chunks (zona trusted) a partir da zona raw."""

import io
import re

import boto3
import pandas as pd

BUCKET = "horizonte-tech-pedrohenriquesousarodrigues-sep26"
MARCADOR_DE_SECAO = r"\n## "  # mesma regra do Desafio Bootcamp

s3 = boto3.client("s3")


def ler_texto(chave):
    objeto = s3.get_object(Bucket=BUCKET, Key=chave)
    return objeto["Body"].read().decode("utf-8")


def gravar_parquet(tabela, chave):
    """Chave fixa: rodar de novo sobrescreve, sem duplicar."""
    buffer = io.BytesIO()
    tabela.to_parquet(buffer, index=False)
    s3.put_object(Bucket=BUCKET, Key=chave, Body=buffer.getvalue())


def dividir_em_chunks(documento):
    texto = ler_texto("raw/" + documento["arquivo"])
    _, *secoes = re.split(MARCADOR_DE_SECAO, texto)
    for secao_bruta in secoes:
        nome, _, conteudo = secao_bruta.partition("\n")
        yield {
            "doc_id": documento["doc_id"],
            "secao": nome.strip(),
            "texto": conteudo.strip(),
            "status": documento["status"],
        }


def main():
    documentos = pd.read_csv(io.StringIO(ler_texto("raw/metadados.csv")), dtype=str)
    chunks = pd.DataFrame(
        chunk
        for _, documento in documentos.iterrows()
        for chunk in dividir_em_chunks(documento)
    )

    gravar_parquet(documentos, "trusted/documentos/documentos.parquet")
    for status, grupo in chunks.groupby("status"):
        # a coluna de partição fica no nome da pasta, não dentro do arquivo
        gravar_parquet(
            grupo.drop(columns="status"),
            f"trusted/chunks/status={status}/chunks.parquet",
        )

    print("documentos:", len(documentos))
    print("chunks:", len(chunks))
    print(chunks["status"].value_counts().to_string())


if __name__ == "__main__":
    main()
