from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "SITE")
if SITE not in sys.path:
    sys.path.insert(0, SITE)

from main import app


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)

