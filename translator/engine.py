"""Starts the engine (llama-server from llama.cpp) and gets translations from it.

The engine is a separate program that keeps the model in the graphics memory. We talk to it
over HTTP on a port that only this computer can reach.
"""

import http.client
import json
import os
import secrets
import socket
import subprocess
import threading
import time

from translator import config
from translator.errors import TranslatorError
from translator.windows_job import stop_together_with_us

_HEALTH_CHECK_PAUSE_SECONDS = 0.2
_HEALTH_CHECK_TIMEOUT_SECONDS = 5
# Long enough for the engine to wake up and load the model again
_ANSWER_TIMEOUT_SECONDS = 180
_LAST_LINE = b"data: [DONE]"


class EngineCrashError(TranslatorError):
    """The engine ended while it was loading a model."""


class Engine:
    """One running llama-server with one model. Two models do not fit in the memory."""

    def __init__(self):
        self._process = None
        self._port = None
        self._loaded_model = None  # None while nothing is loaded completely
        # Other programs and web pages do not know this key, so they cannot use the engine
        self._secret_key = secrets.token_hex()
        self._start_lock = threading.Lock()

    def is_ready(self, model):
        return self._loaded_model == model and self._is_running()

    def make_ready(self, model):
        """Load the model if needed, and wait for it. Returns the port to talk to.

        Each start gets a new port. So after a change of the model, old work gets an error
        instead of answers from the wrong model.
        """
        with self._start_lock:
            if not self.is_ready(model):
                self._loaded_model = None
                self._load_with_second_try(model)
                self._loaded_model = model
            return self._port

    def stop(self):
        if self._is_running():
            self._process.terminate()
            self._process.wait()

    def stream_answer(self, port, prompt, max_output_tokens, stop_signal):
        """Yield the answer of the model bit by bit, while the model writes it.

        After stop_signal.stop() we hang up, and the engine stops working on this answer.
        """
        connection = _connect(port, _ANSWER_TIMEOUT_SECONDS)
        try:
            connection.connect()
            with stop_signal.waking_up_with(lambda: _hang_up(connection)):
                if not stop_signal.is_stopped():
                    yield from self._read_answer(connection, prompt, max_output_tokens)
        except (OSError, http.client.HTTPException) as error:
            # When we hung up ourselves, the broken connection is not a problem
            if not stop_signal.is_stopped():
                raise TranslatorError(
                    "The translation engine stopped answering. Press Translate to try again."
                ) from error
        finally:
            connection.close()

    # ---- Starting ----

    def _is_running(self):
        return self._process is not None and self._process.poll() is None

    def _load_with_second_try(self, model):
        """A crash while loading is mostly bad luck: another program used the graphics card."""
        try:
            self._load(model)
        except EngineCrashError:
            self._load(model)

    def _load(self, model):
        self.stop()
        self._start(model)
        self._wait_until_loaded()

    def _start(self, model):
        if not config.ENGINE_FILE.exists():
            raise TranslatorError(
                "llama.cpp is missing. Put it in the engine folder; README.md explains how."
            )
        if not model.file.exists():
            raise TranslatorError(
                f"The model {model.file_name} is missing. In the Local_Translator folder, run: "
                "uv run python tools/download_models.py"
            )
        self._port = _find_free_port()
        with open(config.ENGINE_LOG_FILE, "wb") as log_file:
            self._process = subprocess.Popen(
                _make_engine_command(model, self._port),
                stdin=subprocess.DEVNULL,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                env={**os.environ, "LLAMA_API_KEY": self._secret_key},
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        stop_together_with_us(self._process)

    def _wait_until_loaded(self):
        deadline = time.monotonic() + config.ENGINE_START_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if not self._is_running():
                raise EngineCrashError(
                    "The translation engine could not start. Close other programs that use the "
                    "graphics card, then try again. The file engine.log shows the details."
                )
            if self._answers_health_check():
                return
            time.sleep(_HEALTH_CHECK_PAUSE_SECONDS)
        self.stop()
        raise TranslatorError("Loading the model took too long. Press Translate to try again.")

    def _answers_health_check(self):
        connection = _connect(self._port, _HEALTH_CHECK_TIMEOUT_SECONDS)
        try:
            connection.request("GET", "/health")
            return connection.getresponse().status == http.client.OK
        except (OSError, http.client.HTTPException):
            return False
        finally:
            connection.close()

    # ---- Talking ----

    def _read_answer(self, connection, prompt, max_output_tokens):
        for line in self._send_prompt(connection, prompt, max_output_tokens):
            if line.strip() == _LAST_LINE:
                return
            yield from _read_stream_line(line)
        # Without this check, half a translation would look like a complete one
        raise http.client.HTTPException("The answer ended too early")

    def _send_prompt(self, connection, prompt, max_output_tokens):
        request = {
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            "max_tokens": max_output_tokens,
            # Always take the most likely word: exact, and the same text gives the same result
            "temperature": 0,
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._secret_key}",
        }
        connection.request("POST", "/v1/chat/completions", json.dumps(request), headers)
        response = connection.getresponse()
        if response.status != http.client.OK:
            details = response.read().decode("utf-8", "replace")
            raise TranslatorError(f"The translation engine refused the text: {details}")
        return response


def _connect(port, timeout_seconds):
    return http.client.HTTPConnection("127.0.0.1", port, timeout=timeout_seconds)


def _hang_up(connection):
    try:
        # Unlike close(), this also wakes up a thread that is reading from the connection
        connection.sock.shutdown(socket.SHUT_RDWR)
    except (OSError, AttributeError):
        pass  # it was closed already


def _make_engine_command(model, port):
    slots = config.PIECES_AT_THE_SAME_TIME
    # We do not say how much of the model goes on the graphics card. The engine then uses the
    # free graphics memory, except for the fit target, and puts the rest in the normal memory.
    return [
        str(config.ENGINE_FILE),
        *("--model", str(model.file)),
        *("--host", "127.0.0.1"),
        *("--port", str(port)),
        *("--parallel", str(slots)),
        *("--ctx-size", str(slots * config.CONTEXT_TOKENS_PER_PIECE)),
        *("--sleep-idle-seconds", str(config.IDLE_SECONDS_BEFORE_SLEEP)),
        # Read the whole model at the start. The normal way reads parts of it later, which made
        # some translations slow and used 7 GB more memory in our test.
        *("--load-mode", "none"),
        "--offline",
        *("--fit-target", str(config.FREE_GRAPHICS_MEMORY_MB)),
        "--no-ui",
    ]


def _find_free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))  # 0 means: Windows chooses a free port
        return probe.getsockname()[1]


def _read_stream_line(line):
    """Yield the new text in one line of the answer, for example: data: {"choices": ...}"""
    prefix = b"data: "
    if not line.startswith(prefix):
        return
    message = json.loads(line[len(prefix) :])
    if "error" in message:
        raise TranslatorError("The translation engine had a problem. Press Translate to try again.")
    for choice in message.get("choices", []):
        if new_text := choice["delta"].get("content"):
            yield new_text
        if choice.get("finish_reason") == "length":
            raise TranslatorError(
                "A part of the text was too long to finish. Split it into shorter paragraphs."
            )
