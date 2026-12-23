"""Phase 3A: knowledge-base API. Upload and registry, duplicate rejection, ingestion stages and failures, soft delete, Owner-only access."""
import io
import sys
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from kb_samples.make_samples import owner_manual, policy, WARRANTY  # noqa: E402


@pytest.fixture(scope="module")
def pdfs(tmp_path_factory):
    d = tmp_path_factory.mktemp("kbapi")
    owner_manual(d / "manual.pdf", pages_target=6)
    owner_manual(d / "other.pdf", model="Other Model", pages_target=4)
    policy(d / "warranty.pdf", "Garage Warranty Policy", WARRANTY)
    scanned = io.BytesIO()                                   # a page with a drawing but no text: what a scanned manual looks like to a parser
    c = canvas.Canvas(scanned)
    c.rect(50, 50, 200, 200, fill=1)
    c.save()
    return {"manual": (d / "manual.pdf").read_bytes(), "other": (d / "other.pdf").read_bytes(), "warranty": (d / "warranty.pdf").read_bytes(), "scanned": scanned.getvalue()}


def upload(client, headers, data: bytes, name="manual.pdf", **form):
    fields = {"docType": "owner_manual", "make": "Sample", "model": "Demo Hatch", "isSynthetic": "true", **form}
    return client.post("/api/kb/documents", headers=headers, files={"file": (name, data, "application/pdf")}, data=fields)


def doc(client, headers, doc_id):
    r = client.get(f"/api/kb/documents/{doc_id}", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def test_only_the_owner_can_use_the_knowledge_base(client, owner, advisor, mechanic, pdfs):
    assert client.get("/api/kb/documents").status_code == 401
    for who in (advisor, mechanic):
        assert client.get("/api/kb/documents", headers=who).status_code == 403
        assert upload(client, who, pdfs["manual"]).status_code == 403
    r = client.get("/api/kb/documents", headers=owner)
    assert r.status_code == 200 and r.json() == [] and r.headers["X-Total-Count"] == "0"
    assert "kb.manage" in client.get("/api/permissions", headers=owner).json()
    roles = {r["name"]: r["permissions"] for r in client.get("/api/roles", headers=owner).json()}
    assert "kb.manage" in roles["Owner"] and "kb.manage" not in roles["Advisor"] and "kb.manage" not in roles["Mechanic"]


def test_upload_runs_parse_clean_chunk_and_records_each_stage(client, owner, pdfs):
    r = upload(client, owner, pdfs["manual"], title="Demo Hatch Owner's Manual", yearFrom="2019", yearTo="2023", allowedRoles="Mechanic,Advisor")
    assert r.status_code == 201, r.text
    created = r.json()
    assert created["allowedRoles"] == ["Owner", "Advisor", "Mechanic"] and created["isSynthetic"] is True and created["yearFrom"] == 2019
    d = doc(client, owner, created["id"])                     # the background task has finished by the time the test client returns
    assert d["status"] == "ready" and d["pageCount"] >= 6 and d["chunkCount"] > 0
    assert [(j["stage"], j["status"]) for j in d["jobs"]] == [("parse", "succeeded"), ("clean", "succeeded"), ("chunk", "succeeded")]
    assert d["jobs"][0]["details"]["pages"] == d["pageCount"] and d["jobs"][1]["details"]["hyphensRepaired"] >= 1
    assert d["jobs"][2]["details"]["chunks"] == d["chunkCount"] and all(j["startedAt"] and j["finishedAt"] for j in d["jobs"])
    chunks = client.get(f"/api/kb/documents/{d['id']}/chunks", headers=owner, params={"limit": 200}).json()
    assert len(chunks) == d["chunkCount"] and [c["index"] for c in chunks] == list(range(len(chunks)))
    assert all(1 <= c["pageStart"] <= c["pageEnd"] <= d["pageCount"] and c["tokenCount"] > 0 and c["text"] for c in chunks)
    assert any("ENGINE OIL" in c["sectionPath"] for c in chunks)
    assert chunks[0]["pageStart"] == 1 and "ENGINE OIL" in chunks[0]["text"]


def test_a_duplicate_upload_is_rejected_but_allowed_again_after_delete(client, owner, pdfs):
    first = upload(client, owner, pdfs["manual"])
    assert first.status_code == 201
    again = upload(client, owner, pdfs["manual"], name="copy-of-manual.pdf", title="Same file, new name")
    assert again.status_code == 409 and "already uploaded" in again.json()["error"]["message"]
    assert client.get("/api/kb/documents", headers=owner).headers["X-Total-Count"] == "1"
    assert upload(client, owner, pdfs["other"]).status_code == 201           # a different file is fine
    assert client.delete(f"/api/kb/documents/{first.json()['id']}", headers=owner).status_code == 204
    assert upload(client, owner, pdfs["manual"]).status_code == 201           # after a soft delete the same file may come back


def test_upload_validation(client, owner, pdfs, monkeypatch):
    assert upload(client, owner, b"hello, not a pdf at all", name="notes.txt").status_code == 422
    r = upload(client, owner, b"hello, I only pretend to be a pdf", name="fake.pdf")
    assert r.status_code == 422 and "PDF" in r.json()["error"]["fields"]["file"]
    assert upload(client, owner, b"", name="empty.pdf").status_code == 422
    r = upload(client, owner, pdfs["manual"], make="", model="")
    assert r.status_code == 422 and set(r.json()["error"]["fields"]) == {"make", "model"}
    r = upload(client, owner, pdfs["manual"], docType="novel", allowedRoles="Owner,Janitor", yearFrom="2030", yearTo="2020")
    assert r.status_code == 422 and {"docType", "allowedRoles", "yearTo"} <= set(r.json()["error"]["fields"])
    assert upload(client, owner, pdfs["manual"], strategy="magic").status_code == 422
    assert upload(client, owner, pdfs["manual"], chunkSize="5").status_code == 422
    assert upload(client, owner, pdfs["warranty"], name="w.pdf", docType="warranty", make="", model="").status_code == 201   # make and model are only needed for manuals
    monkeypatch.setattr(config, "KB_MAX_MB", 0)
    big = upload(client, owner, pdfs["manual"])
    assert big.status_code == 413 and "limit" in big.json()["error"]["message"]
    assert client.get("/api/kb/documents", headers=owner).headers["X-Total-Count"] == "1"      # nothing was registered by the rejected uploads
    assert not list(Path(config.KB_STORAGE_DIR).glob("*.part"))                                # and no temp files were left behind


def test_a_corrupt_pdf_shows_an_error_and_does_not_crash_the_api(client, owner):
    broken = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\nthis file is damaged and has no page tree\n%%EOF"
    r = upload(client, owner, broken, name="broken.pdf")
    assert r.status_code == 201
    d = doc(client, owner, r.json()["id"])
    assert d["status"] == "failed"
    assert [(j["stage"], j["status"]) for j in d["jobs"]] == [("parse", "failed"), ("clean", "skipped"), ("chunk", "skipped")]
    assert d["jobs"][0]["error"] and "could not read" in d["jobs"][0]["error"] and d["chunkCount"] == 0
    assert client.get("/api/health").status_code == 200 and client.get("/api/kb/documents", headers=owner).status_code == 200


def test_a_pdf_with_no_text_fails_with_a_helpful_message(client, owner, pdfs):
    d = doc(client, owner, upload(client, owner, pdfs["scanned"], name="scan.pdf").json()["id"])
    assert d["status"] == "failed" and "scanned" in d["jobs"][0]["error"]


def test_reingest_with_another_strategy_replaces_the_chunks(client, owner, pdfs):
    d = upload(client, owner, pdfs["manual"]).json()
    first = doc(client, owner, d["id"])
    r = client.post(f"/api/kb/documents/{d['id']}/reingest", headers=owner, json={"strategy": "fixed", "chunkSize": 100, "overlapPct": 0, "parser": "pdfplumber"})
    assert r.status_code == 200, r.text
    second = doc(client, owner, d["id"])
    assert second["run"] == 2 and second["status"] == "ready" and second["strategy"] == "fixed" and second["chunkSize"] == 100
    assert second["jobs"][0]["details"]["parser"] == "pdfplumber" and second["jobs"][2]["details"]["strategy"] == "fixed"
    assert second["chunkCount"] > first["chunkCount"]
    chunks = client.get(f"/api/kb/documents/{d['id']}/chunks", headers=owner, params={"limit": 200}).json()
    assert len(chunks) == second["chunkCount"] and {c["strategy"] for c in chunks} == {"fixed"} and max(c["tokenCount"] for c in chunks) <= 100
    bad = client.post(f"/api/kb/documents/{d['id']}/reingest", headers=owner, json={"strategy": "fixed", "chunkSize": 10, "overlapPct": 0})
    assert bad.status_code == 422
    assert client.post(f"/api/kb/documents/{d['id']}/reingest", headers=owner, json={"strategy": "structure"}).status_code == 200
    assert doc(client, owner, d["id"])["run"] == 3


def test_chunk_inspector_search_page_filter_and_paging(client, owner, pdfs):
    d = upload(client, owner, pdfs["manual"]).json()
    url = f"/api/kb/documents/{d['id']}/chunks"
    all_chunks = client.get(url, headers=owner, params={"limit": 200}).json()
    r = client.get(url, headers=owner, params={"limit": 2, "offset": 1})
    assert [c["index"] for c in r.json()] == [1, 2] and r.headers["X-Total-Count"] == str(len(all_chunks))
    hit = client.get(url, headers=owner, params={"q": "dipstick"}).json()
    assert hit and all("dipstick" in c["text"].lower() for c in hit)
    assert client.get(url, headers=owner, params={"q": "%"}).json() == []                 # a wildcard is searched literally
    on_page_2 = client.get(url, headers=owner, params={"page": 2, "limit": 200}).json()
    assert on_page_2 and all(c["pageStart"] <= 2 <= c["pageEnd"] for c in on_page_2)
    assert client.get(url, headers=owner, params={"page": 0}).status_code == 422


def test_soft_delete_hides_the_document_and_is_audited(client, owner, pdfs):
    d = upload(client, owner, pdfs["warranty"], name="w.pdf", docType="warranty", make="", model="", title="Warranty (synthetic)").json()
    assert client.delete(f"/api/kb/documents/{d['id']}", headers=owner).status_code == 204
    assert client.get("/api/kb/documents", headers=owner).json() == []
    shown = client.get("/api/kb/documents", headers=owner, params={"includeDeleted": "true"}).json()
    assert len(shown) == 1 and shown[0]["deletedAt"]
    for path in ("", "/chunks"):
        assert client.get(f"/api/kb/documents/{d['id']}{path}", headers=owner).status_code == 404
    assert client.delete(f"/api/kb/documents/{d['id']}", headers=owner).status_code == 404
    assert client.delete("/api/kb/documents/not-a-uuid", headers=owner).status_code == 404
    actions = [a["action"] for a in client.get("/api/audit", headers=owner, params={"limit": 20}).json()]
    assert "kb.upload" in actions and "kb.delete" in actions


def test_list_filters(client, owner, pdfs):
    upload(client, owner, pdfs["manual"], title="Hatch manual")
    upload(client, owner, pdfs["warranty"], name="w.pdf", docType="warranty", make="", model="", title="Warranty terms")
    assert [d["title"] for d in client.get("/api/kb/documents", headers=owner, params={"docType": "warranty"}).json()] == ["Warranty terms"]
    assert [d["title"] for d in client.get("/api/kb/documents", headers=owner, params={"q": "hatch"}).json()] == ["Hatch manual"]
    assert client.get("/api/kb/documents", headers=owner, params={"status": "failed"}).json() == []


def test_database_has_pgvector_and_an_empty_embedding_column(client, owner, pdfs, db):
    upload(client, owner, pdfs["manual"])
    assert db.execute(text("SELECT count(*) FROM pg_extension WHERE extname = 'vector'")).scalar() == 1
    assert db.execute(text("SELECT format_type(atttypid, atttypmod) FROM pg_attribute WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'")).scalar() == "vector(1024)"
    assert db.execute(text("SELECT count(*) FROM chunks")).scalar() > 0
    assert db.execute(text("SELECT count(*) FROM chunks WHERE embedding IS NOT NULL")).scalar() == 0
