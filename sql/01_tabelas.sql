CREATE DATABASE IF NOT EXISTS horizonte;

CREATE EXTERNAL TABLE IF NOT EXISTS horizonte.documentos (
  doc_id string,
  titulo string,
  area_responsavel string,
  vigencia_inicio string,
  versao string,
  status string,
  arquivo string
)
STORED AS PARQUET
LOCATION 's3://horizonte-tech-pedrohenriquesousarodrigues-sep26/trusted/documentos/';

CREATE EXTERNAL TABLE IF NOT EXISTS horizonte.chunks (
  doc_id string,
  secao string,
  texto string
)
PARTITIONED BY (status string)
STORED AS PARQUET
LOCATION 's3://horizonte-tech-pedrohenriquesousarodrigues-sep26/trusted/chunks/';

MSCK REPAIR TABLE horizonte.chunks;
