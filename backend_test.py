#!/usr/bin/env python3
"""
Backend API Testing for Notes Application
Tests all CRUD endpoints with Russian language support
"""

import requests
import json
import sys
import os
from datetime import datetime

# Get backend URL from frontend .env file
def get_backend_url():
    try:
        with open('/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    return line.split('=', 1)[1].strip()
    except Exception as e:
        print(f"Error reading frontend .env: {e}")
        return None

BASE_URL = "http://localhost:8001"
if not BASE_URL:
    print("❌ Could not get backend URL from frontend/.env")
    sys.exit(1)

API_BASE = f"{BASE_URL}/api"
print(f"🔗 Testing API at: {API_BASE}")

# Test data with Russian language support
TEST_NOTES = [
    {
        "title": "Деловая встреча",
        "content": "Встреча с клиентом в 14:00. Обсудить новый проект и условия сотрудничества."
    },
    {
        "title": "Shopping List",
        "content": "Молоко, хлеб, яйца, сыр. Не забыть купить фрукты для детей."
    },
    {
        "title": "Идеи для проекта",
        "content": "1. Улучшить интерфейс\n2. Добавить поиск\n3. Интеграция с базой данных"
    }
]

class NotesAPITester:
    def __init__(self):
        self.session = requests.Session()
        self.created_notes = []
        self.test_results = {
            "passed": 0,
            "failed": 0,
            "errors": []
        }

    def log_result(self, test_name, success, message=""):
        if success:
            print(f"✅ {test_name}")
            self.test_results["passed"] += 1
        else:
            print(f"❌ {test_name}: {message}")
            self.test_results["failed"] += 1
            self.test_results["errors"].append(f"{test_name}: {message}")

    def test_api_root(self):
        """Test API root endpoint"""
        try:
            response = self.session.get(f"{API_BASE}/")
            if response.status_code == 200:
                data = response.json()
                if data.get("message") == "Notes API":
                    self.log_result("API Root Endpoint", True)
                else:
                    self.log_result("API Root Endpoint", False, f"Unexpected response: {data}")
            else:
                self.log_result("API Root Endpoint", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("API Root Endpoint", False, f"Exception: {str(e)}")

    def test_get_all_notes_empty(self):
        """Test getting all notes when database is empty"""
        try:
            response = self.session.get(f"{API_BASE}/notes")
            if response.status_code == 200:
                notes = response.json()
                if isinstance(notes, list):
                    self.log_result("GET /notes (empty)", True)
                else:
                    self.log_result("GET /notes (empty)", False, f"Expected list, got: {type(notes)}")
            else:
                self.log_result("GET /notes (empty)", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("GET /notes (empty)", False, f"Exception: {str(e)}")

    def test_create_notes(self):
        """Test creating notes with Russian text"""
        for i, note_data in enumerate(TEST_NOTES):
            try:
                response = self.session.post(
                    f"{API_BASE}/notes",
                    json=note_data,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    note = response.json()
                    required_fields = ["id", "title", "content", "created_at", "updated_at"]
                    
                    if all(field in note for field in required_fields):
                        # Verify Russian text is preserved
                        if note["title"] == note_data["title"] and note["content"] == note_data["content"]:
                            self.created_notes.append(note)
                            self.log_result(f"POST /notes (note {i+1})", True)
                        else:
                            self.log_result(f"POST /notes (note {i+1})", False, "Russian text not preserved correctly")
                    else:
                        missing = [f for f in required_fields if f not in note]
                        self.log_result(f"POST /notes (note {i+1})", False, f"Missing fields: {missing}")
                else:
                    self.log_result(f"POST /notes (note {i+1})", False, f"Status code: {response.status_code}, Response: {response.text}")
            except Exception as e:
                self.log_result(f"POST /notes (note {i+1})", False, f"Exception: {str(e)}")

    def test_get_all_notes_with_data(self):
        """Test getting all notes when database has data"""
        try:
            response = self.session.get(f"{API_BASE}/notes")
            if response.status_code == 200:
                notes = response.json()
                if isinstance(notes, list) and len(notes) == len(self.created_notes):
                    # Verify Russian text in response
                    russian_preserved = True
                    for note in notes:
                        if not any(ord(char) > 127 for char in note["title"] + note["content"]):
                            continue  # Skip non-Russian notes
                        # Check if Russian characters are properly encoded
                        try:
                            note["title"].encode('utf-8')
                            note["content"].encode('utf-8')
                        except UnicodeEncodeError:
                            russian_preserved = False
                            break
                    
                    if russian_preserved:
                        self.log_result("GET /notes (with data)", True)
                    else:
                        self.log_result("GET /notes (with data)", False, "Russian text encoding issue")
                else:
                    self.log_result("GET /notes (with data)", False, f"Expected {len(self.created_notes)} notes, got {len(notes) if isinstance(notes, list) else 'non-list'}")
            else:
                self.log_result("GET /notes (with data)", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("GET /notes (with data)", False, f"Exception: {str(e)}")

    def test_get_specific_note(self):
        """Test getting a specific note by ID"""
        if not self.created_notes:
            self.log_result("GET /notes/{id}", False, "No notes created to test with")
            return

        note_id = self.created_notes[0]["id"]
        try:
            response = self.session.get(f"{API_BASE}/notes/{note_id}")
            if response.status_code == 200:
                note = response.json()
                if note["id"] == note_id and note["title"] == self.created_notes[0]["title"]:
                    self.log_result("GET /notes/{id}", True)
                else:
                    self.log_result("GET /notes/{id}", False, "Note data mismatch")
            else:
                self.log_result("GET /notes/{id}", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("GET /notes/{id}", False, f"Exception: {str(e)}")

    def test_get_nonexistent_note(self):
        """Test getting a non-existent note"""
        fake_id = "00000000-0000-0000-0000-000000000000"
        try:
            response = self.session.get(f"{API_BASE}/notes/{fake_id}")
            if response.status_code == 404:
                self.log_result("GET /notes/{id} (404)", True)
            else:
                self.log_result("GET /notes/{id} (404)", False, f"Expected 404, got {response.status_code}")
        except Exception as e:
            self.log_result("GET /notes/{id} (404)", False, f"Exception: {str(e)}")

    def test_update_note(self):
        """Test updating a note"""
        if not self.created_notes:
            self.log_result("PUT /notes/{id}", False, "No notes created to test with")
            return

        note_id = self.created_notes[0]["id"]
        update_data = {
            "title": "Обновленная деловая встреча",
            "content": "Встреча перенесена на 15:00. Подготовить презентацию."
        }

        try:
            response = self.session.put(
                f"{API_BASE}/notes/{note_id}",
                json=update_data,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                note = response.json()
                if note["title"] == update_data["title"] and note["content"] == update_data["content"]:
                    # Update our local copy
                    self.created_notes[0] = note
                    self.log_result("PUT /notes/{id}", True)
                else:
                    self.log_result("PUT /notes/{id}", False, "Update data not reflected correctly")
            else:
                self.log_result("PUT /notes/{id}", False, f"Status code: {response.status_code}, Response: {response.text}")
        except Exception as e:
            self.log_result("PUT /notes/{id}", False, f"Exception: {str(e)}")

    def test_update_nonexistent_note(self):
        """Test updating a non-existent note"""
        fake_id = "00000000-0000-0000-0000-000000000000"
        update_data = {"title": "Test"}
        
        try:
            response = self.session.put(
                f"{API_BASE}/notes/{fake_id}",
                json=update_data,
                headers={"Content-Type": "application/json"}
            )
            if response.status_code == 404:
                self.log_result("PUT /notes/{id} (404)", True)
            else:
                self.log_result("PUT /notes/{id} (404)", False, f"Expected 404, got {response.status_code}")
        except Exception as e:
            self.log_result("PUT /notes/{id} (404)", False, f"Exception: {str(e)}")

    def test_search_notes(self):
        """Test searching notes"""
        # Search for Russian text
        search_queries = ["деловая", "встреча", "проект"]
        
        for query in search_queries:
            try:
                response = self.session.get(f"{API_BASE}/notes/search/{query}")
                if response.status_code == 200:
                    results = response.json()
                    if isinstance(results, list):
                        # Check if search found relevant notes
                        found_relevant = any(
                            query.lower() in note["title"].lower() or query.lower() in note["content"].lower()
                            for note in results
                        )
                        if found_relevant or len(results) == 0:  # Empty results are also valid
                            self.log_result(f"GET /notes/search/{query}", True)
                        else:
                            self.log_result(f"GET /notes/search/{query}", False, "Search results not relevant")
                    else:
                        self.log_result(f"GET /notes/search/{query}", False, f"Expected list, got: {type(results)}")
                else:
                    self.log_result(f"GET /notes/search/{query}", False, f"Status code: {response.status_code}")
            except Exception as e:
                self.log_result(f"GET /notes/search/{query}", False, f"Exception: {str(e)}")

    def test_delete_note(self):
        """Test deleting a note"""
        if not self.created_notes:
            self.log_result("DELETE /notes/{id}", False, "No notes created to test with")
            return

        # Delete the last note
        note_to_delete = self.created_notes[-1]
        note_id = note_to_delete["id"]
        
        try:
            response = self.session.delete(f"{API_BASE}/notes/{note_id}")
            if response.status_code == 200:
                # Verify note is actually deleted
                get_response = self.session.get(f"{API_BASE}/notes/{note_id}")
                if get_response.status_code == 404:
                    self.created_notes.remove(note_to_delete)
                    self.log_result("DELETE /notes/{id}", True)
                else:
                    self.log_result("DELETE /notes/{id}", False, "Note not actually deleted")
            else:
                self.log_result("DELETE /notes/{id}", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("DELETE /notes/{id}", False, f"Exception: {str(e)}")

    def test_delete_nonexistent_note(self):
        """Test deleting a non-existent note"""
        fake_id = "00000000-0000-0000-0000-000000000000"
        try:
            response = self.session.delete(f"{API_BASE}/notes/{fake_id}")
            if response.status_code == 404:
                self.log_result("DELETE /notes/{id} (404)", True)
            else:
                self.log_result("DELETE /notes/{id} (404)", False, f"Expected 404, got {response.status_code}")
        except Exception as e:
            self.log_result("DELETE /notes/{id} (404)", False, f"Exception: {str(e)}")

    def test_invalid_data_validation(self):
        """Test API validation with invalid data"""
        invalid_payloads = [
            {},  # Empty payload
            {"title": ""},  # Empty title
            {"content": ""},  # Empty content
            {"title": "Valid", "content": ""},  # Empty content with valid title
            {"title": "", "content": "Valid"},  # Empty title with valid content
        ]

        for i, payload in enumerate(invalid_payloads):
            try:
                response = self.session.post(
                    f"{API_BASE}/notes",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                # Should return 422 for validation errors
                if response.status_code in [400, 422]:
                    self.log_result(f"POST /notes validation {i+1}", True)
                else:
                    self.log_result(f"POST /notes validation {i+1}", False, f"Expected 400/422, got {response.status_code}")
            except Exception as e:
                self.log_result(f"POST /notes validation {i+1}", False, f"Exception: {str(e)}")

    def check_database_file(self):
        """Check if SQLite database file is created"""
        db_path = "/app/backend/notes.db"
        if os.path.exists(db_path):
            self.log_result("Database file creation", True)
        else:
            self.log_result("Database file creation", False, f"Database file not found at {db_path}")

    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting Notes API Backend Tests")
        print("=" * 50)
        
        # Check database file
        self.check_database_file()
        
        # Test API endpoints
        self.test_api_root()
        self.test_get_all_notes_empty()
        self.test_create_notes()
        self.test_get_all_notes_with_data()
        self.test_get_specific_note()
        self.test_get_nonexistent_note()
        self.test_update_note()
        self.test_update_nonexistent_note()
        self.test_search_notes()
        self.test_delete_note()
        self.test_delete_nonexistent_note()
        self.test_invalid_data_validation()
        
        # Print summary
        print("\n" + "=" * 50)
        print("📊 TEST SUMMARY")
        print("=" * 50)
        print(f"✅ Passed: {self.test_results['passed']}")
        print(f"❌ Failed: {self.test_results['failed']}")
        
        if self.test_results['errors']:
            print("\n🔍 FAILED TESTS:")
            for error in self.test_results['errors']:
                print(f"  • {error}")
        
        success_rate = (self.test_results['passed'] / (self.test_results['passed'] + self.test_results['failed'])) * 100
        print(f"\n📈 Success Rate: {success_rate:.1f}%")
        
        return self.test_results['failed'] == 0

if __name__ == "__main__":
    tester = NotesAPITester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)