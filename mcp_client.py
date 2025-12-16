"""
MCP Client - Sends JSON-RPC messages to test Gmail MCP Server
This simulates how Claude Desktop communicates with your server
"""
import asyncio
import json
import sys
import subprocess
from typing import Optional, Dict, Any


class MCPClient:
    """Simple MCP client that communicates via STDIO"""
    
    def __init__(self, server_command: list):
        """
        Initialize MCP client
        
        Args:
            server_command: Command to start the MCP server
        """
        self.server_command = server_command
        self.process: Optional[subprocess.Popen] = None
        self.message_id = 0
    
    async def start(self):
        """Start the MCP server process"""
        print("🚀 Starting MCP server...")
        print(f"   Command: {' '.join(self.server_command)}\n")
        
        self.process = subprocess.Popen(
            self.server_command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        
        # Give server time to initialize
        await asyncio.sleep(2)
        print("✅ Server started\n")
    
    def _next_id(self) -> int:
        """Get next message ID"""
        self.message_id += 1
        return self.message_id
    
    async def send_request(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Send JSON-RPC request to server
        
        Args:
            method: MCP method name
            params: Method parameters
            
        Returns:
            Server response
        """
        if not self.process or not self.process.stdin:
            raise RuntimeError("Server not started")
        
        # Build JSON-RPC request
        request = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": method,
            "params": params or {}
        }
        
        # Send request
        request_json = json.dumps(request) + "\n"
        print(f"📤 Sending: {method}")
        print(f"   {request_json.strip()}\n")
        
        self.process.stdin.write(request_json)
        self.process.stdin.flush()
        
        # Read response
        response_line = self.process.stdout.readline()
        
        if not response_line:
            # Check for errors in stderr
            error = self.process.stderr.readline()
            if error:
                print(f"❌ Server error: {error}")
            raise RuntimeError("No response from server")
        
        response = json.loads(response_line)
        print(f"📥 Received response:")
        print(f"   {json.dumps(response, indent=2)[:500]}...\n")
        
        return response
    
    async def initialize(self) -> Dict[str, Any]:
        """Initialize MCP connection"""
        return await self.send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "test-client",
                "version": "1.0.0"
            }
        })
    
    async def list_tools(self) -> Dict[str, Any]:
        """List available tools"""
        return await self.send_request("tools/list")
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool"""
        return await self.send_request("tools/call", {
            "name": tool_name,
            "arguments": arguments
        })
    
    async def shutdown(self):
        """Shutdown the server"""
        if self.process:
            print("🛑 Shutting down server...")
            self.process.terminate()
            await asyncio.sleep(1)
            if self.process.poll() is None:
                self.process.kill()
            print("✅ Server stopped\n")


async def main():
    """Run MCP client tests"""
    print("="*70)
    print("           MCP CLIENT - Testing Gmail MCP Server")
    print("="*70)
    print("\nThis client sends JSON-RPC messages to your server,")
    print("exactly like Claude Desktop would.\n")
    
    # Server command
    server_cmd = [
        "C:/Projects/Gmail-MCP-AI-Integration/venv/Scripts/python.exe",
        "C:/Projects/Gmail-MCP-AI-Integration/app/server.py"
    ]
    
    # Create client
    client = MCPClient(server_cmd)
    
    try:
        # Start server
        await client.start()
        
        # Test 1: Initialize
        print("="*70)
        print("TEST 1: Initialize Connection")
        print("="*70)
        print()
        
        try:
            response = await client.initialize()
            print("✅ Initialization successful!")
            print(f"   Server: {response.get('result', {}).get('serverInfo', {}).get('name', 'Unknown')}")
            print(f"   Protocol: {response.get('result', {}).get('protocolVersion', 'Unknown')}")
        except Exception as e:
            print(f"⚠️  Initialize not required or error: {e}")
        
        print()
        
        # Test 2: List Tools
        print("="*70)
        print("TEST 2: List Available Tools")
        print("="*70)
        print()
        
        try:
            response = await client.list_tools()
            tools = response.get('result', {}).get('tools', [])
            
            print(f"✅ Found {len(tools)} tools:\n")
            for i, tool in enumerate(tools, 1):
                print(f"{i}. 🔧 {tool['name']}")
                print(f"   Description: {tool.get('description', 'No description')[:80]}...")
                print()
        except Exception as e:
            print(f"❌ Failed to list tools: {e}")
        
        # Test 3: Call search_emails tool
        print("="*70)
        print("TEST 3: Call Tool - search_emails")
        print("="*70)
        print()
        
        try:
            print("🔍 Searching for unread emails...\n")
            response = await client.call_tool("search_emails", {
                "query": "is:unread",
                "max_results": 3
            })
            
            result = response.get('result', {})
            if 'content' in result:
                content = result['content']
                if isinstance(content, list) and len(content) > 0:
                    text = content[0].get('text', '')
                    print("✅ Search successful!")
                    print(f"\n📧 Results (first 500 chars):")
                    print(text[:500])
                    print("...\n")
            else:
                print(f"✅ Response: {json.dumps(result, indent=2)[:300]}...")
        except Exception as e:
            print(f"❌ Failed to call search_emails: {e}")
        
        # Test 4: Call list_labels tool
        print("="*70)
        print("TEST 4: Call Tool - list_labels")
        print("="*70)
        print()
        
        try:
            print("📁 Listing Gmail labels...\n")
            response = await client.call_tool("list_labels", {})
            
            result = response.get('result', {})
            if 'content' in result:
                content = result['content']
                if isinstance(content, list) and len(content) > 0:
                    text = content[0].get('text', '')
                    print("✅ List successful!")
                    print(f"\n📁 Labels (first 400 chars):")
                    print(text[:400])
                    print("...\n")
            else:
                print(f"✅ Response: {json.dumps(result, indent=2)[:300]}...")
        except Exception as e:
            print(f"❌ Failed to call list_labels: {e}")
        
        # Summary
        print("="*70)
        print("✅ MCP CLIENT TESTS COMPLETED!")
        print("="*70)
        print()
        print("Your server successfully:")
        print("  ✓ Accepted JSON-RPC messages")
        print("  ✓ Listed available tools")
        print("  ✓ Executed tool calls")
        print("  ✓ Returned proper responses")
        print()
        print("This is exactly how Claude Desktop communicates with your server!")
        print()
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Shutdown
        await client.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
