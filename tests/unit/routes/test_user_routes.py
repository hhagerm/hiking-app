from hiking_app.core.auth import hash_token
from hiking_app.core.dependencies import get_session_repo, get_user_service
from hiking_app.core.exceptions import InvalidCredentials, ValidationFailed

REGISTRATION = {
    "email": "mail@example.com",
    "username": "hiker",
    "password1": "Str0ng!pass",
    "password2": "Str0ng!pass",
}

CREDENTIALS = {"username": "hiker", "password": "Str0ng!pass"}


async def test_me_returns_401_without_session_cookie(client, override, session_repo):
    override(get_session_repo, session_repo)

    response = await client.get("/user/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"
    session_repo.get_user_by_token.assert_not_awaited()


async def test_me_returns_401_for_unknown_session(client, override, session_repo):
    session_repo.get_user_by_token.return_value = None
    override(get_session_repo, session_repo)
    client.cookies.set("session", "bogus-token")

    response = await client.get("/user/me")

    assert response.status_code == 401
    session_repo.get_user_by_token.assert_awaited_once()


async def test_me_returns_current_user(client, override, session_repo, user):
    session_repo.get_user_by_token.return_value = user
    override(get_session_repo, session_repo)
    client.cookies.set("session", "valid-token")

    response = await client.get("/user/me")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == user.id
    assert body["username"] == user.username
    assert body["email"] == user.email


async def test_me_looks_up_the_hashed_token(client, override, session_repo, user):
    session_repo.get_user_by_token.return_value = user
    override(get_session_repo, session_repo)
    client.cookies.set("session", "valid-token")

    await client.get("/user/me")

    session_repo.get_user_by_token.assert_awaited_once_with(hash_token("valid-token"))


async def test_login_sets_hardened_session_cookie(
    client, override, user_service, user
):
    user_service.login_user.return_value = (user, "raw-session-token")
    override(get_user_service, user_service)

    response = await client.post("/user/login", json=CREDENTIALS)

    assert response.status_code == 200
    set_cookie = response.headers["set-cookie"].lower()
    assert "session=raw-session-token" in set_cookie
    assert "httponly" in set_cookie
    assert "secure" in set_cookie
    assert "samesite=lax" in set_cookie
    assert "max-age=2592000" in set_cookie


async def test_login_returns_401_on_invalid_credentials(
    client, override, user_service
):
    user_service.login_user.side_effect = InvalidCredentials()
    override(get_user_service, user_service)

    response = await client.post("/user/login", json=CREDENTIALS)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    assert "set-cookie" not in response.headers


async def test_register_returns_201_with_created_user(
    client, override, user_service, user
):
    user_service.register_account.return_value = user
    override(get_user_service, user_service)

    response = await client.post("/user/register", json=REGISTRATION)

    assert response.status_code == 201
    assert response.json()["username"] == user.username


async def test_register_returns_error_envelope_on_validation_failure(
    client, override, user_service
):
    user_service.register_account.side_effect = ValidationFailed(
        "email", "email already taken"
    )
    override(get_user_service, user_service)

    response = await client.post("/user/register", json=REGISTRATION)

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "validation_failed",
            "message": "email already taken",
            "field": "email",
        }
    }
