from hiking_app.core.dependencies import get_poi_repo
from hiking_app.models import PeakDistance

NEARBY_PEAK = PeakDistance(
    osm_type="n",
    osm_id=1,
    name="Snezka",
    ele_m=1603,
    lat=50.73,
    lon=15.74,
    distance_m=1234.5,
)


async def test_nearby_returns_peaks_from_the_repo(client, override, poi_repo):
    poi_repo.peaks_within_radius.return_value = [NEARBY_PEAK]
    override(get_poi_repo, poi_repo)

    response = await client.get("/peaks/nearby?lat=50.73&lon=15.74")

    assert response.status_code == 200
    assert [peak["name"] for peak in response.json()] == ["Snezka"]


async def test_nearby_passes_default_radius_and_limit(client, override, poi_repo):
    poi_repo.peaks_within_radius.return_value = []
    override(get_poi_repo, poi_repo)

    await client.get("/peaks/nearby?lat=50.73&lon=15.74")

    poi_repo.peaks_within_radius.assert_awaited_once_with(50.73, 15.74, 5000, 50)


async def test_nearby_requires_lat_and_lon(client, override, poi_repo):
    override(get_poi_repo, poi_repo)

    response = await client.get("/peaks/nearby")

    assert response.status_code == 422
    poi_repo.peaks_within_radius.assert_not_awaited()
