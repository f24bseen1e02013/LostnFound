STUDENT = {"full_name": "Test Student", "email": "Student@Example.com",
           "registration_number": "f24-bseen-001", "password": "password123"}


def register(client, **over):
    return client.post("/auth/register", json={**STUDENT, **over})


def login(client, email="student@example.com", password="password123"):
    return client.post("/auth/login", data={"username": email, "password": password})


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_success_hides_password(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "student@example.com" and body["role"] == "student"
    assert "password" not in body and "password_hash" not in body


def test_register_duplicate_email(client):
    register(client)
    assert register(client).status_code == 409


def test_register_rejects_short_password_and_bad_email(client):
    assert register(client, password="short").status_code == 422
    assert register(client, email="not-an-email").status_code == 422


def test_login_success_and_wrong_password(client):
    register(client)
    r = login(client)
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"
    assert login(client, password="wrongpass1").status_code == 401
    assert login(client, email="nobody@example.com").status_code == 401


def test_me_needs_token(client):
    assert client.get("/auth/me").status_code == 401
    register(client)
    token = login(client).json()["access_token"]
    r = client.get("/auth/me", headers=auth(token))
    assert r.status_code == 200 and r.json()["email"] == "student@example.com"


def test_fake_token_rejected(client):
    assert client.get("/auth/me", headers=auth("not.a.token")).status_code == 401


def test_student_cannot_use_admin_route_but_admin_can(client, make_admin):
    register(client)
    student_token = login(client).json()["access_token"]
    assert client.get("/admin/users", headers=auth(student_token)).status_code == 403

    email, pw = make_admin()
    admin_token = login(client, email, pw).json()["access_token"]
    r = client.get("/admin/users", headers=auth(admin_token))
    assert r.status_code == 200 and r.json()["total"] == 2 and len(r.json()["items"]) == 2


def test_registration_number_is_required_and_normalised(client):
    body = {k: v for k, v in STUDENT.items() if k != "registration_number"}
    assert client.post("/auth/register", json=body).status_code == 422
    r = register(client)
    assert r.status_code == 201 and r.json()["registration_number"] == "F24-BSEEN-001"


def test_registration_number_format_is_checked(client):
    assert register(client, registration_number="ab").status_code == 422
    assert register(client, registration_number="bad number!").status_code == 422


def test_duplicate_registration_number_rejected(client):
    register(client)
    assert register(client, email="other@example.com", registration_number="F24-BSEEN-001").status_code == 409


def test_login_with_registration_number(client):
    register(client)
    r = client.post("/auth/login", data={"username": " f24-bseen-001 ", "password": "password123"})
    assert r.status_code == 200 and "access_token" in r.json()
