import pytest

pytestmark = pytest.mark.integration


def test_content_health(http_client):
    response = http_client.get("/api/content/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_site_settings_ru(http_client):
    response = http_client.get("/api/content/site-settings", params={"locale": "ru"})
    assert response.status_code == 200
    data = response.json()
    assert data["email"]
    assert isinstance(data["phones"], list)
    assert isinstance(data["socialLinks"], list)
    assert data["address"]


def test_news_ru_and_en_differ(http_client):
    ru = http_client.get("/api/content/news", params={"locale": "ru"})
    en = http_client.get("/api/content/news", params={"locale": "en"})
    assert ru.status_code == 200
    assert en.status_code == 200
    ru_items = ru.json()
    en_items = en.json()
    assert ru_items
    assert en_items
    assert ru_items[0]["title"]
    assert en_items[0]["title"]
    assert ru_items[0]["title"] != en_items[0]["title"]
    assert ru_items[0]["imageUrl"].startswith("/api/content/media/")
    assert ru_items[0]["href"]
    assert ru_items[0]["createdAt"]


def test_news_unknown_locale_falls_back_to_ru(http_client):
    ru = http_client.get("/api/content/news", params={"locale": "ru"})
    unknown = http_client.get("/api/content/news", params={"locale": "de"})
    missing = http_client.get("/api/content/news")
    assert unknown.status_code == 200
    assert missing.status_code == 200
    assert unknown.json() == ru.json()
    assert missing.json() == ru.json()


def test_promotions_recommendations_about(http_client):
    cases = (
        ("/api/content/promotions", ("id", "caption", "imageUrl", "href")),
        ("/api/content/recommendations", ("id", "caption", "description", "imageUrl", "href")),
        ("/api/content/about", ("id", "title", "description", "imageUrl")),
    )
    for path, keys in cases:
        response = http_client.get(path, params={"locale": "ru"})
        assert response.status_code == 200, path
        items = response.json()
        assert items, path
        for key in keys:
            assert items[0][key], f"{path} missing {key}"


def test_legal_documents_have_pdf_url(http_client):
    response = http_client.get("/api/content/legal-documents", params={"locale": "ru"})
    assert response.status_code == 200
    items = response.json()
    assert items
    assert items[0]["title"]
    assert items[0]["url"].startswith("/api/content/media/")


def test_media_file_from_published_news(http_client):
    news = http_client.get("/api/content/news", params={"locale": "ru"})
    assert news.status_code == 200
    image_url = news.json()[0]["imageUrl"]
    response = http_client.get(image_url)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/")
    assert response.content


def test_legal_pdf_file(http_client):
    docs = http_client.get("/api/content/legal-documents", params={"locale": "ru"})
    assert docs.status_code == 200
    pdf_url = docs.json()[0]["url"]
    response = http_client.get(pdf_url)
    assert response.status_code == 200
    assert "pdf" in response.headers["content-type"]
    assert response.content[:4] == b"%PDF"


def test_unknown_content_path(http_client):
    response = http_client.get("/api/content/not-a-resource")
    assert response.status_code == 404
