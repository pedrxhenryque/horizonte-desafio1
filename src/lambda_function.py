import json
from urllib.parse import unquote_plus

import boto3

PREFIXO_ORIGEM = "raw/"
PREFIXO_DESTINO = "refined/ingestao/"

s3 = boto3.client("s3")


def lambda_handler(event, context):
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        chave = unquote_plus(record["s3"]["object"]["key"])
        if eh_arquivo_da_origem(chave):
            registrar_arquivo(bucket, chave)
    return {"status": "ok"}


def eh_arquivo_da_origem(chave):
    return chave.startswith(PREFIXO_ORIGEM) and not chave.endswith("/")


def registrar_arquivo(bucket, chave):
    metadados = ler_metadados(bucket, chave)
    print("ARQUIVO RECEBIDO:", para_json(metadados))
    destino = gravar_registro(bucket, chave, metadados)
    print("REGISTRO GRAVADO:", destino)


def ler_metadados(bucket, chave):
    objeto = s3.head_object(Bucket=bucket, Key=chave)
    return {
        "arquivo": chave,
        "tamanho_bytes": objeto["ContentLength"],
        "data_hora": objeto["LastModified"].isoformat(),
        "etag": objeto["ETag"].strip('"'),
    }


def gravar_registro(bucket, chave, metadados):
    """Idempotente: o mesmo arquivo sobrescreve o mesmo registro."""
    destino = PREFIXO_DESTINO + chave.removeprefix(PREFIXO_ORIGEM) + ".json"
    s3.put_object(Bucket=bucket, Key=destino, Body=para_json(metadados).encode("utf-8"))
    return destino


def para_json(dados):
    return json.dumps(dados, ensure_ascii=False)
