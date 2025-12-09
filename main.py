import asyncio
from dotenv import load_dotenv
load_dotenv()
from browser_use import Agent
from langchain_openai import ChatOpenAI

async def main():
    agent = Agent(
        task="quero que voce acesse https://www.arcgis.com/apps/webappviewer/index.html?id=e8ad7c4f177b4e0797d3c17c96f41fa6 " \
        "e me retorne as cidades que estão com aviso de queimada " \
        "Me retorne com sim ou não se pode queimar em 76351",
        llm=ChatOpenAI(model="gpt-4o"),
    )
    await agent.run()

asyncio.run(main())

#docker compose up -d


