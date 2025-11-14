#!/usr/bin/env python3
"""
Health check script for Product Import System
"""

import requests
import sys
import os

# Configuration
API_BASE = os.getenv('API_BASE', 'http://localhost:8000')
TIMEOUT = 10

def check_health():
    print("🔍 Product Import System - Health Check")
    print("=" * 50)
    
    checks = [
        ("API Server", f"{API_BASE}/health"),
        ("API Documentation", f"{API_BASE}/docs"),
        ("Metrics", f"{API_BASE}/metrics"),
    ]
    
    all_healthy = True
    
    for check_name, url in checks:
        try:
            response = requests.get(url, timeout=TIMEOUT)
            if response.status_code == 200:
                print(f"✅ {check_name}: HEALTHY")
            else:
                print(f"❌ {check_name}: UNHEALTHY (Status: {response.status_code})")
                all_healthy = False
        except requests.exceptions.RequestException as e:
            print(f"❌ {check_name}: ERROR ({e})")
            all_healthy = False
    
    print("=" * 50)
    
    if all_healthy:
        print("🎉 All systems are healthy!")
        return 0
    else:
        print("💥 Some systems are unhealthy!")
        return 1

if __name__ == "__main__":
    sys.exit(check_health())
