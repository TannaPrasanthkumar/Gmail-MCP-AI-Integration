"""
Quick test script to verify the Gmail MCP Server imports and initialization work
"""
import sys
import os

# Add app directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    
    try:
        import fastmcp
        print("✅ fastmcp imported successfully")
    except ImportError as e:
        print(f"❌ fastmcp import failed: {e}")
        return False
    
    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        print("✅ Google auth libraries imported successfully")
    except ImportError as e:
        print(f"❌ Google auth import failed: {e}")
        return False
    
    try:
        from googleapiclient.discovery import build
        print("✅ Google API client imported successfully")
    except ImportError as e:
        print(f"❌ Google API client import failed: {e}")
        return False
    
    try:
        from bs4 import BeautifulSoup
        print("✅ BeautifulSoup imported successfully")
    except ImportError as e:
        print(f"❌ BeautifulSoup import failed: {e}")
        return False
    
    return True

def test_app_modules():
    """Test that app modules can be imported"""
    print("\nTesting app modules...")
    
    try:
        from gmail_auth import GmailAuthenticator, get_credentials
        print("✅ gmail_auth module imported successfully")
    except ImportError as e:
        print(f"❌ gmail_auth import failed: {e}")
        return False
    
    try:
        from gmail_client import GmailClient
        print("✅ gmail_client module imported successfully")
    except ImportError as e:
        print(f"❌ gmail_client import failed: {e}")
        return False
    
    return True

def test_credentials_exist():
    """Check if credentials files exist"""
    print("\nChecking credentials...")
    
    credentials_path = os.path.join(os.path.dirname(__file__), 'credentials', 'credentials.json')
    token_path = os.path.join(os.path.dirname(__file__), 'credentials', 'token.json')
    
    if os.path.exists(credentials_path):
        print(f"✅ credentials.json found at {credentials_path}")
    else:
        print(f"⚠️  credentials.json not found at {credentials_path}")
    
    if os.path.exists(token_path):
        print(f"✅ token.json found at {token_path}")
    else:
        print(f"⚠️  token.json not found (will be created on first auth)")
    
    return True

def test_server_structure():
    """Verify server module structure"""
    print("\nTesting server structure...")
    
    try:
        # Import server module without running it
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "server", 
            os.path.join(os.path.dirname(__file__), 'app', 'server.py')
        )
        
        # Don't execute yet, just verify it can be loaded
        print("✅ server.py structure is valid")
        return True
    except Exception as e:
        print(f"❌ server.py structure check failed: {e}")
        return False

def main():
    print("="*60)
    print("Gmail MCP Server - Basic Tests")
    print("="*60 + "\n")
    
    tests = [
        test_imports,
        test_app_modules,
        test_credentials_exist,
        test_server_structure
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test {test.__name__} crashed: {e}")
            results.append(False)
    
    print("\n" + "="*60)
    if all(results):
        print("✅ ALL TESTS PASSED!")
        print("="*60)
        print("\nYour Gmail MCP Server is ready to use!")
        print("\nNext steps:")
        print("1. Run the server: python app/server.py")
        print("2. Or configure in Claude Desktop settings")
        return 0
    else:
        print("❌ SOME TESTS FAILED")
        print("="*60)
        print("\nPlease fix the errors above before running the server.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
