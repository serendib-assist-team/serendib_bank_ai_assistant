
import csv
import json

import pymupdf
import pytest

from scripts import ingest_documents as ingestion
from scripts import inventory_documents as inventory


def sample_row(**overrides):
    row = {
        "document_id": "DOC-TEST-001",
        "institution": "Test Bank",
        "publisher": "Test Publisher",
        "document_title": "Test Document",
        "source_url": "https://example.com/test.pdf",
        "collection_date": "2026-12-16",
        "publication_date": "",
        "effective_date": "",
        "format": "pdf",
        "licence_or_terms": "Test only",
        "permission_status": "Pending verification",
        "local_path": "",
        "category": "testing",
        "document_status": "pending",
        "approval_status": "pending",
        "validation_status": "pending_review",
        "version": "1",
    }
    row.update(overrides)
    return row


def test_split_words_creates_chunks_with_overlap():
    text = " ".join(f"word{i}" for i in range(300))

    chunks = ingestion.split_words(text)

    assert len(chunks) > 1
    assert len(chunks[0].split()) == 160
    assert chunks[0].split()[-35:] == chunks[1].split()[:35]


def test_split_words_handles_empty_text():
    assert ingestion.split_words("") == []


def test_make_chunk_does_not_auto_approve():
    chunk = ingestion.make_chunk(
        sample_row(),
        "Example extracted content",
        1,
        page=1,
        source_format="pdf",
    )

    assert chunk["extraction_status"] == "extracted"
    assert chunk["validation_status"] == "pending_review"
    assert chunk["approval_status"] == "pending"


def test_make_chunk_includes_required_metadata():
    chunk = ingestion.make_chunk(
        sample_row(),
        "Example content",
        1,
        page=2,
        source_format="pdf",
    )

    assert chunk["document_id"] == "DOC-TEST-001"
    assert chunk["page"] == 2
    assert chunk["format"] == "pdf"
    assert chunk["publisher"] == "Test Publisher"
    assert chunk["source_url"] == "https://example.com/test.pdf"


def test_extract_pdf_creates_chunks(tmp_path, monkeypatch):
    pdf_path = tmp_path / "sample.pdf"

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text(
        (72, 72), "This is a sample banking document for extraction testing."
    )
    document.save(pdf_path)
    document.close()

    monkeypatch.setattr(
        ingestion,
        "find_pdf",
        lambda row: pdf_path,
    )

    chunks, digest, warnings = ingestion.extract_pdf(sample_row())

    assert chunks
    assert len(digest) == 64
    assert chunks[0]["format"] == "pdf"
    assert "sample banking document" in chunks[0]["text"]
    assert isinstance(warnings, list)


def test_extract_pdf_rejects_invalid_file(tmp_path, monkeypatch):
    invalid_pdf = tmp_path / "invalid.pdf"
    invalid_pdf.write_text("This is not a PDF.", encoding="utf-8")

    monkeypatch.setattr(
        ingestion,
        "find_pdf",
        lambda row: invalid_pdf,
    )

    with pytest.raises(ValueError, match="PDF signature"):
        ingestion.extract_pdf(sample_row())


def test_extract_pdf_reports_table_extraction_failure(
    tmp_path,
    monkeypatch,
):
    pdf_path = tmp_path / "table.pdf"

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Banking document with a table.")
    document.save(pdf_path)
    document.close()

    class BrokenTablePage:
        def __init__(self, original_page):
            self.original_page = original_page

        def get_text(self, kind):
            return self.original_page.get_text(kind)

        def find_tables(self):
            raise RuntimeError("Simulated table extraction failure")

    class BrokenTableDocument:
        def __init__(self, original_document):
            self.original_document = original_document
            self.page_count = original_document.page_count
            self.is_encrypted = original_document.is_encrypted

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.original_document.close()

        def __iter__(self):
            for page in self.original_document:
                yield BrokenTablePage(page)

    original_open = ingestion.pymupdf.open

    def mocked_open(path):
        return BrokenTableDocument(original_open(path))

    monkeypatch.setattr(ingestion.pymupdf, "open", mocked_open)
    monkeypatch.setattr(ingestion, "find_pdf", lambda row: pdf_path)

    chunks, digest, warnings = ingestion.extract_pdf(sample_row())

    assert chunks
    assert any("table extraction failed" in warning for warning in warnings)


def test_extract_html_creates_chunks(monkeypatch):
    class FakeResponse:
        content = (
            b"<html><body><h1>Banking</h1><p>Sample HTML content.</p></body></html>"
        )
        text = content.decode("utf-8")
        headers = {"Content-Type": "text/html"}

        def raise_for_status(self):
            pass

    monkeypatch.setattr(
        ingestion.SESSION,
        "get",
        lambda *args, **kwargs: FakeResponse(),
    )

    chunks, digest, warnings = ingestion.extract_html(
        sample_row(
            format="html",
            source_url="https://example.com/banking",
        )
    )

    assert chunks
    assert chunks[0]["format"] == "html"
    assert len(digest) == 64
    assert isinstance(warnings, list)


def test_extract_html_rejects_non_html_content(monkeypatch):
    class FakeResponse:
        content = b"PDF content"
        text = "PDF content"
        headers = {"Content-Type": "application/pdf"}

        def raise_for_status(self):
            pass

    monkeypatch.setattr(
        ingestion.SESSION,
        "get",
        lambda *args, **kwargs: FakeResponse(),
    )

    with pytest.raises(ValueError, match="Expected HTML"):
        ingestion.extract_html(
            sample_row(
                format="html",
                source_url="https://example.com/document",
            )
        )


def test_sha256_duplicate_detection():
    first = ingestion.sha256_bytes(b"same document")
    second = ingestion.sha256_bytes(b"same document")
    different = ingestion.sha256_bytes(b"different document")

    assert first == second
    assert first != different


def test_read_register_rejects_duplicate_ids(tmp_path, monkeypatch):
    register = tmp_path / "source_register.csv"

    row = sample_row(sha256="a" * 64)
    headers = list(row.keys())

    with register.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        writer.writerow(row)
        writer.writerow(row)

    monkeypatch.setattr(ingestion, "REGISTER", register)

    with pytest.raises(ValueError, match="Duplicate document_id"):
        ingestion.read_register()


def test_write_jsonl_creates_valid_json(tmp_path):
    output = tmp_path / "chunks.jsonl"

    chunk = {
        "document_id": "DOC-TEST-001",
        "text": "Test content",
    }

    ingestion.write_jsonl(output, [chunk])

    with output.open(encoding="utf-8") as handle:
        saved = json.loads(handle.readline())

    assert saved == chunk


def test_empty_inventory_is_not_success(tmp_path, monkeypatch):
    monkeypatch.setattr(ingestion, "REGISTER", tmp_path / "missing.csv")

    with pytest.raises(FileNotFoundError):
        ingestion.read_register()


def test_inventory_preserves_existing_approval_values(tmp_path, monkeypatch):
    source = tmp_path / "raw"
    source.mkdir()
    pdf_path = source / "existing.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Existing document")
    doc.save(pdf_path)
    doc.close()

    register = tmp_path / "source_register.csv"
    original = {field: "" for field in inventory.FIELDS}
    original.update(
        {
            "document_id": "DOC-001",
            "local_path": "raw/existing.pdf",
            "document_title": "Existing document",
            "approval_status": "approved",
            "validation_status": "validated",
            "sha256": inventory.sha256_file(pdf_path),
        }
    )
    with register.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=inventory.FIELDS)
        writer.writeheader()
        writer.writerow(original)

    monkeypatch.setattr(inventory, "SOURCE_DIR", source)
    monkeypatch.setattr(inventory, "REGISTER", register)
    monkeypatch.setattr(inventory, "ROOT", tmp_path)
    assert inventory.main() == 0
    with register.open(encoding="utf-8", newline="") as handle:
        row = next(csv.DictReader(handle))
    assert row["approval_status"] == "approved"
    assert row["validation_status"] == "validated"


def test_inventory_new_documents_default_to_pending(tmp_path, monkeypatch):
    source = tmp_path / "raw"
    source.mkdir()
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "New document")
    doc.save(source / "new.pdf")
    doc.close()
    register = tmp_path / "source_register.csv"
    with register.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=inventory.FIELDS)
        writer.writeheader()
    monkeypatch.setattr(inventory, "SOURCE_DIR", source)
    monkeypatch.setattr(inventory, "REGISTER", register)
    monkeypatch.setattr(inventory, "ROOT", tmp_path)

    assert inventory.main() == 0
    with register.open(encoding="utf-8", newline="") as handle:
        row = next(csv.DictReader(handle))
    assert row["approval_status"] == "pending"
    assert row["validation_status"] == "pending_review"


def _inventory_fixture(
    tmp_path, monkeypatch, *, content, existing_row=None, legacy=False
):
    source = tmp_path / "raw"
    source.mkdir(exist_ok=True)
    pdf = source / "doc.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), content)
    doc.save(pdf)
    doc.close()

    register = tmp_path / "register.csv"
    fields = list(inventory.FIELDS)
    if legacy:
        fields.remove("approval_status")
        fields.remove("validation_status")
    with register.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        if existing_row:
            writer.writerow(
                {key: value for key, value in existing_row.items() if key in fields}
            )

    monkeypatch.setattr(inventory, "SOURCE_DIR", source)
    monkeypatch.setattr(inventory, "REGISTER", register)
    monkeypatch.setattr(inventory, "ROOT", tmp_path)
    return pdf, register


def _read_inventory_row(register):
    with register.open(encoding="utf-8", newline="") as handle:
        return next(csv.DictReader(handle))


def test_inventory_migrates_legacy_status_columns_safely(tmp_path, monkeypatch):
    legacy_row = {
        field: ""
        for field in inventory.FIELDS
        if field not in ("approval_status", "validation_status")
    }
    legacy_row.update(
        document_id="DOC-LEGACY",
        local_path="raw/doc.pdf",
        document_title="Legacy",
        sha256="",
        notes="Keep this metadata",
    )
    _, register = _inventory_fixture(
        tmp_path,
        monkeypatch,
        content="Legacy document",
        existing_row=legacy_row,
        legacy=True,
    )

    assert inventory.main() == 0
    row = _read_inventory_row(register)
    assert row["document_id"] == "DOC-LEGACY"
    assert row["approval_status"] == "pending"
    assert row["validation_status"] == "pending_review"
    assert row["notes"] == "Keep this metadata"


def test_changed_content_resets_approval_and_validation(tmp_path, monkeypatch):
    pdf, register = _inventory_fixture(tmp_path, monkeypatch, content="First version")
    assert inventory.main() == 0
    row = _read_inventory_row(register)
    row.update(approval_status="approved", validation_status="validated")
    with register.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=inventory.FIELDS)
        writer.writeheader()
        writer.writerow(row)

    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Changed version")
    doc.save(pdf)
    doc.close()
    assert inventory.main() == 0
    changed = _read_inventory_row(register)
    assert changed["document_id"] == row["document_id"]
    assert changed["approval_status"] == "pending"
    assert changed["validation_status"] == "pending_review"


def test_repeated_inventory_preserves_valid_approval_decisions(tmp_path, monkeypatch):
    _inventory_fixture(tmp_path, monkeypatch, content="Stable content")
    assert inventory.main() == 0
    register = inventory.REGISTER
    row = _read_inventory_row(register)
    row.update(approval_status="approved", validation_status="validated")
    with register.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=inventory.FIELDS)
        writer.writeheader()
        writer.writerow(row)

    assert inventory.main() == 0
    repeated = _read_inventory_row(register)
    assert repeated["approval_status"] == "approved"
    assert repeated["validation_status"] == "validated"
    assert repeated["document_id"] == row["document_id"]


def _run_ingestion(
    tmp_path,
    monkeypatch,
    row,
    pdf_content="Approved banking content",
):
    pdf_path = tmp_path / "test.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), pdf_content)
    doc.save(pdf_path)
    doc.close()

    row = row | {"local_path": str(pdf_path)}
    row.setdefault("sha256", ingestion.sha256_file(pdf_path))

    register = tmp_path / "register.csv"
    with register.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)

    monkeypatch.setattr(ingestion, "REGISTER", register)
    monkeypatch.setattr(ingestion, "ROOT", tmp_path)
    monkeypatch.setattr(ingestion, "RAW_DIR", tmp_path)
    monkeypatch.setattr(ingestion, "OUTPUT_DIR", tmp_path / "processed")
    monkeypatch.setattr(ingestion, "OUTPUT_FILE", tmp_path / "processed/chunks.jsonl")
    monkeypatch.setattr(ingestion, "REPORT_FILE", tmp_path / "processed/report.txt")

    result = ingestion.main()
    output = tmp_path / "processed/chunks.jsonl"
    contents = output.read_text(encoding="utf-8")
    return result, contents


@pytest.mark.parametrize(
    ("approval", "validation", "document_status"),
    [
        ("rejected", "validated", "accepted"),
        ("approved", "pending_review", "accepted"),
        ("pending", "validated", "accepted"),
        ("", "validated", "accepted"),
        ("approved", "validated", "rejected"),
    ],
)
def test_ineligible_document_is_not_ingested(
    tmp_path, monkeypatch, approval, validation, document_status
):
    row = sample_row(
        permission_status="Reuse permitted",
        document_status=document_status,
        approval_status=approval,
        validation_status=validation,
    )
    result, content = _run_ingestion(tmp_path, monkeypatch, row)
    assert result == 1
    assert content == ""


def test_missing_approval_fields_are_not_ingested(tmp_path, monkeypatch):
    row = sample_row(
        permission_status="Reuse permitted",
        document_status="accepted",
        approval_status="approved",
        validation_status="validated",
    )
    row.pop("approval_status")
    row.pop("validation_status")
    pdf_path = tmp_path / "test.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Approved banking content")
    doc.save(pdf_path)
    doc.close()
    row["local_path"] = str(pdf_path)
    register = tmp_path / "register.csv"
    with register.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    monkeypatch.setattr(ingestion, "REGISTER", register)

    with pytest.raises(ValueError, match="missing columns"):
        ingestion.read_register()


def test_fully_approved_and_validated_document_is_ingested(tmp_path, monkeypatch):
    row = sample_row(
        permission_status="Reuse permitted",
        document_status="accepted",
        approval_status="approved",
        validation_status="validated",
    )
    result, content = _run_ingestion(tmp_path, monkeypatch, row)
    assert result == 0
    chunk = json.loads(content.splitlines()[0])
    assert chunk["approval_status"] == "approved"
    assert chunk["validation_status"] == "validated"


def test_modified_pdf_after_approval_is_not_ingested(tmp_path, monkeypatch):
    original_pdf = tmp_path / "original.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), "Approved banking content")
    doc.save(original_pdf)
    doc.close()

    registered_digest = ingestion.sha256_file(original_pdf)

    row = sample_row(
        permission_status="reuse permitted",
        document_status="accepted",
        approval_status="approved",
        validation_status="validated",
        sha256=registered_digest,
    )

    result, content = _run_ingestion(
        tmp_path,
        monkeypatch,
        row,
        pdf_content="Changed after approval",
    )

    assert result == 1
    assert content == ""


@pytest.mark.parametrize("registered_digest", ["", "0" * 64])
def test_missing_or_mismatched_registered_sha_is_not_ingested(
    tmp_path, monkeypatch, registered_digest
):
    row = sample_row(
        permission_status="reuse permitted",
        document_status="accepted",
        approval_status="approved",
        validation_status="validated",
        sha256=registered_digest,
    )
    result, content = _run_ingestion(tmp_path, monkeypatch, row)
    assert result == 1
    assert content == ""


def test_matching_registered_sha_with_valid_approval_is_ingested(tmp_path, monkeypatch):
    row = sample_row(
        permission_status="reuse permitted",
        document_status="accepted",
        approval_status="approved",
        validation_status="validated",
    )
    result, content = _run_ingestion(tmp_path, monkeypatch, row)
    assert result == 0
    assert json.loads(content.splitlines()[0])["document_id"] == row["document_id"]
