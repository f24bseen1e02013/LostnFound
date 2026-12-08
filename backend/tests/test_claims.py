"""Tests for claims, admin decisions and notifications (FR-31 to FR-42, FR-63 to FR-67)."""
import pytest

from tests.test_reports import create, login, signup

EXPLAIN = {"explanation": "It has a blue notebook and a broken zip on the front pocket."}


@pytest.fixture()
def alice(client):  # posts the found item
    return signup(client, "alice@example.com", "Alice")


@pytest.fixture()
def bob(client):  # claimant
    return signup(client, "bob@example.com", "Bob")


@pytest.fixture()
def carol(client):  # second claimant
    return signup(client, "carol@example.com", "Carol")


@pytest.fixture()
def admin(client, make_admin):
    email, pw = make_admin()
    return login(client, email, pw)


@pytest.fixture()
def found(client, alice):
    return create(client, alice, type="found", title="Black backpack")["id"]


def claim(client, headers, report_id, **over):
    return client.post(f"/reports/{report_id}/claims", json={**EXPLAIN, **over}, headers=headers)


def decide(client, headers, claim_id, decision, note=""):
    return client.patch(f"/admin/claims/{claim_id}/decision", json={"decision": decision, "note": note}, headers=headers)


def notes(client, headers, **params):
    return client.get("/notifications", params=params, headers=headers).json()


# ---- submitting (FR-31 to FR-34)
def test_claim_requires_login(client, found):
    assert client.post(f"/reports/{found}/claims", json=EXPLAIN).status_code == 401


def test_student_submits_claim_starts_pending(client, bob, found):
    r = claim(client, bob, found, identifying_details="Laptop sleeve inside")
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "pending" and body["report_title"] == "Black backpack"
    assert body["identifying_details"] == "Laptop sleeve inside" and body["created_at"]
    assert body["decided_at"] is None and body["notice"] is None


def test_explanation_is_required(client, bob, found):
    assert client.post(f"/reports/{found}/claims", json={}, headers=bob).status_code == 422
    assert claim(client, bob, found, explanation="short").status_code == 422


def test_only_found_reports_can_be_claimed(client, alice, bob):
    lost = create(client, alice, type="lost", title="Lost umbrella")["id"]
    assert claim(client, bob, lost).status_code == 409


def test_cannot_claim_own_report_or_as_admin(client, alice, admin, found):
    assert claim(client, alice, found).status_code == 403
    assert claim(client, admin, found).status_code == 403


def test_cannot_claim_report_that_is_not_open(client, alice, bob, found):
    client.patch(f"/reports/{found}/status", json={"status": "closed"}, headers=alice)
    assert claim(client, bob, found).status_code == 409


def test_cannot_claim_hidden_report(client, bob, admin, found):
    client.patch(f"/reports/{found}/status", json={"status": "hidden", "note": "Spam"}, headers=admin)
    assert claim(client, bob, found).status_code == 404


def test_second_pending_claim_blocked_but_allowed_after_rejection(client, bob, admin, found):
    first = claim(client, bob, found).json()
    assert claim(client, bob, found).status_code == 409  # FR-33
    decide(client, admin, first["id"], "rejected", "Details do not match")
    assert claim(client, bob, found).status_code == 201


# ---- viewing (FR-35, FR-36, FR-42)
def test_my_claims_list(client, alice, bob, found):
    other = create(client, alice, type="found", title="Red keys")["id"]
    claim(client, bob, found)
    claim(client, bob, other)
    r = client.get("/claims/mine", headers=bob).json()
    assert r["total"] == 2 and {c["report_title"] for c in r["items"]} == {"Black backpack", "Red keys"}
    assert client.get("/claims/mine", headers=alice).json()["total"] == 0


def test_claim_evidence_is_private(client, alice, bob, carol, admin, found):
    cid = claim(client, bob, found).json()["id"]
    assert client.get(f"/claims/{cid}", headers=bob).status_code == 200
    assert client.get(f"/claims/{cid}", headers=admin).status_code == 200
    assert client.get(f"/claims/{cid}", headers=carol).status_code == 404   # other student
    assert client.get(f"/claims/{cid}", headers=alice).status_code == 404   # the report's own owner (FR-42)
    assert client.get("/claims/9999", headers=bob).status_code == 404


def test_report_responses_do_not_leak_claims(client, alice, bob, found):
    claim(client, bob, found)
    assert "blue notebook" not in client.get(f"/reports/{found}", headers=alice).text


# ---- admin review (FR-37 to FR-41)
def test_admin_queue_shows_claim_details_and_is_admin_only(client, bob, admin, found):
    claim(client, bob, found)
    assert client.get("/admin/claims", headers=bob).status_code == 403
    items = client.get("/admin/claims", headers=admin).json()["items"]
    assert len(items) == 1
    item = items[0]
    assert item["claimant_name"] == "Bob" and item["report_description"] and item["explanation"]
    assert client.get(f"/admin/claims/{item['id']}", headers=admin).json()["report_status"] == "open"
    assert client.get(f"/admin/claims/{item['id']}", headers=bob).status_code == 403


def test_student_cannot_decide(client, bob, found):
    cid = claim(client, bob, found).json()["id"]
    assert decide(client, bob, cid, "approved").status_code == 403


def test_approve_updates_claim_report_and_notifies(client, alice, bob, admin, found):
    cid = claim(client, bob, found).json()["id"]
    r = decide(client, admin, cid, "approved", "ID verified")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "approved" and body["decision_note"] == "ID verified"
    assert body["decided_at"] and "handover" in body["notice"].lower()          # FR-39, NFR-S02
    assert client.get(f"/reports/{found}", headers=bob).json()["status"] == "claimed"   # FR-41
    history = client.get(f"/reports/{found}/history", headers=alice).json()
    assert history[-1]["new_status"] == "claimed"
    messages = [n["message"] for n in notes(client, bob)["items"]]
    assert any("approved" in m for m in messages)                                 # FR-40, FR-63
    dave = signup(client, "dave@example.com", "Dave")
    assert claim(client, dave, found).status_code == 409                         # FR-41: no further claims


def test_approval_closes_other_pending_claims(client, bob, carol, admin, found):
    bob_claim = claim(client, bob, found).json()["id"]
    carol_claim = claim(client, carol, found).json()["id"]
    decide(client, admin, bob_claim, "approved")
    assert client.get(f"/claims/{carol_claim}", headers=carol).json()["status"] == "rejected"
    assert any("another claim" in n["message"] for n in notes(client, carol)["items"])
    assert client.get("/admin/claims", headers=admin).json()["total"] == 0


def test_reject_requires_note_and_notifies(client, bob, admin, found):
    cid = claim(client, bob, found).json()["id"]
    assert decide(client, admin, cid, "rejected").status_code == 422               # FR-38
    assert decide(client, admin, cid, "rejected", "   ").status_code == 422
    r = decide(client, admin, cid, "rejected", "Colour does not match")
    assert r.status_code == 200 and r.json()["status"] == "rejected"
    mine = client.get(f"/claims/{cid}", headers=bob).json()
    assert mine["decision_note"] == "Colour does not match" and mine["decided_at"]
    assert any("rejected" in n["message"] for n in notes(client, bob)["items"])
    assert client.get(f"/reports/{found}", headers=bob).json()["status"] == "open"  # still claimable


def test_claim_cannot_be_decided_twice(client, bob, admin, found):
    cid = claim(client, bob, found).json()["id"]
    decide(client, admin, cid, "rejected", "No match")
    assert decide(client, admin, cid, "approved").status_code == 409


def test_cannot_approve_when_report_no_longer_open(client, alice, bob, admin, found):
    cid = claim(client, bob, found).json()["id"]
    client.patch(f"/reports/{found}/status", json={"status": "closed"}, headers=alice)
    assert decide(client, admin, cid, "approved").status_code == 409


def test_invalid_decision_value(client, bob, admin, found):
    cid = claim(client, bob, found).json()["id"]
    assert decide(client, admin, cid, "pending").status_code == 422


# ---- notifications (FR-64 to FR-67)
def test_admin_is_notified_of_new_claims(client, bob, admin, found):
    claim(client, bob, found)
    assert any("New claim" in n["message"] for n in notes(client, admin)["items"])


def test_notifications_are_private_and_can_be_marked_read(client, bob, carol, admin, found):
    claim(client, bob, found)
    decide(client, admin, client.get("/admin/claims", headers=admin).json()["items"][0]["id"], "rejected", "No")
    data = notes(client, bob)
    assert data["total"] == 1 and data["unread"] == 1 and data["items"][0]["is_read"] is False
    nid = data["items"][0]["id"]
    assert client.patch(f"/notifications/{nid}/read", headers=carol).status_code == 404   # FR-67
    assert notes(client, carol)["total"] == 0
    assert client.patch(f"/notifications/{nid}/read", headers=bob).json()["is_read"] is True   # FR-66
    after = notes(client, bob)
    assert after["unread"] == 0 and notes(client, bob, unread_only=True)["total"] == 0
    assert client.get("/notifications").status_code == 401


def test_mark_all_read(client, alice, bob, carol, admin, found):
    for who in (bob, carol):
        claim(client, who, found)
    assert notes(client, admin)["unread"] == 2
    assert client.post("/notifications/read-all", headers=admin).json() == {"marked": 2}
    assert notes(client, admin)["unread"] == 0


def test_owner_is_notified_when_admin_moderates_their_report(client, alice, admin, found):
    client.patch(f"/reports/{found}/status", json={"status": "hidden", "note": "Contains a phone number"}, headers=admin)
    messages = [n["message"] for n in notes(client, alice)["items"]]
    assert any("hidden" in m and "phone number" in m for m in messages)                # FR-64


def test_owner_closing_own_report_sends_no_moderation_notice(client, alice, found):
    client.patch(f"/reports/{found}/status", json={"status": "closed"}, headers=alice)
    assert notes(client, alice)["total"] == 0
