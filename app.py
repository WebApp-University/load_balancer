from flask import Flask, request, Response
import requests
from flask_cors import CORS
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)
CORS(app)


SERVERS = os.getenv("SERVERS", "").split(",")
SERVERS = [s.strip() for s in SERVERS if s.strip()]
PORT = int(os.getenv("PORT", ""))
HOST = os.getenv("HOST", "")


def get_load(server_url):

    try:
        r = requests.get(f"{server_url}/api/system/load/", timeout = 1)
        r.raise_for_status()
        data = r.json()
        return data["cpu"] + data["queued_tasks"] * 10

    except Exception:
        return float("inf")


def choose_server():
    loads = {s: get_load(s) for s in SERVERS}
    return min(loads, key=loads.get)


@app.route("/<path:path>", methods=["GET", "POST", "PUT", "DELETE"])
def proxy(path):
    server = choose_server()
    url = f"{server}/{path}"
    if not url.endswith('/') and path in ['api/system/load']:
        url += '/'

    resp = requests.request(
        method = request.method,
        url = url,
        headers = {key: value for key, value in request.headers if key != 'Host'},
        data = request.get_data(),
        cookies = request.cookies,
        allow_redirects = False
    )

    excluded_headers = ["content-encoding", "content-length", "transfer-encoding", "connection"]
    headers = [(name, value) for (name, value) in resp.raw.headers.items() if name.lower() not in excluded_headers]

    response = Response(resp.content, resp.status_code, headers)
    return response


if __name__ == "__main__":
    app.run(host = HOST, port = PORT)
