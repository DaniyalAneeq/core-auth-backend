import pytest


@pytest.mark.asyncio(loop_scope="session")
async def test_complete_auth_lifecycle(client):
    user_payload = {
        "email": "test@example.com",
        "password": "StrongPassword123",
    }

    register_response = await client.post("/auth/register", json=user_payload)
    assert register_response.status_code == 201
    registered_user = register_response.json()
    assert "id" in registered_user
    assert registered_user["email"] == "test@example.com"
    assert "password" not in registered_user
    assert "hashed_password" not in registered_user

    duplicate_response = await client.post("/auth/register", json=user_payload)
    assert duplicate_response.status_code == 400
    assert duplicate_response.json()["detail"] == "Email already registered"

    login_response = await client.post("/auth/login", json=user_payload)
    assert login_response.status_code == 200
    login_data = login_response.json()
    assert "access_token" in login_data
    assert "refresh_token" in login_data
    assert login_data["token_type"] == "bearer"

    access_token = login_data["access_token"]
    refresh_token = login_data["refresh_token"]

    me_response = await client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "test@example.com"

    refresh_response = await client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 200
    refresh_data = refresh_response.json()
    assert "access_token" in refresh_data
    assert "refresh_token" in refresh_data
    assert refresh_data["token_type"] == "bearer"

    wrong_token_type_response = await client.post(
        "/auth/refresh",
        json={"refresh_token": access_token},
    )
    assert wrong_token_type_response.status_code == 401
    assert (
        wrong_token_type_response.json()["detail"]
        == "Could not validate refresh token"
    )

    logout_response = await client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert logout_response.status_code == 200
    assert logout_response.json()["detail"] == "Logout successful"

    blacklisted_token_response = await client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert blacklisted_token_response.status_code == 401
    assert (
        blacklisted_token_response.json()["detail"]
        == "Could not validate credentials"
    )


@pytest.mark.asyncio(loop_scope="session")
async def test_login_with_wrong_password_fails(client):
    await client.post(
        "/auth/register",
        json={
            "email": "wrong-password@example.com",
            "password": "StrongPassword123",
        },
    )

    login_response = await client.post(
        "/auth/login",
        json={
            "email": "wrong-password@example.com",
            "password": "WrongPassword123",
        },
    )
    assert login_response.status_code == 401
    assert login_response.json()["detail"] == "Invalid credentials"
