"""Shared runtime configuration for the consolidated backend."""
import os
from pathlib import Path
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[2]
BACKEND=ROOT/'backend'
load_dotenv(ROOT/'.env',override=False)
load_dotenv(BACKEND/'.env',override=False)
DATA=Path(os.getenv('SERENDIPITY_DATA_DIR',str(BACKEND/'.data')))
FRONTEND_ORIGIN=os.getenv('FRONTEND_ORIGIN','http://localhost:3000').rstrip('/')
