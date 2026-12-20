"""Evaluation of the AI agent on a fixed test set (eval/cases.json).

Runs on the demo dataset, so the ground truth is computed exactly from
data/sample_data.json. For every case we measure:

  tool      - the agent called the expected tool
  args      - the key filters passed to that tool are correct
  answer    - the answer contains the facts from the ground truth
              (search: at least min(3, N) correct record numbers;
               analytics: the requested figures; compare: all contracts)
  faithful  - the answer mentions no record numbers outside the ground truth
              (i.e. no hallucinated tenders/contracts)

A case passes when tool, answer and faithful are all true.

Usage:
  python eval/run_eval.py --mode fallback      # rule-based baseline, no key needed
  python eval/run_eval.py --rescore llm        # re-check saved answers (no API calls)
  python eval/run_eval.py --mode llm           # LLM agent: GROQ_API_KEY, GEMINI_API_KEY or ANTHROPIC_API_KEY
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["DATA_SOURCE"] = "mock"

from app.agent import agent as agent_mod  # noqa: E402
from app.goszakup.mock import MockSource  # noqa: E402
from app.models import ChatRequest, SearchFilters  # noqa: E402
from app.services.analytics import contracts_summary, tenders_summary  # noqa: E402

SRC = MockSource()
ID_RE = re.compile(r"DEMO-(?:C-\d{5}|\d{4}-\d{5}-1)")

