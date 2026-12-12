"""Leitura e padronização dos dois arquivos.

Origem e destino foram construídos por equipes diferentes, e isso aparece
nos dados: datas em fusos diferentes, status escritos de jeitos diferentes.
Se eu comparasse tudo do jeito que veio, quase todo pedido ia parecer
errado sem estar. Por isso, antes de qualquer comparação, deixo os dois
lados no mesmo formato.
"""
import pandas as pd


def padronizar_status(coluna):
    """Tira os espaços das pontas e coloca tudo em maiúsculas.

    Assim ' pago ', 'PAGO ' e 'pago' passam a ser todos 'PAGO'.
    """
    return coluna.str.strip().str.upper()


def carregar_origem(caminho):
    """Lê o log de eventos da origem."""
    # Leio tudo como texto primeiro, para o pandas não "adivinhar" tipos
    # e esconder algum problema. As conversões vêm logo abaixo.
    tabela = pd.read_csv(caminho, dtype=str)

    # As datas da origem vêm com o fuso de Brasília (-03:00). Converto
    # para UTC e tiro a informação de fuso, para ficarem no mesmo formato
    # do destino e poderem ser comparadas direto.
    tabela["momento"] = pd.to_datetime(tabela["atualizado_em"], utc=True).dt.tz_localize(None)

    tabela["status"] = padronizar_status(tabela["status"])

    # Quando o valor vem vazio, ele continua vazio (NaN). Não troco por
    # zero, porque "não sei o valor" é diferente de "o valor é zero".
    tabela["valor_total"] = pd.to_numeric(tabela["valor_total"])

    tabela["id_pedido"] = tabela["id_pedido"].astype(int)
    tabela["id_cliente"] = tabela["id_cliente"].astype(int)
    return tabela


def carregar_destino(caminho):
    """Lê a tabela analítica (destino)."""
    tabela = pd.read_csv(caminho, dtype=str)

    # O destino não informa o fuso das datas. Parti do princípio de que
    # está em UTC, e conferi isso nos dados antes de confiar: com a origem
    # convertida para UTC, 122 das 137 linhas batem no minuto exato
    # (consulta 12 de sql/00_exploracao.sql).
    tabela["momento"] = pd.to_datetime(tabela["atualizado_em"])

    # Aqui o status chega bagunçado: ' PAGO', 'ENVIADO ', 'pago'...
    # Depois de padronizar, todos ficam iguais aos da origem.
    tabela["status"] = padronizar_status(tabela["status"])

    tabela["valor_total"] = pd.to_numeric(tabela["valor_total"])
    tabela["id_pedido"] = tabela["id_pedido"].astype(int)
    tabela["id_cliente"] = tabela["id_cliente"].astype(int)
    return tabela
