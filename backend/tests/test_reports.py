"""Tests for report endpoints (FR-11 to FR-30, FR-17 to FR-22)."""
import pytest

REPORT = {
    "type": "found",
    "title": "Black wallet",
    "description": "Black leather wallet found near the library entrance.",
    "category": "Cards & Wallets",
    "location": "Main Library",
    "date_event": "2026-12-03T10:00:00",
}


def signup(client, email, name="Some Student", password="password123"):
    reg = "R-" + email.split("@")[0].upper()  # unique per test user, e.g. R-ALICE
    client.post("/auth/register", json={"full_name": name, "email": email,
                                        "registration_number": reg, "password": password})
    return login(client, email, password)


def login(client, email, password="password123"):
    token = client.post("/auth/login", data={"username": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create(client, headers, **over):
    r = client.post("/reports", json={**REPORT, **over}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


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


# ---- create (FR-11, FR-12, FR-15)
def test_create_requires_login(client):
    assert client.post("/reports", json=REPORT).status_code == 401


def test_create_sets_owner_and_open_status(client, alice):
    r = create(client, alice)
    assert r["status"] == "open" and r["is_mine"] is True and r["id"] >= 1


@pytest.mark.parametrize("missing", ["title", "category", "description", "location", "date_event", "type"])
def test_create_requires_every_field(client, alice, missing):
    body = {k: v for k, v in REPORT.items() if k != missing}
    assert client.post("/reports", json=body, headers=alice).status_code == 422


def test_create_rejects_blank_text(client, alice):
    assert client.post("/reports", json={**REPORT, "title": "    "}, headers=alice).status_code == 422


# ---- privacy (FR-22)
def test_students_do_not_see_owner_details_but_admin_does(client, alice, bob, admin):
    rid = create(client, alice)["id"]
    body = client.get(f"/reports/{rid}", headers=bob).json()
    assert body["owner_name"] is None and body["is_mine"] is False
    assert "email" not in str(body).lower()
    assert client.get(f"/reports/{rid}", headers=admin).json()["owner_name"] == "Alice"


# ---- browse, search, filter, paging (FR-23 to FR-30)
def test_list_default_shows_only_open(client, alice):
    a = create(client, alice, title="Open item")["id"]
    b = create(client, alice, title="Closed item")["id"]
    client.patch(f"/reports/{b}/status", json={"status": "closed"}, headers=alice)
    ids = [x["id"] for x in client.get("/reports", headers=alice).json()["items"]]
    assert a in ids and b not in ids


def test_search_filters_combine(client, alice):
    create(client, alice, title="Blue water bottle", type="lost", category="Other", location="Cafeteria",
           description="Dark blue steel bottle with a dent at the base.")
    create(client, alice, title="Black wallet", type="found")
    create(client, alice, title="Red keys", type="found", category="Keys", location="Parking area",
           description="Three keys on a ring with a red fabric tag.")

    def titles(qs):
        r = client.get(f"/reports?{qs}", headers=alice).json()
        return sorted(x["title"] for x in r["items"])

    assert titles("type=found") == ["Black wallet", "Red keys"]
    assert titles("q=bottle") == ["Blue water bottle"]
    assert titles("q=steel dent") == ["Blue water bottle"]          # every word must match
    assert titles("q=steel wallet") == []
    assert titles("category=keys") == ["Red keys"]                  # case-insensitive
    assert titles("location=parking&type=found") == ["Red keys"]
    assert titles("type=lost&category=Keys") == []
    assert titles("date_from=2026-12-04T00:00:00") == []
    assert titles("date_to=2026-12-04T00:00:00") == ["Black wallet", "Blue water bottle", "Red keys"]


def test_search_treats_percent_as_text(client, alice):
    create(client, alice)
    assert client.get("/reports?q=%25", headers=alice).json()["total"] == 0


def test_pagination(client, alice):
    for i in range(5):
        create(client, alice, title=f"Item number {i}")
    r = client.get("/reports?page_size=2&page=3", headers=alice).json()
    assert r["total"] == 5 and r["pages"] == 3 and len(r["items"]) == 1
    assert client.get("/reports?page_size=500", headers=alice).status_code == 422


def test_empty_results(client, alice):
    r = client.get("/reports?q=nothingmatches", headers=alice).json()
    assert r["items"] == [] and r["total"] == 0 and r["pages"] == 0


def test_mine_lists_own_reports_only(client, alice, bob):
    create(client, alice, title="Alice thing")
    create(client, bob, title="Bob thing")
    r = client.get("/reports?mine=true", headers=alice).json()
    assert [x["title"] for x in r["items"]] == ["Alice thing"]


# ---- edit (FR-17, FR-18)
def test_owner_edits_only_sent_fields(client, alice):
    rid = create(client, alice)["id"]
    r = client.patch(f"/reports/{rid}", json={"location": "Cafeteria"}, headers=alice)
    assert r.status_code == 200 and r.json()["location"] == "Cafeteria" and r.json()["title"] == "Black wallet"


def test_other_student_cannot_edit_or_delete(client, alice, bob):
    rid = create(client, alice)["id"]
    assert client.patch(f"/reports/{rid}", json={"title": "Hacked title"}, headers=bob).status_code == 403
    assert client.delete(f"/reports/{rid}", headers=bob).status_code == 403


def test_cannot_edit_closed_report(client, alice):
    rid = create(client, alice)["id"]
    client.patch(f"/reports/{rid}/status", json={"status": "closed"}, headers=alice)
    assert client.patch(f"/reports/{rid}", json={"title": "New title"}, headers=alice).status_code == 409


# ---- status, moderation, history (FR-19 to FR-21, FR-28)
def test_owner_can_only_close(client, alice):
    rid = create(client, alice)["id"]
    assert client.patch(f"/reports/{rid}/status", json={"status": "hidden", "note": "x"}, headers=alice).status_code == 403
    assert client.patch(f"/reports/{rid}/status", json={"status": "closed"}, headers=alice).json()["status"] == "closed"


def test_other_student_cannot_change_status(client, alice, bob):
    rid = create(client, alice)["id"]
    assert client.patch(f"/reports/{rid}/status", json={"status": "closed"}, headers=bob).status_code == 403


def test_admin_hide_needs_note_and_hides_from_students(client, alice, bob, admin):
    rid = create(client, alice)["id"]
    assert client.patch(f"/reports/{rid}/status", json={"status": "hidden"}, headers=admin).status_code == 422
    r = client.patch(f"/reports/{rid}/status", json={"status": "hidden", "note": "Inappropriate"}, headers=admin)
    assert r.status_code == 200 and r.json()["status"] == "hidden"
    assert client.get(f"/reports/{rid}", headers=bob).status_code == 404       # hidden from others
    assert client.get(f"/reports/{rid}", headers=alice).status_code == 200     # owner still sees it
    assert client.get("/reports?status=hidden", headers=bob).status_code == 403
    listed = client.get("/reports?status=hidden", headers=admin).json()
    assert [x["id"] for x in listed["items"]] == [rid]


def test_status_history_records_actor(client, alice, admin):
    rid = create(client, alice)["id"]
    client.patch(f"/reports/{rid}/status", json={"status": "duplicate", "note": "Same as #1"}, headers=admin)
    h = client.get(f"/reports/{rid}/history", headers=alice).json()
    assert [(x["old_status"], x["new_status"]) for x in h] == [(None, "open"), ("open", "duplicate")]
    assert h[1]["note"] == "Same as #1"


def test_history_not_for_strangers(client, alice, bob):
    rid = create(client, alice)["id"]
    assert client.get(f"/reports/{rid}/history", headers=bob).status_code == 403


# ---- delete
def test_owner_can_delete_own_report(client, alice):
    rid = create(client, alice)["id"]
    assert client.delete(f"/reports/{rid}", headers=alice).status_code == 204
    assert client.get(f"/reports/{rid}", headers=alice).status_code == 404


def test_unknown_report_is_404(client, alice):
    assert client.get("/reports/9999", headers=alice).status_code == 404
