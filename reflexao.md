# Reflexão

**1. Qual decisão técnica você mudaria se fizesse o desafio de novo? Por quê?**

Eu não criaria os recursos clicando no console. Fiz o bucket, a política, a role, a função e o gatilho na mão, e em um momento a role foi criada sem a política anexada, o que só percebi ao conferir a tela. Se tudo estivesse descrito em um script ou modelo de infraestrutura, eu poderia recriar o ambiente do mesmo jeito e revisar o que seria criado antes de criar.

**2. Em qual pergunta a resposta gerada foi pior que a extrativa? O que explica a diferença?**

Na P04. A resposta gerada informa o prazo de 15 dias corridos, mas deixa de fora que notas enviadas fora do prazo não são reembolsadas, que é a informação com maior consequência para o colaborador. A extrativa copia o trecho inteiro. A explicação provável é que o modelo foi instruído a responder em até duas frases usando o trecho e se limitou ao que a pergunta pedia.

**3. Qual permissão você removeu ou reduziu durante o desafio? O que mudou?**

Não removi nenhuma permissão depois de criada: a política nasceu mínima. A redução foi em relação à role automática que o Lambda criaria: usei uma role própria, com leitura só em raw/, escrita só em refined/ingestao/ e logs só no grupo da função. A role não pode listar o bucket, e o teste retornou AccessDenied, enquanto a ingestão continuou funcionando.
