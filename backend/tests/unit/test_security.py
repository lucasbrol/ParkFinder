"""Testes de hash de senha e tokens JWT."""
import jwt
import pytest

from app.core import security


def test_hash_nao_guarda_senha_e_verifica(monkeypatch):
    monkeypatch.setattr(security.settings, "BCRYPT_ROUNDS", 4)  # acelera o teste
    h = security.hash_password("senha-secreta")
    assert "senha-secreta" not in h
    assert h.startswith("$2")
    assert security.verify_password("senha-secreta", h)
    assert not security.verify_password("outra", h)


def test_hash_usa_salt(monkeypatch):
    monkeypatch.setattr(security.settings, "BCRYPT_ROUNDS", 4)
    assert security.hash_password("igual") != security.hash_password("igual")


def test_verify_com_hash_corrompido():
    assert security.verify_password("x", "nao-e-um-hash") is False


def test_token_roundtrip():
    token = security.create_access_token(42, "admin")
    payload = security.decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "admin"


def test_token_expirado(monkeypatch):
    monkeypatch.setattr(security.settings, "ACCESS_TOKEN_EXPIRE_MINUTES", -1)
    token = security.create_access_token(1, "user")
    with pytest.raises(jwt.ExpiredSignatureError):
        security.decode_access_token(token)


def test_token_com_assinatura_errada():
    token = jwt.encode({"sub": "1"}, "outra-chave-com-pelo-menos-32-bytes!!", algorithm="HS256")
    with pytest.raises(jwt.InvalidSignatureError):
        security.decode_access_token(token)
