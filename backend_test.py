import requests
import sys
import json
import os
from datetime import datetime
from pathlib import Path

class RegionClassifierAPITester:
    def __init__(self, base_url="https://locale-scout.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        self.passed_tests = []

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'} if not files else {}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files)
                else:
                    response = requests.post(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                self.passed_tests.append(name)
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                except:
                    print(f"   Response: {response.text[:200]}...")
            else:
                self.failed_tests.append({
                    "test": name,
                    "expected": expected_status,
                    "actual": response.status_code,
                    "response": response.text[:500]
                })
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")

            return success, response.json() if success and response.text else {}

        except Exception as e:
            self.failed_tests.append({
                "test": name,
                "error": str(e)
            })
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API", "GET", "", 200)

    def test_file_upload_csv(self):
        """Test CSV file upload"""
        # Create a test CSV file
        csv_content = """name,url
Google,https://www.google.com
BBC,https://www.bbc.co.uk
Sony,https://www.sony.jp"""
        
        files = {'file': ('test_accounts.csv', csv_content, 'text/csv')}
        return self.run_test("CSV File Upload", "POST", "upload", 200, files=files)

    def test_file_upload_invalid(self):
        """Test invalid file upload"""
        files = {'file': ('test.txt', 'invalid content', 'text/plain')}
        return self.run_test("Invalid File Upload", "POST", "upload", 400, files=files)

    def test_analyze_domain_method(self):
        """Test domain-based analysis"""
        data = {
            "accounts": [
                {"name": "BBC", "url": "https://www.bbc.co.uk"},
                {"name": "Sony", "url": "https://www.sony.jp"},
                {"name": "Google", "url": "https://www.google.com"}
            ],
            "methods": ["domain"],
            "analysis_depth": "medium"
        }
        return self.run_test("Domain Analysis", "POST", "analyze", 200, data=data)

    def test_analyze_ai_claude(self):
        """Test AI Claude analysis"""
        data = {
            "accounts": [
                {"name": "Google", "url": "https://www.google.com"}
            ],
            "methods": ["ai_claude"],
            "analysis_depth": "light"
        }
        return self.run_test("AI Claude Analysis", "POST", "analyze", 200, data=data)

    def test_analyze_ai_gemini(self):
        """Test AI Gemini analysis"""
        data = {
            "accounts": [
                {"name": "Deutsche Bank", "url": "https://www.db.com"}
            ],
            "methods": ["ai_gemini"],
            "analysis_depth": "light"
        }
        return self.run_test("AI Gemini Analysis", "POST", "analyze", 200, data=data)

    def test_analyze_multiple_methods(self):
        """Test analysis with multiple methods"""
        data = {
            "accounts": [
                {"name": "Amazon", "url": "https://www.amazon.com"}
            ],
            "methods": ["domain", "ai_claude"],
            "analysis_depth": "medium"
        }
        return self.run_test("Multiple Methods Analysis", "POST", "analyze", 200, data=data)

    def test_analyze_different_depths(self):
        """Test different analysis depths"""
        for depth in ["light", "medium", "deep"]:
            data = {
                "accounts": [
                    {"name": "Test Company", "url": "https://www.test.com"}
                ],
                "methods": ["domain"],
                "analysis_depth": depth
            }
            success, _ = self.run_test(f"Analysis Depth - {depth}", "POST", "analyze", 200, data=data)
            if not success:
                return False
        return True

    def test_get_results(self):
        """Test getting results"""
        return self.run_test("Get Results", "GET", "results", 200)

    def test_clear_results(self):
        """Test clearing results"""
        return self.run_test("Clear Results", "DELETE", "results", 200)

    def test_analyze_invalid_data(self):
        """Test analysis with invalid data"""
        data = {
            "accounts": [],
            "methods": ["domain"],
            "analysis_depth": "medium"
        }
        return self.run_test("Empty Accounts Analysis", "POST", "analyze", 200, data=data)

    def test_analyze_invalid_method(self):
        """Test analysis with invalid method"""
        data = {
            "accounts": [{"name": "Test", "url": "https://test.com"}],
            "methods": ["invalid_method"],
            "analysis_depth": "medium"
        }
        return self.run_test("Invalid Method Analysis", "POST", "analyze", 200, data=data)

def main():
    print("🚀 Starting Region Classifier API Tests")
    print("=" * 50)
    
    tester = RegionClassifierAPITester()
    
    # Run all tests
    test_methods = [
        tester.test_root_endpoint,
        tester.test_file_upload_csv,
        tester.test_file_upload_invalid,
        tester.test_analyze_domain_method,
        tester.test_analyze_ai_claude,
        tester.test_analyze_ai_gemini,
        tester.test_analyze_multiple_methods,
        tester.test_analyze_different_depths,
        tester.test_get_results,
        tester.test_clear_results,
        tester.test_analyze_invalid_data,
        tester.test_analyze_invalid_method
    ]
    
    for test_method in test_methods:
        try:
            test_method()
        except Exception as e:
            print(f"❌ Test {test_method.__name__} crashed: {str(e)}")
            tester.failed_tests.append({
                "test": test_method.__name__,
                "error": f"Test crashed: {str(e)}"
            })

    # Print final results
    print("\n" + "=" * 50)
    print("📊 FINAL TEST RESULTS")
    print("=" * 50)
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Tests Failed: {len(tester.failed_tests)}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run*100):.1f}%" if tester.tests_run > 0 else "0%")
    
    if tester.failed_tests:
        print("\n❌ FAILED TESTS:")
        for failure in tester.failed_tests:
            error_msg = failure.get('error', f"Expected {failure.get('expected')}, got {failure.get('actual')}")
            print(f"  - {failure['test']}: {error_msg}")
    
    if tester.passed_tests:
        print("\n✅ PASSED TESTS:")
        for test in tester.passed_tests:
            print(f"  - {test}")
    
    return 0 if len(tester.failed_tests) == 0 else 1

if __name__ == "__main__":
    sys.exit(main())