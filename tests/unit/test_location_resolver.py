from dialogue.locations import VietmapLocationResolver, create_location_resolver


def test_vietmap_location_resolver_maps_search_response(monkeypatch) -> None:
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return None

        def read(self) -> bytes:
            return (
                b'[{"ref_id":"geocode:1","name":"Benh vien Bach Mai",'
                b'"display":"Benh vien Bach Mai, Ha Noi","address":"Ha Noi"}]'
            )

    requested_urls: list[str] = []

    def fake_urlopen(url: str, timeout: float):
        requested_urls.append(url)
        assert timeout == 2
        return FakeResponse()

    monkeypatch.setattr("dialogue.locations.vietmap.urlopen", fake_urlopen)
    resolver = VietmapLocationResolver(
        api_key="test-key",
        search_url="https://example.test/search",
        display_type="5",
        focus="21.028511,105.804817",
        city_id="11",
        admin_new="true",
        timeout_seconds=2,
    )

    candidates = resolver.search("Bach Mai")

    assert len(candidates) == 1
    assert candidates[0].ref_id == "geocode:1"
    assert candidates[0].display == "Benh vien Bach Mai, Ha Noi"
    assert "apikey=test-key" in requested_urls[0]
    assert "text=Bach+Mai" in requested_urls[0]
    assert "focus=21.028511%2C105.804817" in requested_urls[0]
    assert "cityId=11" in requested_urls[0]
    assert "admin_new=true" in requested_urls[0]


def test_create_location_resolver_uses_vietmap_by_default(monkeypatch) -> None:
    monkeypatch.delenv("MAP_PROVIDER", raising=False)

    resolver = create_location_resolver()

    assert isinstance(resolver, VietmapLocationResolver)
