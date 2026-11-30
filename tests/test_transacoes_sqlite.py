import sqlite3
import pytest
from pydantic import ValidationError
from src.store import Store


def test_sqlite_transacoes_idempotente(tmp_path):
    db = tmp_path / "audit.db"
    store = Store(db)
    lote = [{
        "lote_remessa": "RM20261103-MER",
        "titulo_id": "TP431502",
        "valor": 1180.86,
        "status_guardiao": "retido",
        "motivo": "R5_conta_alterada",
        "decidido_por": "sistema",
    }]

    assert store.registrar_transacoes_auditadas(lote) == 1
    assert store.registrar_transacoes_auditadas(lote) == 1  # reexecução não duplica

    with sqlite3.connect(db) as conn:
        total = conn.execute("SELECT COUNT(*) FROM transacoes_auditadas").fetchone()[0]
    assert total == 1


def test_pydantic_valida_antes_de_gravar_no_sqlite(tmp_path):
    db = tmp_path / "audit.db"
    store = Store(db)
    invalido = [{
        "lote_remessa": "RM20261103-MER",
        "titulo_id": "TP999999",
        "valor": -500.0,  # inválido: valor negativo bloqueado pelo Pydantic
        "status_guardiao": "retido",
    }]

    with pytest.raises(ValidationError):
        store.registrar_transacoes_auditadas(invalido)

    with sqlite3.connect(db) as conn:
        tabelas = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='transacoes_auditadas'"
        ).fetchall()
    assert tabelas == []