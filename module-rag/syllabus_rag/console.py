"""Make stdout/stderr safe for Kazakh text on legacy Windows code pages.

Kazakh uses letters (ә, қ, ң, ө, ұ, ү, һ, і) that cp1251 - the default console
encoding on a Russian Windows install - cannot encode, so printing a retrieved
Kazakh passage raises UnicodeEncodeError. init() switches both streams to UTF-8
with replacement. It is idempotent and a no-op on streams that cannot be
reconfigured (e.g. when captured by pytest or Streamlit).
"""
from __future__ import annotations

import sys

_done = False


def init() -> None:
    global _done
    if _done:
        return
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass
    _done = True
