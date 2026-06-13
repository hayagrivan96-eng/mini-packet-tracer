"""
main.py
-------
Entry point for Mini Packet Tracer.

Run with:
    python main.py
"""

import sys
import os
import tkinter as tk

# Ensure project root is on the Python path
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def main():
    """Create the root Tk window and launch Mini Packet Tracer."""
    root = tk.Tk()

    # Enable DPI awareness on Windows
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    from ui.app import MiniPacketTracerApp
    app = MiniPacketTracerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
