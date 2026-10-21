import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # Local development only. On Render use:  gunicorn run:app --workers 1 --threads 4
    # debug stays OFF unless you explicitly set FLASK_DEBUG=1 on your own PC.
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
