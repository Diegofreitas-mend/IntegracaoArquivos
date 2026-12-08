import json
import subprocess
import sys
from pathlib import Path

from transferencia import transferir_pendentes

RAIZ = Path(__file__).resolve().parents[1]


def test_transfere_apenas_jsons_completos(tmp_path):
    saida = tmp_path / "integracao" / "saida"
    saida.mkdir(parents=True)
    arquivo = saida / "venda_1001.json"
    arquivo.write_text('{"venda_id": 1001}', encoding="utf-8")
    (saida / "venda_1002.tmp").write_text("incompleto", encoding="utf-8")
    assert transferir_pendentes(tmp_path) == [arquivo.name]
    entrada = tmp_path / "integracao" / "entrada"
    assert json.loads((entrada / arquivo.name).read_text()) == {"venda_id": 1001}
    assert not arquivo.exists()
    assert (saida / "venda_1002.tmp").exists()
    assert transferir_pendentes(tmp_path) == []
    assert "TRANSFERIDO | venda_1001.json" in (saida.parent / "transferencia.log").read_text()


def test_colisao_nao_sobrescreve_nem_bloqueia_outros(tmp_path):
    base = tmp_path / "integracao"
    saida, entrada = base / "saida", base / "entrada"
    saida.mkdir(parents=True)
    entrada.mkdir()
    (entrada / "venda_1.json").write_text("original")
    (saida / "venda_1.json").write_text("novo")
    (saida / "venda_2.json").write_text("outro")
    assert transferir_pendentes(tmp_path) == ["venda_2.json"]
    assert (entrada / "venda_1.json").read_text() == "original"
    assert (saida / "venda_1.json").read_text() == "novo"
    (entrada / "venda_1.json").unlink()
    assert transferir_pendentes(tmp_path) == ["venda_1.json"]
    assert (entrada / "venda_1.json").read_text() == "novo"


def test_terminal_transfere_sem_banco(tmp_path):
    saida = tmp_path / "integracao" / "saida"
    saida.mkdir(parents=True)
    (saida / "teste.json").write_text("JSON inválido de propósito")
    resultado = subprocess.run(
        [sys.executable, str(RAIZ / "transferencia.py"), "--dados", str(tmp_path), "--uma-vez"],
        capture_output=True, text=True, timeout=10,
    )
    assert resultado.returncode == 0, resultado.stderr
    assert (saida.parent / "entrada" / "teste.json").exists()
    assert not (tmp_path / "sistema-estoque").exists()
