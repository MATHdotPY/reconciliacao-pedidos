# Reconciliação de pedidos: origem x destino

O time comercial reclamou que o relatório de pedidos não bate com o sistema.
Este projeto reconstrói, a partir do log de eventos, o estado atual real de cada
pedido, compara com a tabela analítica e gera um relatório de divergências.

**Resultado:** 24 dos 150 pedidos estão errados no relatório, que mostra
R$ 17.683,42 a mais do que o faturamento real. Outros 13 casos não têm resposta
única e estão separados. Os detalhes estão no `RESUMO.md` e no `DECISOES.md`.

## Dados recebidos

- `data/pedidos_origem.csv`: log de eventos do sistema transacional (criação, alteração e exclusão de pedidos). Os eventos chegaram fora de ordem e podem estar repetidos.
- `data/pedidos_destino.csv`: tabela analítica usada nos relatórios. Deveria conter o estado atual de cada pedido da origem.

Os arquivos em `data/` são mantidos exatamente como recebidos.

## Como rodar

Requer Python 3.10 ou superior.

```
pip install -r requirements.txt
python src/explorar.py   # exploração dos dados (opcional)
python src/main.py       # reconciliação completa
```

## Entregáveis

| Arquivo | O que é |
|---|---|
| `output/relatorio_divergencias.csv` | Divergências confirmadas, uma linha por problema |
| `output/casos_ambiguos.csv` | Casos sem resposta única, fora da contagem oficial |
| `RESUMO.md` | Resultado para a área comercial |
| `DECISOES.md` | Decisões, casos ambíguos, premissas, limitações e uso de IA |

## Estrutura

```
data/                     arquivos recebidos
sql/00_exploracao.sql     consultas de exploração (DuckDB ou PostgreSQL)
src/explorar.py           roda a exploração
src/normalizacao.py       leitura e padronização (fuso, status, tipos)
src/eventos.py            remove eventos repetidos e ordena
src/estado.py             estado atual de cada pedido
src/comparacao.py         compara com o destino e classifica as divergências
src/main.py               executa tudo e grava os relatórios
output/                   relatórios gerados
```

## Como o processo funciona

1. **Padronização**: datas convertidas para UTC e status sem espaços e em maiúsculas, nos dois lados.
2. **Limpeza do log**: eventos repetidos pela fila contam uma vez só; os eventos são ordenados pelo momento em que aconteceram, não pela ordem do arquivo.
3. **Estado atual**: para cada pedido, vale o evento mais recente. Se for uma exclusão, o pedido não deveria estar no destino.
4. **Comparação**: cada pedido é classificado como divergente, ambíguo ou correto. Os ambíguos ficam num arquivo separado para não gerar falsos positivos.
