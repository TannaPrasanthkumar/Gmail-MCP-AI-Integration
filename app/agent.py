import asyncio
import os
from dotenv import load_dotenv
from agent_framework.azure import AzureOpenAIChatClient
from agent_framework import ChatMessage

# Load environment variables from .env file
load_dotenv()

async def main():
    """Test Gmail agent using Azure OpenAI with Agent Framework"""
    
    # Create Azure OpenAI chat client (following workflow_visualizer_agentic.py pattern)
    chat_client = AzureOpenAIChatClient(
        endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        model=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4.1-mini"),
        deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4.1-mini")
    )
    
    # Create agent using the chat_client.create_agent() method
    agent = chat_client.create_agent(
        instructions="""You are a helpful Gmail assistant that can search, read, and manage emails.
        You provide clear, concise responses and help users manage their inbox efficiently."""
    )
    
if __name__ == "__main__":
    asyncio.run(main())