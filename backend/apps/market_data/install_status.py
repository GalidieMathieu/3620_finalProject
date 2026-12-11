"""Local installer status and queue. The host worker owns downloads and imports."""

import json
from pathlib import Path
from time import time

from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.session_authentication import WorkspaceSessionAuthentication

from .models import ImportRun
from .table_files.attestation import VERSION

INSTALL = Path("/var/lib/northstar/install")
DATA = Path("/workspace/data")
MANIFEST_SHA = "4156623320e6bc9351e38f1ebf7cbf124c62dca2922f696e1deda8d710347800"


def installed():
    return ImportRun.objects.filter(
        contract_version=VERSION, status="validated", summary__complete=True,
        summary__sealed_manifest_sha256=MANIFEST_SHA,
    ).exists()


class InstallStatus(APIView):
    authentication_classes = [WorkspaceSessionAuthentication]
    permission_classes = [IsAuthenticated]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        return response

    def worker_state(self):
        try:
            return json.loads((INSTALL / "status.json").read_text(encoding="utf8"))
        except (OSError, ValueError):
            return {}

    def can_install(self, request, state):
        return bool(
            settings.DEBUG and state.get("operator") == request.user.get_username()
            and time() - state.get("heartbeat", 0) < 15
        )

    def get(self, request):
        if not settings.DEBUG:
            return Response({"detail": "The local installer is unavailable."}, status=404)
        state = self.worker_state()
        allowed = self.can_install(request, state)
        owner = state.get("operator") == request.user.get_username()
        queued = (INSTALL / "request").exists()
        active = (INSTALL / "request.active").exists()
        phase = state.get("phase", "idle") if owner else "idle"
        if owner and not allowed and (queued or active):
            phase = "interrupted"
        elif allowed and queued and not active:
            phase = "queued"
        return Response({
            "installed": installed(),
            "tables_on_disk": (DATA / "sql_ready/v1/manifest.json").is_file(),
            "evidence_on_disk": (DATA / "relocation_index.json").is_file() and
                (DATA / "reports/database_foundation/attestations_v1_1/index.json").is_file(),
            "automatic_available": allowed,
            "download_url": state.get("download_url", "") if owner else "",
            "download_bytes": state.get("download_bytes", 0) if owner else 0,
            "phase": phase,
            "message": state.get("message", "") if owner else "",
            "progress": state.get("progress") if owner else None,
        })

    def post(self, request):
        state = self.worker_state()
        if not self.can_install(request, state) or request.headers.get("Origin") not in settings.LOCAL_FRONTEND_ORIGINS:
            return Response({"detail": "Start the installer for this local account."}, status=403)
        if installed():
            return Response({"detail": "The research data is already installed."}, status=409)
        if (INSTALL / "request.active").exists() or state.get("phase") in ("download", "extract", "import", "checking"):
            return Response({"detail": "An installation is already running."}, status=409)
        try:
            (INSTALL / "request").touch(exist_ok=False)
        except FileExistsError:
            pass
        except OSError:
            return Response({"detail": "The installer could not accept the request."}, status=503)
        return Response({"phase": "queued"}, status=202)
