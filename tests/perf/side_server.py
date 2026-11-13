"""Run a backend tree (old/new) on a side port without startup hooks, MongoDB via MONGO_URL override."""
import os
import sys

backend, port, mongo = sys.argv[1], int(sys.argv[2]), sys.argv[3]
sys.path.insert(0, backend)
os.chdir(backend)
from dotenv import load_dotenv  # noqa: E402
load_dotenv(os.path.join('/app/backend', '.env'))
os.environ["MONGO_URL"] = mongo
import uvicorn  # noqa: E402
import server  # noqa: E402
server.app.router.on_startup.clear()
uvicorn.run(server.app, host="127.0.0.1", port=port, log_level="warning")
