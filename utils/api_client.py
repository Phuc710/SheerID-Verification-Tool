# -*- coding: utf-8 -*-
"""
SheerID API Client
Uses curl_cffi + anti-detect for TLS fingerprint spoofing
"""

import time
import random
import re
import sys
import os

# Add parent dir to path for anti_detect import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import SHEERID_API_BASE, MIN_DELAY, MAX_DELAY
from anti_detect import (
    create_session, get_headers, generate_newrelic_headers,
    make_request, warm_session, random_delay, get_random_impersonate,
    get_matched_ua_for_impersonate, DEFAULT_IMPERSONATE
)


class SheerIDClient:
    """SheerID API client with anti-detection"""
    
    def __init__(self):
        self.session = None
        self.lib_name = None
        self.impersonate = None
        self.last_response = None
        self.last_status_code = None
        self._init_session()
    
    def _init_session(self):
        """Initialize session with curl_cffi + impersonation"""
        self.session, self.lib_name, self.impersonate = create_session()
        # Warm up session (mimics browser loading SheerID page)
        headers = self._get_fresh_headers()
        warm_session(self.session, headers)
    
    def _get_fresh_headers(self):
        """Generate fresh randomized headers for each request"""
        return get_headers(for_sheerid=True)
    
    def _delay(self):
        """Human-like delay between requests"""
        random_delay(int(MIN_DELAY * 1000), int(MAX_DELAY * 1000))
    
    def refresh_identity(self):
        """
        Refresh session + headers after rate limit
        Creates new TLS fingerprint to look like different browser
        """
        print("   🔄 Refreshing session identity...")
        try:
            if hasattr(self.session, 'close'):
                self.session.close()
        except:
            pass
        
        # Pick a different Chrome version for variety
        new_imp = get_random_impersonate("chrome")
        self.session, self.lib_name, self.impersonate = create_session(impersonate=new_imp)
        warm_session(self.session, self._get_fresh_headers())
        print(f"   ✅ New identity: {self.impersonate or 'default'}")
    
    def collect_military_status(self, verification_id, status="VETERAN"):
        """
        Step 1: POST /verification/{id}/step/collectMilitaryStatus
        Returns response dict or None
        """
        url = f"{SHEERID_API_BASE}/verification/{verification_id}/step/collectMilitaryStatus"
        payload = {"status": status}
        headers = self._get_fresh_headers()
        
        print(f"[Step 1] collectMilitaryStatus -> {status}")
        
        try:
            self._delay()
            response = make_request(
                self.session, "POST", url,
                impersonate=self.impersonate,
                json=payload, headers=headers, timeout=30
            )
            self.last_response = response
            self.last_status_code = response.status_code
            
            if response.status_code == 429:
                print("❌ Rate Limited (429) - verificationLimitExceeded")
                return None
            
            response.raise_for_status()
            data = response.json()
            
            print(f"   ✓ currentStep: {data.get('currentStep')}")
            sub_url = data.get('submissionUrl', '')
            print(f"   ✓ submissionUrl: {sub_url[:60]}..." if sub_url else "   ✗ No submissionUrl")
            
            return data
            
        except Exception as e:
            status_code = getattr(getattr(e, 'response', None), 'status_code', None)
            if status_code:
                self.last_status_code = status_code
            print(f"❌ Step 1 Error: {str(e)[:120]}")
            return None
    
    def submit_personal_info(self, submission_url, veteran_data):
        """
        Step 2: POST personal info to submissionUrl
        Returns response dict or None
        """
        name = f"{veteran_data.get('firstName')} {veteran_data.get('lastName')}"
        print(f"[Step 2] submitPersonalInfo -> {name}")
        
        headers = self._get_fresh_headers()
        
        try:
            self._delay()
            response = make_request(
                self.session, "POST", submission_url,
                impersonate=self.impersonate,
                json=veteran_data, headers=headers, timeout=30
            )
            self.last_response = response
            self.last_status_code = response.status_code
            
            if response.status_code == 429:
                print("❌ Rate Limited (429) - verificationLimitExceeded")
                return None
            
            response.raise_for_status()
            data = response.json()
            
            current_step = data.get('currentStep', '')
            print(f"   ✓ currentStep: {current_step}")
            
            if 'emailLoop' in current_step:
                print("   📧 Email verification required")
            elif 'success' in current_step.lower():
                print("   🎉 Instant verification!")
            elif 'docUpload' in current_step:
                print("   📄 Document upload required")
            
            return data
            
        except Exception as e:
            status_code = getattr(getattr(e, 'response', None), 'status_code', None)
            if status_code:
                self.last_status_code = status_code
                if status_code == 429:
                    print("❌ Rate Limited (429) - verificationLimitExceeded")
                    return None
            
            # Try to extract error details
            try:
                error_data = e.response.json()
                error_ids = error_data.get('errorIds', [])
                print(f"❌ HTTP {status_code}: {error_ids}")
                if 'verificationLimitExceeded' in error_ids:
                    self.last_status_code = 429
                    print("   ⚠️ Verification limit exceeded")
            except:
                print(f"❌ Step 2 Error: {str(e)[:120]}")
            return None
    
    def verify_veteran(self, verification_id, veteran_data):
        """
        Complete 2-step verification
        Returns dict with result or None
        """
        print(f"\n{'='*50}")
        print(f"🎖️  Starting Veteran Verification")
        print(f"   ID: {verification_id}")
        print(f"   Name: {veteran_data.get('firstName')} {veteran_data.get('lastName')}")
        print(f"   Email: {veteran_data.get('email')}")
        print(f"{'='*50}")
        
        # Step 1
        step1 = self.collect_military_status(verification_id)
        if not step1:
            return None
        
        submission_url = step1.get('submissionUrl')
        if not submission_url:
            print("❌ No submissionUrl in response")
            return None
        
        # Step 2
        step2 = self.submit_personal_info(submission_url, veteran_data)
        if not step2:
            return None
        
        return step2


if __name__ == "__main__":
    client = SheerIDClient()
    print(f"\nSheerID Client ready")
    print(f"  Library: {client.lib_name}")
    print(f"  Impersonate: {client.impersonate}")
