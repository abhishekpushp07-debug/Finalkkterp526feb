import pytest
import asyncio

# Configure asyncio mode for pytest-asyncio 1.x
pytest_plugins = ['pytest_asyncio']

@pytest.fixture(scope="session")
def event_loop_policy():
    return asyncio.DefaultEventLoopPolicy()
