#!/usr/bin/env python3
"""
CrowdShield Demo Test - Quick System Validation
Tests all core components without requiring webcam/video.
"""

import requests
import json
import sys
from pathlib import Path

API_URL = "http://localhost:8000"

def test_health():
    """Test API health endpoint."""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Health Check: API is running")
            return True
        else:
            print(f"❌ Health Check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Health Check: Cannot connect to API (is it running on port 8000?)")
        return False

def test_login():
    """Test authentication endpoint."""
    try:
        response = requests.post(
            f"{API_URL}/auth/login",
            json={"username": "admin", "password": "admin123"},
            timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                print(f"✅ Login: Authentication working (role: {data.get('role')})")
                return True
        print(f"❌ Login failed: {response.json()}")
        return False
    except Exception as e:
        print(f"❌ Login error: {e}")
        return False

def test_config():
    """Test configuration endpoint."""
    try:
        response = requests.get(f"{API_URL}/config", timeout=5)
        if response.status_code == 200:
            data = response.json()
            config = data.get("config", {})
            print(f"✅ Config: Retrieved {len(config)} settings")
            print(f"   - Event: {config.get('event_name', 'N/A')}")
            print(f"   - Capacity: {config.get('max_capacity', 'N/A')}")
            return True
        print(f"❌ Config failed: {response.status_code}")
        return False
    except Exception as e:
        print(f"❌ Config error: {e}")
        return False

def test_logs():
    """Test logs endpoint."""
    try:
        response = requests.get(f"{API_URL}/logs?limit=5", timeout=5)
        if response.status_code == 200:
            data = response.json()
            logs = data.get("logs", [])
            print(f"✅ Logs: Retrieved {len(logs)} incidents")
            return True
        print(f"❌ Logs failed: {response.status_code}")
        return False
    except Exception as e:
        print(f"❌ Logs error: {e}")
        return False

def main():
    print("=" * 60)
    print("CrowdShield Demo Test Suite")
    print("=" * 60)
    print()
    
    tests = [
        ("Health Check", test_health),
        ("Authentication", test_login),
        ("Configuration", test_config),
        ("Incident Logs", test_logs),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n[{test_name}]")
        result = test_func()
        results.append((test_name, result))
        print()
    
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print()
    print(f"Result: {passed}/{total} tests passed")
    print()
    
    if passed == total:
        print("🎉 All tests passed! System is ready.")
        print()
        print("Next steps:")
        print("  1. Terminal 1: python -m uvicorn api.main:app --host 127.0.0.1 --port 8000")
        print("  2. Terminal 2: streamlit run app.py")
        print("  3. Open: http://localhost:8501")
        print("  4. Login: admin / admin123")
        return 0
    else:
        print("⚠️ Some tests failed. Check API is running on port 8000.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
