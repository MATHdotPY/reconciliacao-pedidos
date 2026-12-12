"""Etapa 2: remove eventos repetidos e ordena pelo momento real."""
import duckdb

# Ordem usada só para desempatar eventos diferentes de um mesmo pedido
# gravados no mesmo instante (10054, 10105 e 10149).
# ATENÇÃO: não é uma regra de negócio. Os dados não seguem um ciclo de vida
# (39 pedidos têm CANCELADO seguido de outro status), então nenhum desempate
# é confiável. Ele existe só para o resultado ser sempre o mesmo a cada
# execução; por isso, empates em que o destino bate com qualquer candidato
# vão para os casos ambíguos (ver comparacao.py).
ORDEM_STATUS = {"NOVO": 0, "PAGO": 1, "ENVIADO": 2, "ENTREGUE": 3, "CANCELADO": 4}


def deduplicar(eventos):
    """Evento entregue duas vezes pela fila (mesmo conteúdo) conta uma vez só.

    'FROM eventos' funciona porque o DuckDB encontra a variável Python
    'eventos' (um DataFrame do pandas) e a lê como se fosse uma tabela.
    A coluna atualizado_em (texto original) fica de fora: 'momento', já
    convertido para UTC, carrega a mesma informação.
    """
    return duckdb.sql("""
        SELECT DISTINCT id_pedido, id_cliente, status, valor_total, momento, operacao
        FROM eventos
        ORDER BY id_pedido, momento, status, valor_total, id_cliente, operacao
    """).df()


def ordenar(eventos):
    """Ordena pelo momento real do evento, NUNCA pela posição no arquivo
    (os eventos chegaram fora de ordem).

    Desempate no mesmo instante: ORDEM_STATUS (critério arbitrário, mas
    fixo; ver o comentário acima dela). A operação (I/U/D) não entra no
    desempate: nestes dados não há exclusão empatada com outro evento.
    """
    eventos = eventos.copy()
    eventos["ordem_status"] = eventos["status"].map(ORDEM_STATUS)
    return eventos.sort_values(["id_pedido", "momento", "ordem_status"], kind="stable")
