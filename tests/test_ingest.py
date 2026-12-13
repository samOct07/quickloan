"""Tests for approved-source validation before Chroma collection replacement."""

import hashlib
import json

import pytest

from data import ingest


def test_repository_documents_match_approved_manifest():
    approved = ingest.load_approved_documents(ingest.DOCUMENTS_DIR)

    assert {path.name for path, _content, _digest in approved} == {
        "business_loan_guide.md",
        "faq.md",
        "fastfinance_policy.md",
        "gold_loan_guide.md",
        "home_loan_guide.md",
        "personal_loan_guide.md",
    }


def test_modified_document_is_rejected_before_touching_vectorstore(tmp_path, monkeypatch):
    documents_dir = tmp_path / "documents"
    documents_dir.mkdir()
    document = documents_dir / "policy.md"
    document.write_text("unreviewed policy change", encoding="utf-8")
    manifest = {
        "version": 1,
        "sources": {"policy.md": hashlib.sha256(b"approved content").hexdigest()},
    }
    (documents_dir / ingest.MANIFEST_NAME).write_text(
        json.dumps(manifest), encoding="utf-8"
    )

    def unexpected_vectorstore_access(**_kwargs):
        raise AssertionError("Validation must happen before opening ChromaDB.")

    monkeypatch.setattr(ingest.chromadb, "PersistentClient", unexpected_vectorstore_access)

    with pytest.raises(ValueError, match="hash does not match"):
        ingest.ingest_documents(documents_dir, tmp_path / "vectorstore")


def test_unlisted_markdown_document_is_rejected(tmp_path):
    documents_dir = tmp_path / "documents"
    documents_dir.mkdir()
    (documents_dir / "policy.md").write_text("approved", encoding="utf-8")
    (documents_dir / "extra.md").write_text("unreviewed", encoding="utf-8")
    digest = hashlib.sha256(b"approved").hexdigest()
    (documents_dir / ingest.MANIFEST_NAME).write_text(
        json.dumps({"version": 1, "sources": {"policy.md": digest}}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="do not match"):
        ingest.load_approved_documents(documents_dir)
