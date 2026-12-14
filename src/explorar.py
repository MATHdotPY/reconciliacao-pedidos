"""Roda as consultas de exploração direto sobre os arquivos CSV.

Para executar: python src/explorar.py

As consultas ficam em sql/00_exploracao.sql. Escrevi esse arquivo para
funcionar tanto aqui, com o DuckDB, quanto no PostgreSQL. Este script
só prepara os dados e mostra o resultado de cada consulta.
"""
import re
import sys
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_SQL = RAIZ / "sql" / "00_exploracao.sql"

# O terminal do Windows nem sempre usa UTF-8, e aí os acentos saem
# quebrados. Essa linha resolve.
sys.stdout.reconfigure(encoding="utf-8")


def preparar_banco():
    """Cria um banco temporário, em memória, com os dois CSVs como tabelas.

    Dou às tabelas os mesmos nomes que usei no PostgreSQL (pedidos_origem
    e pedidos_destino), para o mesmo SQL rodar nos dois lugares.

    Leio todas as colunas como texto de propósito: na exploração, quero
    ver o dado exatamente como veio. Se o banco convertesse sozinho, um
    status ' PAGO' com espaço, por exemplo, poderia passar despercebido.
    """
    banco = duckdb.connect()
    banco.execute("SET TimeZone = 'UTC'")
    for nome in ("pedidos_origem", "pedidos_destino"):
        caminho = (RAIZ / "data" / f"{nome}.csv").as_posix()
        banco.execute(
            f"CREATE VIEW {nome} AS "
            f"SELECT * FROM read_csv('{caminho}', all_varchar = true)"
        )
    return banco


def separar_consultas(texto_sql):
    """Quebra o arquivo SQL em consultas separadas.

    Cada consulta termina com ';'. Para o título, uso o comentário numerado
    que vem antes dela (por exemplo, '-- 1. Volume: ...'), assim a saída
    no terminal fica fácil de acompanhar.
    """
    consultas = []
    for bloco in texto_sql.split(";"):
        linhas = bloco.strip().splitlines()
        titulos = [
            linha.lstrip("- ").strip()
            for linha in linhas
            if re.match(r"\s*--\s*\d+\.", linha)
        ]
        codigo = [linha for linha in linhas if linha.strip() and not linha.lstrip().startswith("--")]
        if codigo:
            titulo = titulos[0] if titulos else "Consulta"
            consultas.append((titulo, "\n".join(codigo)))
    return consultas


def main():
    banco = preparar_banco()
    texto_sql = ARQUIVO_SQL.read_text(encoding="utf-8")
    for titulo, consulta in separar_consultas(texto_sql):
        print(f"\n{titulo}")
        banco.sql(consulta).show(max_rows=30)


if __name__ == "__main__":
    main()
