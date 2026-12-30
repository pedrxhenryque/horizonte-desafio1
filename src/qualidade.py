"""Parte 3: quatro verificações de qualidade e reconciliação raw x trusted."""

import io

import boto3
import pandas as pd

BUCKET = "horizonte-tech-pedrohenriquesousarodrigues-sep26"
COLUNAS_DOCUMENTOS = [
    "doc_id", "titulo", "area_responsavel", "vigencia_inicio",
    "versao", "status", "arquivo",
]
COLUNAS_CHUNKS = ["doc_id", "secao", "texto", "status"]

s3 = boto3.client("s3")


def ler_bytes(chave):
    return s3.get_object(Bucket=BUCKET, Key=chave)["Body"].read()


def listar(prefixo):
    resposta = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefixo)
    return [o["Key"] for o in resposta.get("Contents", []) if not o["Key"].endswith("/")]


def ler_chunks():
    partes = []
    for chave in listar("trusted/chunks/"):
        parte = pd.read_parquet(io.BytesIO(ler_bytes(chave)))
        parte["status"] = chave.split("status=")[1].split("/")[0]
        partes.append(parte)
    return pd.concat(partes, ignore_index=True)


def contar_nulos(tabela):
    return int((tabela.isna() | tabela.eq("")).sum().sum())


def contar_duplicados(tabela, chaves):
    return int(tabela.duplicated(subset=chaves).sum())


def schema_ok(tabela, colunas):
    return list(tabela.columns) == colunas and all(
        pd.api.types.is_string_dtype(tabela[coluna]) for coluna in colunas
    )


def resultado(nome, passou, detalhe):
    print(f"{nome}: {'APROVADO' if passou else 'FALHOU'} ({detalhe})")


def main():
    documentos = pd.read_parquet(io.BytesIO(ler_bytes("trusted/documentos/documentos.parquet")))
    chunks = ler_chunks()

    # origem: contagem feita direto na zona raw
    arquivos_raw = listar("raw/")
    documentos_raw = [a for a in arquivos_raw if a.endswith(".md")]
    secoes_raw = {
        a.removeprefix("raw/"): sum(
            linha.startswith("## ") for linha in ler_bytes(a).decode("utf-8").splitlines()
        )
        for a in documentos_raw
    }
    total_secoes_raw = sum(secoes_raw.values())

    print("VERIFICAÇÕES")
    resultado("1. Contagem", len(documentos) == 12 and len(chunks) == 46,
              f"documentos={len(documentos)}, chunks={len(chunks)}")
    nulos = contar_nulos(documentos) + contar_nulos(chunks)
    resultado("2. Nulos ou vazios", nulos == 0, f"encontrados={nulos}")
    duplicados = (contar_duplicados(documentos, ["doc_id"])
                  + contar_duplicados(chunks, ["doc_id", "secao"]))
    resultado("3. Duplicidade", duplicados == 0, f"encontrados={duplicados}")
    resultado("4. Schema",
              schema_ok(documentos, COLUNAS_DOCUMENTOS) and schema_ok(chunks, COLUNAS_CHUNKS),
              "colunas e tipo texto")

    print("\nRECONCILIAÇÃO (arquivo | seções raw | seções trusted | diferença)")
    por_documento = chunks.groupby("doc_id").size()
    for _, doc in documentos.sort_values("doc_id").iterrows():
        origem = secoes_raw.get(doc["arquivo"], 0)
        destino = int(por_documento.get(doc["doc_id"], 0))
        print(f"{doc['arquivo']} | {origem} | {destino} | {origem - destino}")
    print(f"Arquivos em raw: {len(arquivos_raw)} | documentos .md: {len(documentos_raw)} "
          f"| linhas em documentos: {len(documentos)}")
    print(f"Seções em raw: {total_secoes_raw} | linhas em chunks: {len(chunks)}")

    print("\nTESTE CONTROLADO (falha simulada só em memória, o S3 não muda)")
    com_falha = pd.concat([chunks, chunks.head(1)], ignore_index=True)
    antes = contar_duplicados(com_falha, ["doc_id", "secao"])
    tratada = com_falha.drop_duplicates(subset=["doc_id", "secao"])
    depois = contar_duplicados(tratada, ["doc_id", "secao"])
    print(f"Linha repetida de propósito: duplicados={antes}, linhas={len(com_falha)}")
    print(f"Após drop_duplicates: duplicados={depois}, linhas={len(tratada)}")


if __name__ == "__main__":
    main()
