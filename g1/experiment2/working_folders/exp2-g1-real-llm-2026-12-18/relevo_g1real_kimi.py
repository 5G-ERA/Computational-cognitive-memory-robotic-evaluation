#!/usr/bin/python3
"""Lanzador del relevo del G1 REAL (clase S3) para el brazo «kimi». Todo está en relevo_g1real.py."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import relevo_g1real                                # noqa: E402

if __name__ == "__main__":
    relevo_g1real.main("kimi")
