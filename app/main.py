"""WSGI entry point and local development server."""
if not __package__:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application import create_app
from app.settings import settings


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=settings.APP_PORT, debug=False)
