#!/usr/bin/env python3
"""
run.py - Entrypoint for El Laboratorio de OSK
Run: python run.py
"""

import sys
import os

# Ensure project root is in Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn

if __name__ == "__main__":
    print("=" * 55)
    print("  ⚗️  EL LABORATORIO DE OSK")
    print("=" * 55)
    print("  Servidor iniciando en: http://localhost:8000")
    print("  Comparte la URL con los jugadores de tu red local.")
    print("  Ctrl+C para detener.")
    print("=" * 55)
    uvicorn.run(
        "osk.backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
