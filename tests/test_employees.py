from fastapi.testclient import TestClient


SAMPLE_EMPLOYEE = {
    "full_name": "Arun Kumar",
    "email": "arun.kumar@example.com",
    "department": "Engineering",
    "role_title": "Backend Developer",
    "salary": "95000.00",
    "is_active": True,
}


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_employees_requires_auth(client: TestClient) -> None:
    response = client.get("/employees")
    assert response.status_code == 401


def test_register_duplicate_and_bad_login(client: TestClient) -> None:
    payload = {"email": "user@example.com", "password": "secretpassword99"}
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 409

    bad_login = client.post(
        "/auth/login",
        data={"username": "user@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401


def test_employee_crud_lifecycle(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    created = client.post("/employees", json=SAMPLE_EMPLOYEE, headers=auth_headers)
    assert created.status_code == 201
    emp_id = created.json()["id"]
    assert created.json()["email"] == SAMPLE_EMPLOYEE["email"]

    duplicate = client.post("/employees", json=SAMPLE_EMPLOYEE, headers=auth_headers)
    assert duplicate.status_code == 409

    fetched = client.get(f"/employees/{emp_id}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["full_name"] == "Arun Kumar"

    updated_payload = {**SAMPLE_EMPLOYEE, "role_title": "Senior Backend Developer"}
    updated = client.put(
        f"/employees/{emp_id}", json=updated_payload, headers=auth_headers
    )
    assert updated.status_code == 200
    assert updated.json()["role_title"] == "Senior Backend Developer"

    deleted = client.delete(f"/employees/{emp_id}", headers=auth_headers)
    assert deleted.status_code == 204

    missing = client.get(f"/employees/{emp_id}", headers=auth_headers)
    assert missing.status_code == 404


def test_employee_search_filter_and_pagination(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    rows = [
        {
            "full_name": "Divya Nair",
            "email": "divya@example.com",
            "department": "Engineering",
            "role_title": "ML Engineer",
            "salary": "120000.00",
            "is_active": True,
        },
        {
            "full_name": "Karthik Raj",
            "email": "karthik@example.com",
            "department": "Sales",
            "role_title": "Account Executive",
            "salary": "70000.00",
            "is_active": False,
        },
        {
            "full_name": "Meera Iyer",
            "email": "meera@example.com",
            "department": "Engineering",
            "role_title": "Platform Engineer",
            "salary": "110000.00",
            "is_active": True,
        },
    ]
    for row in rows:
        res = client.post("/employees", json=row, headers=auth_headers)
        assert res.status_code == 201

    page_one = client.get(
        "/employees",
        params={"department": "Engineering", "is_active": True, "page": 1, "page_size": 1},
        headers=auth_headers,
    )
    assert page_one.status_code == 200
    body = page_one.json()
    assert body["total"] == 2
    assert len(body["items"]) == 1
    assert body["items"][0]["email"] == "meera@example.com"

    searched = client.get(
        "/employees",
        params={"search": "divya"},
        headers=auth_headers,
    )
    assert searched.status_code == 200
    assert searched.json()["total"] == 1
    assert searched.json()["items"][0]["full_name"] == "Divya Nair"
