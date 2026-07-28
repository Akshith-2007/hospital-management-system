"""Runs the Hospital App as a Windows service (via pywin32), serving with
Waitress. See README.md "Run as a Windows service" for install instructions.

IMPORTANT: run this with SYSTEM Python (plain `python`), not the venv's
python.exe. pythonservice.exe bootstraps pywin32 against whichever Python
actually launches it, and that only works reliably against a normal,
registry-registered install — not a virtualenv. The app's own dependencies
(Django, Waitress, ReportLab) still come from the venv; its site-packages is
appended to sys.path below, deliberately *after* importing pywin32 itself, so
it can never shadow the system pywin32 install with the venv's copy.

Usage (from an elevated/Administrator PowerShell):
    python winservice.py install        # register the service
    python winservice.py start          # start it
    python winservice.py stop           # stop it
    python winservice.py remove         # uninstall it
    python winservice.py debug          # run in the foreground for troubleshooting
    python winservice.py --startup auto install   # auto-start on boot
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

import servicemanager
import win32event
import win32service
import win32serviceutil

# Only add the venv's site-packages now, appended (not inserted first) so it
# can't shadow the system pywin32 modules just imported above.
_VENV_SITE_PACKAGES = os.path.join(BASE_DIR, 'venv', 'Lib', 'site-packages')
if os.path.isdir(_VENV_SITE_PACKAGES) and _VENV_SITE_PACKAGES not in sys.path:
    sys.path.append(_VENV_SITE_PACKAGES)
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)


class HospitalAppService(win32serviceutil.ServiceFramework):
    _svc_name_ = 'HospitalApp'
    _svc_display_name_ = 'Hospital App (Django + Waitress)'
    _svc_description_ = (
        'Serves the Hospital App Django web application locally via Waitress.'
    )

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.server = None

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        if self.server is not None:
            self.server.close()

    def SvcDoRun(self):
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, ''),
        )
        # Working directory defaults to System32 for services — anchor it to
        # the project directory so relative paths (db.sqlite3, media/) resolve.
        os.chdir(BASE_DIR)
        try:
            from serve_waitress import build_server
            self.server = build_server()
            # Must tell the SCM we're actually up before blocking in server.run() —
            # otherwise it waits for this signal and eventually times out with
            # "The service did not respond to the start or control request".
            self.ReportServiceStatus(win32service.SERVICE_RUNNING)
            self.server.run()
        except Exception:
            import traceback
            servicemanager.LogErrorMsg(f"{self._svc_name_} crashed:\n{traceback.format_exc()}")
            raise


if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(HospitalAppService)
