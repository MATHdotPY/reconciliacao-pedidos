"""Comparação entre o estado real dos pedidos (origem) e o destino.

Aqui é onde a reconciliação acontece de fato. O resultado sai em duas listas:

- divergências: problemas que eu consigo afirmar que existem. Elas vão
  para o relatório oficial;
- ambíguos: casos em que os dados não deixam afirmar que há erro. Ficam
  num arquivo separado, porque o enunciado deixa claro que apontar um
  falso problema é tão ruim quanto deixar de apontar um real.
"""
import pandas as pd

# Uma diferença de até 1 centavo eu trato como arredondamento entre os
# sistemas, e não como erro. Foi uma escolha minha (ver DECISOES.md).
TOLERANCIA_CENTAVOS = 0.01


# ---------------------------------------------------------------------
# Funções de apoio
# ---------------------------------------------------------------------

def nova_linha(id_pedido, tipo, valor_origem, valor_destino, detalhe=""):
    """Monta uma linha do relatório, com as colunas que o case pede
    e mais uma ('detalhe') para explicar cada caso."""
    return {
        "id_pedido": id_pedido,
        "tipo_divergencia": tipo,
        "valor_origem": valor_origem,
        "valor_destino": valor_destino,
        "detalhe": detalhe,
    }


def descrever(registro):
    """Resume um pedido numa frase curta, como 'PAGO | R$ 1500.00 | cliente 510'.

    Uso isso nas colunas valor_origem e valor_destino, para quem abrir
    o relatório entender o caso sem precisar consultar outro arquivo.
    """
    valor = "nulo" if pd.isna(registro["valor_total"]) else f"R$ {registro['valor_total']:.2f}"
    return f"{registro['status']} | {valor} | cliente {registro['id_cliente']}"


def valores_iguais(valor_a, valor_b):
    """Compara dois valores, considerando que dois vazios são iguais.

    Preciso disso porque, no pandas, vazio comparado com vazio dá
    "diferente", o que geraria um falso problema.
    """
    if pd.isna(valor_a) and pd.isna(valor_b):
        return True
    return valor_a == valor_b


def escolher_linha_destino(linhas_destino, status_origem):
    """Escolhe qual linha do destino comparar, quando o pedido aparece repetido.

    A repetição em si já é apontada como problema. Se eu comparasse com a
    linha "errada", o mesmo pedido apareceria de novo como status divergente.
    Então, quando existe uma linha com o mesmo status da origem, uso essa.
    """
    mesma_status = linhas_destino[linhas_destino["status"] == status_origem]
    if len(mesma_status) > 0:
        return mesma_status.iloc[0]
    return linhas_destino.iloc[0]


def destino_e_evento_antigo(linha_destino, eventos_do_pedido, origem):
    """Verifica se o destino ficou "parado no passado".

    Isso acontece quando o destino é idêntico a um evento que aconteceu
    antes do estado atual. Na prática, quer dizer que a carga recebeu
    o pedido, mas perdeu as mudanças que vieram depois.
    """
    anteriores = eventos_do_pedido[eventos_do_pedido["momento"] < origem["momento"]]
    for _, evento in anteriores.iterrows():
        if (evento["momento"] == linha_destino["momento"]
                and evento["status"] == linha_destino["status"]
                and evento["id_cliente"] == linha_destino["id_cliente"]
                and valores_iguais(evento["valor_total"], linha_destino["valor_total"])):
            return True
    return False


# ---------------------------------------------------------------------
# Comparação de um pedido que existe nos dois lados
# ---------------------------------------------------------------------

def comparar_pedido(id_pedido, origem, destino, eventos_do_pedido, candidatos_empate,
                    divergencias, ambiguos):
    """Compara um pedido que está vivo na origem com a linha dele no destino.

    A ordem das verificações importa: primeiro vejo se o caso tem uma
    explicação única (destino desatualizado ou empate). Só se não tiver,
    comparo campo a campo.
    """

    # 1) O destino está parado numa versão antiga do pedido?
    # Se sim, aponto um problema só. Sem isso, o mesmo pedido apareceria
    # três vezes (status, valor e data), quando a causa é uma só.
    if destino_e_evento_antigo(destino, eventos_do_pedido, origem):
        conteudo_igual = (destino["status"] == origem["status"]
                          and destino["id_cliente"] == origem["id_cliente"]
                          and valores_iguais(destino["valor_total"], origem["valor_total"]))
        if conteudo_igual:
            # Caso do 10023: o último evento repetiu os mesmos dados numa
            # data posterior. Status, valor e cliente estão certos; só a
            # data ficou para trás. Para o negócio, nada muda, então não
            # chamo de erro.
            ambiguos.append(nova_linha(
                id_pedido, "DATA_MAIS_ANTIGA_NO_DESTINO", str(origem["momento"]), str(destino["momento"]),
                "conteúdo igual; destino ficou com a data de um evento anterior idêntico"))
            return
        divergencias.append(nova_linha(
            id_pedido, "DESTINO_DESATUALIZADO", descrever(origem), descrever(destino),
            f"destino parou no evento de {destino['momento']}; o último é de {origem['momento']} (UTC)"))
        return

    # 2) O pedido teve dois eventos diferentes no mesmo instante?
    # Nesse caso eu não sei qual é o verdadeiro. Se o destino bate com
    # qualquer um deles, não tenho como dizer que ele está errado.
    if candidatos_empate is not None:
        bate_com_candidato = (destino["status"], destino["valor_total"]) in candidatos_empate
        if (bate_com_candidato
                and destino["id_cliente"] == origem["id_cliente"]
                and destino["momento"] == origem["momento"]):
            ambiguos.append(nova_linha(
                id_pedido, "EMPATE_DE_HORARIO_NA_ORIGEM", str(candidatos_empate), descrever(destino),
                "dois eventos no mesmo instante; destino bate com um deles"))
            return

    # 3) Nenhuma explicação única: comparo campo a campo.
    # Conto quantos problemas o pedido teve, porque isso muda como
    # interpreto uma diferença de data lá embaixo.
    problemas_do_pedido = 0

    if origem["status"] != destino["status"]:
        divergencias.append(nova_linha(id_pedido, "STATUS_DIVERGENTE", origem["status"], destino["status"]))
        problemas_do_pedido += 1

    if origem["id_cliente"] != destino["id_cliente"]:
        divergencias.append(nova_linha(id_pedido, "CLIENTE_DIVERGENTE", origem["id_cliente"], destino["id_cliente"]))
        problemas_do_pedido += 1

    if pd.isna(origem["valor_total"]):
        # A origem não tem o valor desse pedido, e o destino gravou um número
        # (nos três casos, zero). "Não sei" e "zero" não são a mesma coisa,
        # mas também não consigo provar que o zero está errado.
        ambiguos.append(nova_linha(
            id_pedido, "VALOR_NULO_NA_ORIGEM", "nulo", destino["valor_total"],
            "origem sem valor; destino gravou um número"))
    else:
        # Arredondo para centavos antes de comparar, porque contas com
        # decimais no computador às vezes deixam "sobras" minúsculas.
        diferenca = round(destino["valor_total"] - origem["valor_total"], 2)
        if abs(diferenca) > TOLERANCIA_CENTAVOS:
            divergencias.append(nova_linha(
                id_pedido, "VALOR_DIVERGENTE", origem["valor_total"], destino["valor_total"],
                f"diferença de {diferenca:+.2f}"))
            problemas_do_pedido += 1
        elif diferenca != 0:
            ambiguos.append(nova_linha(
                id_pedido, "VALOR_DIFERENCA_DE_CENTAVOS", origem["valor_total"], destino["valor_total"],
                f"diferença de {diferenca:+.2f}; tratado como arredondamento"))

    if origem["momento"] != destino["momento"]:
        if destino["momento"] > origem["momento"] and problemas_do_pedido == 0:
            # Todo o resto bate, só a data do destino é mais nova que o último
            # evento que eu conheço. Pode ser um reprocessamento ou um evento
            # que não chegou ao log. Sem como saber, fica como ambíguo.
            ambiguos.append(nova_linha(
                id_pedido, "DATA_MAIS_RECENTE_NO_DESTINO", str(origem["momento"]), str(destino["momento"]),
                "conteúdo igual; só a data do destino é posterior ao último evento"))
        else:
            divergencias.append(nova_linha(
                id_pedido, "ATUALIZADO_EM_DIVERGENTE", str(origem["momento"]), str(destino["momento"]),
                "horários comparados em UTC"))


# ---------------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------------

def comparar(estado, empates, destino, eventos):
    """Passa por todos os pedidos e devolve duas tabelas: divergências e ambíguos."""
    divergencias = []
    ambiguos = []

    # Organizo os dados por pedido logo no começo, para não precisar
    # procurar nas tabelas inteiras a cada pedido.
    destino_por_pedido = dict(tuple(destino.groupby("id_pedido")))
    eventos_por_pedido = dict(tuple(eventos.groupby("id_pedido")))
    candidatos_por_pedido = {}
    for empate in empates.itertuples():
        candidatos_por_pedido[empate.id_pedido] = empate.candidatos

    # Primeiro olho o destino sozinho: algum pedido aparece mais de uma vez?
    # Isso é grave, porque o pedido entra em dobro no faturamento.
    for id_pedido, linhas in destino_por_pedido.items():
        if len(linhas) > 1:
            linhas_diferentes = linhas.drop_duplicates(["id_cliente", "status", "valor_total", "momento"])
            if len(linhas_diferentes) == 1:
                tipo = "DUPLICADO_NO_DESTINO"
            else:
                tipo = "DUPLICADO_NO_DESTINO_CONFLITANTE"
            divergencias.append(nova_linha(
                id_pedido, tipo, "1 linha", f"{len(linhas)} linhas",
                "status no destino: " + " / ".join(linhas["status"])))

    # Algum pedido no destino que a origem nem conhece?
    # Nestes dados não aparece nenhum, mas a verificação fica aqui para
    # o processo continuar correto com outros arquivos.
    for id_pedido in destino_por_pedido:
        if id_pedido not in estado.index:
            divergencias.append(nova_linha(id_pedido, "EXISTE_SO_NO_DESTINO", "não existe", "presente"))

    # Agora, pedido a pedido da origem.
    for id_pedido, origem in estado.iterrows():
        linhas_destino = destino_por_pedido.get(id_pedido)

        # Pedido excluído: o certo é ele não estar no destino.
        if not origem["vivo"]:
            if linhas_destino is not None:
                divergencias.append(nova_linha(
                    id_pedido, "EXCLUIDO_NA_ORIGEM_PRESENTE_NO_DESTINO",
                    "excluído", descrever(linhas_destino.iloc[0])))
            continue

        # Pedido vivo que nem chegou ao destino.
        if linhas_destino is None:
            divergencias.append(nova_linha(id_pedido, "AUSENTE_NO_DESTINO", descrever(origem), "ausente"))
            continue

        # Está nos dois lados: hora de comparar os detalhes.
        linha_destino = escolher_linha_destino(linhas_destino, origem["status"])
        comparar_pedido(id_pedido, origem, linha_destino, eventos_por_pedido[id_pedido],
                        candidatos_por_pedido.get(id_pedido), divergencias, ambiguos)

    return pd.DataFrame(divergencias), pd.DataFrame(ambiguos)
