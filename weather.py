from mcp.server.fastmcp import FastMCP


mcp = FastMCP("Weather")

@mcp.tool()
async def get_weather(location: str)-> str:
    """Get the weather location."""
    return "Its always reaining in California"


if __name__ == "__main__":
    mcp.run("streamable-http")