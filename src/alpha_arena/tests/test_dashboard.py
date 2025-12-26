"""Test Dashboard API Endpoints"""

import sys
from pathlib import Path
import asyncio

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from fastapi.testclient import TestClient
from src.alpha_arena.dashboard.arena_app import app


def test_dashboard_api():
    """Test dashboard API endpoints"""
    print("\n" + "="*60)
    print("Testing Dashboard API")
    print("="*60)

    client = TestClient(app)

    # Test 1: Health check
    print("\n[1] Testing health endpoint...")
    try:
        response = client.get("/health")
        assert response.status_code == 200, f"❌ Expected 200, got {response.status_code}"

        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"

        print(f"✓ Health check passed: {data}")

    except Exception as e:
        print(f"❌ Error testing health endpoint: {e}")
        raise

    # Test 2: Status endpoint
    print("\n[2] Testing status endpoint...")
    try:
        response = client.get("/api/status")
        assert response.status_code == 200

        data = response.json()
        assert "status" in data

        print(f"✓ Status endpoint working: {data}")

    except Exception as e:
        print(f"❌ Error testing status endpoint: {e}")
        raise

    # Test 3: Leaderboard endpoint
    print("\n[3] Testing leaderboard endpoint...")
    try:
        response = client.get("/api/leaderboard")
        assert response.status_code == 200

        data = response.json()
        assert "leaderboard" in data
        assert isinstance(data["leaderboard"], list)

        print(f"✓ Leaderboard endpoint working ({len(data['leaderboard'])} entries)")

    except Exception as e:
        print(f"❌ Error testing leaderboard endpoint: {e}")
        raise

    # Test 4: Agents endpoint
    print("\n[4] Testing agents endpoint...")
    try:
        response = client.get("/api/agents")
        assert response.status_code == 200

        data = response.json()
        assert "agents" in data
        assert isinstance(data["agents"], list)

        print(f"✓ Agents endpoint working ({len(data['agents'])} agents)")

    except Exception as e:
        print(f"❌ Error testing agents endpoint: {e}")
        raise

    # Test 5: Recent trades endpoint
    print("\n[5] Testing recent trades endpoint...")
    try:
        response = client.get("/api/trades/recent")
        assert response.status_code == 200

        data = response.json()
        assert "trades" in data
        assert isinstance(data["trades"], list)

        print(f"✓ Recent trades endpoint working ({len(data['trades'])} trades)")

    except Exception as e:
        print(f"❌ Error testing recent trades endpoint: {e}")
        raise

    # Test 6: Agent details endpoint
    print("\n[6] Testing agent details endpoint...")
    try:
        response = client.get("/api/agents/test_agent")
        assert response.status_code == 200

        data = response.json()
        assert "agent_id" in data

        print(f"✓ Agent details endpoint working")

    except Exception as e:
        print(f"❌ Error testing agent details endpoint: {e}")
        raise

    # Test 7: Dashboard HTML
    print("\n[7] Testing dashboard HTML...")
    try:
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

        content = response.text
        assert "Alpha Arena" in content or "ALPHA ARENA" in content

        print(f"✓ Dashboard HTML loads ({len(content)} bytes)")

    except Exception as e:
        print(f"❌ Error testing dashboard HTML: {e}")
        raise

    print("\n" + "="*60)
    print("✅ Dashboard API Tests: PASSED")
    print("="*60)
    return True


if __name__ == "__main__":
    try:
        success = test_dashboard_api()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Tests failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
