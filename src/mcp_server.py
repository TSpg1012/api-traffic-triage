import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp.server.fastmcp import FastMCP
import tools

mcp = FastMCP("api-traffic-triage")


@mcp.tool()
def top_clients(metric: str = "requests", endpoint: str | None = None, n: int = 3) -> list:
    """Rank clients by 'requests' or 'peak_requests_1s'."""
    return tools.top_clients(metric, endpoint, n)


@mcp.tool()
def client_stats(client_id: str) -> dict:
    """Request count, burst rate, gaps, user agent, ip, verified_in_registry."""
    return tools.client_stats(client_id)


@mcp.tool()
def simulate_bucket(client_id: str, r: float, b: float) -> dict:
    """Token bucket (starts full) over the client's whole log; rejected = HTTP 429 count."""
    return tools.sim_bucket(client_id, r, b)


@mcp.tool()
def shared_ips() -> list:
    """IP addresses used by more than one client."""
    return tools.shared_ips()


@mcp.tool()
def get_policy(query: str) -> list | dict:
    """Retrieve policy sections by client class, e.g. 'verified AI agent'."""
    return tools.get_policy(query)


if __name__ == "__main__":
    mcp.run()