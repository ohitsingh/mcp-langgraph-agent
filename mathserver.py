from typing import Any


from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Math")
@mcp.tool()
def add(a: int, b: int) -> int:
    """_summery_
    Add two numbers together
    """
    return a + b


@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two numbers together"""
    return a * b
#  the transport = "stdio" argument tells the MCP server to use the standard input and output(stdin and stdout) 
# to receive and respond to function calls.

if __name__ == "__main__":
    mcp.run(transport="stdio")
