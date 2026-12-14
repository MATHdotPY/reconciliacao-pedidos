"""Roda a reconciliação do começo ao fim.

Para executar: python src/main.py

O script lê os dois arquivos de data/ (sem alterar nada neles) e gera
dois arquivos em output/:
- relatorio_divergencias.csv: os problemas confirmados;
- casos_ambiguos.csv: os casos em que não dá para afirmar que há erro.
"""
import sys
from pathlib import Path

# Permite importar os outros arquivos da pasta src/, de onde quer que o
# script seja chamado.
sys.path.insert(0, str(Path(__file__).parent))
from normalizacao import carregar_origem, carregar_destino
from eventos import deduplicar, ordenar
from estado import estado_atual
from comparacao import comparar

RAIZ = Path(__file__).resolve().parent.parent

# O terminal do Windows nem sempre usa UTF-8, e aí os acentos saem
# quebrados. Essa linha resolve.
sys.stdout.reconfigure(encoding="utf-8")


def main():
    # 1) Ler e padronizar os dois lados.
    origem = carregar_origem(RAIZ / "data" / "pedidos_origem.csv")
    destino = carregar_destino(RAIZ / "data" / "pedidos_destino.csv")

    # 2) Limpar o log, descobrir como cada pedido está hoje e comparar.
    eventos = ordenar(deduplicar(origem))
    estado, empates = estado_atual(eventos)
    divergencias, ambiguos = comparar(estado, empates, destino, eventos)

    # 3) Gravar os dois relatórios, ordenados por tipo para facilitar a leitura.
    pasta_saida = RAIZ / "output"
    pasta_saida.mkdir(exist_ok=True)
    divergencias.sort_values(["tipo_divergencia", "id_pedido"]).to_csv(
        pasta_saida / "relatorio_divergencias.csv", index=False)
    ambiguos.sort_values(["tipo_divergencia", "id_pedido"]).to_csv(
        pasta_saida / "casos_ambiguos.csv", index=False)

    # 4) Calcular o impacto em dinheiro.
    # O faturamento real soma só os pedidos vivos na origem. Quando o valor
    # é desconhecido, conto como zero, por falta de informação melhor.
    # O faturamento do relatório soma tudo o que está no destino, do jeito
    # que a área comercial vê hoje, inclusive as linhas repetidas.
    vivos = estado[estado["vivo"]]
    faturamento_real = vivos["valor_total"].fillna(0).sum()
    faturamento_relatorio = destino["valor_total"].sum()

    # 5) Mostrar um resumo no terminal.
    print(f"Origem: {len(origem)} eventos ({len(eventos)} sem repetição), {len(estado)} pedidos "
          f"({len(vivos)} vivos, {(~estado['vivo']).sum()} excluídos)")
    print(f"Destino: {len(destino)} linhas, {destino['id_pedido'].nunique()} pedidos")
    print(f"\nPedidos com divergência: {divergencias['id_pedido'].nunique()}")
    print(divergencias["tipo_divergencia"].value_counts().to_string())
    print(f"\nCasos ambíguos: {len(ambiguos)}")
    print(ambiguos["tipo_divergencia"].value_counts().to_string())
    print(f"\nFaturamento real: R$ {faturamento_real:,.2f}")
    print(f"Faturamento no relatório: R$ {faturamento_relatorio:,.2f}")
    print(f"Diferença: R$ {faturamento_relatorio - faturamento_real:+,.2f}")


if __name__ == "__main__":
    main()
