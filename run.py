"""SENZO start karo: python run.py  ->  http://127.0.0.1:8765"""
import uvicorn
if __name__ == "__main__":
    print("SENZO Command Center: http://127.0.0.1:8765  (band karne ke liye Ctrl+C)")
    uvicorn.run("backend.app:app", host="127.0.0.1", port=8765)
