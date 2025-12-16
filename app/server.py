import sys
import traceback
import io

# Force UTF-8 encoding for stdout/stderr on Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Enable error logging to stderr
sys.stderr.reconfigure(line_buffering=True)

def log_error(message):
    print(f"[ERROR] {message}", file=sys.stderr, flush=True)

# Wrap everything in a try-except
try:
    import os
    import asyncio
    from pathlib import Path
    from typing import Optional
    from fastmcp import FastMCP

    # Add parent directory to path for imports
    sys.path.insert(0, str(Path(__file__).parent))

    from gmail_auth import GmailAuthenticator
    from gmail_client import GmailClient

    # Initialize MCP server
    mcp = FastMCP("Gmail MCP Server", version="1.0.0")

    # Global Gmail client instance
    gmail_client: Optional[GmailClient] = None

    async def initialize_gmail():
        """Initialize Gmail client with authentication"""
        global gmail_client
        
        # Check if using environment variables (Azure deployment)
        if os.getenv('GOOGLE_REFRESH_TOKEN'):
            print("🔐 Using environment variables for Gmail authentication", file=sys.stderr)
            print(f"   Client ID: {os.getenv('GOOGLE_CLIENT_ID')[:20]}...", file=sys.stderr)
            print(f"   Refresh Token: {os.getenv('GOOGLE_REFRESH_TOKEN')[:20]}...", file=sys.stderr)
            
            # Use the get_credentials function from gmail_auth
            from gmail_auth import get_credentials
            creds = get_credentials()
            
            if not creds:
                raise ValueError("Failed to create credentials from environment variables")
            
            # Create Gmail client
            gmail_client = GmailClient(creds)
            print("✅ Gmail authentication successful!", file=sys.stderr)
            print("✅ Gmail MCP Server ready!", file=sys.stderr)
            return gmail_client
        
        # Fallback to file-based auth for local development
        base_dir = Path(__file__).parent.parent
        credentials_path = base_dir / "credentials" / "credentials.json"
        token_path = base_dir / "credentials" / "token.json"
        
        print(f"📁 Looking for credentials at: {credentials_path}", file=sys.stderr)
        
        if not credentials_path.exists():
            raise FileNotFoundError(
                f"❌ credentials.json not found at {credentials_path}\n"
                "Please place your credentials.json file in the credentials/ folder"
            )
        
        # Initialize authenticator
        authenticator = GmailAuthenticator(
            credentials_path=str(credentials_path),
            token_path=str(token_path),
            scopes=[
                'https://www.googleapis.com/auth/gmail.readonly',
                'https://www.googleapis.com/auth/gmail.send',
                'https://www.googleapis.com/auth/gmail.modify',
                'https://www.googleapis.com/auth/gmail.labels'
            ]
        )
        
        # Authenticate
        print("🔐 Authenticating with Gmail API...", file=sys.stderr)
        creds = await authenticator.authenticate()
        
        # Create Gmail client
        gmail_client = GmailClient(creds)
        print("✅ Gmail authentication successful!", file=sys.stderr)
        print("✅ Gmail MCP Server ready!", file=sys.stderr)
        
        return gmail_client

    @mcp.tool()
    async def search_emails(
        query: str,
        max_results: int = 10,
        include_spam_trash: bool = False
    ) -> str:
        """
        Search for emails using Gmail query syntax.
        
        Examples:
        - "from:john@example.com" - emails from specific sender
        - "subject:meeting" - emails with "meeting" in subject
        - "is:unread" - unread emails
        - "has:attachment" - emails with attachments
        - "after:2024/01/01" - emails after a date
        - "from:john@example.com subject:report" - combined search
        
        Args:
            query: Gmail search query
            max_results: Maximum number of results (default: 10, max: 50)
            include_spam_trash: Include spam and trash folders (default: False)
        
        Returns:
            JSON string with email summaries
        """
        try:
            if not gmail_client:
                await initialize_gmail()
            
            # Limit max results
            max_results = min(max_results, 50)
            
            results = await gmail_client.search_emails(
                query=query,
                max_results=max_results,
                include_spam_trash=include_spam_trash
            )
            
            if not results:
                return f"No emails found matching query: {query}"
            
            # Format results with proper Unicode handling
            import json
            return json.dumps({
                'query': query,
                'count': len(results),
                'emails': results
            }, indent=2, ensure_ascii=False)
            
        except Exception as e:
            error_msg = str(e).encode('utf-8', errors='replace').decode('utf-8')
            return f"Error searching emails: {error_msg}"

    @mcp.tool()
    async def read_email(message_id: str) -> str:
        """
        Read the complete content of a specific email.
        
        Args:
            message_id: The Gmail message ID (get from search_emails)
        
        Returns:
            JSON string with complete email content including body
        """
        try:
            if not gmail_client:
                await initialize_gmail()
            
            email_data = await gmail_client.read_email(message_id)
            
            import json
            return json.dumps(email_data, indent=2, ensure_ascii=False)
            
        except Exception as e:
            error_msg = str(e).encode('utf-8', errors='replace').decode('utf-8')
            return f"Error reading email: {error_msg}"

    @mcp.tool()
    async def send_email(
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
        html: bool = False
    ) -> str:
        """
        Send an email via Gmail.
        
        Args:
            to: Recipient email address
            subject: Email subject line
            body: Email body content
            cc: CC recipients (comma-separated, optional)
            bcc: BCC recipients (comma-separated, optional)
            html: Whether body is HTML format (default: False)
        
        Returns:
            JSON string with sent message details
        """
        try:
            if not gmail_client:
                await initialize_gmail()
            
            result = await gmail_client.send_email(
                to=to,
                subject=subject,
                body=body,
                cc=cc if cc else None,
                bcc=bcc if bcc else None,
                html=html
            )
            
            import json
            return json.dumps(result, indent=2, ensure_ascii=False)
            
        except Exception as e:
            error_msg = str(e).encode('utf-8', errors='replace').decode('utf-8')
            return f"Error sending email: {error_msg}"

    @mcp.tool()
    async def list_labels() -> str:
        """
        List all Gmail labels/folders.
        
        Returns:
            JSON string with all labels
        """
        try:
            if not gmail_client:
                await initialize_gmail()
            
            labels = await gmail_client.list_labels()
            
            import json
            # Use ensure_ascii=False to properly handle Unicode characters
            result = json.dumps({
                'count': len(labels),
                'labels': labels
            }, indent=2, ensure_ascii=False)
            
            return result
            
        except Exception as e:
            error_msg = str(e).encode('utf-8', errors='replace').decode('utf-8')
            return f"Error listing labels: {error_msg}"

    @mcp.tool()
    async def get_thread(thread_id: str) -> str:
        """
        Get all messages in an email thread/conversation.
        
        Args:
            thread_id: The Gmail thread ID (get from search_emails)
        
        Returns:
            JSON string with all messages in the thread
        """
        try:
            if not gmail_client:
                await initialize_gmail()
            
            thread = await gmail_client.get_thread(thread_id)
            
            import json
            return json.dumps(thread, indent=2, ensure_ascii=False)
            
        except Exception as e:
            error_msg = str(e).encode('utf-8', errors='replace').decode('utf-8')
            return f"Error fetching thread: {error_msg}"

    # Run server
    if __name__ == "__main__":
        print("=" * 60, file=sys.stderr, flush=True)
        print("🚀 Gmail MCP Server Starting", file=sys.stderr, flush=True)
        print("=" * 60, file=sys.stderr, flush=True)
        
        try:
            # Determine transport type
            transport = os.getenv("MCP_TRANSPORT", "stdio")
            
            print(f"🔧 Transport mode: {transport}", file=sys.stderr, flush=True)
            print(f"🔧 Python version: {sys.version}", file=sys.stderr, flush=True)
            print(f"🔧 Working directory: {os.getcwd()}", file=sys.stderr, flush=True)
            print(f"🔧 Script location: {__file__}", file=sys.stderr, flush=True)
            
            if transport == "stdio":
                # For Claude Desktop (stdio)
                print("📧 Starting in STDIO mode for Claude Desktop", file=sys.stderr, flush=True)
                print("📧 Gmail will initialize on first tool use", file=sys.stderr, flush=True)
                print("📧 Registered tools:", file=sys.stderr, flush=True)
                
                # Debug: Check if tools are registered
                print(f"   - search_emails", file=sys.stderr, flush=True)
                print(f"   - read_email", file=sys.stderr, flush=True)
                print(f"   - send_email", file=sys.stderr, flush=True)
                print(f"   - list_labels", file=sys.stderr, flush=True)
                print(f"   - get_thread", file=sys.stderr, flush=True)
                
                print("📧 Calling mcp.run() - server should now block and wait...", file=sys.stderr, flush=True)
                
                # Run the server - this should block indefinitely
                mcp.run(transport="stdio")
                
                # If we get here, something went wrong
                print("⚠️ WARNING: mcp.run() exited unexpectedly!", file=sys.stderr, flush=True)
                print("⚠️ This should never happen - the server should keep running", file=sys.stderr, flush=True)
            else:
                # For web deployment (SSE)
                print("🚀 Starting in SSE mode for web deployment", file=sys.stderr, flush=True)
                port = int(os.getenv("PORT", 8000))
                print(f"🔧 Binding to port: {port}", file=sys.stderr, flush=True)
                
                # Initialize Gmail for web mode
                asyncio.run(initialize_gmail())
                
                # Run with SSE transport on all interfaces
                # FastMCP will automatically create /sse and /messages endpoints
                print("📡 MCP endpoints available at /sse and /messages", file=sys.stderr, flush=True)
                mcp.run(transport="sse", port=port, host="0.0.0.0")
        except KeyboardInterrupt:
            print("🛑 Server stopped by user (Ctrl+C)", file=sys.stderr, flush=True)
            sys.exit(0)
        except Exception as e:
            print("=" * 60, file=sys.stderr, flush=True)
            print(f"❌ FATAL ERROR: {e}", file=sys.stderr, flush=True)
            print("=" * 60, file=sys.stderr, flush=True)
            traceback.print_exc(file=sys.stderr)
            sys.exit(1)

except Exception as e:
    log_error(f"Fatal error: {e}")
    traceback.print_exc(file=sys.stderr)
    sys.exit(1)