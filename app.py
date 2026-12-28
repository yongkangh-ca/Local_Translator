"""Starts Local Translator: a small web server that only this computer can reach.

It has three web addresses:
- /               the page (templates/index.html and static/)
- /api/prepare    loads a model, so the first translation does not have to wait
- /api/translate  gets a text and answers with the translation, bit by bit
The real work is in the translator folder. Nothing is ever sent to the internet.
"""

import json
import logging
import socket
import threading
import webbrowser

from flask import Flask, Response, jsonify, render_template, request

from translator import config
from translator.engine import Engine
from translator.errors import TranslatorError
from translator.languages import AUTOMATIC, LANGUAGES
from translator.models import MODELS
from translator.translation import Translator

BROWSER_DELAY_SECONDS = 1
# CSP (rules for what the page may load): only our own files, nothing from the internet
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_REQUEST_BYTES
# Other websites could point their own name at this computer; we answer only to these names
app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]
# Browsers must ask for new files each time, so changed code shows after a reload
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

engine = Engine()
translator = Translator(engine)


@app.get("/")
def show_page():
    return render_template("index.html", automatic=AUTOMATIC, languages=LANGUAGES, models=MODELS)


@app.post("/api/prepare")
def prepare_model():
    engine.make_ready(_read_model(_read_order()))
    return jsonify(isReady=True)


@app.post("/api/translate")
def translate():
    order = _read_order()
    language = order.get("language", AUTOMATIC)
    if language != AUTOMATIC and language not in LANGUAGES:
        raise TranslatorError("This language is not in the list. Choose another one.")
    events = translator.translate(
        model=_read_model(order),
        text=str(order.get("text", "")),
        requested_language=language,
        glossary_text=str(order.get("glossary", "")),
    )
    return Response(_write_lines(events), mimetype="application/x-ndjson")


def _read_order():
    # get_json accepts only JSON requests. Browsers do not let other websites send those here.
    order = request.get_json()
    if not isinstance(order, dict):
        raise TranslatorError("The text did not arrive. Please try again.")
    return order


def _read_model(order):
    model = MODELS.get(str(order.get("model")))
    if model is None:
        raise TranslatorError("This model is not in the list. Reload the page and try again.")
    return model


def _write_lines(events):
    """Send each event as one line of JSON."""
    try:
        for event in events:
            yield json.dumps(event) + "\n"
    finally:
        # Flask closes only this generator when the page hangs up, so we pass it on
        events.close()


@app.after_request
def add_security_rules(response):
    response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
    return response


@app.errorhandler(TranslatorError)
def show_known_error(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(413)
def show_too_big_error(_error):
    return jsonify(error="The text is too long. Translate it in several parts."), 413


def _is_already_running():
    with socket.socket() as connection:
        return connection.connect_ex((config.SERVER_HOST, config.SERVER_PORT)) == 0


def main():
    site_url = f"http://{config.SERVER_HOST}:{config.SERVER_PORT}/"
    if _is_already_running():
        print(f"Port {config.SERVER_PORT} is already in use, so Local Translator is probably open.")
        print("To start it fresh, close its other window first, then start again.")
        webbrowser.open(site_url)
        return
    print(f"Local Translator is running at {site_url}")
    print("Keep this window open while you translate. Close it to stop Local Translator.")
    # One line for each loaded file would hide the important messages
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    threading.Timer(BROWSER_DELAY_SECONDS, webbrowser.open, [site_url]).start()
    app.run(host=config.SERVER_HOST, port=config.SERVER_PORT, threaded=True)


if __name__ == "__main__":
    main()
