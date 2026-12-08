"""Tests for feedback (FR-52, FR-54 to FR-60)."""
import pytest

from app.config import settings
from tests.test_reports import create, login, signup


@pytest.fixture()
def alice(client):  # posted the found item
    return signup(client, "alice@example.com", "Alice")


@pytest.fixture()
def bob(client):  # claimed it
    return signup(client, "bob@example.com", "Bob")


@pytest.fixture()
def carol(client):  # unrelated student
    return signup(client, "carol@example.com", "Carol")


@pytest.fixture()
def admin(client, make_admin):
    email, pw = make_admin()
    return login(client, email, pw)


@pytest.fixture()
def pending(client, alice, bob):
    """A found report with a claim that is still pending."""
    rid = create(client, alice, type="found", title="Black backpack")["id"]
    cid = client.post(f"/reports/{rid}/claims", headers=bob,
                      json={"explanation": "Blue notebook and a broken zip inside."}).json()["id"]
    return cid


@pytest.fixture()
def recovery(client, admin, pending):
    """The same claim, approved: a completed recovery."""
    client.patch(f"/admin/claims/{pending}/decision", json={"decision": "approved"}, headers=admin)
    return pending


def give(client, headers, claim_id, rating=5, comment="Quick and easy"):
    return client.post(f"/claims/{claim_id}/feedback", json={"rating": rating, "comment": comment}, headers=headers)


def test_rules_show_the_scale(client):
    rules = client.get("/feedback/rules").json()
    assert rules == {"min_rating": 1, "max_rating": settings.feedback_max_rating,
                     "max_comment_length": settings.feedback_max_comment}


def test_feedback_needs_login(client, recovery):
    assert client.post(f"/claims/{recovery}/feedback", json={"rating": 5}).status_code == 401


def test_only_completed_recoveries_are_eligible(client, bob, pending):
    assert give(client, bob, pending).status_code == 409                      # claim still pending
    assert client.get("/feedback/eligible", headers=bob).json() == []


def test_claimant_and_finder_can_each_rate_once(client, alice, bob, recovery):
    r = give(client, bob, recovery, 4, "Handed over politely")
    assert r.status_code == 201
    body = r.json()
    assert body["rating"] == 4 and body["claim_id"] == recovery and body["report_title"] == "Black backpack"
    assert body["created_at"] and body["reopened"] is False
    assert give(client, alice, recovery, 5).status_code == 201                # the finder too
    assert give(client, bob, recovery).status_code == 409                     # FR-56: no duplicates


def test_stranger_and_admin_cannot_leave_feedback(client, carol, admin, recovery):
    assert give(client, carol, recovery).status_code == 404
    assert give(client, admin, recovery).status_code == 403
    assert give(client, carol, 9999).status_code == 404


def test_rating_and_comment_are_validated(client, bob, recovery, monkeypatch):
    assert give(client, bob, recovery, 0).status_code == 422
    assert give(client, bob, recovery, settings.feedback_max_rating + 1).status_code == 422
    monkeypatch.setattr(settings, "feedback_max_comment", 10)
    assert give(client, bob, recovery, 3, "x" * 11).status_code == 422
    monkeypatch.setattr(settings, "feedback_max_rating", 10)                  # the scale is configurable
    assert give(client, bob, recovery, 9, "x" * 10).status_code == 201


def test_eligible_list_and_my_feedback(client, alice, bob, carol, recovery):
    eligible = client.get("/feedback/eligible", headers=bob).json()
    assert eligible == [{"claim_id": recovery, "report_id": eligible[0]["report_id"],
                         "report_title": "Black backpack", "feedback_submitted": False}]
    assert len(client.get("/feedback/eligible", headers=alice).json()) == 1
    assert client.get("/feedback/eligible", headers=carol).json() == []
    give(client, bob, recovery, 5)
    assert client.get("/feedback/eligible", headers=bob).json()[0]["feedback_submitted"] is True
    mine = client.get("/feedback/mine", headers=bob).json()
    assert mine["total"] == 1 and mine["items"][0]["rating"] == 5
    assert client.get("/feedback/mine", headers=alice).json()["total"] == 0   # FR-59: own feedback only


def test_admin_reviews_feedback_with_average(client, alice, bob, admin, recovery):
    give(client, bob, recovery, 5)
    give(client, alice, recovery, 3)
    assert client.get("/admin/feedback", headers=bob).status_code == 403
    page = client.get("/admin/feedback", headers=admin).json()
    assert page["total"] == 2 and page["average_rating"] == 4.0
    assert {i["author_name"] for i in page["items"]} == {"Alice", "Bob"}
    only_three = client.get("/admin/feedback?rating=3", headers=admin).json()
    assert only_three["total"] == 1 and only_three["average_rating"] == 3.0
    assert client.get("/admin/feedback?rating=1", headers=admin).json()["average_rating"] is None


def test_reopen_lets_author_correct_once(client, bob, carol, admin, recovery):
    fid = give(client, bob, recovery, 2, "Bad").json()["id"]
    body = {"rating": 4, "comment": "Resolved, thanks"}
    assert client.put(f"/feedback/{fid}", json=body, headers=bob).status_code == 409   # not reopened yet
    assert client.post(f"/admin/feedback/{fid}/reopen", headers=bob).status_code == 403
    assert client.post(f"/admin/feedback/{fid}/reopen", headers=admin).json()["reopened"] is True
    assert client.post(f"/admin/feedback/{fid}/reopen", headers=admin).status_code == 409
    assert any("reopened" in n["message"] for n in client.get("/notifications", headers=bob).json()["items"])
    assert client.put(f"/feedback/{fid}", json=body, headers=carol).status_code == 404
    r = client.put(f"/feedback/{fid}", json=body, headers=bob)
    assert r.status_code == 200 and r.json()["rating"] == 4 and r.json()["reopened"] is False
    assert client.put(f"/feedback/{fid}", json=body, headers=bob).status_code == 409   # only once per reopening
