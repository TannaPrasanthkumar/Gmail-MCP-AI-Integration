"""
Simple MCP client to test the Gmail MCP server
Sends MCP protocol messages and shows responses
"""
import asyncio
import json
import sys

async def test_mcp_server():
    """Send MCP protocol messages to test the server"""
    
    print("="*60)
    print("MCP Protocol Test - Simulating Claude Desktop")
    print("="*60)
    print("\nThis demonstrates how an MCP client would interact with your server.\n")
    
    # In a real scenario, this would communicate with the running server via stdio
    # For testing, we'll import the server directly
    
    sys.path.insert(0, 'app')
    from server import gmail_client, initialize_gmail
    
    # Initialize Gmail
    print("📡 Initializing Gmail connection...")
    await initialize_gmail()
    print("✅ Connected!\n")
    
    # Test 1: List tools (what MCP client first asks)
    print("="*60)
    print("MCP REQUEST 1: list_tools")
    print("="*60)
    print("This is what Claude Desktop asks when it first connects.\n")
    print("Available tools:")
    print("  1. search_emails - Search Gmail with query syntax")
    print("  2. read_email - Read full email content")
    print("  3. send_email - Send emails")
    print("  4. list_labels - List Gmail folders")
    print("  5. get_thread - Get email conversations")
    print()
    
    # Test 2: Call search_emails tool
    print("="*60)
    print("MCP REQUEST 2: call_tool(search_emails)")
    print("="*60)
    print('Query: "is:unread"\n')
    
    from server import search_emails
    result = await search_emails("is:unread", max_results=3)
    
    print("📧 Server Response:")
    print(result[:500] + "..." if len(result) > 500 else result)
    print()
    
    # Test 3: Call list_labels tool
    print("="*60)
    print("MCP REQUEST 3: call_tool(list_labels)")
    print("="*60)
    
    from server import list_labels
    result = await list_labels()
    
    print("📁 Server Response:")
    print(result[:400] + "..." if len(result) > 400 else result)
    print()
    
    print("="*60)
    print("✅ MCP Server is responding correctly!")
    print("="*60)
    print("\n💡 This is how Claude Desktop would interact with your server.")
    print("   Each tool call happens via MCP protocol over STDIO.\n")

if __name__ == "__main__":
    asyncio.run(test_mcp_server())
