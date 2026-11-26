"""Ponto de entrada unico do pipeline com logging, tratamento de erro e retomada por etapa."""

import logging
from pathlib import Path
import subprocess
import sys
import time

import config

log = logging.getLogger("pipeline")


def etapa_ingestao():
    import ingerir_transfers
    import ingerir_brasileirao

    ingerir_transfers.main()
    ingerir_brasileirao.main()


def etapa_exploracao():
    import explorar

    explorar.main()


def etapa_transformacao():
    import transformar_transfers
    import transformar_brasileirao

    transformar_transfers.main()
    transformar_brasileirao.main()


def etapa_carga():
    import carga

    carga.main()


def etapa_modelagem():
    dbt_venv = Path(sys.executable).parent / "dbt"
    comando_dbt = str(dbt_venv) if dbt_venv.exists() else "dbt"
    subprocess.run(
        [comando_dbt, "run"],
        cwd=config.RAIZ / "ecox14",
        check=True,
    )
    subprocess.run(
        [comando_dbt, "test"],
        cwd=config.RAIZ / "ecox14",
        check=True,
    )


ETAPAS = [
    ("ingestao", etapa_ingestao),
    ("exploracao", etapa_exploracao),
    ("transformacao", etapa_transformacao),
    ("carga", etapa_carga),
    ("modelagem", etapa_modelagem),
]


def executar(nome, funcao):
    log.info("etapa %s: inicio", nome)
    inicio = time.perf_counter()
    try:
        funcao()
    except Exception:
        log.exception("etapa %s falhou", nome)
        raise
    duracao = time.perf_counter() - inicio
    log.info("etapa %s: fim em %.1fs", nome, duracao)


def main(a_partir_de=None):
    config.configurar_log()

    nomes_validos = [nome for nome, _ in ETAPAS]
    if a_partir_de is not None and a_partir_de not in nomes_validos:
        log.error("Etapa invalida '%s'. Opcoes: %s", a_partir_de, ", ".join(nomes_validos))
        sys.exit(1)

    comecou = a_partir_de is None
    for nome, funcao in ETAPAS:
        if nome == a_partir_de:
            comecou = True
        if not comecou or funcao is None:
            log.info("etapa %s: pulada", nome)
            continue
        executar(nome, funcao)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
