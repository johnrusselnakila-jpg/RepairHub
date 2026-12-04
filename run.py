from app import create_app

app = create_app()

if __name__ == "__main__":
    # Debug mode is disabled to avoid exposing interactive tracebacks.
    app.run(host="127.0.0.1", port=5000, debug=False)
