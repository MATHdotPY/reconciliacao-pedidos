# Reconciliação de pedidos: origem x destino

> Em andamento.

O time comercial reclamou que o relatório de pedidos não bate com o sistema.
O objetivo é descobrir o tamanho do problema e quais pedidos estão afetados.

## Dados recebidos

- `data/pedidos_origem.csv`: log de eventos do sistema transacional (criação, alteração e exclusão de pedidos). Os eventos chegaram fora de ordem e podem estar repetidos.
- `data/pedidos_destino.csv`: tabela analítica usada nos relatórios. Deveria conter o estado atual de cada pedido da origem.

Os arquivos em `data/` são mantidos exatamente como recebidos.

## Plano

1. [x] Explorar os dados e mapear os problemas de qualidade.
2. [ ] Reconstruir, a partir do log, o estado atual de cada pedido.
3. [ ] Comparar com o destino e classificar as divergências.
4. [ ] Documentar decisões, premissas e limitações.

## Como rodar a exploração

Requer Python 3.10 ou superior.

```
pip install -r requirements.txt
python src/explorar.py
```

As consultas estão em `sql/00_exploracao.sql` e também rodam no PostgreSQL,
com os CSVs carregados nas tabelas `pedidos_origem` e `pedidos_destino`.
