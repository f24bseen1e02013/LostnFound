"""Tests for photo upload (FR-13, FR-14, FR-27, NFR-P03, NFR-SEC05)."""
import pytest

from app.config import settings
from tests.test_reports import REPORT, create, login, signup  # reuse the helpers

PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"x" * 64
WEBP = b"RIFF" + b"\x00\x00\x00\x00" + b"WEBP" + b"x" * 32


@pytest.fixture()
def alice(client):
    return signup(client, "alice@example.com", "Alice")


@pytest.fixture()
def bob(client):
    return signup(client, "bob@example.com", "Bob")


@pytest.fixture()
def admin(client, make_admin):
    email, pw = make_admin()
    return login(client, email, pw)


def upload(client, headers, report_id, data=PNG, name="photo.png", mime="image/png"):
    return client.post(f"/reports/{report_id}/images", files={"file": (name, data, mime)}, headers=headers)


def files_on_disk(folder):
    root = folder / "reports"
    return sorted(p.name for p in root.iterdir()) if root.exists() else []


def test_upload_rules_are_public(client):
    r = client.get("/upload-rules").json()
    assert r["max_bytes"] == settings.max_image_bytes and "PNG" in r["allowed_types"]


@pytest.mark.parametrize("data", [PNG, JPEG, WEBP])
def test_upload_allowed_formats_and_show_in_report(client, alice, data):
    rid = create(client, alice)["id"]
    r = upload(client, alice, rid, data)
    assert r.status_code == 201
    image = r.json()
    assert image["url"] == f"/images/{image['id']}"
    assert client.get(f"/reports/{rid}", headers=alice).json()["images"] == [image]


def test_download_returns_same_bytes_with_safe_headers(client, alice, bob):
    rid = create(client, alice)["id"]
    url = upload(client, alice, rid, PNG).json()["url"]
    r = client.get(url, headers=bob)  # any signed-in student can see an active report's photo
    assert r.status_code == 200 and r.content == PNG
    assert r.headers["content-type"] == "image/png" and r.headers["x-content-type-options"] == "nosniff"


def test_images_need_login(client, alice):
    rid = create(client, alice)["id"]
    assert client.post(f"/reports/{rid}/images", files={"file": ("a.png", PNG, "image/png")}).status_code == 401
    url = upload(client, alice, rid).json()["url"]
    assert client.get(url).status_code == 401


def test_rejects_non_image_even_if_named_jpg_and_labelled_png(client, alice, isolated_uploads):
    rid = create(client, alice)["id"]
    r = upload(client, alice, rid, b"<script>alert(1)</script>", name="cute.jpg", mime="image/png")
    assert r.status_code == 415
    assert files_on_disk(isolated_uploads) == []  # nothing was stored


def test_rejects_svg_and_empty_files(client, alice):
    rid = create(client, alice)["id"]
    assert upload(client, alice, rid, b"<svg xmlns='http://www.w3.org/2000/svg'></svg>", "a.svg", "image/svg+xml").status_code == 415
    assert upload(client, alice, rid, b"").status_code == 400


def test_rejects_oversize_before_storing(client, alice, monkeypatch, isolated_uploads):
    monkeypatch.setattr(settings, "max_image_bytes", 100)
    rid = create(client, alice)["id"]
    assert upload(client, alice, rid, PNG + b"x" * 200).status_code == 413
    assert files_on_disk(isolated_uploads) == []
    assert upload(client, alice, rid, PNG[:50]).status_code == 201  # under the limit is fine


def test_limit_on_images_per_report(client, alice, monkeypatch):
    monkeypatch.setattr(settings, "max_images_per_report", 2)
    rid = create(client, alice)["id"]
    assert upload(client, alice, rid).status_code == 201
    assert upload(client, alice, rid).status_code == 201
    assert upload(client, alice, rid).status_code == 409


def test_client_filename_is_never_used(client, alice, isolated_uploads):
    rid = create(client, alice)["id"]
    assert upload(client, alice, rid, name="../../evil.png").status_code == 201
    names = files_on_disk(isolated_uploads)
    assert len(names) == 1 and names[0].endswith(".png") and "evil" not in names[0]
    assert len(names[0]) == 36  # 32 hex characters + ".png"


def test_only_owner_can_upload_or_delete(client, alice, bob):
    rid = create(client, alice)["id"]
    assert upload(client, bob, rid).status_code == 403
    iid = upload(client, alice, rid).json()["id"]
    assert client.delete(f"/reports/{rid}/images/{iid}", headers=bob).status_code == 403


def test_cannot_change_photos_on_closed_report(client, alice):
    rid = create(client, alice)["id"]
    client.patch(f"/reports/{rid}/status", json={"status": "closed"}, headers=alice)
    assert upload(client, alice, rid).status_code == 409


def test_delete_image_removes_record_and_file(client, alice, isolated_uploads):
    rid = create(client, alice)["id"]
    image = upload(client, alice, rid).json()
    assert client.delete(f"/reports/{rid}/images/{image['id']}", headers=alice).status_code == 204
    assert client.get(image["url"], headers=alice).status_code == 404
    assert files_on_disk(isolated_uploads) == []
    assert client.delete(f"/reports/{rid}/images/{image['id']}", headers=alice).status_code == 404


def test_deleting_a_report_removes_its_photos(client, alice, isolated_uploads):
    rid = create(client, alice)["id"]
    upload(client, alice, rid)
    upload(client, alice, rid, JPEG, "b.jpg", "image/jpeg")
    assert len(files_on_disk(isolated_uploads)) == 2
    assert client.delete(f"/reports/{rid}", headers=alice).status_code == 204
    assert files_on_disk(isolated_uploads) == []


def test_hidden_report_photos_are_hidden_from_other_students(client, alice, bob, admin):
    rid = create(client, alice)["id"]
    url = upload(client, alice, rid).json()["url"]
    client.patch(f"/reports/{rid}/status", json={"status": "hidden", "note": "Inappropriate"}, headers=admin)
    assert client.get(url, headers=bob).status_code == 404
    assert client.get(url, headers=alice).status_code == 200
    assert client.get(url, headers=admin).status_code == 200


def test_listing_includes_photos(client, alice):
    rid = create(client, alice)["id"]
    upload(client, alice, rid)
    item = client.get("/reports", headers=alice).json()["items"][0]
    assert len(item["images"]) == 1
