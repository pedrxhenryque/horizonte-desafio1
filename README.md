# Desafio 1: do dado ao assistente na nuvem

Pipeline sem servidor na AWS (us-east-1) para as políticas da Horizonte Tech (empresa fictícia, dados sintéticos).

`S3 raw -> Lambda (registro) | script -> S3 trusted (Parquet) -> Glue/Athena | assistente -> Bedrock`

## Estrutura

- `saidas.md`: evidências por Parte
- `reflexao.md`: reflexão
- `infra/`: política IAM e gatilho
- `src/`: Lambda, geração das tabelas, qualidade e assistente
- `sql/`: tabelas e consultas do Athena

Para rodar os scripts: CloudShell, `pip install pandas pyarrow scikit-learn`. O assistente lê o corpus do bucket e o `perguntas_gabarito.csv` (dos insumos) da pasta local.

## Decisões e trade-offs

| Decisão                              | Ganho                                         | Perda                                                          |
| ------------------------------------ | --------------------------------------------- | -------------------------------------------------------------- |
| Tabelas criadas por DDL, sem crawler | Sem cobrança por execução e schema controlado | Colunas e partições novas exigem ajuste manual                 |
| Partição por status                  | Busca de revogadas lê 86% menos               | Quase sem ganho ao filtrar vigentes, com só 46 linhas          |
| Nova Micro                           | Menor custo                                   | Respostas mais curtas, que às vezes omitem detalhes            |
| Scripts no CloudShell                | Sem chave de acesso e sem instalar nada       | Execução manual, com o perfil AlunoAdmin e não com role mínima |
| Role própria para a Lambda           | Menor privilégio, testado                     | Mais passos que usar a role automática                         |

## Custo estimado

US$ 0,05 por mês (premissas em `saidas.md`).

## Como usei IA

Ferramenta: Claude.

Utilizei o Claude como apoio para entender e utilizar corretamente algumas ferramentas e serviços da AWS, esclarecer dúvidas ao longo do desenvolvimento e obter dicas sobre como estruturar e organizar corretamente a documentação do projeto. Sempre que solicitava ajuda relacionada à AWS, também pedia que a IA fornecesse os links das fontes utilizadas, dando preferência à documentação oficial da AWS, para que pudesse consultar e conferir as informações. Também utilizei a IA para revisar e organizar códigos que eu já havia escrito, buscando aplicar boas práticas de Clean Code, melhorar a legibilidade e manter a estrutura e a lógica que havia idealizado. Durante todo o processo, procurei evitar ao máximo compartilhar qualquer conteúdo sensível ou informações que pudessem conter dados pessoais ou confidenciais.

Validação dos resultados: conferi as sugestões da IA analisando o código, executando as alterações e verificando se mantinham o funcionamento esperado do projeto. Também consultei as fontes fornecidas, especialmente a documentação oficial da AWS, para validar as orientações recebidas.

Sugestões aceitas: correções e melhorias no meu próprio código, principalmente relacionadas à organização, legibilidade e aplicação de Clean Code, além das orientações para organização da documentação.

Sugestões recusadas: códigos completamente diferentes daqueles que eu havia idealizado, pois preferi manter minha abordagem original e aprimorá-la, em vez de substituir a implementação por outra solução.

**Sugestão aceita:** criar as tabelas por DDL no Athena em vez de crawler, porque o crawler é cobrado a cada execução.

**Sugestão rejeitada:** os comentários de separação no código do assistente. Pedi para retirar porque só repetiam o que os nomes das funções já diziam.
