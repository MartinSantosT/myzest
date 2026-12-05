"""v2.2.0 — one file per language, check_locales.py, sign-up language, sharing and EXIF."""
import importlib.util
import io
import json
import os

from app import models

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCALES = os.path.join(ROOT, "app", "static", "locales")

_spec = importlib.util.spec_from_file_location("check_locales", os.path.join(ROOT, "scripts", "check_locales.py"))
assert _spec and _spec.loader
check_locales = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_locales)


def _write(d, name, data):
    with open(os.path.join(d, name), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


# --- Translations ---------------------------------------------------------

def test_repo_locales_are_complete():
    lines, problems = check_locales.check(LOCALES)
    assert problems == 0, "\n".join(lines)
    assert check_locales.main(["--dir", LOCALES]) == 0


def test_manifest_lists_en_and_es():
    with open(os.path.join(LOCALES, "index.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    codes = [l["code"] for l in manifest["languages"]]
    assert codes[:2] == ["en", "es"]
    assert all(l.get("name") for l in manifest["languages"])


def test_check_detects_missing_extra_and_placeholders(tmp_path):
    d = str(tmp_path)
    _write(d, "index.json", {"languages": [{"code": "en", "name": "English"}, {"code": "xx", "name": "Test"}]})
    _write(d, "en.json", {"a": "One", "b": "Hello {name}", "c": "Three"})
    _write(d, "xx.json", {"a": "Uno", "b": "Hola", "zzz": "extra"})
    lines, problems = check_locales.check(d)
    report = "\n".join(lines)
    assert "missing      c" in report and "extra        zzz" in report and "placeholder  b" in report
    assert problems == 3
    assert check_locales.main(["--dir", d]) == 1


def test_check_detects_manifest_mismatch(tmp_path):
    d = str(tmp_path)
    _write(d, "index.json", {"languages": [{"code": "en", "name": "English"}, {"code": "fr", "name": "Français"}]})
    _write(d, "en.json", {"a": "One"})
    _write(d, "pt.json", {"a": "Um"})
    lines, problems = check_locales.check(d)
    report = "\n".join(lines)
    assert "'fr' is in index.json but fr.json does not exist" in report
    assert "pt.json exists but is not listed in index.json" in report
    assert problems == 2


def test_pages_get_locales_version(client, db):
    for path in ("/welcome",):
        html = client.get(path).text
        assert "__LOCALES_V__" not in html and 'name="zest-locales-v"' in html
    app_html = client.get("/app").text
    assert "__LOCALES_V__" not in app_html and "data-lang-select" in app_html


def test_static_code_and_texts_revalidate(client):
    for path in ("/static/js/i18n.js", "/static/locales/en.json", "/static/locales/index.json"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert r.headers.get("cache-control") == "no-cache", path


# --- Sign-up language seeds the examples in it ----------------------------

def test_first_user_examples_follow_signup_language(client, db):
    r = client.post("/auth/register", json={"name": "Ana", "email": "ana@zest.local",
                                            "password": "secret1", "language": "es-MX"})
    assert r.status_code == 200, r.text
    titles = [x.title for x in db.query(models.Recipe).filter(models.Recipe.is_example == True).all()]
    assert len(titles) == 4
    assert "Pasta Dominical de la Abuela" in titles


def test_first_user_examples_default_to_english(client, db):
    r = client.post("/auth/register", json={"name": "Bo", "email": "bo@zest.local", "password": "secret1"})
    assert r.status_code == 200, r.text
    recipes = db.query(models.Recipe).filter(models.Recipe.is_example == True).all()
    assert len(recipes) == 4
    assert any("Grandma" in x.title for x in recipes)
    listed = client.get("/recipes/", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).json()
    assert all("is_example" in x for x in listed)


# --- Sharing ---------------------------------------------------------------

def _shared_memory(db, user, title):
    mem = models.Memory(user_id=user.id, title=title, description="desc")
    db.add(mem); db.commit(); db.refresh(mem)
    link = models.ShareLink(token="tok123", user_id=user.id, memory_id=mem.id)
    db.add(link); db.commit()
    return mem


def test_shared_memory_escapes_user_text_and_is_noindex(client, db, test_user):
    _shared_memory(db, test_user, '"><script>alert(1)</script>')
    r = client.get("/shared/memory/tok123", headers={"X-Forwarded-Proto": "https"})
    assert r.status_code == 200
    assert "<script>alert(1)</script>" not in r.text
    assert "&lt;script&gt;" in r.text
    assert r.headers.get("x-robots-tag") == "noindex, nofollow"


def test_shared_memory_card_is_public_png(client, db, test_user):
    _shared_memory(db, test_user, "Sunday lunch")
    r = client.get("/shared/memory/tok123/card.png")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert client.get("/shared/memory/nope/card.png").status_code == 404


# --- EXIF ------------------------------------------------------------------

def test_exif_endpoint_reads_date(client, auth_headers):
    from PIL import Image
    img = Image.new("RGB", (8, 8), "orange")
    exif = Image.Exif()
    exif[0x0132] = "2025:12:24 20:30:00"
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    r = client.post("/api/exif", files={"file": ("a.jpg", buf.getvalue(), "image/jpeg")}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["date"] == "2025-12-24"


def test_exif_endpoint_requires_login(client):
    r = client.post("/api/exif", files={"file": ("a.jpg", b"x", "image/jpeg")})
    assert r.status_code in (401, 403)


# --- Security: whole-instance operations are admin-only; uploads must be images ---

def test_full_database_and_backups_are_admin_only(client, auth_headers):
    # test_user is NOT an admin
    for method, path in [("get", "/export/database"), ("get", "/backup/config"), ("post", "/backup/now"),
                         ("get", "/backup/list"), ("delete", "/backup/zest_auto_x.zip"),
                         ("post", "/backup/restore/zest_auto_x.zip")]:
        r = getattr(client, method)(path, headers=auth_headers)
        assert r.status_code == 403, (path, r.status_code)
    r = client.post("/import/database", files={"file": ("x.zip", b"PK", "application/zip")}, headers=auth_headers)
    assert r.status_code == 403


def test_admin_can_export_database(client, db):
    r = client.post("/auth/register", json={"name": "Admin", "email": "admin@zest.local", "password": "secret1"})
    token = r.json()["access_token"]
    r = client.get("/export/database", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"


def test_upload_rejects_non_images_even_with_image_mime(client, auth_headers):
    r = client.post("/upload/", files={"file": ("evil.html", b"<script>alert(1)</script>", "image/png")}, headers=auth_headers)
    assert r.status_code == 400


def test_upload_accepts_heic_sent_as_octet_stream(client, auth_headers):
    from PIL import Image
    import pillow_heif
    pillow_heif.register_heif_opener()
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), "orange").save(buf, format="HEIF")
    r = client.post("/upload/", files={"file": ("IMG_0001.HEIC", buf.getvalue(), "application/octet-stream")}, headers=auth_headers)
    assert r.status_code == 200, r.text
    assert r.json()["url"].endswith(".jpg")


def test_recipe_without_servings_is_saved(client, auth_headers):
    r = client.post("/recipes/", json={"title": "Pozole", "servings": None, "ingredients": [], "steps": [],
                                        "category_ids": [], "tag_ids": []}, headers=auth_headers)
    assert r.status_code == 200, r.text
    assert r.json()["servings"] == 1


# --- Deleting files: only your own, only inside uploads/ ---------------------

def _victim_photo(db):
    import uuid
    b = models.User(email="b@zest.local", name="B", password_hash="x", is_admin=False)
    db.add(b); db.commit(); db.refresh(b)
    name = f"v220-{uuid.uuid4().hex}.jpg"
    path = os.path.join("app", "static", "uploads", name)
    with open(path, "wb") as f:
        f.write(b"\xff\xd8 not important")
    url = f"/static/uploads/{name}"
    db.add(models.Recipe(title="B's", image_url=url, user_id=b.id)); db.commit()
    return url, path


def test_user_cannot_delete_another_users_photo(client, db, auth_headers):
    url, path = _victim_photo(db)
    try:
        assert client.delete(f"/upload/?url={url}", headers=auth_headers).status_code == 403
        assert os.path.exists(path)
    finally:
        if os.path.exists(path):
            os.remove(path)


def test_cookbook_cover_cannot_delete_another_users_photo(client, db, auth_headers, test_user):
    url, path = _victim_photo(db)
    try:
        cb = models.Cookbook(name="trick", user_id=test_user.id, cover_image_url=url)
        db.add(cb); db.commit(); db.refresh(cb)
        assert client.delete(f"/cookbooks/{cb.id}", headers=auth_headers).status_code == 200
        assert os.path.exists(path)
    finally:
        if os.path.exists(path):
            os.remove(path)


def test_delete_upload_rejects_path_traversal(client, auth_headers):
    import uuid
    sentinel = os.path.join("app", "static", f"v220-sentinel-{uuid.uuid4().hex}.txt")
    with open(sentinel, "w") as f:
        f.write("keep me")
    try:
        r = client.delete(f"/upload/?url=/static/uploads/../{os.path.basename(sentinel)}", headers=auth_headers)
        assert r.status_code == 400 and os.path.exists(sentinel)
    finally:
        os.remove(sentinel)


def test_backup_zip_with_unsafe_paths_is_rejected(client):
    import zipfile
    r = client.post("/auth/register", json={"name": "Admin", "email": "admin@zest.local", "password": "secret1"})
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    for bad in ("../escape.txt", "uploads/sub/x.jpg", "uploads/page.html", "app/main.py"):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr(bad, b"payload")
        resp = client.post("/import/database", files={"file": ("b.zip", buf.getvalue(), "application/zip")}, headers=h)
        assert resp.status_code == 400, (bad, resp.status_code)
