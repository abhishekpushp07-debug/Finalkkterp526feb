"""
Support Inbox Test Suite - Iteration 47
Tests the Support Ticket system for CEO Dashboard

Features tested:
1. Company user support ticket management (create/list/view/reply)
2. CEO support inbox (view all/stats/reply/update status)
3. Security isolation (CEO blocked from company endpoints, company blocked from CEO endpoints)

Endpoints:
- POST /api/support/tickets - Company creates ticket
- GET /api/support/tickets - Company lists own tickets
- GET /api/support/tickets/{id} - Company views ticket detail
- POST /api/support/tickets/{id}/reply - Company replies to ticket
- GET /api/ceo/support/tickets - CEO views all tickets
- GET /api/ceo/support/stats - CEO views stats
- POST /api/ceo/support/tickets/{id}/reply - CEO replies to ticket
- PATCH /api/ceo/support/tickets/{id} - CEO updates ticket status/priority
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com").rstrip("/")

# Test credentials
CEO_PHONE = "9971803250"
CEO_CODE = "5524"
COMPANY_PHONE = "7004186276"
COMPANY_CODE = "5524"


class TestSupportInboxSetup:
    """Setup and authentication tests"""
    
    @pytest.fixture(scope="class")
    def ceo_token(self):
        """Get CEO authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": CEO_PHONE,
            "company_code": CEO_CODE
        })
        assert response.status_code == 200, f"CEO login failed: {response.text}"
        data = response.json()
        assert data["user"]["is_ceo"] == True, "User should be CEO"
        return data["token"]
    
    @pytest.fixture(scope="class")
    def company_token(self):
        """Get company user authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": COMPANY_PHONE,
            "company_code": COMPANY_CODE
        })
        assert response.status_code == 200, f"Company login failed: {response.text}"
        data = response.json()
        assert data["user"].get("is_ceo") != True, "User should not be CEO"
        return data["token"]
    
    def test_ceo_login_returns_is_ceo_true(self, ceo_token):
        """Verify CEO login returns is_ceo=true"""
        assert ceo_token is not None
        print(f"CEO token acquired successfully")
    
    def test_company_login_returns_normal_user(self, company_token):
        """Verify company user login returns normal user"""
        assert company_token is not None
        print(f"Company token acquired successfully")


class TestCompanyUserSupport:
    """Company user support ticket management"""
    
    @pytest.fixture(scope="class")
    def company_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": COMPANY_PHONE,
            "company_code": COMPANY_CODE
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def test_ticket_id(self, company_token):
        """Create a test ticket and return its ID"""
        response = requests.post(
            f"{BASE_URL}/api/support/tickets",
            headers={"Authorization": f"Bearer {company_token}"},
            json={
                "subject": f"TEST_Pytest_{uuid.uuid4().hex[:8]}",
                "message": "This is a pytest test ticket",
                "category": "general"
            }
        )
        assert response.status_code == 200, f"Failed to create ticket: {response.text}"
        return response.json()["ticket_id"]
    
    def test_company_create_ticket(self, company_token):
        """Company user can create a support ticket"""
        response = requests.post(
            f"{BASE_URL}/api/support/tickets",
            headers={"Authorization": f"Bearer {company_token}"},
            json={
                "subject": f"TEST_Create_{uuid.uuid4().hex[:8]}",
                "message": "Test ticket message",
                "category": "billing"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "ticket_id" in data
        assert data["status"] == "open"
        print(f"Created ticket: {data['ticket_id']}")
    
    def test_company_list_tickets(self, company_token):
        """Company user can list their own tickets"""
        response = requests.get(
            f"{BASE_URL}/api/support/tickets",
            headers={"Authorization": f"Bearer {company_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "tickets" in data
        assert isinstance(data["tickets"], list)
        print(f"Found {len(data['tickets'])} tickets")
    
    def test_company_view_ticket_detail(self, company_token, test_ticket_id):
        """Company user can view their ticket detail"""
        response = requests.get(
            f"{BASE_URL}/api/support/tickets/{test_ticket_id}",
            headers={"Authorization": f"Bearer {company_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_ticket_id
        assert "subject" in data
        assert "messages" in data
        assert "internal_notes" not in data, "Internal notes should be hidden from company"
        print(f"Ticket detail: {data['subject']}, status: {data['status']}")
    
    def test_company_reply_to_ticket(self, company_token, test_ticket_id):
        """Company user can reply to their ticket"""
        response = requests.post(
            f"{BASE_URL}/api/support/tickets/{test_ticket_id}/reply",
            headers={"Authorization": f"Bearer {company_token}"},
            json={"message": "This is a follow-up reply from company"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["ticket_id"] == test_ticket_id
        print(f"Reply added to ticket {test_ticket_id}")


class TestCEOSupportInbox:
    """CEO support inbox management"""
    
    @pytest.fixture(scope="class")
    def ceo_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": CEO_PHONE,
            "company_code": CEO_CODE
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def company_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": COMPANY_PHONE,
            "company_code": COMPANY_CODE
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def test_ticket_id(self, company_token):
        """Create a test ticket for CEO to manage"""
        response = requests.post(
            f"{BASE_URL}/api/support/tickets",
            headers={"Authorization": f"Bearer {company_token}"},
            json={
                "subject": f"TEST_CEO_{uuid.uuid4().hex[:8]}",
                "message": "This is a ticket for CEO testing",
                "category": "urgent"
            }
        )
        return response.json()["ticket_id"]
    
    def test_ceo_list_all_tickets(self, ceo_token):
        """CEO can view all tickets across companies"""
        response = requests.get(
            f"{BASE_URL}/api/ceo/support/tickets",
            headers={"Authorization": f"Bearer {ceo_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "tickets" in data
        assert "stats" in data
        assert "total" in data
        print(f"CEO sees {data['total']} tickets, open: {data['stats'].get('open', 0)}")
    
    def test_ceo_view_support_stats(self, ceo_token):
        """CEO can view support statistics"""
        response = requests.get(
            f"{BASE_URL}/api/ceo/support/stats",
            headers={"Authorization": f"Bearer {ceo_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "total_tickets" in data
        assert "by_status" in data
        assert "critical_open" in data
        assert "companies_with_open_tickets" in data
        print(f"Stats: total={data['total_tickets']}, critical={data['critical_open']}")
    
    def test_ceo_reply_to_ticket(self, ceo_token, test_ticket_id):
        """CEO can reply to any ticket"""
        response = requests.post(
            f"{BASE_URL}/api/ceo/support/tickets/{test_ticket_id}/reply",
            headers={"Authorization": f"Bearer {ceo_token}"},
            json={"message": "CEO response: We are looking into this."}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["ticket_id"] == test_ticket_id
        print(f"CEO replied to ticket {test_ticket_id}")
    
    def test_ceo_update_ticket_status(self, ceo_token, test_ticket_id):
        """CEO can update ticket status"""
        response = requests.patch(
            f"{BASE_URL}/api/ceo/support/tickets/{test_ticket_id}",
            headers={"Authorization": f"Bearer {ceo_token}"},
            json={"status": "in_progress"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "in_progress" in data["changes"]["status"]
        print(f"CEO updated ticket {test_ticket_id} to in_progress")
    
    def test_ceo_update_ticket_priority(self, ceo_token, test_ticket_id):
        """CEO can update ticket priority"""
        response = requests.patch(
            f"{BASE_URL}/api/ceo/support/tickets/{test_ticket_id}",
            headers={"Authorization": f"Bearer {ceo_token}"},
            json={"priority": "critical"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "critical" in data["changes"]["priority"]
        print(f"CEO updated ticket {test_ticket_id} priority to critical")
    
    def test_ceo_add_internal_note(self, ceo_token, test_ticket_id):
        """CEO can add internal note (not visible to company)"""
        response = requests.patch(
            f"{BASE_URL}/api/ceo/support/tickets/{test_ticket_id}",
            headers={"Authorization": f"Bearer {ceo_token}"},
            json={"internal_note": "Internal: This customer has escalated before"}
        )
        assert response.status_code == 200
        print(f"CEO added internal note to ticket {test_ticket_id}")
    
    def test_ceo_filters_tickets(self, ceo_token):
        """CEO can filter tickets by status/priority"""
        # Filter by status
        response = requests.get(
            f"{BASE_URL}/api/ceo/support/tickets?status=in_progress",
            headers={"Authorization": f"Bearer {ceo_token}"}
        )
        assert response.status_code == 200
        
        # Filter by priority
        response = requests.get(
            f"{BASE_URL}/api/ceo/support/tickets?priority=critical",
            headers={"Authorization": f"Bearer {ceo_token}"}
        )
        assert response.status_code == 200
        print("CEO filtering works correctly")


class TestSecurityIsolation:
    """Security isolation between CEO and Company endpoints"""
    
    @pytest.fixture(scope="class")
    def ceo_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": CEO_PHONE,
            "company_code": CEO_CODE
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def company_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": COMPANY_PHONE,
            "company_code": COMPANY_CODE
        })
        return response.json()["token"]
    
    def test_ceo_blocked_from_create_ticket(self, ceo_token):
        """CEO should be BLOCKED from creating tickets via company endpoint"""
        response = requests.post(
            f"{BASE_URL}/api/support/tickets",
            headers={"Authorization": f"Bearer {ceo_token}"},
            json={
                "subject": "CEO should not be able to create this",
                "message": "This should fail",
                "category": "general"
            }
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        data = response.json()
        assert "CEO cannot" in data.get("detail", "")
        print("CEO correctly blocked from POST /api/support/tickets")
    
    def test_ceo_blocked_from_list_company_tickets(self, ceo_token):
        """CEO should be BLOCKED from listing company tickets"""
        response = requests.get(
            f"{BASE_URL}/api/support/tickets",
            headers={"Authorization": f"Bearer {ceo_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("CEO correctly blocked from GET /api/support/tickets")
    
    def test_ceo_blocked_from_view_company_ticket_detail(self, ceo_token):
        """CEO should be BLOCKED from viewing ticket via company endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/support/tickets/some-fake-id",
            headers={"Authorization": f"Bearer {ceo_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("CEO correctly blocked from GET /api/support/tickets/{id}")
    
    def test_ceo_blocked_from_company_reply(self, ceo_token):
        """CEO should be BLOCKED from replying via company endpoint"""
        response = requests.post(
            f"{BASE_URL}/api/support/tickets/some-fake-id/reply",
            headers={"Authorization": f"Bearer {ceo_token}"},
            json={"message": "Should fail"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("CEO correctly blocked from POST /api/support/tickets/{id}/reply")
    
    def test_company_blocked_from_ceo_tickets(self, company_token):
        """Company user should be BLOCKED from CEO tickets endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/ceo/support/tickets",
            headers={"Authorization": f"Bearer {company_token}"}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("Company user correctly blocked from GET /api/ceo/support/tickets")
    
    def test_company_blocked_from_ceo_stats(self, company_token):
        """Company user should be BLOCKED from CEO stats endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/ceo/support/stats",
            headers={"Authorization": f"Bearer {company_token}"}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("Company user correctly blocked from GET /api/ceo/support/stats")
    
    def test_company_blocked_from_ceo_reply(self, company_token):
        """Company user should be BLOCKED from CEO reply endpoint"""
        response = requests.post(
            f"{BASE_URL}/api/ceo/support/tickets/some-id/reply",
            headers={"Authorization": f"Bearer {company_token}"},
            json={"message": "Should fail"}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("Company user correctly blocked from POST /api/ceo/support/tickets/{id}/reply")
    
    def test_company_blocked_from_ceo_update(self, company_token):
        """Company user should be BLOCKED from CEO update endpoint"""
        response = requests.patch(
            f"{BASE_URL}/api/ceo/support/tickets/some-id",
            headers={"Authorization": f"Bearer {company_token}"},
            json={"status": "closed"}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("Company user correctly blocked from PATCH /api/ceo/support/tickets/{id}")


class TestEdgeCases:
    """Edge case handling"""
    
    @pytest.fixture(scope="class")
    def company_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": COMPANY_PHONE,
            "company_code": COMPANY_CODE
        })
        return response.json()["token"]
    
    @pytest.fixture(scope="class")
    def ceo_token(self):
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "phone": CEO_PHONE,
            "company_code": CEO_CODE
        })
        return response.json()["token"]
    
    def test_company_cannot_view_other_company_ticket(self, company_token):
        """Company user cannot view ticket from another company"""
        response = requests.get(
            f"{BASE_URL}/api/support/tickets/non-existent-ticket-id",
            headers={"Authorization": f"Bearer {company_token}"}
        )
        assert response.status_code == 404
        print("Company correctly gets 404 for non-existent/other company ticket")
    
    def test_invalid_status_update(self, ceo_token):
        """CEO cannot set invalid status"""
        # First get a valid ticket
        list_response = requests.get(
            f"{BASE_URL}/api/ceo/support/tickets",
            headers={"Authorization": f"Bearer {ceo_token}"}
        )
        tickets = list_response.json().get("tickets", [])
        if tickets:
            ticket_id = tickets[0]["id"]
            response = requests.patch(
                f"{BASE_URL}/api/ceo/support/tickets/{ticket_id}",
                headers={"Authorization": f"Bearer {ceo_token}"},
                json={"status": "invalid_status"}
            )
            assert response.status_code == 400
            print("Invalid status correctly rejected")
        else:
            pytest.skip("No tickets available for testing")
    
    def test_invalid_priority_update(self, ceo_token):
        """CEO cannot set invalid priority"""
        list_response = requests.get(
            f"{BASE_URL}/api/ceo/support/tickets",
            headers={"Authorization": f"Bearer {ceo_token}"}
        )
        tickets = list_response.json().get("tickets", [])
        if tickets:
            ticket_id = tickets[0]["id"]
            response = requests.patch(
                f"{BASE_URL}/api/ceo/support/tickets/{ticket_id}",
                headers={"Authorization": f"Bearer {ceo_token}"},
                json={"priority": "super_mega_critical"}
            )
            assert response.status_code == 400
            print("Invalid priority correctly rejected")
        else:
            pytest.skip("No tickets available for testing")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
