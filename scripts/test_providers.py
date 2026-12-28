"""Bina key ke saare provider endpoints fetch/test karo. Asal key ho to .env se uthayega.
Chalao: python scripts/test_providers.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend import providers
for name in providers.PROVIDERS:
    r = providers.validate_provider(name)
    print(f"{name:12} {r['label']:12} -> {r['status']:12} {r.get('detail','')[:90]}")
