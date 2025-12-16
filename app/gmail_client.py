
"""
Gmail API Client Wrapper
Provides high-level methods for Gmail operations
"""
import base64
import asyncio
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Optional, Any
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.oauth2.credentials import Credentials
from bs4 import BeautifulSoup

class GmailClient:
    """Wrapper for Gmail API operations"""
    
    def __init__(self, creds: Credentials):
        """
        Initialize the Gmail API client
        
        Args:
            creds: OAuth2 Credentials object
        """
        self.creds = creds
        self.service = build('gmail', 'v1', credentials=self.creds)

    async def search_emails(
            self,
            query: str,
            max_results: int = 10,
            include_spam_trash: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Search for emails matching the query syntax

        Args:
            query: Gmail search query string
            max_results: Maximum number of results to return
            include_spam_trash: Whether to include spam and trash folders
        Returns:
            List of email summaries with id, threadId, snippet, and metadata
        """

        try:

            loop = asyncio.get_event_loop()

            results = await loop.run_in_executor(

                None,
                lambda : self.service.users().messages().list(
                    userId='me',
                    q=query,
                    maxResults=max_results,
                    includeSpamTrash=include_spam_trash
                )
                .execute()
            )

            messages = results.get('messages', [])

            if not messages:
                return []
            
            detailed_messages = []

            for msg in messages:

                msg_detail = await self._get_message_details(msg['id'])
                detailed_messages.append(msg_detail)

            return detailed_messages
        
        except HttpError as error:
            print(f'An error occurred: {error}')
            return []
        
    async def _get_message_details(self, msg_id: str) -> Dict[str, Any]:

        """
        Get detailed information for a specific email message
        Args:
            msg_id: The ID of the email message
        Returns:
            Dictionary with message details including id, threadId, subject, sender email, recipient email, and date

        """
        try:
            loop = asyncio.get_event_loop()

            message = await loop.run_in_executor(
                None,
                lambda : self.service.users().messages().get(
                    userId='me',
                    id=msg_id,
                    format='full',
                ).execute()
            )

            headers = message.get('payload', {}).get('headers', [])

            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            from_email = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
            to_email = next((h['value'] for h in headers if h['name'] == 'To'), 'Unknown Recipient')
            date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown Date')

            return {
                'id': message['id'],
                'threadId': message['threadId'],
                'subject': subject,
                'from': from_email,
                'to': to_email,
                'date': date
            }
        
        except HttpError as error:
            print(f'An error occurred while fetching message {msg_id}: {error}')
            return {}
        
    async def read_email(
            self,
            msg_id: str
    ) -> Dict[str, Any]:
        """
        Read the full content of an email message

        Args:
            msg_id: The ID of the email message
        Returns:
            Dictionary with email details including body and attachments
        """
        try:
            loop = asyncio.get_event_loop()
            message = await loop.run_in_executor(
                None,
                lambda : self.service.users().messages().get(
                    userId='me',
                    id=msg_id,
                    format='full',
                ).execute()
            )

            headers = message.get('payload', {}).get('headers', [])
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            from_email = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
            to_email = next((h['value'] for h in headers if h['name'] == 'To'), 'Unknown Recipient')
            date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown Date')

            body = self._get_email_body(message.get('payload', {}))
            attachments = self._get_attachments_info(message.get('payload', {}))

            return {
                'id': message['id'],
                'threadId': message['threadId'],
                'subject': subject,
                'from': from_email,
                'to': to_email,
                'date': date,
                'body': body,
                'snippet': message.get('snippet', ''),
                'labelIds': message.get('labelIds', []),
                'attachments': attachments
            }
        except HttpError as error:
            print(f'An error occurred while reading message {msg_id}: {error}')
            return ''
        
    def _get_email_body(self, payload: Dict[str, Any]) -> str:
        """
        Extract the plain text body from the email payload

        Args:
            payload: The payload dictionary from the email message

        Returns:
                The plain text body of the email
        """

        if 'body' in payload and 'data' in payload['body']:
            data = payload['body']['data']
            decoded_bytes = base64.urlsafe_b64decode(data)
            return decoded_bytes.decode('utf-8', errors='ignore')
            
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        return base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
                elif part['mimeType'] == "text/html":
                    if 'data' in part['body']:
                        html_content = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
                        return self._html_to_text(html_content)
                elif 'parts' in part:
                    return self._get_email_body(part)
                
        return "No readable content found."
        
    async def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        cc: Optional[str] = None,
        bcc: Optional[str] = None,
        html: bool = False,
        attachments: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send an email
        
        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body content
            cc: CC recipients (comma-separated)
            bcc: BCC recipients (comma-separated)
            html: Whether body is HTML
            attachments: List of file paths to attach
            
        Returns:
            Sent message details
        """
        try:
            # Create message
            message = MIMEMultipart()
            message['to'] = to
            message['subject'] = subject
            
            if cc:
                message['cc'] = cc
            if bcc:
                message['bcc'] = bcc
            
            # Attach body
            if html:
                message.attach(MIMEText(body, 'html'))
            else:
                message.attach(MIMEText(body, 'plain'))
            
            # Attach files
            if attachments:
                for file_path in attachments:
                    self._attach_file(message, file_path)
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send message
            loop = asyncio.get_event_loop()
            sent_message = await loop.run_in_executor(
                None,
                lambda: self.service.users().messages().send(
                    userId='me',
                    body={'raw': raw_message}
                ).execute()
            )
            
            return {
                'id': sent_message['id'],
                'threadId': sent_message['threadId'],
                'status': 'sent',
                'to': to,
                'subject': subject
            }
            
        except HttpError as error:
            raise Exception(f"Error sending email: {error}")
    
    async def list_labels(self) -> List[Dict[str, str]]:
        """
        List all Gmail labels
        
        Returns:
            List of labels with id and name
        """
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None,
                lambda: self.service.users().labels().list(userId='me').execute()
            )
            
            labels = results.get('labels', [])
            return [
                {'id': label['id'], 'name': label['name']}
                for label in labels
            ]
            
        except HttpError as error:
            raise Exception(f"Error listing labels: {error}")
    
    async def get_thread(self, thread_id: str) -> Dict[str, Any]:
        """
        Get all messages in a thread
        
        Args:
            thread_id: Gmail thread ID
            
        Returns:
            Thread with all messages
        """
        try:
            loop = asyncio.get_event_loop()
            thread = await loop.run_in_executor(
                None,
                lambda: self.service.users().threads().get(
                    userId='me',
                    id=thread_id,
                    format='full'
                ).execute()
            )
            
            messages = []
            for message in thread.get('messages', []):
                headers = message.get('payload', {}).get('headers', [])
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                from_email = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
                date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown')
                
                messages.append({
                    'id': message['id'],
                    'subject': subject,
                    'from': from_email,
                    'date': date,
                    'snippet': message.get('snippet', '')
                })
            
            return {
                'id': thread['id'],
                'messageCount': len(messages),
                'messages': messages
            }
            
        except HttpError as error:
            raise Exception(f"Error fetching thread: {error}")
    
    def _html_to_text(self, html_content: str) -> str:
        """
        Convert HTML content to plain text
        
        Args:
            html_content: The HTML content as a string
            
        Returns:
            The plain text representation of the HTML
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        return soup.get_text()
    
    def _get_attachments_info(self, payload: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Extract attachment information from email payload
        
        Args:
            payload: The payload dictionary from the email message
            
        Returns:
            List of attachment details (filename, mimeType, size, attachmentId)
        """
        attachments = []
        
        if 'parts' in payload:
            for part in payload['parts']:
                if part.get('filename'):
                    attachment_info = {
                        'filename': part['filename'],
                        'mimeType': part['mimeType'],
                        'size': part['body'].get('size', 0),
                        'attachmentId': part['body'].get('attachmentId', '')
                    }
                    attachments.append(attachment_info)
                elif 'parts' in part:
                    # Recursive search for nested parts
                    attachments.extend(self._get_attachments_info(part))
        
        return attachments
    
    async def download_attachment(
        self,
        msg_id: str,
        attachment_id: str,
        filename: str,
        save_path: str = '.'
    ) -> str:
        """
        Download an email attachment
        
        Args:
            msg_id: The ID of the email message
            attachment_id: The attachment ID from Gmail API
            filename: Name to save the file as
            save_path: Directory to save the file (default: current directory)
            
        Returns:
            Full path to the downloaded file
        """
        try:
            loop = asyncio.get_event_loop()
            
            # Get attachment data
            attachment = await loop.run_in_executor(
                None,
                lambda: self.service.users().messages().attachments().get(
                    userId='me',
                    messageId=msg_id,
                    id=attachment_id
                ).execute()
            )
            
            # Decode attachment data
            file_data = base64.urlsafe_b64decode(attachment['data'])
            
            # Save to file
            file_path = os.path.join(save_path, filename)
            with open(file_path, 'wb') as f:
                f.write(file_data)
            
            return file_path
            
        except HttpError as error:
            raise Exception(f"Error downloading attachment: {error}")
    
    def _attach_file(self, message: MIMEMultipart, file_path: str) -> None:
        """
        Attach a file to a MIME message
        
        Args:
            message: The MIMEMultipart message to attach to
            file_path: Path to the file to attach
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Attachment file not found: {file_path}")
        
        filename = os.path.basename(file_path)
        
        with open(file_path, 'rb') as f:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(f.read())
        
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename= {filename}'
        )
        
        message.attach(part)