# Evidências por Parte

## Parte 0: setup

Bucket: `horizonte-tech-pedrohenriquesousarodrigues-sep26` (us-east-1), com os prefixos `raw/`, `trusted/` e `refined/`. Acesso público bloqueado.

Política IAM `horizonte-ingestao-policy`, anexada à role `horizonte-ingestao-role`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "LerArquivosRaw",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::horizonte-tech-pedrohenriquesousarodrigues-sep26/raw/*"
    },
    {
      "Sid": "GravarRegistro",
      "Effect": "Allow",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::horizonte-tech-pedrohenriquesousarodrigues-sep26/refined/ingestao/*"
    },
    {
      "Sid": "EscreverLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:us-east-1:ID_DA_CONTA:log-group:/aws/lambda/horizonte-ingestao:*"
    }
  ]
}
```

| Permissão | Por que é necessária |
|---|---|
| s3:GetObject em raw/* | Ler os dados do arquivo que chegou (usado pelo head_object) |
| s3:PutObject em refined/ingestao/* | Gravar o registro do arquivo recebido |
| logs:CreateLogGroup | Criar o grupo de log da função |
| logs:CreateLogStream | Criar o fluxo de log de cada ambiente de execução |
| logs:PutLogEvents | Escrever as linhas de log |

Teste de acesso negado (código temporário na Lambda, com a mesma role, tentando listar o bucket):

```
TESTE ACESSO NEGADO: An error occurred (AccessDenied) when calling the ListObjectsV2 operation: User: arn:aws:sts::********:assumed-role/horizonte-ingestao-role/horizonte-ingestao is not authorized to perform: s3:ListBucket on resource: "arn:aws:s3:::horizonte-tech-pedrohenriquesousarodrigues-sep26" because no identity-based policy allows the s3:ListBucket action
```

## Parte 1: ingestão por evento

Configuração do evento:

```
Evento S3: todos os eventos de criação de objeto
Bucket: horizonte-tech-pedrohenriquesousarodrigues-sep26
Prefixo: raw/   Sufixo: nenhum
Destino: Lambda horizonte-ingestao
```

Envio dos 13 arquivos (12 documentos e metadados.csv): 13 registros em `refined/ingestao/`, 0 erros.

Log no CloudWatch (envio e reenvio de metadados.csv):

```
2026-12-29T20:19:12.280Z ARQUIVO RECEBIDO: raw/metadados.csv, 1402 bytes
2026-12-29T20:19:12.333Z REGISTRO GRAVADO: refined/ingestao/metadados.csv.json
2026-12-29T20:23:22.050Z ARQUIVO RECEBIDO: raw/metadados.csv, 1402 bytes
2026-12-29T20:23:22.097Z REGISTRO GRAVADO: refined/ingestao/metadados.csv.json
```

(linhas resumidas: mostram apenas o nome e o tamanho)

Reprocessamento: antes, 13 registros (metadados gravado às 17:19:13, horário local); depois, 13 registros (17:23:23). Sem duplicação.

## Parte 2: catálogo e consultas

Banco `horizonte` no Glue Data Catalog, registrado por DDL no Athena (sem crawler).

- `documentos`: doc_id, titulo, area_responsavel, vigencia_inicio, versao, status, arquivo (todas string)
- `chunks`: doc_id, secao, texto (string); partição: status (string)

### Consulta 1 (junta as duas tabelas), 0,90 KB verificados

```sql
SELECT d.doc_id, d.titulo, d.status, COUNT(*) AS total_secoes
FROM horizonte.documentos d
JOIN horizonte.chunks c ON d.doc_id = c.doc_id
GROUP BY d.doc_id, d.titulo, d.status
ORDER BY d.doc_id;
```

| doc_id | status | total_secoes |
|---|---|---|
| FAQ-001 | vigente | 6 |
| POL-001 | vigente | 3 |
| POL-002 | vigente | 4 |
| POL-003 | vigente | 4 |
| POL-004 | revogada | 3 |
| POL-005 | vigente | 3 |
| POL-006 | vigente | 4 |
| POL-007 | vigente | 4 |
| POL-008 | vigente | 4 |
| POL-009 | vigente | 4 |
| POL-010 | vigente | 3 |
| POL-011 | vigente | 4 |

### Consulta 2, 0,30 KB verificados

```sql
SELECT area_responsavel, COUNT(*) AS total_documentos
FROM horizonte.documentos
WHERE status = 'vigente'
GROUP BY area_responsavel
ORDER BY total_documentos DESC;
```

| area_responsavel | total_documentos |
|---|---|
| Pessoas e Cultura | 8 |
| Compliance | 1 |
| Segurança da Informação | 1 |
| Financeiro | 1 |

### Consulta 3: com e sem filtro de partição

Sem filtro: 46 linhas (todas as seções), 5,74 KB verificados.

```sql
SELECT doc_id, secao, texto
FROM horizonte.chunks;
```

Com filtro: 3 linhas, 0,79 KB verificados.

```sql
SELECT doc_id, secao, texto
FROM horizonte.chunks
WHERE status = 'revogada';
```

| doc_id | secao | texto |
|---|---|---|
| POL-004 | Regra de trabalho remoto | O colaborador pode trabalhar de forma remota em até 2 dias por semana. Os dias remotos são combinados com o gestor direto. |
| POL-004 | Auxílio | Não há auxílio financeiro para trabalho remoto nesta versão da política. |
| POL-004 | Equipamento | A empresa fornece apenas o notebook corporativo. Outros equipamentos são de responsabilidade do colaborador. |

Justificativa: o assistente separa documentos vigentes de revogados, então status é um filtro natural. O ganho é grande ao buscar revogadas (cerca de 86% menos dados); ao filtrar vigentes (43 de 46 seções) é pequeno.

## Parte 3: qualidade e reconciliação

| Verificação | Resultado |
|---|---|
| Contagem | APROVADO (documentos=12, chunks=46) |
| Nulos ou vazios | APROVADO (0) |
| Duplicidade | APROVADO (0) |
| Schema (colunas e tipos) | APROVADO |

| Arquivo | Seções raw | Seções trusted | Diferença |
|---|---|---|---|
| FAQ-001_perguntas_frequentes.md | 6 | 6 | 0 |
| POL-001_onboarding.md | 3 | 3 | 0 |
| POL-002_ferias.md | 4 | 4 | 0 |
| POL-003_beneficios.md | 4 | 4 | 0 |
| POL-004_home_office_v1_REVOGADA.md | 3 | 3 | 0 |
| POL-005_trabalho_hibrido_v2.md | 3 | 3 | 0 |
| POL-006_reembolso.md | 4 | 4 | 0 |
| POL-007_avaliacao_desempenho.md | 4 | 4 | 0 |
| POL-008_desligamento.md | 4 | 4 | 0 |
| POL-009_seguranca_informacao.md | 4 | 4 | 0 |
| POL-010_treinamento.md | 3 | 3 | 0 |
| POL-011_codigo_conduta.md | 4 | 4 | 0 |

raw tem 13 arquivos e documentos tem 12 linhas: o metadados.csv é a lista dos documentos, não um documento. Seções: 46 em raw e 46 em trusted.

Nenhuma verificação falhou nos dados reais. Falha **simulada** só em memória, para testar o tratamento: uma linha repetida de propósito (duplicados=1, linhas=47); após drop_duplicates (duplicados=0, linhas=46).

## Parte 4: assistente no Bedrock

Modelo: Amazon Nova Micro (`amazon.nova-micro-v1:0`). Threshold: 0.29. A função buscar() não foi alterada.

### Comparação

| Pergunta | Fidelidade | Omitido na gerada | Custo (US$) | Latência extrativa (ms) | Latência gerada (ms) |
|---|---|---|---|---|---|
| P01 | fiel | nada relevante | 0,0000091 | 4 | 313 |
| P02 | fiel | dias presenciais | 0,0000060 | 3 | 274 |
| P03 | fiel | data do crédito | 0,0000067 | 6 | 277 |
| P04 | fiel | fora do prazo não há reembolso | 0,0000083 | 3 | 318 |
| P05 | fiel | composição e troca da senha | 0,0000064 | 3 | 296 |
| P06 | fiel | frequência anual | 0,0000051 | 3 | 307 |
| P07 | fiel | outros itens e agendamento | 0,0000070 | 3 | 285 |
| P08 | fiel | como pedir aprovação | 0,0000092 | 3 | 368 |
| P09 | fiel | nada | 0,0000082 | 3 | 345 |
| P10 | não encontrada | modelo não chamado | 0 | 3 | 3 |

Custo total da versão gerada: US$ 0,000066 (extrativa: US$ 0). A latência não inclui a carga do corpus.

### Saídas das 10 perguntas

#### P01

Extrativa:

```
PERGUNTA: Com quantos dias de antecedência devo solicitar minhas férias?
RESPOSTA: A solicitação é feita no portal de Pessoas e Cultura com antecedência mínima de 30 dias em relação ao início das férias. O gestor direto aprova ou recusa em até 5 dias úteis.
FONTE: POL-002 | Política de Férias | Seção: Como solicitar
SCORE: 0.41
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Com quantos dias de antecedência devo solicitar minhas férias?
RESPOSTA: Deve solicitar suas férias com antecedência mínima de 30 dias. O gestor direto aprova ou recusa em até 5 dias úteis.
FONTE: POL-002 | Política de Férias | Seção: Como solicitar
SCORE: 0.41
STATUS: encontrado
```

#### P02

Extrativa:

```
PERGUNTA: Quantos dias por semana posso trabalhar de forma remota?
RESPOSTA: O colaborador pode trabalhar de forma remota em até 3 dias por semana. Os dias presenciais obrigatórios são terça-feira e quinta-feira.
FONTE: POL-005 | Política de Trabalho Híbrido (versão 2) | Seção: Regra de trabalho remoto
SCORE: 0.53
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Quantos dias por semana posso trabalhar de forma remota?
RESPOSTA: Você pode trabalhar de forma remota em até 3 dias por semana.
FONTE: POL-005 | Política de Trabalho Híbrido (versão 2) | Seção: Regra de trabalho remoto
SCORE: 0.53
STATUS: encontrado
```

#### P03

Extrativa:

```
PERGUNTA: Qual é o valor do vale-refeição por dia?
RESPOSTA: O valor do vale-refeição é de 40 reais por dia útil trabalhado. O crédito é feito no primeiro dia útil de cada mês.
FONTE: POL-003 | Política de Benefícios | Seção: Vale-refeição
SCORE: 0.56
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Qual é o valor do vale-refeição por dia?
RESPOSTA: O valor do vale-refeição é de 40 reais por dia útil trabalhado.
FONTE: POL-003 | Política de Benefícios | Seção: Vale-refeição
SCORE: 0.56
STATUS: encontrado
```

#### P04

Extrativa:

```
PERGUNTA: Qual é o prazo para enviar uma nota fiscal de reembolso?
RESPOSTA: A nota fiscal deve ser enviada no portal Financeiro em até 15 dias corridos após a data da despesa. Notas enviadas fora do prazo não são reembolsadas.
FONTE: POL-006 | Política de Reembolso de Despesas | Seção: Prazo para envio
SCORE: 0.31
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Qual é o prazo para enviar uma nota fiscal de reembolso?
RESPOSTA: O prazo para enviar uma nota fiscal de reembolso é de até 15 dias corridos após a data da despesa.
FONTE: POL-006 | Política de Reembolso de Despesas | Seção: Prazo para envio
SCORE: 0.31
STATUS: encontrado
```

#### P05

Extrativa:

```
PERGUNTA: Qual é o tamanho mínimo da senha corporativa?
RESPOSTA: As senhas devem ter no mínimo 12 caracteres, com letras, números e símbolos. A troca de senha é obrigatória a cada 180 dias.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Senhas
SCORE: 0.33
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Qual é o tamanho mínimo da senha corporativa?
RESPOSTA: O tamanho mínimo da senha corporativa é de no mínimo 12 caracteres.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Senhas
SCORE: 0.33
STATUS: encontrado
```

#### P06

Extrativa:

```
PERGUNTA: Em quais meses acontece a avaliação de desempenho?
RESPOSTA: A avaliação de desempenho ocorre duas vezes por ano, nos meses de junho e dezembro.
FONTE: POL-007 | Política de Avaliação de Desempenho | Seção: Ciclo
SCORE: 0.50
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Em quais meses acontece a avaliação de desempenho?
RESPOSTA: A avaliação de desempenho ocorre nos meses de junho e dezembro.
FONTE: POL-007 | Política de Avaliação de Desempenho | Seção: Ciclo
SCORE: 0.50
STATUS: encontrado
```

#### P07

Extrativa:

```
PERGUNTA: Em quantos dias devo devolver o notebook após o desligamento?
RESPOSTA: O colaborador deve devolver notebook, monitor, cadeira e crachá em até 5 dias úteis após o último dia de trabalho. A devolução é agendada com o time de TI.
FONTE: POL-008 | Política de Desligamento | Seção: Devolução de equipamentos
SCORE: 0.39
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Em quantos dias devo devolver o notebook após o desligamento?
RESPOSTA: O colaborador deve devolver o notebook em até 5 dias úteis após o último dia de trabalho.
FONTE: POL-008 | Política de Desligamento | Seção: Devolução de equipamentos
SCORE: 0.39
STATUS: encontrado
```

#### P08

Extrativa:

```
PERGUNTA: Posso colocar dados de clientes em uma ferramenta de inteligência artificial externa?
RESPOSTA: É proibido inserir dados de clientes, dados pessoais ou código-fonte proprietário em ferramentas de inteligência artificial externas sem aprovação prévia da área de Segurança da Informação. O pedido de aprovação é feito por chamado no portal de TI.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Uso de ferramentas de inteligência artificial externas
SCORE: 0.47
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Posso colocar dados de clientes em uma ferramenta de inteligência artificial externa?
RESPOSTA: Não é permitido colocar dados de clientes em uma ferramenta de inteligência artificial externa sem aprovação prévia da área de Segurança da Informação.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Uso de ferramentas de inteligência artificial externas
SCORE: 0.47
STATUS: encontrado
```

#### P09

Extrativa:

```
PERGUNTA: Qual é o orçamento anual de treinamento por colaborador?
RESPOSTA: Cada colaborador tem um orçamento anual de 2000 reais para treinamentos. O saldo não utilizado não é transferido para o ano seguinte.
FONTE: POL-010 | Política de Treinamento e Desenvolvimento | Seção: Orçamento
SCORE: 0.32
STATUS: encontrado
```

Gerada:

```
PERGUNTA: Qual é o orçamento anual de treinamento por colaborador?
RESPOSTA: O orçamento anual de treinamento por colaborador é de 2000 reais. O saldo não utilizado não é transferido para o ano seguinte.
FONTE: POL-010 | Política de Treinamento e Desenvolvimento | Seção: Orçamento
SCORE: 0.32
STATUS: encontrado
```

#### P10

Extrativa:

```
PERGUNTA: Qual é a política de estacionamento da empresa?
RESPOSTA: Não encontrei essa informação nas políticas vigentes. Procure a área de Pessoas e Cultura.
FONTE: nenhuma
SCORE: 0.27
STATUS: nao_encontrado
```

Gerada:

```
PERGUNTA: Qual é a política de estacionamento da empresa?
RESPOSTA: Não encontrei essa informação nas políticas vigentes. Procure a área de Pessoas e Cultura.
FONTE: nenhuma
SCORE: 0.27
STATUS: nao_encontrado
```

## Parte 5: custo e operação

Premissas mensais (AWS Pricing Calculator, us-east-1, sem nível gratuito):

- S3 Standard: 1 GB, 1.000 gravações e 10.000 leituras
- Lambda: 1.000 execuções de 300 ms, 128 MB
- Athena: 100 consultas de 10 MB
- Bedrock Nova Micro: 1 pergunta por minuto, 1 hora por dia (cerca de 1.800 por mês), 200 tokens de entrada e 40 de saída

Estimativa: **US$ 0,05 por mês** (S3 0,03; Bedrock 0,02; Lambda e Athena 0,00).

Logs:

- Lambda: CloudWatch, grupo `/aws/lambda/horizonte-ingestao`
- Athena: histórico em "Consultas recentes"; resultados em `refined/athena-results/`
- Assistente e Bedrock: saída salva em `resultado.txt` no CloudShell (log de chamadas do Bedrock não ativado)
- S3: log de acesso não ativado

Recursos removidos: gatilho S3, Lambda horizonte-ingestao, grupo de logs, role horizonte-ingestao-role e política horizonte-ingestao-policy.

Mantidos até a avaliação: bucket e banco `horizonte` no Glue.
