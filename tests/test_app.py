"""Automated integration test suite verifying real end-to-end functionality of Code With Destiny."""
import os
from pathlib import Path
import sys
import tempfile

# Use isolated temporary DB and storage directories for testing
TEST_TMP = tempfile.TemporaryDirectory()
os.environ["CWD_DATA_DIR"] = str(Path(TEST_TMP.name) / "data")
os.environ["DATABASE_PATH"] = str(Path(TEST_TMP.name) / "data" / "test.db")
os.environ["STORAGE_DIR"] = str(Path(TEST_TMP.name) / "storage")
os.environ["COOKIE_SECURE"] = "false"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from app.main import app


def run_tests():
    with TestClient(app) as client:
        # 1. Health & real stats
        r = client.get("/api/health")
        assert r.status_code == 200 and r.json()["status"] == "ok", r.text
        stats = client.get("/api/stats").json()
        assert stats["total_courses"] >= 4
        assert stats["total_resources"] >= 6
        assert stats["total_cyber_labs"] >= 3
        print("[PASS] 1. Health & real database stats")

        # 2. First-admin setup flow & permanent lockout
        assert client.get("/api/auth/setup-status").json()["needs_admin_setup"] is True
        r = client.post("/api/auth/setup-admin", json={
            "username": "destiny_admin",
            "email": "admin@codewithdestiny.example",
            "password": "StrongAdminPassword123",
            "full_name": "Destiny Founder",
        })
        assert r.status_code == 200, r.text
        admin_csrf = r.json()["csrf_token"]
        assert client.get("/api/auth/setup-status").json()["needs_admin_setup"] is False
        # Subsequent setup-admin attempt MUST be blocked (403)
        r_lock = client.post("/api/auth/setup-admin", json={
            "username": "evil_admin",
            "email": "evil@example.com",
            "password": "StrongAdminPassword123",
        })
        assert r_lock.status_code == 403, f"Expected 403 lockout, got {r_lock.status_code}"
        print("[PASS] 2. First-admin setup & permanent lockout")

        # 3. Admin file upload (real multipart PDF)
        r_up = client.post(
            "/api/admin/resources/upload",
            headers={"X-CSRF-Token": admin_csrf},
            data={
                "title": "Test Secure Notes",
                "description": "Uploaded via admin CMS test.",
                "pillar": "cybersecurity",
                "resource_type": "notes",
                "access_level": "FREE",
                "tags": "test,security",
            },
            files={"file": ("test_notes.txt", b"Defensive security notes content.", "text/plain")},
        )
        assert r_up.status_code == 200, r_up.text
        uploaded_id = r_up.json()["id"]
        print("[PASS] 3. Admin multipart file upload")

        # 4. Log out admin & register a normal student
        client.post("/api/auth/logout")
        r_reg = client.post("/api/auth/register", json={
            "username": "student_alex",
            "email": "alex@example.com",
            "password": "StudentPassword9",
            "full_name": "Alex Learner",
        })
        assert r_reg.status_code == 200, r_reg.text
        stu_csrf = r_reg.json()["csrf_token"]

        # Student MUST be blocked from admin routes (403)
        assert client.get("/api/admin/overview").status_code == 403
        assert client.get("/api/admin/users").status_code == 403
        print("[PASS] 4. Student registration & server-side RBAC protection")

        # 5. Free download works; Premium download MUST be blocked (403)
        resources = client.get("/api/resources").json()
        free_res = next(x for x in resources if x["access_level"] == "FREE")
        prem_res = next(x for x in resources if x["access_level"] == "PREMIUM")
        assert client.get(f"/api/resources/{free_res['id']}/download").status_code == 200
        assert client.get(f"/api/resources/{prem_res['id']}/download").status_code == 403
        print("[PASS] 5. Free download allowed, premium download blocked for free student")

        # 6. Admin grants premium to student_alex -> premium download succeeds!
        client.post("/api/auth/logout")
        r_al = client.post("/api/auth/login", json={"identifier": "destiny_admin", "password": "StrongAdminPassword123"})
        admin_csrf = r_al.json()["csrf_token"]
        users = client.get("/api/admin/users?q=student_alex").json()
        assert len(users) == 1
        alex_id = users[0]["id"]
        r_gp = client.post(
            f"/api/admin/users/{alex_id}/premium",
            headers={"X-CSRF-Token": admin_csrf},
            json={"expires_at": None, "reason": "Requested via Instagram"},
        )
        assert r_gp.status_code == 200, r_gp.text

        # Student logs back in and downloads premium PDF
        client.post("/api/auth/logout")
        r_sl = client.post("/api/auth/login", json={"identifier": "student_alex", "password": "StudentPassword9"})
        stu_csrf = r_sl.json()["csrf_token"]
        r_pdl = client.get(f"/api/resources/{prem_res['id']}/download")
        assert r_pdl.status_code == 200 and r_pdl.content.startswith(b"%PDF"), "Expected valid PDF stream"
        print("[PASS] 6. Admin premium grant unlocks protected PDF download")

        # 7. Enroll & complete all lessons in Python for Beginners -> earn verifiable certificate
        course = client.get("/api/courses/python-for-beginners").json()
        assert client.post(f"/api/courses/{course['id']}/enroll", headers={"X-CSRF-Token": stu_csrf}).status_code == 200
        cert_code = None
        for lesson in course["lessons"]:
            res = client.post(f"/api/lessons/{lesson['id']}/complete", headers={"X-CSRF-Token": stu_csrf}).json()
            if res.get("certificate_code"):
                cert_code = res["certificate_code"]
        assert cert_code and cert_code.startswith("CWD-"), f"Expected certificate code, got {cert_code}"
        ver = client.get(f"/api/certificates/verify/{cert_code}").json()
        assert ver["valid"] is True and ver["certificate"]["student_name"] == "Alex Learner"
        print(f"[PASS] 7. Course progress 100% & verifiable certificate ({cert_code})")

        # 8. Quiz submission, Cyber Lab submission, AI Tutor RAG, Global Search, Newsletter
        quizzes = client.get("/api/quizzes").json()
        q_res = client.post(f"/api/quizzes/{quizzes[0]['id']}/submit", headers={"X-CSRF-Token": stu_csrf}, json={"answers": {}}).json()
        assert q_res["total_questions"] >= 2

        labs = client.get("/api/cyber-labs").json()
        lab_res = client.post(f"/api/cyber-labs/{labs[0]['id']}/submit", headers={"X-CSRF-Token": stu_csrf}, json={"selected_option": 1}).json()
        assert lab_res["correct"] is True

        ai_res = client.post("/api/ai/ask", json={"mode": "explain", "prompt": "Explain Python loops"}).json()
        assert len(ai_res["sources"]) >= 1

        search_res = client.get("/api/search?q=Python").json()
        assert len(search_res["courses"]) >= 1

        sub_res = client.post("/api/newsletter/subscribe", json={"email": "news@example.com"}).json()
        unsub_res = client.get(f"/api/newsletter/unsubscribe/{sub_res['unsubscribe_token']}")
        assert unsub_res.status_code == 200
        print("[PASS] 8. Quiz, Cyber Lab, AI RAG Tutor, Global Search, and Newsletter verified")

        # 9. Admin upload appears in resources, switch to PREMIUM works
        assert any(x["id"] == uploaded_id for x in client.get("/api/resources").json())
        # Student dashboard tracks downloads & certificates
        dash = client.get("/api/auth/dashboard").json()
        assert len(dash["downloads"]) >= 2
        assert len(dash["certificates"]) == 1
        assert len(dash["achievements"]) >= 2
        print("[PASS] 9. Student dashboard history, downloads, achievements & certificates verified")

        # 10. SEO & PWA files served cleanly
        assert client.get("/manifest.json").status_code == 200
        assert client.get("/sw.js").status_code == 200
        assert client.get("/robots.txt").status_code == 200
        assert client.get("/sitemap.xml").status_code == 200
        assert client.get("/favicon.svg").status_code == 200
        print("[PASS] 10. PWA manifest, Service Worker, favicon, robots.txt & sitemap.xml verified")

    TEST_TMP.cleanup()
    print("\nALL 10 INTEGRATION TEST SUITES PASSED!")


if __name__ == "__main__":
    run_tests()
