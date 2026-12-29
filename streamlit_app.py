"""The public demo. On your own computer, use `uv run shield-pdf web` instead."""

import os
import runpy

os.environ["SHIELD_DEMO"] = "1"
runpy.run_module("shield_pdf.web.app", run_name="__main__")
