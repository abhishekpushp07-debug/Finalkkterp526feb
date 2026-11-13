"""Find which middleware adds the keep-alive delay: run server.app (no startup hooks) on a side port with middlewares removed."""
import os
import sys
import time
import subprocess

import uvicorn

sys.path.insert(0, '/app/backend')
os.chdir('/app/backend')
from dotenv import load_dotenv  # noqa: E402
load_dotenv('/app/backend/.env')
import server  # noqa: E402

drop = set(sys.argv[2].split(',')) if len(sys.argv) > 2 and sys.argv[2] else set()
app = server.app
app.router.on_startup.clear()
app.user_middleware = [m for m in app.user_middleware if getattr(m.cls, '__name__', str(m.cls)) not in drop]
print("middlewares:", [getattr(m.cls, '__name__', str(m.cls)) for m in app.user_middleware], flush=True)
app.middleware_stack = None
port = int(sys.argv[1])
uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
