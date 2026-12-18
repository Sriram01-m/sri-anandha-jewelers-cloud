"""Public exhibition, catalog filtering, detail, and health endpoint tests."""

from __future__ import annotations


def test_public_pages_render_cleanly(client):
    for path in ["/", "/exhibition", "/collections", "/bridal-studio", "/quiz"]:
        resp = client.get(path)
        assert resp.status_code == 200, f"Failed on {path}"
        assert b"Sri Anandha Jewelers" in resp.data


def test_catalog_filters_and_detail_page(client):
    resp = client.get("/collections?q=Kasu&sort=price_asc")
    assert resp.status_code == 200
    assert b"Thanjavur 108-Coin Kasu Mala" in resp.data

    detail = client.get("/jewelry/SAJ-NCK-002")
    assert detail.status_code == 200
    assert b"Kumbakonam" in detail.data

    missing = client.get("/jewelry/SAJ-DOES-NOT-EXIST")
    assert missing.status_code == 404


def test_health_endpoint_reports_dynamodb(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["backend"] == "dynamodb"
    assert payload["status"] == "healthy"
