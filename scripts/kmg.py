#!/usr/bin/env python3
# Created By: Karim-(KaReem Elhlag)-Abdelhady
"""KMG engine entry point.  python kmg.py <onboard|verify|request|certify|status> ..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kmg.cli import main
if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
