import runpy
import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from src import app as app_module

client = TestClient(app_module.app)


def test_unregister_participant_from_activity():
    activity = app_module.activities["Chess Club"]
    original_participants = list(activity["participants"])

    try:
        if not original_participants:
            activity["participants"] = ["temp@mergington.edu"]
            original_participants = ["temp@mergington.edu"]

        email = original_participants[0]
        response = client.delete(
            "/activities/Chess%20Club/unregister",
            params={"email": email},
        )

        assert response.status_code == 200
        assert response.json()["message"] == f"Unregistered {email} from Chess Club"
        assert email not in activity["participants"]
    finally:
        activity["participants"] = original_participants


def test_main_starts_uvicorn():
    with patch("src.app.uvicorn.run") as run_mock:
        app_module.main()

    run_mock.assert_called_once_with(app_module.app, host="0.0.0.0", port=8000, reload=False)


def test_activities_endpoint_disables_browser_caching():
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"


def test_save_activities_persists_to_disk(tmp_path):
    storage_file = tmp_path / "activities.json"
    app_module.ACTIVITIES_FILE = storage_file
    app_module.activities["Chess Club"]["participants"].append("persisted@mergington.edu")

    app_module.save_activities(app_module.activities)

    saved_data = json.loads(storage_file.read_text(encoding="utf-8"))
    assert "persisted@mergington.edu" in saved_data["Chess Club"]["participants"]


def test_script_entrypoint_registers_activities_route():
    with patch("uvicorn.run") as run_mock:
        module_globals = runpy.run_path("/workspaces/skills-getting-started-with-github-copilot/src/app.py", run_name="__main__")

    assert any(getattr(route, "path", None) == "/activities" for route in module_globals["app"].routes)
    run_mock.assert_called_once_with(module_globals["app"], host="0.0.0.0", port=8000, reload=False)
