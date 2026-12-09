-- Exploração dos dados recebidos
-- Objetivo: mapear os problemas de qualidade ANTES de escrever a solução.
--
-- Tabelas esperadas: pedidos_origem e pedidos_destino, de preferência
-- com todas as colunas como texto, para ver o dado exatamente como veio.

-- 1. Volume: a origem é um histórico (várias linhas por pedido).
SELECT 'origem' AS arquivo, COUNT(*) AS linhas, COUNT(DISTINCT id_pedido) AS pedidos
FROM pedidos_origem
UNION ALL
SELECT 'destino', COUNT(*), COUNT(DISTINCT id_pedido)
FROM pedidos_destino;


-- 2. Operações registradas no log (I = criação, U = alteração, D = exclusão)
SELECT operacao, COUNT(*) AS eventos
FROM pedidos_origem
GROUP BY operacao
ORDER BY operacao;


-- 3. Formato da data: a origem tem fuso (-03:00), o destino não
(SELECT 'origem' AS arquivo, CAST(atualizado_em AS VARCHAR) AS exemplo FROM pedidos_origem LIMIT 1)
UNION ALL
(SELECT 'destino', CAST(atualizado_em AS VARCHAR) FROM pedidos_destino LIMIT 1);


-- 4. Grafias de status. Os colchetes deixam espaços visíveis
SELECT 'origem' AS arquivo, '[' || status || ']' AS status_bruto, COUNT(*) AS qtd
FROM pedidos_origem
GROUP BY status
UNION ALL
SELECT 'destino', '[' || status || ']', COUNT(*)
FROM pedidos_destino
GROUP BY status
ORDER BY arquivo, status_bruto;


-- 5. Eventos entregues mais de uma vez pela fila (linhas idênticas)
SELECT COUNT(*) AS eventos_repetidos
FROM (
    SELECT id_pedido, id_cliente, status, valor_total, atualizado_em, operacao
    FROM pedidos_origem
    GROUP BY id_pedido, id_cliente, status, valor_total, atualizado_em, operacao
    HAVING COUNT(*) > 1
) repetidos;


-- 6. Pedidos que aparecem mais de uma vez no destino.
SELECT id_pedido, COUNT(*) AS linhas, STRING_AGG(TRIM(status), ' / ') AS status
FROM pedidos_destino
GROUP BY id_pedido
HAVING COUNT(*) > 1
ORDER BY id_pedido;


-- 7. Pedidos sem evento de criação: a captura começou depois do sistema
SELECT id_pedido
FROM pedidos_origem
GROUP BY id_pedido
HAVING COUNT(*) FILTER (WHERE operacao = 'I') = 0
ORDER BY id_pedido;


-- 8. Pedidos excluídos e depois recriados.
--    O DISTINCT é necessário: sem ele, um evento I repetido pela fila
--    (caso do 10061) parece uma recriação
SELECT id_pedido,
       COUNT(*) FILTER (WHERE operacao = 'I') AS criacoes,
       COUNT(*) FILTER (WHERE operacao = 'D') AS exclusoes
FROM (SELECT DISTINCT * FROM pedidos_origem) eventos
GROUP BY id_pedido
HAVING COUNT(*) FILTER (WHERE operacao = 'D') > 0
   AND COUNT(*) FILTER (WHERE operacao = 'I') > 1
ORDER BY id_pedido;


-- 9. Valores nulos
SELECT 'origem' AS arquivo, COUNT(*) FILTER (WHERE valor_total IS NULL) AS valor_nulo
FROM pedidos_origem
UNION ALL
SELECT 'destino', COUNT(*) FILTER (WHERE valor_total IS NULL)
FROM pedidos_destino;


-- 10. Eventos diferentes de um mesmo pedido no mesmo instante (empate)
SELECT id_pedido, atualizado_em, COUNT(*) AS eventos
FROM (SELECT DISTINCT * FROM pedidos_origem) eventos
GROUP BY id_pedido, atualizado_em
HAVING COUNT(*) > 1
ORDER BY id_pedido;


-- 11. Pedidos que só existem de um lado
SELECT
    (SELECT COUNT(DISTINCT id_pedido) FROM pedidos_origem
      WHERE id_pedido NOT IN (SELECT id_pedido FROM pedidos_destino)) AS so_na_origem,
    (SELECT COUNT(DISTINCT id_pedido) FROM pedidos_destino
      WHERE id_pedido NOT IN (SELECT id_pedido FROM pedidos_origem)) AS so_no_destino;


-- 12. Teste da premissa de fuso: o destino está gravado em UTC?
--     Converte o último evento da origem para UTC e mede a diferença
--     para o destino. Se a maioria der zero, a premissa se confirma
WITH ultimo AS (
    SELECT id_pedido, MAX(CAST(atualizado_em AS TIMESTAMPTZ)) AS momento
    FROM pedidos_origem
    GROUP BY id_pedido
)
SELECT CAST(d.atualizado_em AS TIMESTAMP) - (u.momento AT TIME ZONE 'UTC') AS diferenca,
       COUNT(*) AS pedidos
FROM ultimo u
JOIN pedidos_destino d ON d.id_pedido = u.id_pedido
GROUP BY 1
ORDER BY pedidos DESC;
-- Premissa confirmada, o destino está em UTC 