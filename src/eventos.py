"""Limpeza do log: tira os eventos repetidos e coloca tudo em ordem.

A fila que trouxe os eventos pode entregar o mesmo evento mais de uma vez,
e eles chegaram fora de ordem. Antes de descobrir como cada pedido está
hoje, preciso resolver essas duas coisas.
"""
import duckdb

# Esta ordem só serve para um caso raro: quando um pedido tem dois eventos
# diferentes no mesmo instante (10054, 10105 e 10149).
#
# Importante: isto não é uma regra de negócio. Eu até pensei em usar o
# "ciclo de vida" do pedido, mas os dados não seguem um: 39 pedidos têm
# CANCELADO e depois outro status. Então não existe um desempate confiável.
# A ordem fica aqui só para o resultado ser sempre o mesmo a cada execução.
# Por isso, na comparação, esses empates vão para os casos ambíguos.
ORDEM_STATUS = {"NOVO": 0, "PAGO": 1, "ENVIADO": 2, "ENTREGUE": 3, "CANCELADO": 4}


def deduplicar(eventos):
    """Faz cada evento contar uma vez só, mesmo que tenha chegado repetido.

    Só considero repetido o que é idêntico em todas as colunas. Se eu usasse
    só pedido e horário, acabaria apagando os empates, que são eventos
    diferentes no mesmo instante, e não repetições.

    Uma curiosidade do DuckDB: o 'FROM eventos' funciona porque ele encontra
    sozinho a variável Python 'eventos' (uma tabela do pandas) e a consulta
    como se fosse uma tabela do banco.

    Deixo de fora a coluna atualizado_em (o texto original da data), porque
    'momento', já convertido para UTC, guarda a mesma informação.
    """
    return duckdb.sql("""
        SELECT DISTINCT id_pedido, id_cliente, status, valor_total, momento, operacao
        FROM eventos
        ORDER BY id_pedido, momento, status, valor_total, id_cliente, operacao
    """).df()


def ordenar(eventos):
    """Coloca os eventos de cada pedido na ordem em que aconteceram.

    Uso o momento do evento, e não a posição no arquivo: a posição só diz
    a ordem em que os eventos chegaram pela fila, o que não é confiável.

    Quando dois eventos têm o mesmo momento, desempato pela ORDEM_STATUS
    (ver o comentário lá em cima). A operação (I, U ou D) não entra no
    desempate porque, nestes dados, nenhuma exclusão empata com outro evento.
    """
    eventos = eventos.copy()
    eventos["ordem_status"] = eventos["status"].map(ORDEM_STATUS)

    # O kind="stable" garante que, se ainda sobrar empate depois de tudo,
    # a ordem não muda de uma execução para outra.
    return eventos.sort_values(["id_pedido", "momento", "ordem_status"], kind="stable")
