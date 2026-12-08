"""RF02: monitora a saída de vendas e transfere os JSONs para o estoque."""

import argparse
import logging
import time
from pathlib import Path

INTERVALO_MONITOR = 2


def transferir_pendentes(raiz: Path) -> list[str]:
    """Move os JSONs completos, sem validar ou alterar o conteúdo da venda."""
    integracao = Path(raiz) / "integracao"
    saida = integracao / "saida"
    entrada = integracao / "entrada"
    saida.mkdir(parents=True, exist_ok=True)
    entrada.mkdir(parents=True, exist_ok=True)

    logger = logging.Logger("transferencia")
    handler = logging.FileHandler(integracao / "transferencia.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)
    transferidos = []
    try:
        for arquivo in sorted(saida.glob("*.json")):
            if not arquivo.is_file() or arquivo.is_symlink():
                continue
            destino = entrada / arquivo.name
            try:
                # As pastas ficam no mesmo sistema de arquivos. A renomeação
                # publica o arquivo completo de uma vez.
                if destino.exists() or destino.is_symlink():
                    logger.warning("AGUARDANDO | %s | nome já existe na entrada", arquivo.name)
                    continue
                arquivo.rename(destino)
            except FileNotFoundError:
                # Outro executor pode ter movido o mesmo arquivo.
                continue
            except OSError as erro:
                logger.error("ERRO | %s | %s", arquivo.name, erro)
                continue
            transferidos.append(arquivo.name)
            logger.info("TRANSFERIDO | %s", arquivo.name)
    finally:
        handler.close()
    return transferidos


def main() -> None:
    parser = argparse.ArgumentParser(description="Arvendro - transferência de arquivos")
    parser.add_argument("--dados", type=Path, help="Raiz alternativa dos dados")
    parser.add_argument("--uma-vez", action="store_true", help="Transfere e encerra")
    argumentos = parser.parse_args()
    raiz = argumentos.dados or Path(__file__).resolve().parent

    print("Transferência: saída -> entrada. Ctrl+C para encerrar.", flush=True)
    try:
        while True:
            try:
                for nome in transferir_pendentes(raiz):
                    print(f"TRANSFERIDO | {nome}", flush=True)
            except OSError as erro:
                print(f"Erro na transferência: {erro}", flush=True)
                if argumentos.uma_vez:
                    raise SystemExit(1) from erro
            if argumentos.uma_vez:
                break
            time.sleep(INTERVALO_MONITOR)
    except KeyboardInterrupt:
        print("\nTransferência encerrada.")


if __name__ == "__main__":
    main()
