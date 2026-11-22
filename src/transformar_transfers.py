import json
import logging
from datetime import datetime
import pandas as pd
import numpy as np

import config
import limpeza

log = logging.getLogger(__name__)

BRONZE = config.BRONZE_TRANSFERMARKT
PRATA = config.PRATA
PADRAO = config.PADRAO_TRANSFERS

# Mapeamento por club_id do Transfermarkt -> nome canonico no Brasileirao.
# Usar club_id evita colisoes com clubes estrangeiros homonimos (ex.: Santos FC da Costa Rica,
# Atl. Parana da Argentina, Vasco da Gama de Portugal, FK Internacional da Servia) e captura
# automaticamente mudancas de nome do mesmo clube (ex.: Atletico-PR / Athletico-PR, Bragantino / RB Bragantino).
MAPA_CLUBES_TM_ID = {
    2863: "america-mg",
    679: "athletico-pr",
    15172: "atletico-go",
    330: "atletico-mg",
    2035: "avai",
    10010: "bahia",
    537: "botafogo-rj",
    8793: "bragantino",
    2029: "ceara",
    17776: "chapecoense",
    199: "corinthians",
    776: "coritiba",
    7178: "criciuma",
    609: "cruzeiro",
    18545: "csa",
    28022: "cuiaba",
    614: "flamengo",
    2462: "fluminense",
    10870: "fortaleza",
    3197: "goias",
    210: "gremio",
    6600: "internacional",
    10492: "juventude",
    3876: "mirassol",
    1023: "palmeiras",
    309: "parana",
    221: "santos",
    585: "sao paulo",
    8718: "sport",
    978: "vasco",
    2125: "vitoria",
}

def carregar():
    """Busca o arquivo CSV mais recente na camada Bronze e carrega em DataFrame."""
    arquivos = sorted(BRONZE.glob(PADRAO))
    if not arquivos:
        raise FileNotFoundError(f"Nada encontrado em {BRONZE}")
    
    caminho = arquivos[-1]
    df = pd.read_csv(caminho)
    log.info("Lido: %s %s", caminho.name, df.shape)
    
    return df, caminho

CHAVE_TRANSFERS = ["player_id", "transfer_date", "from_club_id", "to_club_id"]

def conferir_chave(df, chave=CHAVE_TRANSFERS):
    """Verifica e remove duplicatas com base na chave composta da tabela de transferencias."""
    repetidas = int(df.duplicated(subset=chave).sum())
    if repetidas:
        log.warning("Chaves repetidas em %s: %d", chave, repetidas)
    else:
        log.info("Chaves repetidas em %s: 0", chave)
    return df.drop_duplicates(subset=chave).copy()

def remover_colunas_inuteis(df):
    """Remove a coluna de temporada europeia."""
    # Lista de colunas descartáveis
    colunas_para_cair = ["transfer_season"]
    df = df.drop(columns=colunas_para_cair, errors="ignore")
    
    return df

def filtrar_e_formatar_datas(df, ano_minimo=config.ANO_MINIMO, ano_maximo=config.ANO_MAXIMO):
    """Garante o tipo datetime para datas, cria atributo de ano civil e filtra registros fora da janela."""
    df["transfer_date"] = pd.to_datetime(df["transfer_date"], errors="coerce")
    
    # Criacao de atributo derivado: ano civil da transferencia
    df["transfer_year"] = df["transfer_date"].dt.year.astype("Int64")
    
    # Aplicacao do filtro de dominio temporal
    valido = (df["transfer_year"] >= ano_minimo) & (df["transfer_year"] <= ano_maximo)
    df_filtrado = df[valido].copy()

    removidos = int((~valido).sum())
    log.info("Registros fora da faixa %d-%d removidos: %d", ano_minimo, ano_maximo, removidos)
    
    return df_filtrado

def padronizar_nomes_clubes(df):
    """Mapeia os clubes brasileiros da Serie A por club_id para o nome canonico do Brasileirao."""
    df["to_club_name_padrao"] = df["to_club_id"].map(MAPA_CLUBES_TM_ID)
    df["from_club_name_padrao"] = df["from_club_id"].map(MAPA_CLUBES_TM_ID)

    return df

def converter_moeda_texto(valor):
    """Extrai valores numericos de strings monetarias ou converte transferencias gratuitas para 0.0."""
    if pd.isna(valor):
        return np.nan
        
    valor_str = str(valor).strip().lower()
    
    # Regra de negocio: termos que indicam ausencia de custo direto de transferencia
    # Checamos "-" e "?" por igualdade exata para nao mascarar valores numericos negativos (ex.: "-500000")
    if valor_str in {"-", "?"} or any(palavra in valor_str for palavra in ["free", "loan", "draft"]):
        return 0.0
        
    # Remocao de caracteres de moeda
    valor_str = valor_str.replace("€", "").replace("£", "")
    
    # Conversao de sufixos de milhar e milhao para notacao cientifica/float
    try:
        if "m" in valor_str:
            return float(valor_str.replace("m", "")) * 1_000_000
        elif "k" in valor_str or "th" in valor_str:
            return float(valor_str.replace("k", "").replace("th", "")) * 1_000
        else:
            return float(valor_str)
    except ValueError:
        return np.nan

def tratar_valores_financeiros(df):
    """Aplica a funcao de conversao monetaria nas colunas financeiras do DataFrame."""
    colunas_financeiras = ["transfer_fee", "market_value_in_eur"]
    
    for col in colunas_financeiras:
        df[col + "_num"] = df[col].apply(converter_moeda_texto)
    
    log.info("Ausentes reais em taxa de transferencia apos conversao: %d", df["transfer_fee_num"].isna().sum())
    
    return df

def remover_erros_financeiros(df, teto_mundial=config.TETO_MUNDIAL_EUR):
    """Remove registros com valores financeiros fisicamente impossíveis (negativos ou irreais)."""
    # A linha é válida se os valores forem nulos (desconhecidos) OU estiverem entre zero e o teto máximo
    valido_fee = df["transfer_fee_num"].isna() | df["transfer_fee_num"].between(0.0, teto_mundial)
    valido_mv = df["market_value_in_eur_num"].isna() | df["market_value_in_eur_num"].between(0.0, teto_mundial)
    valido = valido_fee & valido_mv
    
    df_filtrado = df[valido].copy()
    
    removidos = int((~valido).sum())
    if removidos:
        log.warning("Erros financeiros comprovados removidos (fora da faixa 0 - %.1f): %d", teto_mundial, removidos)
    else:
        log.info("Erros financeiros comprovados removidos (fora da faixa 0 - %.1f): 0", teto_mundial)
    
    return df_filtrado

def salvar(df):
    """Grava o DataFrame tratado na camada Prata utilizando o formato Parquet."""
    PRATA.mkdir(parents=True, exist_ok=True)
    destino = PRATA / "transfers.parquet"
    df.to_parquet(destino, index=False)
    
    log.info("Salvo em: %s %s", destino, df.shape)
    return destino

def registrar(origem, destino, antes, depois, decisoes):
    """Registra as operacoes realizadas no arquivo de log de proveniencia em JSONL."""
    info = {
        "origem": origem.name,
        "arquivo_prata": destino.name,
        "linhas_antes": antes,
        "linhas_depois": depois,
        "decisoes": decisoes,
        "transformado_em": datetime.now().isoformat(timespec="seconds"),
    }
    
    caminho = PRATA / "proveniencia.jsonl"
    with caminho.open("a", encoding="utf-8") as f:
        f.write(json.dumps(info, ensure_ascii=False) + "\n")

def main():
    # Execucao sequencial do pipeline de transformacao
    df, origem = carregar()
    antes = len(df)
    
    df = limpeza.tirar_espacos(df)
    df = remover_colunas_inuteis(df)
    df = filtrar_e_formatar_datas(df, ano_minimo=config.ANO_MINIMO, ano_maximo=config.ANO_MAXIMO)
    df = conferir_chave(df)
    df = padronizar_nomes_clubes(df)
    df = tratar_valores_financeiros(df)
    df = remover_erros_financeiros(df)
    
    destino = salvar(df)
    
    # Documentacao de metadados das alteracoes estruturais
    registrar(origem, destino, antes, len(df), [
        "espacos vazios removidos das extremidades das strings",
        "coluna transfer_season europeia descartada",
        "criacao de transfer_year e recorte temporal para 2018-2025 (alinhado ao Brasileirao e sem datas futuras de 2026)",
        "conferencia de unicidade da chave composta (player_id, transfer_date, from_club_id, to_club_id)",
        "padronizacao de clubes brasileiros por club_id para evitar colisoes com homonimos estrangeiros",
        "extracao de valores financeiros de texto para float64 (cost-free tipado como 0.0)",
        "remocao de erros financeiros comprovados (valores negativos ou acima do teto mundial)"
    ])

if __name__ == "__main__":
    config.configurar_log()
    main()