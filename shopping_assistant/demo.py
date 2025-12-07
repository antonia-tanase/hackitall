#!/usr/bin/env python3
"""
Demo script for the LocalFinds Shopping Assistant.

Run with:
  conda run -n torch python demo.py           # Streaming (default)
  conda run -n torch python demo.py --no-stream  # Non-streaming
"""

import argparse
import sys

sys.path.insert(0, "/home/student/hackitall/shopping_assistant")

from workflow import run_interactive, run_non_streaming

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LocalFinds Shopping Assistant")
    parser.add_argument(
        "--no-stream",
        action="store_true",
        help="Disable streaming output (wait for full response)",
    )
    args = parser.parse_args()

    if args.no_stream:
        run_non_streaming()
    else:
        run_interactive()
