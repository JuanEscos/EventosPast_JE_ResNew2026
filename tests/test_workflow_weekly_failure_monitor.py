from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
pipeline = (ROOT / ".github" / "workflows" / "ejecucion_scraping.yml").read_text(encoding="utf-8")
watchdog_path = ROOT / ".github" / "workflows" / "monitor_ejecucion_scraping.yml"

assert watchdog_path.is_file(), "Falta el watchdog semanal del workflow"
watchdog = watchdog_path.read_text(encoding="utf-8")


def test_pipeline_imports_the_published_csv_into_flowdata():
    assert "aniadir_resultados_por_prueba_para_WP_a_JE_FlowData2026.php" in pipeline, (
        "El pipeline debe importar el CSV publicado en JE_FlowData2026"
    )

def test_weekly_watchdog_is_complete_and_handles_madrid_dst():
    required = [
        "0 7 * * 3",
        "0 8 * * 3",
        'ZoneInfo("Europe/Madrid")',
        "ejecucion_scraping.yml/runs?status=completed&per_page=1",
        "conclusion",
        "failed = False",
        "--connect-timeout 10",
        "--max-time 30",
        "--retry 2",
        'Authorization: Bearer ${{ github.token }}',
        "CURL_STATUS",
        'conclusion = "error del monitor"',
        "continue-on-error: true",
        "steps.check.outcome == 'failure'",
        "dawidd6/action-send-mail@4226df7daafa6fc901a43789c49bf7ab309066e7",
        "jescosq@gmail.com",
        "steps.check.outputs.failed == 'true'",
    ]
    missing = [fragment for fragment in required if fragment not in watchdog]
    assert not missing, f"Watchdog semanal incompleto: {missing}"
    assert "GH_TOKEN" not in watchdog

    permissions_block = watchdog.split("permissions:", 1)[1].split("jobs:", 1)[0]
    assert "actions: read" in permissions_block
    assert "contents:" not in permissions_block

    curl_block = watchdog.split("RESPONSE=$(curl", 1)[1].split("CURL_STATUS=$?", 1)[0]
    assert 'Authorization: Bearer ${{ github.token }}' in curl_block

    # En verano, 07:00 UTC son las 09:00 de Madrid; en invierno lo son las 08:00 UTC.
    madrid = ZoneInfo("Europe/Madrid")
    assert datetime(2026, 7, 1, 7, tzinfo=timezone.utc).astimezone(madrid).hour == 9
    assert datetime(2026, 7, 1, 8, tzinfo=timezone.utc).astimezone(madrid).hour != 9
    assert datetime(2026, 1, 7, 8, tzinfo=timezone.utc).astimezone(madrid).hour == 9
    assert datetime(2026, 1, 7, 7, tzinfo=timezone.utc).astimezone(madrid).hour != 9
