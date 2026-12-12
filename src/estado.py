"""Reconstrução do estado atual de cada pedido a partir do log.

O log guarda a história do pedido, não a foto de agora. Para saber como
o pedido está hoje, basta olhar o que aconteceu por último com ele.
"""
import pandas as pd


def estado_atual(eventos_ordenados):
    """Devolve duas tabelas: o estado atual de cada pedido e os empates.

    Para cada pedido, fico com o evento mais recente. Se esse evento é uma
    exclusão (D), marco o pedido como não vivo: ele existiu, mas foi apagado.

    Um caso que merece atenção: alguns pedidos foram excluídos e, depois,
    criados de novo com o mesmo número (10011, 10029 e 10126). Como o evento
    mais recente deles é a nova criação, considero o pedido vivo, com os
    dados novos.

    Os empates são os pedidos em que o último momento tem dois ou mais
    eventos diferentes, e eu não tenho como saber qual veio por último.
    Guardo os candidatos (status e valor de cada um) para a comparação
    decidir o que fazer com eles.
    """
    linhas_estado = []
    linhas_empate = []

    for id_pedido, eventos_do_pedido in eventos_ordenados.groupby("id_pedido"):
        momento_mais_recente = eventos_do_pedido["momento"].max()
        eventos_mais_recentes = eventos_do_pedido[eventos_do_pedido["momento"] == momento_mais_recente]

        # Quase sempre só tem um evento aqui. Quando tem mais de um (empate),
        # pego o último da lista, que segue a ordem definida em eventos.ordenar.
        # Não é uma escolha "certa", só uma escolha fixa, para o resultado
        # não mudar de uma execução para outra.
        escolhido = eventos_mais_recentes.iloc[-1]

        linhas_estado.append({
            "id_pedido": id_pedido,
            "id_cliente": escolhido["id_cliente"],
            "status": escolhido["status"],
            "valor_total": escolhido["valor_total"],
            "momento": momento_mais_recente,
            "vivo": escolhido["operacao"] != "D",
        })

        if len(eventos_mais_recentes) > 1:
            linhas_empate.append({
                "id_pedido": id_pedido,
                "candidatos": list(zip(eventos_mais_recentes["status"], eventos_mais_recentes["valor_total"])),
            })

    estado = pd.DataFrame(linhas_estado).set_index("id_pedido")

    # Passo as colunas explicitamente para a tabela ter o formato certo
    # mesmo quando não existe nenhum empate.
    empates = pd.DataFrame(linhas_empate, columns=["id_pedido", "candidatos"])

    return estado, empates
