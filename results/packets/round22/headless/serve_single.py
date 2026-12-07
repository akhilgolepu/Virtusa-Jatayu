"""Round 22 headless check of the single-utterance screen: the app on a throwaway database. python serve_single.py; port 8019."""
import sys
import tempfile
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from jatayu.api import create_app

work = Path(tempfile.mkdtemp(prefix="r22ui-"))
uvicorn.run(create_app(db_path=work / "a.sqlite", audio_dir=work / "a", recordings_dir=work / "r"), host="127.0.0.1", port=8019, log_level="warning")
