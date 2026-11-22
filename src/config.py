"""Configuracoes centrais de caminhos, parametros e logging do pipeline."""

import logging
from pathlib import Path

# Diretorios principais (independentes do diretorio de execucao)
RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
BRONZE = DADOS / "bronze"
BRONZE_BRASILEIRAO = BRONZE / "brasileirao"
BRONZE_TRANSFERMARKT = BRONZE / "transfermarkt"
PRATA = DADOS / "prata"
OURO = DADOS / "ouro"
RELATORIOS = RAIZ / "relatorios"

# Banco analitico da camada Ouro (DuckDB)
BANCO = OURO / "projeto.duckdb"
ARQUIVO_LOG = RAIZ / "pipeline.log"

# Fontes de dados (Kaggle)
DATASET_BRASILEIRAO = "adaoduque/campeonato-brasileiro-de-futebol"
DATASET_TRANSFERMARKT = "davidcariboo/player-scores"

# Padroes de arquivos na camada Bronze
PADRAO_PARTIDAS = "partidas_*.csv"
PADRAO_TRANSFERS = "transfers_*.csv"

# Parametros de recorte e validacao de dominio
ANO_MINIMO = 2018
ANO_MAXIMO = 2025
TETO_GOLS = 15
TETO_MUNDIAL_EUR = 300_000_000.0


def configurar_log(nivel=logging.INFO):
    """Configura o logging para registrar no terminal e em pipeline.log."""
    logging.basicConfig(
        level=nivel,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.FileHandler(ARQUIVO_LOG, encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )
