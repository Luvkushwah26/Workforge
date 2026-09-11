"""Public brand labels must not rename compatibility identifiers or stored issuers."""
from sqlalchemy import func, select
from app.main import app
from app.models.platform import ApplicationSetting


def test_public_brand_preserves_service_contract_and_stored_company(client, headers, db):
    assert app.openapi()["info"]["title"] == "Guru GlobalHQ API"
    assert client.get("/").json() == {"status": "ok", "service": "WorkForge API"}
    assert client.get("/health").json() == {"status": "healthy"}
    assert client.get("/settings/company", headers=headers["admin"]).json()["name"] == "Guru GlobalHQ"
    assert db.scalar(select(func.count()).select_from(ApplicationSetting)) == 0
    # A configured issuer is business data, even if it happens to match the old brand.
    assert client.put("/settings/company", headers=headers["admin"], json={"name": "WorkForge"}).status_code == 200
    assert client.get("/settings/company", headers=headers["admin"]).json()["name"] == "WorkForge"
    export = client.get("/reports/tasks?start=2026-09-01&end=2026-09-30&format=csv", headers=headers["admin"])
    assert export.status_code == 200
    assert export.headers["content-disposition"] == 'attachment; filename="guru-globalhq-tasks-2026-09-01-2026-09-30.csv"'
    assert export.headers["cache-control"] == "no-store"
    assert client.get("/settings/company", headers=headers["member"]).status_code == 403
