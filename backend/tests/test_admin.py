"""Tests for administrator tools and dashboards (FR-9, FR-43 to FR-47, FR-53, FR-61, FR-62)."""
import pytest

from tests.test_reports import create, login, signup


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


def user_id(client, admin, email):
    items = client.get(f"/admin/users?q={email}", headers=admin).json()["items"]
    return items[0]["id"]


# ---- admin dashboard (FR-43, FR-44, FR-62)
def test_admin_dashboard_counts(client, alice, bob, admin):
    create(client, alice, type="lost", title="Lost umbrella")
    found = create(client, alice, type="found", title="Black backpack")["id"]
    client.post(f"/reports/{found}/claims", headers=bob, json={"explanation": "It has a blue notebook inside."})
    d = client.get("/admin/dashboard", headers=admin).json()
    assert d["active_lost_reports"] == 1 and d["active_found_reports"] == 1 and d["pending_claims"] == 1
    assert d["users_total"] == 3 and d["users_active"] == 3
    assert len(d["recent_reports"]) == 2 and d["recent_reports"][0]["owner_name"] == "Alice"
    assert d["recent_activity"]


def test_dashboards_are_protected(client, alice):
    assert client.get("/admin/dashboard", headers=alice).status_code == 403
    assert client.get("/admin/dashboard").status_code == 401
    assert client.get("/dashboard").status_code == 401


# ---- accounts (FR-9, FR-45, FR-46)
def test_search_and_filter_users(client, alice, bob, admin):
    assert client.get("/admin/users", headers=alice).status_code == 403
    assert client.get("/admin/users", headers=admin).json()["total"] == 3
    assert [u["full_name"] for u in client.get("/admin/users?q=bob", headers=admin).json()["items"]] == ["Bob"]
    assert client.get("/admin/users?q=R-ALICE", headers=admin).json()["total"] == 1     # registration number
    assert client.get("/admin/users?role=admin", headers=admin).json()["total"] == 1
    assert client.get("/admin/users?is_active=false", headers=admin).json()["total"] == 0
    assert client.get("/admin/users?q=%25", headers=admin).json()["total"] == 0          # % is plain text


def test_deactivate_requires_reason_and_blocks_sign_in(client, alice, bob, admin):
    bid = user_id(client, admin, "bob@example.com")
    url = f"/admin/users/{bid}/status"
    assert client.patch(url, json={"is_active": False}, headers=alice).status_code == 403
    assert client.patch(url, json={"is_active": False}, headers=admin).status_code == 422     # reason needed
    r = client.patch(url, json={"is_active": False, "reason": "Posted spam"}, headers=admin)
    assert r.status_code == 200 and r.json()["is_active"] is False
    # FR-9: cannot sign in, and the token Bob already held stops working
    assert client.post("/auth/login", data={"username": "bob@example.com", "password": "password123"}).status_code == 401
    assert client.get("/auth/me", headers=bob).status_code == 401
    assert client.patch(url, json={"is_active": False, "reason": "again"}, headers=admin).status_code == 409
    assert client.patch(url, json={"is_active": True}, headers=admin).status_code == 200      # reactivate
    assert client.get("/auth/me", headers=login(client, "bob@example.com")).status_code == 200


def test_admin_cannot_deactivate_self_or_unknown_user(client, admin):
    me = client.get("/auth/me", headers=admin).json()["id"]
    assert client.patch(f"/admin/users/{me}/status", json={"is_active": False, "reason": "x"}, headers=admin).status_code == 409
    assert client.patch("/admin/users/9999/status", json={"is_active": False, "reason": "x"}, headers=admin).status_code == 404


# ---- all reports (FR-47)
def test_admin_sees_every_report_with_filters(client, alice, bob, admin):
    a = create(client, alice, type="found", title="Black wallet")["id"]
    b = create(client, bob, type="lost", title="Blue bottle", category="Other")["id"]
    client.patch(f"/reports/{a}/status", json={"status": "hidden", "note": "Spam"}, headers=admin)
    assert client.get("/admin/reports", headers=alice).status_code == 403
    assert client.get("/admin/reports", headers=admin).json()["total"] == 2          # includes the hidden one
    assert [r["id"] for r in client.get("/admin/reports?status=hidden", headers=admin).json()["items"]] == [a]
    assert [r["id"] for r in client.get("/admin/reports?type=lost", headers=admin).json()["items"]] == [b]
    assert [r["id"] for r in client.get("/admin/reports?category=other", headers=admin).json()["items"]] == [b]
    owner = user_id(client, admin, "alice@example.com")
    assert [r["id"] for r in client.get(f"/admin/reports?owner_id={owner}", headers=admin).json()["items"]] == [a]
    assert client.get("/admin/reports?q=bottle", headers=admin).json()["total"] == 1


# ---- activity view (FR-53, NFR-SEC08)
def test_activity_view_records_key_actions(client, alice, bob, admin):
    found = create(client, alice, type="found", title="Black backpack")["id"]
    cid = client.post(f"/reports/{found}/claims", headers=bob, json={"explanation": "It has a blue notebook inside."}).json()["id"]
    client.patch(f"/admin/claims/{cid}/decision", json={"decision": "approved"}, headers=admin)
    bid = user_id(client, admin, "bob@example.com")
    client.patch(f"/admin/users/{bid}/status", json={"is_active": False, "reason": "Test"}, headers=admin)

    assert client.get("/admin/activity", headers=alice).status_code == 403
    actions = {a["action"] for a in client.get("/admin/activity?page_size=100", headers=admin).json()["items"]}
    assert {"register", "claim_created", "claim_approved", "report_status", "account_deactivated"} <= actions
    approved = client.get("/admin/activity?action=claim_approved", headers=admin).json()
    assert approved["total"] == 1 and approved["items"][0]["actor_name"] == "Admin"
    admin_id = client.get("/auth/me", headers=admin).json()["id"]
    assert all(a["actor_id"] == admin_id for a in client.get(f"/admin/activity?actor_id={admin_id}", headers=admin).json()["items"])


# ---- student dashboard (FR-61)
def test_student_dashboard(client, alice, bob, admin):
    create(client, alice, type="lost", title="Lost umbrella")
    found = create(client, alice, type="found", title="Black backpack")["id"]
    client.post(f"/reports/{found}/claims", headers=bob, json={"explanation": "It has a blue notebook inside."})
    mine = client.get("/dashboard", headers=alice).json()
    assert mine["reports_by_status"] == {"open": 2} and mine["claims_by_status"] == {}
    assert len(mine["recent_reports"]) == 2 and mine["recent_reports"][0]["owner_name"] is None
    theirs = client.get("/dashboard", headers=bob).json()
    assert theirs["claims_by_status"] == {"pending": 1} and theirs["reports_by_status"] == {}
    assert theirs["recent_claims"][0]["report_title"] == "Black backpack" and theirs["unread_notifications"] == 0
    client.patch(f"/reports/{found}/status", json={"status": "hidden", "note": "Contains a phone number"}, headers=admin)
    assert client.get("/dashboard", headers=alice).json()["unread_notifications"] == 1
