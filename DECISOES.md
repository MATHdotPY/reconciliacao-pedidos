# Decisões

## Como o problema foi abordado

1. **Explorar antes de resolver** (`sql/00_exploracao.sql`): 12 consultas para mapear os problemas de qualidade dos dois arquivos.
2. **Padronizar** (`src/normalizacao.py`): fuso horário, grafia de status e tipos.
3. **Limpar e ordenar o log** (`src/eventos.py`): remover eventos repetidos e ordenar pelo momento real.
4. **Reconstruir o estado atual** (`src/estado.py`): o evento mais recente de cada pedido.
5. **Comparar e classificar** (`src/comparacao.py`): separar divergências confirmadas de casos sem resposta única.

## Decisões tomadas

1. **O estado atual é o evento mais recente, não o último do arquivo.** Os eventos chegaram fora de ordem; a posição no arquivo não diz nada sobre quando aconteceram.

2. **Fuso horário.** A origem grava `-03:00` e o destino não grava fuso. Converti a origem para UTC e assumi o destino em UTC. Não deixei isso só como suposição: a consulta 12 da exploração mostra que, com essa conversão, 122 das 137 linhas do destino batem no minuto exato. Sem a conversão, quase todos os pedidos divergiriam em 3 horas. Descartado: comparar o texto da data como veio.

3. **Status com grafias diferentes no destino** (`' PAGO'`, `'ENVIADO '`, `'pago'`). Padronizo (sem espaços nas pontas, em maiúsculas) antes de comparar. É diferença de formato, não de informação, e não entra no relatório.

4. **Eventos repetidos na origem** (5). Conto uma vez só, porque o enunciado avisa que a fila pode entregar o mesmo evento mais de uma vez. Isso precisa vir **antes** de qualquer contagem: o pedido 10061 tem o mesmo evento de criação entregue duas vezes e, sem remover a repetição, pareceria um pedido excluído e recriado.
   - **A chave da repetição é a linha inteira.** Só considero repetido o evento idêntico em todas as colunas. Descartado: usar só pedido + horário como chave, porque isso apagaria os empates (10054, 10105 e 10149), que são eventos diferentes no mesmo instante. Seria esconder um conflito, não remover uma repetição.
   - **Limite:** sem um identificador próprio de cada evento, não dá para distinguir "o mesmo evento entregue duas vezes" de "dois eventos legítimos com conteúdo idêntico". Para o estado atual, as duas situações dão o mesmo resultado, então aqui o risco é nulo. Em produção, eu pediria um ID por evento e deduplicaria por ele.
   - Os arquivos originais nunca são alterados: a limpeza acontece só em memória.

5. **Pedidos sem evento de criação** (10013, 10059, 10081 e 10103). Não são erro: a captura começou depois de o sistema já estar em operação. O estado atual é reconstruído normalmente a partir das alterações. O próprio destino confirma: nos quatro casos, ele bate com o estado reconstruído.

6. **Destino parado numa versão antiga** (`DESTINO_DESATUALIZADO`). Quando o destino é idêntico a um evento anterior da origem, reporto **uma** divergência, e não três (status, valor e data). A causa é uma só: o processo de carga perdeu as últimas atualizações. Isso deixa o relatório mais fácil de usar e aponta a causa, não apenas o sintoma.

7. **Pedido repetido no destino.** Reportado como `DUPLICADO_NO_DESTINO`, ou `DUPLICADO_NO_DESTINO_CONFLITANTE` quando as linhas têm conteúdos diferentes. Para comparar os campos, uso a linha com o mesmo status da origem, para que o mesmo problema não apareça também como "status divergente". Nos três conflitantes (10032, 10079 e 10127), a linha a mais é sempre `NOVO`, com o mesmo valor e a mesma data da linha correta: um padrão, não um acaso.

8. **Valor.** Diferença acima de R$ 0,01 é `VALOR_DIVERGENTE`. Diferença de exatamente R$ 0,01 vai para os casos ambíguos, como provável arredondamento. O limite é uma escolha minha: o pedido 10020 (R$ 0,03) fica como divergência por estar acima dele.

9. **Cliente.** Comparo o cliente do evento mais recente com o do destino. Quando o cliente muda dentro do próprio log (10004, 10114, 10128 e 10027), trato como mudança legítima, e o destino está correto nesses casos.

10. **Relatório oficial separado dos casos duvidosos.** Os casos sem resposta única vão para `output/casos_ambiguos.csv` e não entram na contagem. O enunciado diz que um falso positivo pesa tanto quanto uma omissão, e um relatório em que o negócio não confia é pior do que nenhum.

## Casos sem resposta única

- **Pedido excluído e depois recriado** (10011, 10029 e 10126: um `D` seguido de um novo `I`). Critério: vale o evento mais recente, então o pedido está **ativo**, com os dados da recriação. Descartado: considerar o pedido excluído para sempre. Risco: se o sistema reaproveita o número para um pedido diferente, o "pedido" do destino pode ser outro. A favor do critério: nos três casos, o próprio destino mostra exatamente o estado da recriação.

- **Eventos diferentes no mesmo minuto** (10054, 10105 e 10149). O log não tem um número de sequência para desempatar, e o status não serve como desempate: os dados não seguem um ciclo de vida (ver "Problemas nos dados"). Considerei usar a ordem de chegada no arquivo e descartei, porque o enunciado diz que ela não é confiável. Critério: **nenhum desempate é confiável, então o empate não é tratado como erro.** Se o destino é igual a qualquer um dos candidatos, o caso vai para os ambíguos. O código ainda precisa escolher um candidato para calcular o faturamento; ele usa uma ordem fixa de status só para o resultado ser o mesmo a cada execução. Efeito colateral: no 10054, o faturamento real muda R$ 303,41 conforme o candidato escolhido.

- **Valor vazio na origem** (10064, 10098 e 10119) contra R$ 0,00 no destino. Vazio quer dizer "não sei"; zero quer dizer "vale zero". Não afirmo que há erro. No faturamento real, conto vazio como zero por falta de outra informação, o que pode subestimar o valor real.

- **Diferença de 1 centavo** (10031, 10045 e 10141). Pode ser arredondamento entre sistemas ou erro. Sem a regra de negócio, ficou como ambíguo.

- **Só a data diverge, com o conteúdo igual.** Em 10053, 10060 e 10129, o destino tem uma data **posterior** ao último evento (de 12 a 37 dias, sempre em dias inteiros). Pode ser reprocessamento ou um evento que o log não registrou. No 10023, o destino ficou com a data de um evento **anterior** idêntico ao último. Nos quatro casos, status, valor e cliente estão certos, então o número que o negócio vê está correto. Critério: ambíguo, nas duas direções.

- **Pedido excluído que continua no destino.** Reporto como divergência, assumindo que a exclusão deveria se refletir no relatório. Se a regra de negócio fosse manter pedidos excluídos para histórico, isso deixaria de ser erro. Nos cinco casos (10010, 10024, 10026, 10038 e 10056), o destino é exatamente o último evento antes da exclusão: a carga processou todas as mudanças, menos a exclusão.

## Problemas encontrados no enunciado e nos dados

- **O fuso do destino não está documentado.** A premissa de UTC foi testada nos dados (decisão 2), mas deveria estar escrita na especificação do destino.
- **O destino tem pedidos repetidos**, embora deva ter "exatamente o estado atual de cada pedido". Falta uma chave única em `id_pedido`.
- **O log não tem como desempatar eventos no mesmo instante.** Um número de sequência ou um horário com segundos resolveria os empates.
- **O destino tem datas posteriores ao último evento do log** (10053, 10060 e 10129). Ou o log perdeu eventos, ou o destino grava a data da carga em vez da data do evento. Vale perguntar a quem mantém o processo.
- **Clientes errados com padrão fixo.** Em 10001, 10003 e 10140, o cliente do destino é exatamente o da origem **+ 23**, e esse cliente nunca aparece no histórico desses pedidos (são clientes reais de outros pedidos). Três casos não provam a causa, mas sugerem um erro sistemático de mapeamento de clientes, e não erros soltos.
- **O processo de carga não aplica exclusões.** Nos cinco pedidos excluídos que continuam no destino, o destino parou exatamente no evento anterior à exclusão. É a causa com evidência mais forte do case, e a que mais pesa em dinheiro.
- **As mudanças de status não seguem uma regra.** 39 pedidos têm `CANCELADO` seguido de outro status (por exemplo, 10016: NOVO, CANCELADO, ENTREGUE), 30 voltam a um status anterior, e há 29 mudanças de valor depois de `ENTREGUE` ou `CANCELADO`. Ou o sistema permite qualquer transição, ou o log tem eventos com status errado. Por isso o status não pode ser usado para desempatar eventos.
- **Os pedidos ausentes não são explicados por uma data de corte.** O destino tem dados até 21/07, e o último evento de cada pedido ausente é anterior a isso. Eles realmente se perderam na carga.
- **O enunciado não diz se o número do pedido pode ser reaproveitado** depois de uma exclusão, o que afeta os casos de recriação.

## Premissas

- O destino está em UTC (testado, ver decisão 2).
- A data do destino deveria ser igual à do evento mais recente da origem.
- O faturamento real soma os pedidos ativos da origem (vazio conta como zero). O faturamento do relatório soma todas as linhas do destino, inclusive as repetidas, porque é assim que um relatório somaria.
- Um pedido excluído não deveria aparecer no destino.

## Limitações

- **Volume.** O processamento é em memória, com laços em Python pedido a pedido em `estado.py` e `comparacao.py`. Com 1000 vezes mais dados, isso ficaria lento e poderia não caber na memória. Eu levaria a lógica para SQL num banco ou data warehouse (funções de janela como `ROW_NUMBER() OVER (PARTITION BY id_pedido ORDER BY momento DESC)` no lugar do laço) e processaria de forma incremental, só os pedidos com eventos novos.
- **Tolerância de centavos** fixa, sem validação com a área de negócio.
- **Detecta, mas não prova a causa.** Para alguns problemas há evidência forte (exclusões não aplicadas); para outros, só hipótese (o padrão +23 nos clientes, a linha `NOVO` a mais nas duplicatas). Confirmar exige olhar o código do processo de carga.
- **Sem testes automatizados.** A validação foi feita conferindo casos à mão e checando que a soma do impacto por causa fecha exatamente com a diferença total de faturamento.

## O que eu faria com mais tempo

- **Confirmar as causas com quem mantém a carga.** Principalmente as exclusões não aplicadas e o padrão +23 nos clientes, olhando o código do processo.
- **Validar os casos ambíguos com a área de negócio**: se R$ 0,01 é arredondamento aceitável, o que significa valor vazio e se um número de pedido pode ser reaproveitado.
- **Testes automatizados** para cada regra de classificação, com pequenos conjuntos de dados montados à mão (um pedido excluído, um repetido, um empate...).
- **Levar a lógica para SQL** e rodar de forma incremental, só nos pedidos com eventos novos, pensando no volume de produção.
- **Monitorar a fila**: acompanhar quantos eventos chegam repetidos e quantos pedidos divergem a cada carga, para perceber cedo quando algo piora.

## Uso de IA

Utilizei o **Claude Code** (Anthropic), tanto no aplicativo desktop quanto na extensão do VS Code, como ferramenta de apoio durante o desenvolvimento do case.

**Em quais partes e para quê:**

- **Leitura do enunciado e dos dados:** realizei a leitura e análise dos requisitos, utilizando a ferramenta para revisar interpretações, identificar pontos de atenção e verificar possíveis problemas de qualidade dos dados, como fusos horários, status, duplicidades, exclusões e empates.

- **Exploração em SQL:** montei as queries para explorar os dados e compreender melhor sua estrutura e comportamento. Com a ajuda do Claude, revisei as consultas, aprimorei verificações e analisei possíveis inconsistências. Executei as consultas no PostgreSQL (pgAdmin), conferindo os resultados diretamente no banco de dados.

- **Código em Python:** desenvolvi os módulos responsáveis pelo processamento e pelas regras do projeto. Utilizei o Claude para revisar a lógica das funções, verificar possíveis erros, aprimorar a legibilidade e avaliar a consistência das implementações. Também utilizei a ferramenta para revisar decisões de estrutura, como manter a comparação em Python puro e utilizar SQL na remoção de eventos repetidos.

- **Documentação:** elaborei o conteúdo dos documentos em um arquivo TXT, registrando os resultados, critérios e decisões técnicas do projeto. Posteriormente, utilizei o Claude para estruturar e organizar todo o conteúdo em formato Markdown, preservando as informações e a intenção original do texto.

- **Revisão e validação:** utilizei o Claude Code para revisar o projeto em relação aos requisitos do enunciado, verificar possíveis inconsistências na implementação e investigar falsos positivos nos resultados apresentados.

Utilizei a IA como ferramenta de apoio à produtividade e qualidade técnica, principalmente em revisões, verificações e aprimoramentos. Mantive a responsabilidade sobre as implementações, a execução das consultas, a validação dos resultados e as decisões tomadas ao longo do projeto.