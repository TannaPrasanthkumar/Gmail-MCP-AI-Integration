"""
Gmail OAuth Authentication Handler
Handles OAuth 2.0 flow, token storage, and automatic refresh
"""
import os
import json
import asyncio
import webbrowser
from pathlib import Path
from typing import Optional, List
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow, Flow
from google.auth.transport.requests import Request


class GmailAuthenticator:
    """Handles Gmail OAuth authentication and token management"""
    
    def __init__(
        self,
        credentials_path: str,
        token_path: str,
        scopes: Optional[List[str]] = None
    ):
        """
        Initialize the authenticator
        
        Args:
            credentials_path: Path to credentials.json from GCP
            token_path: Path to store/load token.json
            scopes: List of Gmail API scopes needed
        """
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.scopes = scopes or [
            'https://www.googleapis.com/auth/gmail.readonly',
            'https://www.googleapis.com/auth/gmail.send',
            'https://www.googleapis.com/auth/gmail.modify',
            'https://www.googleapis.com/auth/gmail.labels'
        ]
        self.creds: Optional[Credentials] = None
    
    def _load_existing_token(self) -> Optional[Credentials]:
        """Load existing token from file if it exists"""
        if os.path.exists(self.token_path):
            try:
                self.creds = Credentials.from_authorized_user_file(
                    self.token_path, 
                    self.scopes
                )
                return self.creds
            except Exception as e:
                print(f"⚠️  Error loading token: {e}")
                return None
        return None
    
    def _save_token(self):
        """Save credentials to token file"""
        if self.creds:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.token_path), exist_ok=True)
            
            # Save token
            with open(self.token_path, 'w') as token_file:
                token_file.write(self.creds.to_json())
            print(f"✅ Token saved to {self.token_path}")
    
    def _refresh_token(self) -> bool:
        """Refresh expired token if possible"""
        if self.creds and self.creds.expired and self.creds.refresh_token:
            try:
                print("🔄 Refreshing expired token...")
                self.creds.refresh(Request())
                self._save_token()
                print("✅ Token refreshed successfully")
                return True
            except Exception as e:
                print(f"❌ Error refreshing token: {e}")
                return False
        return False
    
    def _run_oauth_flow(self) -> Credentials:
        """Run OAuth flow to get new credentials"""
        print("\n" + "="*60)
        print("🔐 Gmail OAuth Authentication Required")
        print("="*60)
        print("Using out-of-band authentication...")
        print("="*60 + "\n")
        
        # Run OAuth flow
        flow = InstalledAppFlow.from_client_secrets_file(
            self.credentials_path,
            self.scopes
        )
        
        # Set redirect URI explicitly
        flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'
        
        # Get authorization URL with redirect_uri
        auth_url, _ = flow.authorization_url(
            prompt='consent',
            access_type='offline'
        )
        
        print("📋 Please follow these steps:\n")
        print("1. Opening browser automatically...")
        print("   (If browser doesn't open, copy this URL manually):")
        print(f"\n   {auth_url}\n")
        print("2. Sign in with your Google account")
        print("3. Click 'Allow' to grant permissions")
        print("4. Copy the authorization code from the browser")
        print("5. Paste the code below and press Enter\n")
        print("="*60 + "\n")
        
        # Try to open browser automatically
        try:
            webbrowser.open(auth_url)
            print("✅ Browser opened automatically\n")
        except Exception:
            print("⚠️  Could not open browser automatically. Please copy URL above.\n")
        
        # Get authorization code from user
        code = input("Enter the authorization code: ").strip()
        
        # Exchange code for credentials
        flow.fetch_token(code=code)
        self.creds = flow.credentials
        
        # Save the credentials
        self._save_token()
        
        return self.creds
    
    async def authenticate(self) -> Credentials:
        """
        Main authentication method
        Returns valid credentials, handling refresh and new auth as needed
        """
        # Try to load existing token
        self.creds = self._load_existing_token()
        
        # If no valid credentials available
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                # Try to refresh
                if not self._refresh_token():
                    # Refresh failed, need new auth
                    self.creds = self._run_oauth_flow()
            else:
                # No credentials or no refresh token, need new auth
                self.creds = self._run_oauth_flow()
        else:
            print("✅ Using existing valid credentials")
        
        return self.creds
    
    def get_credentials_sync(self) -> Optional[Credentials]:
        """Get current credentials"""
        return self.creds
    
    def is_authenticated(self) -> bool:
        """Check if we have valid credentials"""
        return self.creds is not None and self.creds.valid
    
    def revoke_credentials(self):
        """Revoke and delete stored credentials"""
        if self.creds:
            try:
                self.creds.revoke(Request())
                print("✅ Credentials revoked")
            except Exception as e:
                print(f"⚠️  Error revoking credentials: {e}")
        
        # Delete token file
        if os.path.exists(self.token_path):
            os.remove(self.token_path)
            print(f"✅ Token file deleted: {self.token_path}")


def get_credentials():
    """Get credentials from environment variables or token file"""
    
    # First, try to get from environment variables (for Azure)
    if os.getenv('GOOGLE_REFRESH_TOKEN'):
        creds_info = {
            'client_id': os.getenv('GOOGLE_CLIENT_ID'),
            'client_secret': os.getenv('GOOGLE_CLIENT_SECRET'),
            'refresh_token': os.getenv('GOOGLE_REFRESH_TOKEN'),
            'token_uri': 'https://oauth2.googleapis.com/token',
        }
        creds = Credentials.from_authorized_user_info(creds_info)
        
        # Refresh if expired
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        
        return creds
    
    # Fallback to token.json for local development
    token_path = os.path.join(os.path.dirname(__file__), '..', 'credentials', 'token.json')
    
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path)
        
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        
        return creds
    
    return None

def get_oauth_flow():
    """Create OAuth flow for initial authorization"""
    
    # Try environment variable for client config
    if os.getenv('GOOGLE_CLIENT_ID'):
        client_config = {
            "installed": {
                "client_id": os.getenv('GOOGLE_CLIENT_ID'),
                "client_secret": os.getenv('GOOGLE_CLIENT_SECRET'),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [os.getenv('GOOGLE_REDIRECT_URI', 'http://localhost:8000/oauth/callback')]
            }
        }
    else:
        # Fallback to client_secret.json for local
        secret_path = os.path.join(os.path.dirname(__file__), '..', 'credentials', 'client_secret.json')
        with open(secret_path, 'r') as f:
            client_config = json.load(f)
    
    flow = Flow.from_client_config(
        client_config,
        scopes=['https://www.googleapis.com/auth/gmail.modify']
    )
    
    return flow

async def handle_oauth_callback(code: str):
    """Handle OAuth callback and save token"""
    flow = get_oauth_flow()
    flow.fetch_token(code=code)
    
    creds = flow.credentials
    
    # Return token info that should be saved as environment variable
    return {
        'refresh_token': creds.refresh_token,
        'token': creds.token,
        'client_id': creds.client_id,
        'client_secret': creds.client_secret
    }