from langchain_mcp_adapters.client import MultiServerMCPClient
# from langgraph.prebuilt import create_react_agent
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from dotenv import load_dotenv

import mathserver
import weather
load_dotenv()

import asyncio

async def main():
    client = MultiServerMCPClient(
        {
            "math":{
                "command": "python",
                "args": ["mathserver.py"],
                "transport": "stdio",

            },
            "weather":{
                "url": "http://localhost:8000/mcp",
                "transport": "streamable_http",

            }
        }
    )

    tools = await client.get_tools()
    model = ChatGroq(model="llama-3.3-70b-versatile")
    agent = create_agent(
        model,tools
    )

    math_responce = await agent.ainvoke(
        {"messages":[{"role":"user","content":"multiply 8 and 12 and 10?"}]}
    )
    print("Math responce: ",math_responce['messages'][-1].content)

    weather_responce = await agent.ainvoke(
        {"messages":[{"role":"user","content":"what is weather in California?"}]}
    )
    print("weather_responce: ",weather_responce['messages'][-1].content)

asyncio.run(main())






