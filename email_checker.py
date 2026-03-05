# -*- coding: utf-8 -*-
"""
TinyHost.shop Email Checker
Multi-domain temporary email API integration
"""

import requests
import time
import random
import re
from bs4 import BeautifulSoup

# Available domains from tinyhost.shop (updated)
AVAILABLE_DOMAINS = [
    "gallowayelectric.net",
    "questenv.net",
    "bn2fitness.net",
    "anime-yiddies.com",
    "voucherkingdome.com",
    "salt-sym.com",
    "cannabiscompanybuilder.com",
    "borgenlaw.net",
    "bleustar.net",
    "bel-air-media.com",
    "namnhi.online",
    "indigopearl.net",
    "aspirelifecoaching.net",
    "tckpartnersus.com",
    "ndegermany.com",
    "brooksfinancialadvisory.com",
    "furryfriendscare.net",
    "thanhnhontienbao.com",
    "shadowboxdesigns.net",
    "cleanorlando.net",
]


class TinyHostEmailChecker:
    """TinyHost.shop temporary email API client"""
    
    BASE_URL = "https://tinyhost.shop/api/email"
    
    def __init__(self, domain=None, user=None):
        """
        Initialize email checker.
        If domain/user not provided, generate random ones.
        """
        self.domain = domain or random.choice(AVAILABLE_DOMAINS)
        self.user = user or self._generate_random_user()
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        self.processed_ids = set()
        
    def _generate_random_user(self):
        """Generate random email username"""
        import string
        prefix = ''.join(random.choices(string.ascii_lowercase, k=8))
        suffix = ''.join(random.choices(string.digits, k=4))
        return f"{prefix}{suffix}"
    
    def get_email_address(self):
        """Get full email address"""
        return f"{self.user}@{self.domain}"
    
    def regenerate_email(self):
        """Generate new random email with random domain"""
        self.domain = random.choice(AVAILABLE_DOMAINS)
        self.user = self._generate_random_user()
        self.processed_ids.clear()
        return self.get_email_address()
    
    def get_emails(self, page=1, limit=20):
        """
        Get list of emails for this inbox
        GET /api/email/{domain}/{user}/
        """
        url = f"{self.BASE_URL}/{self.domain}/{self.user}/"
        params = {"page": page, "limit": limit}
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            
            if response.status_code == 404:
                # No emails yet - this is normal for new inbox
                return {"emails": [], "total": 0}
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"❌ API Error: {str(e)}")
            return None
    
    def get_email_detail(self, email_id):
        """
        Get email details by ID
        GET /api/email/{domain}/{user}/{email_id}
        """
        url = f"{self.BASE_URL}/{self.domain}/{self.user}/{email_id}"
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"❌ API Error: {str(e)}")
            return None
    
    def extract_sheerid_link(self, html_content):
        """Extract SheerID verification link from email HTML"""
        if not html_content:
            return None
            
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Method 1: Find links with sheerid.com and emailToken
        for a in soup.find_all('a', href=True):
            href = a['href']
            if 'sheerid.com' in href and ('emailToken' in href or 'token' in href):
                return href
        
        # Method 2: Regex fallback for any sheerid URL
        match = re.search(r'https://[^\s"\'<>]+sheerid\.com[^\s"\'<>]+', html_content)
        if match:
            return match.group(0)
        
        # Method 3: Look for verify.sheerid.com links
        match = re.search(r'https://verify\.sheerid\.com[^\s"\'<>]+', html_content)
        if match:
            return match.group(0)
            
        return None
    
    def wait_for_sheerid_email(self, timeout=120, poll_interval=5):
        """
        Wait for new SheerID verification email
        Returns verification link if found
        """
        email_addr = self.get_email_address()
        print(f"📧 Waiting for SheerID email at: {email_addr}")
        print(f"⏳ Timeout: {timeout}s | Poll interval: {poll_interval}s")
        
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            elapsed = int(time.time() - start_time)
            print(f"   Checking... ({elapsed}s)", end='\r')
            
            result = self.get_emails(limit=10)
            
            if result and result.get('emails'):
                for email in result['emails']:
                    email_id = email.get('id')
                    
                    # Skip already processed
                    if email_id in self.processed_ids:
                        continue
                    
                    sender = email.get('sender', '').lower()
                    subject = email.get('subject', '').lower()
                    
                    # Check if it's from SheerID
                    if 'sheerid' in sender or 'verify' in subject or 'verification' in subject:
                        print(f"\n📩 Found email: {email.get('subject')}")
                        self.processed_ids.add(email_id)
                        
                        # Get HTML body
                        html_body = email.get('html_body', '')
                        if not html_body:
                            # Fetch full detail if html_body not in list
                            detail = self.get_email_detail(email_id)
                            if detail:
                                html_body = detail.get('html_body', '')
                        
                        # Extract verification link
                        link = self.extract_sheerid_link(html_body)
                        if link:
                            print(f"🔗 Verification Link: {link[:80]}...")
                            return link
                        else:
                            print("⚠️ Could not extract link from email")
            
            time.sleep(poll_interval)
        
        print(f"\n⚠️ Timeout ({timeout}s) - No SheerID email received")
        return None
    
    def process_verification_link(self, link):
        """
        Visit verification link and check result
        Returns True if verification succeeded
        """
        print(f"⚡ Visiting verification link...")
        
        try:
            response = self.session.get(link, allow_redirects=True, timeout=30)
            
            if response.status_code == 200:
                text = response.text.lower()
                final_url = response.url.lower()
                
                # Check for success indicators
                if 'success' in final_url or 'verified' in text or 'congratulations' in text:
                    print("✅ Verification SUCCESS!")
                    return True
                elif 'not approved' in text or 'could not verify' in text or 'rejected' in text:
                    print("🛑 Verification REJECTED")
                    return False
                else:
                    print(f"⚠️ Status unclear. Final URL: {response.url}")
                    return False
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return False


if __name__ == "__main__":
    # Test
    checker = TinyHostEmailChecker()
    print(f"📧 Email: {checker.get_email_address()}")
    
    # Check inbox
    result = checker.get_emails()
    print(f"📬 Inbox: {result}")