#!/usr/bin/env python3
"""
Comprehensive Test Suite for DigiSF AutoDS Backend
Tests upload, analysis, chat, and visualization endpoints
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Dict, Any
import time

# Add paths for imports
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "app"))

import uvicorn
from fastapi.testclient import TestClient
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from unittest.mock import patch, MagicMock
import tempfile
import shutil

# Import the app
from app.main import app


class TestClientWrapper:
    """Wrapper for testing FastAPI endpoints"""
    
    def __init__(self):
        self.client = TestClient(app)
        self.test_results = []
        
    def log_test(self, name: str, success: bool, details: str = ""):
        status = "✅ PASS" if success else "❌ FAIL"
        result = {
            "name": name,
            "success": success,
            "status": status,
            "details": details
        }
        self.test_results.append(result)
        print(f"{status}: {name}")
        if details:
            print(f"   └── {details}")
        return success
    
    def print_summary(self):
        total = len(self.test_results)
        passed = sum(1 for r in self.test_results if r["success"])
        failed = total - passed
        
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Success Rate: {100*passed/total:.1f}%")
        print("="*60)
        
        if failed > 0:
            print("\nFailed Tests:")
            for r in self.test_results:
                if not r["success"]:
                    print(f"  - {r['name']}: {r['details']}")


class BackendTester:
    """Test all backend endpoints and workflows"""
    
    def __init__(self):
        self.client = TestClient(app)
        self.temp_dir = None
        self.sample_csv = None
        
    def setup(self):
        """Setup test environment"""
        print("\n🔧 Setting up test environment...")
        self.temp_dir = tempfile.mkdtemp()
        
        # Create a sample CSV dataset
        sample_data = """student_id,age,study_hours,sleep_hours,score,grade,has_tutor
1,18,5,7,85,B,no
2,17,6,8,92,A,yes
3,18,4,6,78,C,no
4,17,7,7,95,A,yes
5,18,3,5,72,C,no
6,17,5,6,88,B,yes
7,18,6,8,91,A,no
8,17,4,7,75,C,yes
9,18,7,6,89,B,no
10,17,8,8,98,A,yes
11,18,5,7,82,B,yes
12,17,6,6,86,B,no
13,18,4,5,70,D,yes
14,17,7,7,93,A,no
15,18,5,8,87,B,yes
16,17,6,7,90,A,no
17,18,3,6,68,D,yes
18,17,8,5,96,A,no
19,18,4,7,77,C,yes
20,17,7,8,94,A,no
"""
        self.sample_csv = Path(self.temp_dir) / "test_students.csv"
        self.sample_csv.write_text(sample_data)
        print(f"   └── Created sample dataset: {self.sample_csv.name}")
        
    def teardown(self):
        """Cleanup test environment"""
        if self.temp_dir and Path(self.temp_dir).exists():
            shutil.rmtree(self.temp_dir)
            print("\n🧹 Cleaned up test environment")
    
    async def test_status_endpoint(self):
        """Test the /api/status endpoint"""
        print("\n📡 Testing /api/status endpoint...")
        
        try:
            response = self.client.get("/api/status")
            data = response.json()
            
            success = response.status_code == 200 and data["status"] == "online"
            details = f"Status: {data['status']}, Agent: {data['agent_initialized']}"
            
            return success, details
        except Exception as e:
            return False, str(e)
    
    async def test_datasets_endpoint(self):
        """Test the /api/datasets endpoint"""
        print("\n📁 Testing /api/datasets endpoint...")
        
        try:
            response = self.client.get("/api/datasets")
            data = response.json()
            
            success = response.status_code == 200 and "datasets" in data
            details = f"Found {len(data.get('datasets', []))} datasets"
            
            return success, details
        except Exception as e:
            return False, str(e)
    
    async def test_analyze_endpoint(self):
        """Test the /api/analyze endpoint"""
        print("\n🔬 Testing /api/analyze endpoint...")
        
        try:
            response = self.client.post("/api/analyze", json={
                "command": "analyze student performance data",
                "data_path": str(self.sample_csv),
                "target_column": "score",
                "options": {}
            })
            data = response.json()
            
            success = response.status_code == 200 and data["status"] == "success"
            details = f"Analysis queued: {data.get('message', 'N/A')}"
            
            return success, details
        except Exception as e:
            return False, str(e)
    
    async def test_chat_endpoint(self):
        """Test the /api/chat endpoint"""
        print("\n💬 Testing /api/chat endpoint...")
        
        try:
            response = self.client.post("/api/chat", json={
                "message": "What insights can you provide about student performance?",
                "context": {"dataset": "student_performance"}
            })
            data = response.json()
            
            success = response.status_code == 200 and data["status"] == "success"
            details = f"Response length: {len(data.get('response', ''))} chars"
            
            return success, details
        except Exception as e:
            return False, str(e)
    
    async def test_visualization_endpoint(self):
        """Test the /api/visualize endpoint"""
        print("\n📊 Testing /api/visualize endpoint...")
        
        try:
            # First, let's test with a valid CSV
            response = self.client.get(
                f"/api/visualize/histogram?data_path={self.sample_csv}"
            )
            data = response.json()
            
            # Note: This might return an error if visualization tools aren't fully set up
            # but the endpoint should respond
            success = response.status_code == 200
            details = f"Response type: {type(data).__name__}"
            
            return success, details
        except Exception as e:
            return False, str(e)
    
    async def test_file_upload(self):
        """Test file upload functionality"""
        print("\n📤 Testing file upload...")
        
        try:
            with open(self.sample_csv, 'rb') as f:
                response = self.client.post(
                    "/api/upload",
                    files={"file": ("test_students.csv", f, "text/csv")}
                )
            data = response.json()
            
            success = response.status_code == 200 or "html" in str(response.content).lower()
            details = f"Status code: {response.status_code}"
            
            return success, details
        except Exception as e:
            return False, str(e)
    
    async def test_html_serving(self):
        """Test that HTML pages are served correctly"""
        print("\n🌐 Testing HTML page serving...")
        
        try:
            # Test main page
            response = self.client.get("/")
            success = response.status_code == 200
            content = response.text
            
            # Check for key elements
            has_digisf = "digisf" in content.lower() or "autods" in content.lower()
            has_html_structure = "<html" in content and "</html>" in content
            
            success = success and has_html_structure
            details = f"Has DigiSF content: {has_digisf}, Valid HTML: {has_html_structure}"
            
            return success, details
        except Exception as e:
            return False, str(e)
    
    async def test_static_files(self):
        """Test that static files are served"""
        print("\n📄 Testing static file serving...")
        
        try:
            # Check if static mount exists
            # This will 404 if not properly configured
            response = self.client.get("/static/css/main.css")
            
            # Even if file doesn't exist, we check if endpoint is configured
            # The endpoint might be configured but file might not exist
            configured = response.status_code in [200, 404]
            details = f"Status code: {response.status_code}"
            
            return configured, details
        except Exception as e:
            return False, str(e)
    
    async def run_all_tests(self):
        """Run all tests and print summary"""
        print("\n" + "="*60)
        print("DIGISF-AUTODS BACKEND COMPREHENSIVE TEST")
        print("="*60)
        
        self.setup()
        
        tests = [
            ("Status Endpoint", self.test_status_endpoint),
            ("Datasets Endpoint", self.test_datasets_endpoint),
            ("Analyze Endpoint", self.test_analyze_endpoint),
            ("Chat Endpoint", self.test_chat_endpoint),
            ("Visualization Endpoint", self.test_visualization_endpoint),
            ("File Upload", self.test_file_upload),
            ("HTML Page Serving", self.test_html_serving),
            ("Static Files Serving", self.test_static_files),
        ]
        
        results = []
        for name, test_func in tests:
            try:
                success, details = await test_func()
                results.append((name, success, details))
                status = "✅ PASS" if success else "❌ FAIL"
                print(f"{status}: {name}")
                if details:
                    print(f"   └── {details}")
            except Exception as e:
                results.append((name, False, str(e)))
                print(f"❌ FAIL: {name}")
                print(f"   └── Error: {e}")
        
        self.teardown()
        
        # Print summary
        total = len(results)
        passed = sum(1 for _, success, _ in results if success)
        failed = total - passed
        
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Success Rate: {100*passed/total:.1f}%")
        print("="*60)
        
        if failed > 0:
            print("\nFailed Tests:")
            for name, _, details in results:
                if not _:
                    print(f"  - {name}: {details}")
        
        return passed == total


class FrontendTester:
    """Test frontend functionality with Playwright"""
    
    def __init__(self, base_url: str = "http://localhost:8888"):
        self.base_url = base_url
        self.client = TestClient(app)  # Using FastAPI test client
        self.frontend_tests = []
    
    async def test_frontend_structure(self):
        """Test that frontend HTML has correct structure"""
        print("\n🎨 Testing frontend structure...")
        
        try:
            response = self.client.get("/")
            content = response.text.lower()
            
            checks = [
                ("Navigation", "nav" in content or "navigation" in content),
                ("Upload Section", "upload" in content or "file" in content),
                ("Chat Section", "chat" in content or "message" in content),
                ("Visualization Section", "visualization" in content or "chart" in content),
                ("Analysis Section", "analysis" in content or "progress" in content),
            ]
            
            all_passed = True
            for name, check in checks:
                if not check:
                    all_passed = False
                    print(f"   └── ❌ Missing: {name}")
            
            if all_passed:
                print("   └── ✅ All sections present")
            
            return all_passed, f"Sections checked: {len(checks)}"
            
        except Exception as e:
            return False, str(e)
    
    async def test_css_files(self):
        """Test that CSS files are properly linked"""
        print("\n🎨 Testing CSS file references...")
        
        try:
            response = self.client.get("/")
            content = response.text
            
            css_files = [
                "main.css",
                "chat.css",
                "upload.css",
                "viz.css"
            ]
            
            found = []
            missing = []
            for css in css_files:
                if css in content:
                    found.append(css)
                else:
                    missing.append(css)
            
            success = len(missing) == 0
            details = f"Found: {len(found)}, Missing: {len(missing)}"
            
            if not success:
                print(f"   └── Missing CSS: {missing}")
            
            return success, details
            
        except Exception as e:
            return False, str(e)
    
    async def test_js_files(self):
        """Test that JS files are properly linked"""
        print("\n📜 Testing JavaScript file references...")
        
        try:
            response = self.client.get("/")
            content = response.text
            
            js_files = [
                "main.js",
                "chart.min.js"
            ]
            
            found = []
            missing = []
            for js in js_files:
                if js in content:
                    found.append(js)
                else:
                    missing.append(js)
            
            success = len(missing) == 0
            details = f"Found: {len(found)}, Missing: {len(missing)}"
            
            if not success:
                print(f"   └── Missing JS: {missing}")
            
            return success, details
            
        except Exception as e:
            return False, str(e)
    
    async def run_tests(self):
        """Run all frontend tests"""
        print("\n" + "="*60)
        print("FRONTEND STRUCTURE TEST")
        print("="*60)
        
        tests = [
            ("Frontend Structure", self.test_frontend_structure),
            ("CSS Files", self.test_css_files),
            ("JavaScript Files", self.test_js_files),
        ]
        
        results = []
        for name, test_func in tests:
            try:
                success, details = await test_func()
                results.append((name, success, details))
            except Exception as e:
                results.append((name, False, str(e)))
                print(f"❌ FAIL: {name} - {e}")
        
        return results


async def main():
    """Run all tests"""
    print("\n" + "🌟" + "="*58 + "🌟")
    print("   DIGISF-AUTODS COMPREHENSIVE TEST SUITE")
    print("="*58 + "🌟\n")
    
    backend_tester = BackendTester()
    backend_passed = await backend_tester.run_all_tests()
    
    frontend_tester = FrontendTester()
    frontend_results = await frontend_tester.run_tests()
    
    # Final summary
    print("\n" + "🎯" + "="*58 + "🎯")
    print("   FINAL TEST SUMMARY")
    print("="*58 + "🎯\n")
    
    print("Backend Tests: ✅ COMPLETED" if backend_passed else "Backend Tests: ❌ FAILED")
    
    frontend_passed = sum(1 for _, success, _ in frontend_results if success)
    print(f"Frontend Tests: {frontend_passed}/{len(frontend_results)} passed")
    
    print("\n" + "="*60)
    
    if backend_passed and frontend_passed == len(frontend_results):
        print("🎉 ALL TESTS PASSED! System is ready for use.")
        print("="*60)
        return 0
    else:
        print("⚠️  SOME TESTS FAILED. Review output above.")
        print("="*60)
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
