import hashlib, io, os, re, tempfile
from sqlalchemy import create_engine, inspect
_tmp = tempfile.mkdtemp()
os.environ.update(SECRET_KEY="test-secret", DATABASE_URL=f"sqlite:///{_tmp}/t.db", FLASK_DEBUG="False",
                  OPENROUTER_API_KEY="", UPI_ID="student-test@upi", RAZORPAY_KEY_ID="ignored-key",
                  RAZORPAY_KEY_SECRET="ignored-secret", ADMIN_EMAIL="admin@t.co", ADMIN_PASSWORD="AdminPass@123")
import pytest
from extensions import db
from app import app
from models import User, Subscription, SubscriptionActivation, Document
import init_db
app.config["UPLOAD_FOLDER"] = os.path.join(_tmp, "uploads")
with app.app_context():
    db.create_all()
    a = User(full_name="Admin", username="admin", email="admin@t.co", role="admin"); a.set_password("AdminPass@123"); db.session.add(a); db.session.commit()

PW = "Passw0rd!x"
def token(c, path):
    return re.search(r'name="csrf-token" content="([^"]+)"', c.get(path).data.decode()).group(1)
def post(c, path, data, t): return c.post(path, data={**data, "csrf_token": t})
def js(c, path, body, t, method="post"): return getattr(c, method)(path, json=body, headers={"X-CSRFToken": t})
def student(email, username=None):
    c = app.test_client()
    t = token(c, "/auth/register")
    post(c, "/auth/register", {"full_name": "Test User", "username": username or email.split("@")[0], "email": email, "password": PW, "confirm_password": PW, "agree_terms": "on"}, t)
    t = token(c, "/auth/login"); post(c, "/auth/login", {"email": email, "password": PW}, t)
    return c, token(c, "/student/dashboard")
def admin():
    c = app.test_client(); t = token(c, "/auth/login"); post(c, "/auth/login", {"email": "admin@t.co", "password": "AdminPass@123"}, t)
    return c, token(c, "/admin/payments")
def user(email):
    with app.app_context(): return User.query.filter_by(email=email).first()

def test_csrf_blocks_forms():
    c = app.test_client(); token(c, "/auth/register")
    c.post("/auth/register", data={"full_name": "No Csrf", "username": "nocsrf", "email": "nocsrf@t.co", "password": PW, "confirm_password": PW})
    assert user("nocsrf@t.co") is None

def test_register_login_dashboard():
    c, _ = student("alice1@t.co")
    assert c.get("/student/dashboard").status_code == 200
    assert user("alice1@t.co").consent_at is not None


def test_note_editor_has_clean_text_controls_and_accessible_color_choices():
    c, _ = student("noteeditor@t.co")
    response = c.get("/student/notes/create")

    assert response.status_code == 200
    assert b"Create a note" in response.data
    assert b"Your notes" in response.data
    assert b"Bulleted list" in response.data
    assert b"aria-label=\"Note color" in response.data
    assert b"function updateWordCount()" in response.data
    assert "💾".encode() not in response.data
    assert "🗑".encode() not in response.data


def test_registration_does_not_send_verification_email(monkeypatch):
    sent = []
    monkeypatch.setattr("routes.auth.send_email", lambda *args: sent.append(args))

    c, _ = student("noverifyemail@t.co")

    assert sent == []
    assert b"Your email is not verified" not in c.get("/student/dashboard").data


def test_dashboard_requires_login():
    assert app.test_client().get("/student/dashboard").status_code == 302


def test_public_homepage_and_static_assets_load():
    client = app.test_client()

    homepage = client.get("/")
    stylesheet = client.get("/static/css/style.css")
    script = client.get("/static/js/main.js")
    logo = client.get("/static/images/logo.png")
    google_verification = client.get("/googlee6eb1f6d096a6024.html")
    favicon = client.get("/favicon.ico")

    assert homepage.status_code == 200
    assert b"SmartStudy.ai" in homepage.data
    assert b'<header class="mast">' in homepage.data
    assert b'<section class="opening" id="opening">' in homepage.data
    assert b"landing-nav" not in homepage.data
    assert b"landing-hero" not in homepage.data
    assert stylesheet.status_code == 200
    assert b"body" in stylesheet.data
    assert script.status_code == 200
    assert logo.status_code == 200
    assert logo.mimetype == "image/png"
    assert google_verification.status_code == 200
    assert google_verification.data.strip() == b"google-site-verification: googlee6eb1f6d096a6024.html"
    assert favicon.status_code == 200
    assert favicon.mimetype == "image/vnd.microsoft.icon"


def test_ads_txt_is_served_for_the_configured_publisher():
    response = app.test_client().get("/ads.txt")

    assert response.status_code == 200
    assert response.mimetype == "text/plain"
    assert response.get_data(as_text=True).strip() == (
        "google.com, pub-5353581270059224, DIRECT, f08c47fec0942fa0"
    )


def test_adsense_script_is_limited_to_study_articles():
    client = app.test_client()
    adsense_loader = b"adsbygoogle.js?client=ca-pub-5353581270059224"

    for path in ("/", "/pricing", "/terms", "/privacy", "/refund", "/resources"):
        assert adsense_loader not in client.get(path).data

    article = client.get("/resources/turn-notes-into-a-self-test")
    assert article.status_code == 200
    assert adsense_loader in article.data
    assert adsense_loader not in client.get("/auth/login").data

    student_client, _ = student("adsui@example.test", "adsui")
    assert adsense_loader not in student_client.get("/student/dashboard").data


def test_public_study_guides_are_listed_and_in_sitemap():
    client = app.test_client()

    index = client.get("/resources")
    assert index.status_code == 200
    assert b"Turn class notes into a self-test" in index.data
    assert b"Build flashcards that test one idea" in index.data
    assert b"Plan a focused 45-minute study session" in index.data

    guide = client.get("/resources/build-useful-flashcards")
    assert guide.status_code == 200
    assert b"Where does glycolysis take place?" in guide.data
    assert b"Try to answer before flipping the card." in guide.data
    assert client.get("/resources/not-a-guide").status_code == 404

    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/resources</loc>" in sitemap
    assert "/resources/build-useful-flashcards</loc>" in sitemap


def test_vercel_uses_writable_temporary_upload_directory(monkeypatch, tmp_path):
    from extensions import create_app
    import tempfile

    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("UPLOAD_FOLDER", "")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'vercel.sqlite'}")

    vercel_app = create_app()

    assert vercel_app.config["UPLOAD_FOLDER"] == os.path.join(
        tempfile.gettempdir(), "smartstudy-uploads"
    )


def test_public_pricing_page_explains_manual_payment_and_document_uploads():
    response = app.test_client().get("/pricing")

    assert response.status_code == 200
    assert b"Pricing Plans | SmartStudy.ai" in response.data
    assert b'<header class="mast">' in response.data
    assert b'class="price-layout"' in response.data
    assert b'class="pricing-hero"' not in response.data
    assert b"Study document uploads are available on every plan" in response.data
    assert b"up to 3 study document uploads" not in response.data
    assert b"12-digit UTR" in response.data
    assert b"admin confirms the payment" in response.data
    assert b"/payment/pricing" not in response.data


def test_authenticated_pricing_actions_keep_their_destinations():
    client, _ = student("pricingui@example.test", "pricingui")

    response = client.get("/pricing")

    assert response.status_code == 200
    assert b'href="/payment/pricing"' in response.data
    assert b'href="/student/dashboard"' in response.data


def test_institution_plan_is_not_available_as_single_user_checkout():
    client, csrf_token = student("institutioncheckout@t.co", "institutioncheckout")

    response = js(
        client,
        "/payment/create-order",
        {"plan_type": "institution"},
        csrf_token
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid plan type"


def test_upi_payment_needs_admin_approval():
    c, t = student("pay1@t.co")
    oid = js(c, "/payment/create-order", {"plan_type": "monthly"}, t).get_json()["order_id"]
    assert js(c, "/payment/direct-upi-verify", {"order_id": oid, "utr_number": "INSTANT_TEST_PASS", "is_test_mode": True}, t).status_code == 400
    with app.app_context():
        sub = Subscription.query.filter_by(order_id=oid).one()
        assert sub.payment_status == "pending" and not sub.is_active
        assert Subscription.query.filter_by(order_id=oid).count() == 1
    assert c.post("/payment/verify", json={}, headers={"X-CSRFToken": t}).status_code == 404
    assert js(c, "/payment/direct-upi-verify", {"order_id": oid, "utr_number": "111122223333"}, t).status_code == 200
    assert user("pay1@t.co").subscription_plan == "free"
    ac, at = admin()
    with app.app_context(): sid = Subscription.query.filter_by(order_id=oid).first().id
    assert ac.post(f"/admin/payments/{sid}/approve").status_code == 302      # no CSRF token -> not approved
    assert user("pay1@t.co").subscription_plan == "free"
    post(ac, f"/admin/payments/{sid}/approve", {}, at)
    assert user("pay1@t.co").subscription_plan == "monthly"

def test_utr_cannot_be_reused_or_stolen():
    c1, t1 = student("pay2@t.co"); c2, t2 = student("pay3@t.co")
    o1 = js(c1, "/payment/create-order", {"plan_type": "monthly"}, t1).get_json()["order_id"]
    o2 = js(c2, "/payment/create-order", {"plan_type": "monthly"}, t2).get_json()["order_id"]
    assert js(c1, "/payment/direct-upi-verify", {"order_id": o1, "utr_number": "444455556666"}, t1).status_code == 200
    assert js(c2, "/payment/direct-upi-verify", {"order_id": o2, "utr_number": "444455556666"}, t2).status_code == 400
    assert js(c2, "/payment/direct-upi-verify", {"order_id": o1, "utr_number": "777788889999"}, t2).status_code == 404

def test_students_cannot_see_each_others_documents():
    c1, t1 = student("iso1@t.co"); c2, t2 = student("iso2@t.co")
    r = c1.post("/student/workspace/upload", data={"file": (io.BytesIO(b"Mitochondria produce ATP in cells."), "a.txt"), "subject": "Bio", "csrf_token": t1}, content_type="multipart/form-data")
    with app.app_context(): did = Document.query.filter_by(user_id=user("iso1@t.co").id).first().id
    assert c1.get(f"/student/workspace/document/{did}").status_code == 200
    assert c2.get(f"/student/workspace/document/{did}").status_code == 404
    assert js(c2, "/api/ai/generate-notes", {"document_id": did}, t2).status_code in (404, 503)


def test_free_account_can_upload_more_than_three_documents():
    client, csrf_token = student("manyuploads@t.co")
    with app.app_context():
        account = User.query.filter_by(email="manyuploads@t.co").one()
        account.free_uploads_used = 3
        db.session.add_all([
            Document(
                user_id=account.id,
                original_name=f"old-{index}.txt",
                stored_name=f"old-{index}.txt",
                file_type="txt",
                file_size=20
            )
            for index in range(3)
        ])
        db.session.commit()

    response = client.post(
        "/student/workspace/upload",
        data={
            "file": (io.BytesIO(b"Additional study material for upload."), "fourth.txt"),
            "subject": "General",
            "csrf_token": csrf_token
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 302
    with app.app_context():
        account = User.query.filter_by(email="manyuploads@t.co").one()
        assert Document.query.filter_by(user_id=account.id).count() == 4
        assert account.can_upload is True
        assert account.uploads_remaining == -1


def test_supabase_upload_url_is_scoped_to_logged_in_user(monkeypatch):
    client, csrf_token = student("signedupload@t.co")
    monkeypatch.setitem(app.config, "SUPABASE_STORAGE_ENABLED", True)
    requested_keys = []

    def fake_create_upload_url(object_key):
        requested_keys.append(object_key)
        return "https://storage.example/signed-upload"

    monkeypatch.setattr("routes.student.create_supabase_upload_url", fake_create_upload_url)
    response = js(
        client,
        "/student/workspace/upload-url",
        {"filename": "lecture notes.PDF"},
        csrf_token
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["signed_url"] == "https://storage.example/signed-upload"
    assert payload["filename"] == "lecture_notes.PDF"
    assert requested_keys == [payload["object_key"]]
    assert re.fullmatch(rf'{user("signedupload@t.co").id}/[0-9a-f]{{32}}\.pdf', payload["object_key"])


def test_supabase_upload_completion_checks_owner_and_file_size(monkeypatch, tmp_path):
    client, csrf_token = student("completeupload@t.co")
    monkeypatch.setitem(app.config, "SUPABASE_STORAGE_ENABLED", True)
    content = b"Photosynthesis converts light energy into chemical energy."
    object_key = f'{user("completeupload@t.co").id}/{"a" * 32}.txt'
    local_path = tmp_path / "upload.txt"

    def fake_download(key, suffix):
        assert key == object_key
        local_path.write_bytes(content)
        return str(local_path), len(content)

    monkeypatch.setattr("routes.student.download_supabase_object", fake_download)
    invalid_size = js(
        client,
        "/student/workspace/upload-complete",
        {"object_key": object_key, "filename": "notes.txt", "file_size": len(content) + 1},
        csrf_token
    )
    assert invalid_size.status_code == 400
    assert not local_path.exists()

    other_user_client, other_user_token = student("othercompleteupload@t.co")
    unauthorized = js(
        other_user_client,
        "/student/workspace/upload-complete",
        {"object_key": object_key, "filename": "notes.txt", "file_size": len(content)},
        other_user_token
    )
    assert unauthorized.status_code == 400

    completed = js(
        client,
        "/student/workspace/upload-complete",
        {"object_key": object_key, "filename": "notes.txt", "file_size": len(content)},
        csrf_token
    )
    assert completed.status_code == 200
    with app.app_context():
        document = Document.query.filter_by(user_id=user("completeupload@t.co").id).one()
        assert document.stored_name == f"supabase:{object_key}"
        assert document.content_text == content.decode()
        assert document.file_size == len(content)
    assert not local_path.exists()


def test_supabase_document_preview_and_delete_use_storage(monkeypatch):
    client, csrf_token = student("cloudpreview@t.co")
    monkeypatch.setitem(app.config, "SUPABASE_STORAGE_ENABLED", True)
    object_key = f'{user("cloudpreview@t.co").id}/{"b" * 32}.pdf'
    with app.app_context():
        document = Document(
            user_id=user("cloudpreview@t.co").id,
            original_name="notes.pdf",
            stored_name=f"supabase:{object_key}",
            file_type="pdf",
            file_size=20
        )
        db.session.add(document)
        db.session.commit()
        document_id = document.id

    monkeypatch.setattr(
        "routes.student.create_supabase_download_url",
        lambda key: f"https://storage.example/{key}"
    )
    preview = client.get(f"/student/workspace/file/{document_id}")
    assert preview.status_code == 302
    assert preview.headers["Location"] == f"https://storage.example/{object_key}"
    assert preview.headers["X-Frame-Options"] == "SAMEORIGIN"

    deleted_keys = []
    monkeypatch.setattr("routes.student.delete_supabase_object", deleted_keys.append)
    client.post(
        f"/student/workspace/document/{document_id}/delete",
        data={"csrf_token": csrf_token}
    )
    assert deleted_keys == [object_key]
    with app.app_context():
        assert db.session.get(Document, document_id) is None

def test_student_cannot_use_admin_area():
    c, t = student("noadmin@t.co")
    assert c.get("/admin/payments").status_code == 302
    assert c.get("/admin/dashboard").status_code == 302

def test_oversize_upload_rejected():
    c, t = student("big@t.co")
    c.post("/student/workspace/upload", data={"file": (io.BytesIO(b"x" * (5 * 1024 * 1024)), "big.txt"), "subject": "G", "csrf_token": t}, content_type="multipart/form-data")
    with app.app_context(): assert Document.query.filter_by(user_id=user("big@t.co").id).count() == 0

def test_upload_file_size_limit_is_enforced(monkeypatch):
    c, t = student("filelimit@t.co")
    monkeypatch.setitem(app.config, "MAX_UPLOAD_FILE_SIZE", 1024 * 1024)
    response = c.post(
        "/student/workspace/upload",
        data={
            "file": (io.BytesIO(b"x" * (1024 * 1024 + 1)), "large.txt"),
            "subject": "General",
            "csrf_token": t
        },
        content_type="multipart/form-data",
        follow_redirects=True
    )
    assert b"Maximum file size is 1 MB." in response.data
    with app.app_context():
        assert Document.query.filter_by(user_id=user("filelimit@t.co").id).count() == 0

def test_ai_without_key_is_clean_error():
    c, t = student("aitester@t.co"); r = js(c, "/api/ai/chat", {"message": "hi"}, t)
    assert r.status_code == 503 and "OPENROUTER_API_KEY" in r.get_json()["error"]

def test_login_is_throttled():
    c = app.test_client(); t = token(c, "/auth/login")
    for _ in range(5): post(c, "/auth/login", {"email": "alice1@t.co", "password": "wrong"}, t)
    assert post(c, "/auth/login", {"email": "alice1@t.co", "password": PW}, t).status_code == 429

def test_logout_is_post_only():
    c, t = student("out@t.co")
    assert c.get("/auth/logout").status_code == 405
    post(c, "/auth/logout", {}, t); assert c.get("/student/dashboard").status_code == 302

def test_admin_can_reset_student_password():
    student("reset@t.co"); ac, at = admin(); uid = user("reset@t.co").id
    post(ac, f"/admin/students/{uid}/reset-password", {}, at)
    c = app.test_client(); t = token(c, "/auth/login")
    assert post(c, "/auth/login", {"email": "reset@t.co", "password": PW}, t).status_code == 200   # old password no longer works

def test_seo_files():
    c = app.test_client()
    assert "Disallow: /student/" in c.get("/robots.txt").data.decode()
    assert "<urlset" in c.get("/sitemap.xml").data.decode()
    for p in ("/terms", "/privacy", "/refund", "/"): assert c.get(p).status_code == 200


def test_registration_requires_terms_consent():
    c = app.test_client()
    t = token(c, "/auth/register")
    response = post(c, "/auth/register", {
        "full_name": "No Consent", "username": "noconsent", "email": "noconsent@t.co",
        "password": PW, "confirm_password": PW
    }, t)
    assert b"agree to the Terms and Privacy Policy" in response.data
    assert user("noconsent@t.co") is None


def test_password_reset_is_generic_hashed_expiring_and_single_use(monkeypatch):
    student("passwordreset1@t.co")
    sent = []
    monkeypatch.setattr("routes.auth.send_email", lambda recipient, subject, body: sent.append((recipient, subject, body)))
    c = app.test_client()
    t = token(c, "/auth/forgot-password")
    existing = c.post("/auth/forgot-password", data={"email": "passwordreset1@t.co", "csrf_token": t}, follow_redirects=True)
    existing_text = existing.data.decode()
    t = token(c, "/auth/forgot-password")
    unknown = c.post("/auth/forgot-password", data={"email": "unknown-reset@t.co", "csrf_token": t}, follow_redirects=True)
    assert "If an account matches that email" in existing_text
    assert "If an account matches that email" in unknown.data.decode()
    assert len(sent) == 1

    reset_link = re.search(r'/auth/reset-password/(\S+)', sent[0][2]).group(1)
    raw_hash = hashlib.sha256(reset_link.encode()).hexdigest()
    with app.app_context():
        from models import PasswordResetToken
        reset_record = PasswordResetToken.query.filter_by(token_hash=raw_hash).one()
        assert reset_record.used_at is None
        assert len(reset_record.token_hash) == 64 and reset_link not in reset_record.token_hash

    path = f"/auth/reset-password/{reset_link}"
    t = token(c, path)
    post(c, path, {"password": "NewPassw0rd!", "confirm_password": "NewPassw0rd!"}, t)
    with app.app_context():
        from models import PasswordResetToken
        reset_record = PasswordResetToken.query.filter_by(token_hash=raw_hash).one()
        assert reset_record.used_at is not None
        assert user("passwordreset1@t.co").check_password("NewPassw0rd!")
    assert c.get(path).status_code == 302


def test_email_verification_uses_signed_token():
    c, _ = student("verifyemail1@t.co")
    with app.app_context():
        import routes.auth as auth
        account = user("verifyemail1@t.co")
        signed = auth._token_serializer().dumps({"user_id": account.id, "email": account.email})
        assert not account.is_verified
    response = c.get(f"/auth/verify-email/{signed}")
    assert response.status_code == 302
    with app.app_context():
        account = user("verifyemail1@t.co")
        assert account.is_verified and account.email_verified_at is not None


def test_manual_upi_is_the_only_payment_flow_and_approval_is_idempotent(monkeypatch):
    c, t = student("manualupi1@t.co")
    assert "RAZORPAY_KEY_ID" not in app.config
    assert "RAZORPAY_KEY_SECRET" not in app.config
    created = js(c, "/payment/create-order", {"plan_type": "monthly"}, t)
    assert created.status_code == 200
    order = created.get_json()
    assert order["gateway"] == "upi_manual"
    assert order["upi_id"] == "student-test@upi"
    assert c.post("/payment/webhook", data=b"{}").status_code == 404

    sent = []
    monkeypatch.setattr("routes.payment.send_email", lambda *args: sent.append(args))
    with app.app_context():
        sub_id = Subscription.query.filter_by(order_id=order["order_id"]).one().id

    assert js(c, "/payment/direct-upi-verify", {
        "order_id": order["order_id"], "utr_number": "987654321012"
    }, t).status_code == 200
    admin_client, admin_token = admin()
    post(admin_client, f"/admin/payments/{sub_id}/approve", {}, admin_token)
    with app.app_context():
        sub = db.session.get(Subscription, sub_id)
        activated_at = sub.starts_at
        assert sub.payment_status == "paid" and sub.is_active
        assert SubscriptionActivation.query.filter_by(subscription_id=sub_id).count() == 1

    post(admin_client, f"/admin/payments/{sub_id}/approve", {}, admin_token)
    with app.app_context():
        sub = db.session.get(Subscription, sub_id)
        assert sub.starts_at == activated_at
        assert SubscriptionActivation.query.filter_by(subscription_id=sub_id).count() == 1
    assert len(sent) == 1


def test_upi_order_requires_server_configuration(monkeypatch):
    monkeypatch.setitem(app.config, "UPI_ID", "")
    c, t = student("noupiid1@t.co")
    response = js(c, "/payment/create-order", {"plan_type": "monthly"}, t)
    assert response.status_code == 503
    assert "Set UPI_ID" in response.get_json()["error"]
def test_ai_provider_errors_are_actionable():
    from routes.api import ai_error_response

    class ProviderError(Exception):
        def __init__(self, message, status_code):
            super().__init__(message)
            self.status_code = status_code

    class APITimeoutError(Exception):
        pass

    cases = [
        (ProviderError("Incorrect API key", 401), 401, "API key"),
        (ProviderError("Quota exceeded", 429), 429, "quota"),
        (ProviderError("The model does not exist", 404), 400, "OPENROUTER_MODEL"),
        (APITimeoutError("Request timed out"), 504, "timed out"),
    ]
    with app.test_request_context("/"):
        for exc, expected_status, expected_text in cases:
            response, status = ai_error_response(exc)
            assert status == expected_status
            assert expected_text.lower() in response.get_json()["error"].lower()


def test_openrouter_provider_uses_configured_model(monkeypatch):
    from routes.api import require_ai_client

    client_options = {}
    class FakeOpenAI:
        def __init__(self, **kwargs):
            client_options.update(kwargs)

    monkeypatch.setitem(app.config, "OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setitem(app.config, "OPENROUTER_MODEL", "test/model")
    monkeypatch.setattr("openai.OpenAI", FakeOpenAI)

    with app.test_request_context("/"):
        client, model, error = require_ai_client()

    assert error is None
    assert isinstance(client, FakeOpenAI)
    assert model == "test/model"
    assert client_options["api_key"] == "test-openrouter-key"
    assert client_options["base_url"] == "https://openrouter.ai/api/v1"
    assert client_options["default_headers"] == {
        "HTTP-Referer": "https://smartstudy.ai",
        "X-OpenRouter-Title": "SmartStudy.ai",
    }


def test_openrouter_provider_reports_missing_key(monkeypatch):
    from routes.api import require_ai_client

    monkeypatch.setitem(app.config, "OPENROUTER_API_KEY", "")
    monkeypatch.setenv("OPENROUTER_API_KEY", "")

    with app.test_request_context("/"):
        client, model, error = require_ai_client()
        response, status = error

    assert client is None and model is None
    assert status == 503
    assert "OPENROUTER_API_KEY" in response.get_json()["error"]


def test_openrouter_vision_uses_compatible_multimodal_api():
    from routes.api import generate_vision_response
    from types import SimpleNamespace

    request_data = {}
    class FakeCompletions:
        def create(self, **kwargs):
            request_data.update(kwargs)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Analyzed image"))]
            )

    client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))

    with app.test_request_context("/"):
        result = generate_vision_response(
            client, "test/vision-model", "Analyze this", [("image/png", b"image-bytes")], 100
        )

    assert result == "Analyzed image"
    assert request_data["model"] == "test/vision-model"
    assert request_data["messages"][0]["content"] == [
        {"type": "text", "text": "Analyze this"},
        {
            "type": "image_url",
            "image_url": {"url": "data:image/png;base64,aW1hZ2UtYnl0ZXM="},
        },
    ]


def test_legacy_user_schema_migrates_without_dropping_data(tmp_path):
    from schema_migrations import migrate_legacy_columns

    engine = create_engine(f"sqlite:///{(tmp_path / 'legacy.sqlite').as_posix()}")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(120) NOT NULL)"
        )
        connection.exec_driver_sql("INSERT INTO users (id, email) VALUES (1, 'existing@t.co')")
    migrate_legacy_columns(engine)
    columns = {column['name'] for column in inspect(engine).get_columns('users')}
    with engine.connect() as connection:
        existing_email = connection.exec_driver_sql("SELECT email FROM users WHERE id = 1").scalar_one()
    assert {'email_verified_at', 'consent_at'} <= columns
    assert existing_email == 'existing@t.co'
    engine.dispose()


def test_database_url_supports_postgres_provider_formats(monkeypatch):
    from extensions import _database_uri_from_env

    monkeypatch.setenv('DATABASE_URL', 'postgres://user:pass@host/db')
    assert _database_uri_from_env() == 'postgresql+psycopg://user:pass@host/db'

    monkeypatch.setenv('DATABASE_URL', 'postgresql://user:pass@host/db')
    assert _database_uri_from_env() == 'postgresql+psycopg://user:pass@host/db'

    monkeypatch.setenv('DATABASE_URL', 'postgresql+psycopg://user:pass@host/db')
    assert _database_uri_from_env() == 'postgresql+psycopg://user:pass@host/db'

    monkeypatch.setenv('DATABASE_URL', '')
    assert _database_uri_from_env() == 'sqlite:///smartstudy.db'


def test_scanned_pdf_without_ai_key_shows_clear_message():
    student("scanpdf1@t.co")
    from pypdf import PdfWriter

    pdf_buffer = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.write(pdf_buffer)
    c = app.test_client()
    token_value = token(c, "/auth/login")
    post(c, "/auth/login", {"email": "scanpdf1@t.co", "password": PW}, token_value)
    csrf_token = token(c, "/student/workspace")
    response = c.post(
        "/student/workspace/upload",
        data={
            "file": (io.BytesIO(pdf_buffer.getvalue()), "scan.pdf"),
            "subject": "Biology",
            "csrf_token": csrf_token
        },
        content_type="multipart/form-data",
        follow_redirects=True
    )
    assert b"OPENROUTER_API_KEY" in response.data
    with app.app_context():
        document = Document.query.filter_by(original_name="scan.pdf").one()
        assert not document.is_processed
        assert document.page_count == 1


def test_mixed_pdf_extracts_text_and_analyzes_sparse_pages(monkeypatch):
    class FakePage:
        def __init__(self, text, images=None):
            self.text = text
            self.images = images or []

        def extract_text(self, extraction_mode):
            assert extraction_mode == "layout"
            return self.text

    class FakeReader:
        is_encrypted = False
        pages = [
            FakePage(
                "This page has enough selectable text, but also contains an important chart.",
                images=["chart.png"]
            ),
            FakePage(""),
        ]

    monkeypatch.setattr("pypdf.PdfReader", lambda _file: FakeReader())
    monkeypatch.setattr(
        "routes.student.transcribe_scanned_pdf",
        lambda _path, _subject, _filename, page_numbers: (
            "Page 2\nDiagram labels and an explanation of the diagram.", None
        ) if page_numbers == [1, 2] else ("", "Unexpected page list.")
    )
    client, csrf_token = student("mixedpdf@t.co")
    response = client.post(
        "/student/workspace/upload",
        data={
            "file": (io.BytesIO(b"fake pdf"), "mixed.pdf"),
            "subject": "Biology",
            "csrf_token": csrf_token
        },
        content_type="multipart/form-data",
        follow_redirects=True
    )
    assert response.status_code == 200
    with app.app_context():
        document = Document.query.filter_by(original_name="mixed.pdf").one()
        document_id = document.id
        original_file_path = os.path.join(
            app.config["UPLOAD_FOLDER"], str(document.user_id), document.stored_name
        )
        assert document.is_processed
        assert document.page_count == 2
        assert "selectable text" in document.content_text
        assert "Diagram labels" in document.content_text

    document_page = client.get(f"/student/workspace/document/{document_id}")
    assert b"function switchDocTab(tab)" in document_page.data
    assert b"initializePdfPreview();" in document_page.data

    pdf_response = client.get(f"/student/workspace/file/{document_id}")
    assert pdf_response.status_code == 200
    assert pdf_response.headers["X-Frame-Options"] == "SAMEORIGIN"
    pdf_response.close()

    os.remove(original_file_path)
    missing_response = client.get(f"/student/workspace/file/{document_id}")
    assert missing_response.status_code == 404
    assert missing_response.get_json()["error"].startswith("The original upload is no longer available")


def test_long_document_chunks_cover_all_source_content():
    from routes.api import split_text_into_chunks

    source = "first page\n" + ("body paragraph.\n" * 800) + "LAST_PAGE_SENTINEL"
    chunks = split_text_into_chunks(source, max_chars=500)

    assert len(chunks) > 1
    assert all(len(chunk) <= 500 for chunk in chunks)
    assert "".join(chunks) == source
    assert "LAST_PAGE_SENTINEL" in chunks[-1]


def test_summary_generation_sends_every_chunk_to_provider():
    from types import SimpleNamespace
    from routes.api import generate_document_material

    submitted_sources = []

    class FakeCompletions:
        def create(self, **kwargs):
            submitted_sources.append(kwargs["messages"][-1]["content"])
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Section summary"))]
            )

    client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    source = "FIRST_PAGE_SENTINEL\n" + ("biology content. " * 900) + "\nLAST_PAGE_SENTINEL"

    result = generate_document_material(
        client, "test-model", "biology.pdf", "Biology", source, "summary"
    )

    assert result == "Section summary"
    assert any("FIRST_PAGE_SENTINEL" in item for item in submitted_sources)
    assert any("LAST_PAGE_SENTINEL" in item for item in submitted_sources)
    assert len(submitted_sources) > 2


def test_youtube_video_links_are_validated():
    from routes.student import extract_youtube_video_id

    assert extract_youtube_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10") == "dQw4w9WgXcQ"
    assert extract_youtube_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_youtube_video_id("https://youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"

    for invalid_url in (
        "https://example.com/watch?v=dQw4w9WgXcQ",
        "https://youtu.be/too-short",
        "javascript://youtube.com/watch?v=dQw4w9WgXcQ",
    ):
        with pytest.raises(ValueError):
            extract_youtube_video_id(invalid_url)


def test_youtube_study_material_is_saved_with_its_source(monkeypatch):
    from routes import student as student_routes

    client, csrf_token = student("youtubenotes@t.co")
    transcript = "A useful lecture transcript explaining a key scientific concept. " * 4
    generated_material = []

    monkeypatch.setattr(student_routes, "fetch_youtube_transcript", lambda video_id: transcript)
    monkeypatch.setattr(
        "routes.api.require_ai_client",
        lambda: (object(), "test-model", None)
    )

    def generate_material(client, model, title, subject, content, material_type):
        generated_material.append(material_type)
        return "## Video notes\n- Key concept" if material_type == "notes" else "A clear video summary."

    monkeypatch.setattr("routes.api.generate_document_material", generate_material)
    workspace = client.get("/student/workspace")
    assert workspace.status_code == 200
    assert b'id="youtube-form"' in workspace.data

    response = post(
        client,
        "/student/workspace/youtube",
        {"video_url": "https://youtu.be/dQw4w9WgXcQ", "subject": "Biology"},
        csrf_token
    )

    assert response.status_code == 302
    assert generated_material == ["notes", "summary"]

    with app.app_context():
        document = Document.query.filter_by(file_type="youtube").one()
        document_id = document.id
        note = document.notes.one()
        assert document.user_id == user("youtubenotes@t.co").id
        assert document.stored_name == "dQw4w9WgXcQ"
        assert document.content_text == transcript
        assert document.summary == "A clear video summary."
        assert note.is_ai_generated is True
        assert note.content == "## Video notes\n- Key concept"

    document_page = client.get(response.headers["Location"])
    assert b"youtube-nocookie.com/embed/dQw4w9WgXcQ" in document_page.data
    assert b"Video transcript" in document_page.data
    assert client.get(f"/student/workspace/file/{document_id}").status_code == 404

    delete_token = token(client, "/student/workspace")
    delete_response = post(
        client,
        f"/student/workspace/document/{document_id}/delete",
        {},
        delete_token
    )
    assert delete_response.status_code == 302
    with app.app_context():
        assert Document.query.filter_by(file_type="youtube").count() == 0
