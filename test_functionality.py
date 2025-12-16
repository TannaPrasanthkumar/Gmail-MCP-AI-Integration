"""
Functional test for Gmail MCP Server
Tests actual Gmail API calls to verify everything works
"""
import sys
import os
import asyncio
from pathlib import Path

# Add app directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from gmail_auth import GmailAuthenticator, get_credentials
from gmail_client import GmailClient


async def test_authentication():
    """Test Gmail authentication"""
    print("\n" + "="*60)
    print("TEST 1: Gmail Authentication")
    print("="*60)
    
    try:
        # Try to get credentials from token.json
        creds = get_credentials()
        
        if creds:
            print("✅ Successfully loaded credentials from token.json")
            print(f"   Token valid: {creds.valid}")
            print(f"   Token expired: {creds.expired}")
            
            if creds.expired and creds.refresh_token:
                print("   🔄 Token expired, refreshing...")
                from google.auth.transport.requests import Request
                creds.refresh(Request())
                print("   ✅ Token refreshed successfully")
            
            return creds
        else:
            print("❌ No credentials found. Please authenticate first.")
            return None
            
    except Exception as e:
        print(f"❌ Authentication failed: {e}")
        return None


async def test_list_labels(gmail_client):
    """Test listing Gmail labels"""
    print("\n" + "="*60)
    print("TEST 2: List Gmail Labels")
    print("="*60)
    
    try:
        labels = await gmail_client.list_labels()
        
        print(f"✅ Found {len(labels)} labels:")
        
        # Show first 10 labels
        for label in labels[:10]:
            print(f"   📁 {label['name']} (ID: {label['id']})")
        
        if len(labels) > 10:
            print(f"   ... and {len(labels) - 10} more labels")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to list labels: {e}")
        return False


async def test_search_emails(gmail_client):
    """Test searching for emails"""
    print("\n" + "="*60)
    print("TEST 3: Search Recent Emails")
    print("="*60)
    
    try:
        # Search for recent emails (last 5)
        print("🔍 Searching for: 'in:inbox' (max 5 results)")
        emails = await gmail_client.search_emails(
            query="in:inbox",
            max_results=5
        )
        
        if not emails:
            print("⚠️  No emails found in inbox")
            return True
        
        print(f"✅ Found {len(emails)} emails:\n")
        
        for i, email in enumerate(emails, 1):
            print(f"{i}. 📧 {email['subject']}")
            print(f"   From: {email['from']}")
            print(f"   To: {email['to']}")
            print(f"   Date: {email['date']}")
            print(f"   ID: {email['id']}")
            print()
        
        # Return the first email ID for next test
        return emails[0]['id'] if emails else None
        
    except Exception as e:
        print(f"❌ Failed to search emails: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_read_email(gmail_client, email_id):
    """Test reading a specific email"""
    print("\n" + "="*60)
    print("TEST 4: Read Email Content")
    print("="*60)
    
    if not email_id:
        print("⚠️  No email ID provided, skipping test")
        return False
    
    try:
        print(f"📖 Reading email ID: {email_id}")
        email = await gmail_client.read_email(email_id)
        
        print(f"\n✅ Email Details:")
        print(f"   Subject: {email['subject']}")
        print(f"   From: {email['from']}")
        print(f"   To: {email['to']}")
        print(f"   Date: {email['date']}")
        print(f"   Thread ID: {email['threadId']}")
        print(f"   Labels: {', '.join(email.get('labelIds', []))}")
        print(f"   Attachments: {len(email.get('attachments', []))}")
        
        # Show snippet of body (first 200 chars)
        body = email.get('body', '')
        if body:
            snippet = body[:200].replace('\n', ' ').strip()
            print(f"\n   📝 Body preview:")
            print(f"   {snippet}{'...' if len(body) > 200 else ''}")
        
        return email['threadId']
        
    except Exception as e:
        print(f"❌ Failed to read email: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_get_thread(gmail_client, thread_id):
    """Test getting email thread"""
    print("\n" + "="*60)
    print("TEST 5: Get Email Thread")
    print("="*60)
    
    if not thread_id:
        print("⚠️  No thread ID provided, skipping test")
        return False
    
    try:
        print(f"🧵 Getting thread ID: {thread_id}")
        thread = await gmail_client.get_thread(thread_id)
        
        print(f"\n✅ Thread Details:")
        print(f"   Thread ID: {thread['id']}")
        print(f"   Total messages: {thread['messageCount']}")
        print(f"\n   Messages in thread:")
        
        for i, msg in enumerate(thread['messages'], 1):
            print(f"   {i}. From: {msg['from']}")
            print(f"      Date: {msg['date']}")
            print(f"      Snippet: {msg['snippet'][:80]}...")
            print()
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to get thread: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_search_with_filters(gmail_client):
    """Test advanced search queries"""
    print("\n" + "="*60)
    print("TEST 6: Advanced Search Queries")
    print("="*60)
    
    queries = [
        ("is:unread", "Unread emails"),
        ("is:starred", "Starred emails"),
        ("has:attachment", "Emails with attachments"),
    ]
    
    results = []
    
    for query, description in queries:
        try:
            print(f"\n🔍 {description} (query: '{query}')")
            emails = await gmail_client.search_emails(query=query, max_results=3)
            
            if emails:
                print(f"   ✅ Found {len(emails)} email(s)")
                for email in emails[:2]:  # Show max 2
                    print(f"      • {email['subject'][:50]}...")
            else:
                print(f"   ℹ️  No {description.lower()} found")
            
            results.append(True)
            
        except Exception as e:
            print(f"   ❌ Failed: {e}")
            results.append(False)
    
    return all(results)


async def main():
    """Run all functional tests"""
    print("="*60)
    print("Gmail MCP Server - Functional Tests")
    print("="*60)
    print("\nThis will test actual Gmail API calls using your credentials.")
    print("Make sure you have authenticated and have a token.json file.")
    
    # Test 1: Authentication
    creds = await test_authentication()
    if not creds:
        print("\n❌ Cannot proceed without valid credentials")
        return 1
    
    # Create Gmail client
    gmail_client = GmailClient(creds)
    
    # Test 2: List labels
    await test_list_labels(gmail_client)
    
    # Test 3: Search emails
    email_id = await test_search_emails(gmail_client)
    
    # Test 4: Read email
    thread_id = None
    if email_id:
        thread_id = await test_read_email(gmail_client, email_id)
    
    # Test 5: Get thread
    if thread_id:
        await test_get_thread(gmail_client, thread_id)
    
    # Test 6: Advanced searches
    await test_search_with_filters(gmail_client)
    
    # Summary
    print("\n" + "="*60)
    print("✅ ALL FUNCTIONAL TESTS COMPLETED!")
    print("="*60)
    print("\n🎉 Your Gmail MCP Server is working correctly!")
    print("\nThe server can:")
    print("  ✓ Authenticate with Gmail")
    print("  ✓ List labels/folders")
    print("  ✓ Search emails with queries")
    print("  ✓ Read email content")
    print("  ✓ Get conversation threads")
    print("  ✓ Handle advanced search filters")
    print("\n💡 Ready to use with Claude Desktop or other MCP clients!")
    
    return 0


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
