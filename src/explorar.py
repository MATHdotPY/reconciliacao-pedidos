"""Executa as consultas de exploração (sql/00_exploracao.sql) sobre os CSVs.

Uso: python src/explorar.py
"""
import re
import sys
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_SQL = RAIZ / "sql" / "00_exploracao.sql"

# O terminal do Windows nem sempre usa UTF-8; sem isso, acentos quebram.
sys.stdout.reconfigure(encoding="utf-8")


def preparar_banco():
    """Cria um banco em memória com os CSVs expostos como tabelas.

    Tudo é lido como texto (all_varchar) para que nenhuma conversão
    automática esconda um problema antes de ele ser visto.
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
    """Divide o arquivo em consultas (separadas por ';').

    O título de cada uma é o comentário numerado que a precede,
    por exemplo '-- 1. Volume: ...'.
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
