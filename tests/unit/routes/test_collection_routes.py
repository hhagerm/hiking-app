from datetime import datetime, timezone

import pytest

from hiking_app.core.dependencies import get_collection_repo, get_session_repo
from hiking_app.core.exceptions import POINotFound
from hiking_app.models import CollectedPeak

CLAIMED_PEAK = CollectedPeak(
    osm_type="n",
    osm_id=1,
    name="Snezka",
    ele_m=1603,
    lat=50.73,
    lon=15.74,
    collect_ts=datetime(2026, 1, 1, tzinfo=timezone.utc),
)


@pytest.fixture
def authenticated(client, override, session_repo, collection_repo, user):
    session_repo.get_user_by_token.return_value = user
    override(get_session_repo, session_repo)
    override(get_collection_repo, collection_repo)
    client.cookies.set("session", "valid-token")
    return client


@pytest.fixture
def anonymous(client, override, session_repo, collection_repo):
    override(get_session_repo, session_repo)
    override(get_collection_repo, collection_repo)
    return client


async def test_claim_requires_authentication(anonymous, collection_repo):
    response = await anonymous.post("/collection/claim?osm_type=n&osm_id=1")

    assert response.status_code == 401
    collection_repo.claim_poi.assert_not_awaited()


async def test_unclaim_requires_authentication(anonymous, collection_repo):
    response = await anonymous.post("/collection/unclaim?osm_type=n&osm_id=1")

    assert response.status_code == 401
    collection_repo.unclaim_poi.assert_not_awaited()


async def test_list_requires_authentication(anonymous, collection_repo):
    response = await anonymous.get("/collection/list")

    assert response.status_code == 401
    collection_repo.list_claims.assert_not_awaited()


async def test_claim_claims_for_the_authenticated_user(
    authenticated, collection_repo, user
):
    collection_repo.claim_poi.return_value = None

    response = await authenticated.post("/collection/claim?osm_type=n&osm_id=1")

    assert response.status_code == 201
    collection_repo.claim_poi.assert_awaited_once_with(user.id, "n", 1)


async def test_unclaim_unclaims_for_the_authenticated_user(
    authenticated, collection_repo, user
):
    collection_repo.unclaim_poi.return_value = None

    response = await authenticated.post("/collection/unclaim?osm_type=n&osm_id=1")

    assert response.status_code == 204
    collection_repo.unclaim_poi.assert_awaited_once_with(user.id, "n", 1)


async def test_list_returns_claims_of_the_authenticated_user(
    authenticated, collection_repo, user
):
    collection_repo.list_claims.return_value = [CLAIMED_PEAK]

    response = await authenticated.get("/collection/list")

    assert response.status_code == 200
    assert [peak["name"] for peak in response.json()] == ["Snezka"]
    collection_repo.list_claims.assert_awaited_once_with(user.id)


async def test_claim_returns_404_when_peak_is_unknown(
    authenticated, collection_repo
):
    collection_repo.claim_poi.side_effect = POINotFound()

    response = await authenticated.post("/collection/claim?osm_type=n&osm_id=1")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "poi_not_found"


async def test_claim_rejects_unknown_osm_type(authenticated, collection_repo):
    response = await authenticated.post("/collection/claim?osm_type=x&osm_id=1")

    assert response.status_code == 422
    collection_repo.claim_poi.assert_not_awaited()
