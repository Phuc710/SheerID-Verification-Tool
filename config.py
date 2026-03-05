# -*- coding: utf-8 -*-
"""
SheerID Veteran Auto-Verification Configuration
Clean version without ChatGPT browser dependencies
"""

import json

# ============================================================================
# SHEERID API CONFIGURATION
# ============================================================================

SHEERID_API_BASE = "https://services.sheerid.com/rest/v2"
SHEERID_API_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}

# ============================================================================
# CHATGPT SESSION API
# ============================================================================

CHATGPT_SESSION_URL = "https://chatgpt.com/api/auth/session"
CHATGPT_VETERANS_CLAIM_URL = "https://chatgpt.com/veterans-claim"

# ============================================================================
# MILITARY BRANCH -> SHEERID ORGANIZATION MAPPING
# ============================================================================

ORGANIZATIONS = {
    # Main Active Duty Branches
    "ARMY": {"id": 4070, "name": "Army"},
    "US ARMY": {"id": 4070, "name": "Army"},
    "AIR FORCE": {"id": 4073, "name": "Air Force"},
    "US AIR FORCE": {"id": 4073, "name": "Air Force"},
    "NAVY": {"id": 4072, "name": "Navy"},
    "US NAVY": {"id": 4072, "name": "Navy"},
    "MARINE CORPS": {"id": 4071, "name": "Marine Corps"},
    "US MARINE CORPS": {"id": 4071, "name": "Marine Corps"},
    "COAST GUARD": {"id": 4074, "name": "Coast Guard"},
    "US COAST GUARD": {"id": 4074, "name": "Coast Guard"},
    "SPACE FORCE": {"id": 4544268, "name": "Space Force"},
    "US SPACE FORCE": {"id": 4544268, "name": "Space Force"},
    
    # National Guard
    "ARMY NATIONAL GUARD": {"id": 4075, "name": "Army National Guard"},
    "AIR NATIONAL GUARD": {"id": 4079, "name": "Air National Guard"},
    
    # Reserve Forces
    "ARMY RESERVE": {"id": 4076, "name": "Army Reserve"},
    "AIR FORCE RESERVE": {"id": 4080, "name": "Air Force Reserve"},
    "NAVY RESERVE": {"id": 4078, "name": "Navy Reserve"},
    "MARINE CORPS RESERVE": {"id": 4077, "name": "Marine Corps Reserve"},
    "COAST GUARD RESERVE": {"id": 4081, "name": "Coast Guard Reserve"},
}

# Default organization if branch not found
DEFAULT_ORGANIZATION = {"id": 4070, "name": "Army"}

# ============================================================================
# OPENAI METADATA (Required for SheerID submissions)
# ============================================================================

CHATGPT_METADATA = {
    "marketConsentValue": False,
    "refererUrl": "",
    "verificationId": "",
    "flags": json.dumps({
        "doc-upload-considerations": "default",
        "doc-upload-may24": "default",
        "doc-upload-redesign-use-legacy-message-keys": False,
        "docUpload-assertion-checklist": "default",
        "include-cvec-field-france-student": "not-labeled-optional",
        "org-search-overlay": "default",
        "org-selected-display": "default"
    }),
    "submissionOptIn": "By submitting the personal information above, I acknowledge that my personal information is being collected under the <a target=\"_blank\" rel=\"noopener noreferrer\" class=\"sid-privacy-policy sid-link\" href=\"https://openai.com/policies/privacy-policy/\">privacy policy</a> of the business from which I am seeking a discount, and I understand that my personal information will be shared with SheerID as a processor/third-party service provider in order for SheerID to confirm my eligibility for a special offer. Contact OpenAI Support for further assistance at support@openai.com"
}

# ============================================================================
# TIMING CONFIGURATION
# ============================================================================

# Delay between API calls (simulate human)
MIN_DELAY = 1.0
MAX_DELAY = 3.0

# Delay between veterans
MIN_VETERAN_DELAY = 2
MAX_VETERAN_DELAY = 5

# Rate limit handling
RATE_LIMIT_BASE_DELAY = 30        # Base delay on 429 (seconds)
RATE_LIMIT_MAX_DELAY = 300        # Max backoff delay (seconds)
RATE_LIMIT_MAX_CONSECUTIVE = 3    # Ask for IP change after N consecutive 429s

# Email check settings
EMAIL_CHECK_TIMEOUT = 120  # seconds
EMAIL_POLL_INTERVAL = 2

# ============================================================================
# DEFAULTS
# ============================================================================

DEFAULT_LOCALE = "en-US"
DEFAULT_COUNTRY = "US"

# Maximum discharge date range (days ago)
# Veterans must be discharged within this period for OpenAI
DISCHARGE_DATE_RANGE = 365  # 1 year