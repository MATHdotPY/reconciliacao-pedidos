# Resumo: relatório de pedidos x sistema

**Tamanho do problema.** O sistema registrou 150 pedidos: 133 ativos e 17 excluídos. **24 deles (16%) estão errados no relatório.** Outros 13 casos são duvidosos e ficaram fora dessa conta (ver o fim desta página).

| Problema | Pedidos |
|---|---|
| Relatório parado numa versão antiga do pedido (status ou valor de antes) | 6 |
| Pedido excluído no sistema que continua no relatório | 5 |
| Pedido ativo que não aparece no relatório | 5 |
| Pedido repetido no relatório (em 3 deles, as duas linhas têm status diferentes) | 4 |
| Pedido atribuído ao cliente errado | 3 |
| Valor diferente (3 centavos) | 1 |

**Impacto em dinheiro.** O faturamento real é **R$ 290.549,49**. O relatório mostra **R$ 308.232,91**, ou seja, **R$ 17.683,42 a mais (6%)**. De onde vem a diferença:

| Causa | Efeito no relatório |
|---|---|
| Pedidos excluídos que continuam somando | + R$ 16.270,76 |
| Pedidos repetidos, somados duas vezes | + R$ 12.166,63 |
| Pedidos ativos que não aparecem | − R$ 11.173,64 |
| Versões antigas de pedidos, centavos e casos duvidosos | + R$ 419,67 |

Os erros se compensam em parte: o relatório soma R$ 28,4 mil a mais e deixa R$ 11,2 mil de fora.

**O que eu resolveria primeiro.** Os pedidos excluídos e os repetidos, que juntos inflam o faturamento em R$ 28,4 mil. A causa das exclusões está clara: nos 5 casos, o relatório recebeu todas as mudanças do pedido, menos a exclusão. Ou seja, o processo que alimenta o relatório simplesmente não apaga pedidos. Os repetidos indicam que o mesmo processo às vezes cria uma linha nova em vez de atualizar a existente. Corrigir esses dois pontos resolve a maior parte do erro em dinheiro. Em seguida, os pedidos que não aparecem e os que estão em versão antiga, que indicam atualizações perdidas no caminho.

**Casos duvidosos (13).** Em nenhum deles é possível afirmar que o relatório está errado sem confirmar com a área responsável:
- 3 pedidos sem valor no sistema, que o relatório mostra como R$ 0,00;
- 3 diferenças de 1 centavo, que podem ser arredondamento;
- 3 pedidos que o sistema registrou de duas formas no mesmo minuto;
- 4 pedidos com dados corretos, mas com a data da última atualização diferente.
