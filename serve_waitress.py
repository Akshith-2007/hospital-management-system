"""Serve the Hospital App with Waitress — a production-quality, pure-Python
WSGI server (unlike `manage.py runserver`, which Django explicitly warns not to
leave running unattended). Used directly for a quick foreground test, and
imported by winservice.py to run the same thing as a background Windows service.

Configurable via environment variables (note: for the Windows service, a
*Machine*-level env var change generally needs a full reboot before
services.exe hands it to a restarted service — so the default below is set
directly for LAN access rather than relying on that):
    HOSPITAL_APP_HOST  (default: 0.0.0.0 — reachable from other devices on
                         your network; set to 127.0.0.1 to restrict to this
                         machine only)
    HOSPITAL_APP_PORT  (default: 8000)
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hospital.settings')

DEFAULT_HOST = '0.0.0.0'
DEFAULT_PORT = 8000


def get_wsgi_app():
    import django
    django.setup()
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from django.core.wsgi import get_wsgi_application
    # waitress bypasses runserver's automatic static-file serving, so static/
    # assets (CSS) need to be served explicitly via StaticFilesHandler here.
    app = StaticFilesHandler(get_wsgi_application())

    # Temporary diagnostic logging (remove once LAN access is confirmed
    # working) — logs every request's start/finish so we can see whether
    # requests from other devices ever reach Django, and how long they take.
    import time
    log_path = os.path.join(BASE_DIR, 'waitress_access.log')

    def logged_app(environ, start_response):
        client = environ.get('REMOTE_ADDR')
        path = environ.get('PATH_INFO')
        t0 = time.time()
        with open(log_path, 'a') as f:
            f.write(f"{time.strftime('%H:%M:%S')} START {client} {path}\n")
        try:
            result = list(app(environ, start_response))
            with open(log_path, 'a') as f:
                f.write(f"{time.strftime('%H:%M:%S')} DONE  {client} {path} {time.time() - t0:.3f}s\n")
            return result
        except Exception as exc:
            with open(log_path, 'a') as f:
                f.write(f"{time.strftime('%H:%M:%S')} ERROR {client} {path} {exc!r}\n")
            raise

    return logged_app


def build_server(host=None, port=None):
    from waitress.server import create_server
    host = host or os.environ.get('HOSPITAL_APP_HOST', DEFAULT_HOST)
    port = int(port or os.environ.get('HOSPITAL_APP_PORT', DEFAULT_PORT))
    return create_server(get_wsgi_app(), host=host, port=port)


def run():
    server = build_server()
    print(f"Serving Hospital App on http://{server.effective_host}:{server.effective_port}/ (Ctrl+C to stop)")
    server.run()


if __name__ == '__main__':
    run()
