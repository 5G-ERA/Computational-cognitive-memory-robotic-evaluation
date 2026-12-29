#!/usr/bin/python3
"""Lanzador del relevo de S1 (Summit XL) para el brazo «kimi». Todo está en relevo_s1.py."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import relevo_s1                                    # noqa: E402

if __name__ == "__main__":
    relevo_s1.main("kimi")
