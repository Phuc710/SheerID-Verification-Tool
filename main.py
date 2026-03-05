#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SheerID Veteran Auto-Verification Tool
Optimized: curl_cffi + smart rate limit handling + no data loss on 429
"""

import csv
import json
import time
import random
import os
from datetime import datetime

from config import (
    ORGANIZATIONS, DEFAULT_ORGANIZATION, CHATGPT_METADATA,
    MIN_VETERAN_DELAY, MAX_VETERAN_DELAY, EMAIL_CHECK_TIMEOUT, EMAIL_POLL_INTERVAL,
    DEFAULT_LOCALE, DEFAULT_COUNTRY,
    RATE_LIMIT_BASE_DELAY, RATE_LIMIT_MAX_DELAY, RATE_LIMIT_MAX_CONSECUTIVE
)
from email_checker import TinyHostEmailChecker
from utils.api_client import SheerIDClient
from browser_helper import BrowserAutomation, load_cookies

# ============================================================================
ACCOUNTS_FOLDER = "accounts"
os.makedirs(ACCOUNTS_FOLDER, exist_ok=True)


# ============================================================================
# CSV
# ============================================================================

def load_veterans():
    """Load veterans from CSV"""
    csv_file = "oke_filtered.csv" if os.path.exists("oke_filtered.csv") else "oke.csv"
    if not os.path.exists(csv_file):
        print(f"❌ File not found: {csv_file}")
        return []
    try:
        veterans = []
        with open(csv_file, 'r', encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                if row.get('first') and row.get('last'):
                    veterans.append({
                        'first_name': row['first'].strip(),
                        'last_name': row['last'].strip(),
                        'birth_date': row.get('dob', '').strip(),
                        'branch': row.get('branch', 'ARMY').strip(),
                        'discharge_date': row.get('discharge_date', '').strip()
                    })
        print(f"✅ Loaded {len(veterans)} veterans from {csv_file}")
        return veterans
    except Exception as e:
        print(f"❌ CSV error: {e}")
        return []


def delete_veteran(first, last):
    """Remove veteran from oke.csv"""
    csv_file = "oke.csv"
    try:
        rows, fields = [], None
        with open(csv_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames
            rows = [r for r in reader if not (r.get('first','').strip() == first and r.get('last','').strip() == last)]
        with open(csv_file, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        print(f"🗑️  Removed {first} {last}")
    except Exception as e:
        print(f"⚠️ Delete failed: {e}")


# ============================================================================
# PAYLOAD
# ============================================================================

def get_org(branch):
    """Map branch to SheerID organization"""
    b = branch.upper().strip()
    for key, val in ORGANIZATIONS.items():
        if key in b or b in key:
            return val
    return DEFAULT_ORGANIZATION


def convert_date(date_str):
    """M/D/YYYY → YYYY-MM-DD"""
    if not date_str:
        return None
    try:
        parts = date_str.strip().split('/')
        if len(parts) == 3:
            m, d, y = parts
            return f"{y}-{int(m):02d}-{int(d):02d}"
    except:
        pass
    return date_str if '-' in date_str and len(date_str) == 10 else None


def make_payload(vet, email, referer=""):
    """Build SheerID API payload"""
    dd = convert_date(vet.get('discharge_date', ''))
    if not dd:
        print(f"   ⚠️ No discharge_date for {vet['first_name']}")
        return None
    meta = CHATGPT_METADATA.copy()
    meta["refererUrl"] = referer
    meta["marketConsentValue"] = False
    return {
        "firstName": vet['first_name'], "lastName": vet['last_name'],
        "birthDate": vet['birth_date'], "email": email, "phoneNumber": "",
        "organization": get_org(vet['branch']), "dischargeDate": dd,
        "locale": DEFAULT_LOCALE, "country": DEFAULT_COUNTRY, "metadata": meta
    }


# ============================================================================
# SAVE RESULT
# ============================================================================

def save_result(vet, status, email, payload=None):
    """Save result to accounts/"""
    folder = os.path.join(ACCOUNTS_FOLDER, f"{status.lower()}_{int(time.time())}")
    os.makedirs(folder, exist_ok=True)
    try:
        with open(os.path.join(folder, "result.json"), "w", encoding="utf-8") as f:
            json.dump({
                "name": f"{vet['first_name']} {vet['last_name']}",
                "branch": vet['branch'], "birth": vet['birth_date'],
                "email": email, "status": status, "payload": payload,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }, f, indent=2, ensure_ascii=False)
        print(f"💾 Saved to {folder}")
    except:
        pass


# ============================================================================
# RATE LIMIT HELPER
# ============================================================================

def calc_backoff(consecutive: int) -> float:
    """Exponential backoff: 30 → 60 → 120 → 300 (capped)"""
    delay = RATE_LIMIT_BASE_DELAY * (2 ** (consecutive - 1))
    return min(delay, RATE_LIMIT_MAX_DELAY)


def handle_rate_limit(consecutive: int, api: SheerIDClient) -> int:
    """
    Handle 429 rate limit:
    - Exponential backoff on first N hits
    - Pause and ask for IP change after RATE_LIMIT_MAX_CONSECUTIVE hits
    Returns updated consecutive count
    """
    consecutive += 1
    backoff = calc_backoff(consecutive)

    print(f"\n{'!'*60}")
    print(f"⚠️  RATE LIMITED #{consecutive} — verificationLimitExceeded")

    if consecutive >= RATE_LIMIT_MAX_CONSECUTIVE:
        print(f"🛑 {consecutive} bị 429 liên tiếp — cần đổi IP!")
        print(f"{'!'*60}")
        input("👉 Đổi IP xong nhấn ENTER để tiếp tục... ")
        consecutive = 0
        # Refresh session identity after IP change
        api.refresh_identity()
    else:
        print(f"⏳ Chờ {backoff:.0f}s (lần {consecutive}/{RATE_LIMIT_MAX_CONSECUTIVE}) rồi thử lại...")
        print(f"{'!'*60}")
        # Refresh identity so next request has fresh TLS fingerprint
        api.refresh_identity()
        time.sleep(backoff)

    return consecutive


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("\n" + "="*60)
    print("🎖️  SheerID Veteran Auto-Verification")
    print("="*60)
    print(f"🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # --- Step 1: Cookies ---
    print("\n[1/3] Loading Cookies")
    print("-"*40)
    cookie_str = load_cookies()
    if not cookie_str:
        print("❌ No cookies. Exiting.")
        return

    # --- Step 2: Browser ---
    print("\n[2/3] Starting Browser")
    print("-"*40)
    browser = BrowserAutomation()
    if not browser.start(cookie_str):
        print("❌ Browser failed. Exiting.")
        return

    api = SheerIDClient()
    email_checker = TinyHostEmailChecker()
    print("✅ All systems ready")

    # --- Step 3: Load & Run ---
    print("\n[3/3] Running Automation")
    print("-"*40)

    veterans = load_veterans()
    if not veterans:
        browser.close()
        return

    stats = {"processed": 0, "success": 0, "not_approved": 0, "unable": 0}
    # Track consecutive 429s to decide when to ask for IP change
    consecutive_429 = 0

    try:
        while True:
            # ★ Browser health check
            if not browser.is_alive():
                print("\n💀 Browser died! Stopping to protect data.")
                print("👉 Restart: python main.py")
                break

            veterans = load_veterans()
            if not veterans:
                print("\n🏁 Done! No more veterans.")
                break

            vet = veterans[0]
            stats["processed"] += 1
            name = f"{vet['first_name']} {vet['last_name']}"

            print(f"\n{'='*60}")
            print(f"🔄 #{stats['processed']}: {name}")
            print(f"   {vet['branch']} | DOB: {vet['birth_date']} | Discharge: {vet.get('discharge_date','N/A')}")
            print(f"{'='*60}")

            try:
                # A: Get verification ID
                vid, referer = browser.get_verification_id()
                if not vid:
                    if not browser.is_alive():
                        print("💀 Browser crashed! Stopping.")
                        break
                    print("❌ No verification ID - skipping")
                    delete_veteran(vet['first_name'], vet['last_name'])
                    continue

                # B: Temp email
                email = email_checker.regenerate_email()
                print(f"📧 {email}")

                # C: Build payload
                payload = make_payload(vet, email, referer or "")
                if not payload:
                    delete_veteran(vet['first_name'], vet['last_name'])
                    continue

                # D: Submit to SheerID API
                result = api.verify_veteran(vid, payload)

                # ── RATE LIMITED ──────────────────────────────────────────
                if not result and api.last_status_code == 429:
                    consecutive_429 = handle_rate_limit(consecutive_429, api)
                    # ⚠️ DO NOT delete the veteran — try again with same record
                    continue

                # ── OTHER FAILURE ─────────────────────────────────────────
                if not result:
                    print("❌ Verification failed — removing veteran")
                    delete_veteran(vet['first_name'], vet['last_name'])
                    continue

                # ── SUCCESS PATH ──────────────────────────────────────────
                # Reset 429 counter on successful API call
                consecutive_429 = 0
                step = result.get('currentStep', '')

                # E: Handle result
                if 'emailLoop' in step:
                    print(f"\n📧 Waiting for email...")
                    link = email_checker.wait_for_sheerid_email(
                        timeout=EMAIL_CHECK_TIMEOUT, poll_interval=EMAIL_POLL_INTERVAL)

                    if link:
                        browser.complete_email_verification(link)
                        status = browser.check_verification_result()

                        if status == "SUCCESS":
                            print(f"\n🎉 SUCCESS: {name} ✅✅✅")
                            stats["success"] += 1
                            save_result(vet, "SUCCESS", email, payload)
                            delete_veteran(vet['first_name'], vet['last_name'])
                            input("⏸️ Nhấn ENTER để tiếp tục... ")

                        elif status == "NOT_APPROVED":
                            print(f"❌ NOT APPROVED: {name}")
                            stats["not_approved"] += 1
                            delete_veteran(vet['first_name'], vet['last_name'])

                        elif status == "UNABLE_TO_VERIFY":
                            print("⚠️ UNABLE TO VERIFY — có thể bị ban IP!")
                            input("👉 Đổi IP rồi nhấn ENTER... ")
                            browser._click_try_again()
                            time.sleep(2)
                            stats["unable"] += 1
                            # Don't delete - retry same veteran after IP change
                            continue

                        elif status == "RATE_LIMITED":
                            consecutive_429 = handle_rate_limit(consecutive_429, api)
                            browser._click_try_again()
                            time.sleep(2)
                            continue  # Retry same veteran

                        else:
                            print(f"⚠️ Unclear result: {status}")
                            delete_veteran(vet['first_name'], vet['last_name'])
                    else:
                        print("❌ Email timeout")
                        delete_veteran(vet['first_name'], vet['last_name'])

                elif 'success' in step.lower():
                    print(f"🎉 INSTANT VERIFIED: {name}")
                    stats["success"] += 1
                    save_result(vet, "SUCCESS", email, payload)
                    delete_veteran(vet['first_name'], vet['last_name'])

                elif 'docUpload' in step:
                    print("📄 Doc upload required - skipping")
                    delete_veteran(vet['first_name'], vet['last_name'])

                else:
                    print(f"⚠️ Unknown step: {step}")
                    delete_veteran(vet['first_name'], vet['last_name'])

                delay = random.uniform(MIN_VETERAN_DELAY, MAX_VETERAN_DELAY)
                print(f"⏳ Wait {delay:.1f}s...")
                time.sleep(delay)

            except KeyboardInterrupt:
                raise
            except Exception as e:
                msg = str(e)
                print(f"\n❌ Error: {msg[:120]}")

                if 'invalid session id' in msg.lower() or not browser.is_alive():
                    print("💀 Browser dead! Stopping.")
                    break

                if '429' in msg or 'verificationLimitExceeded' in msg:
                    consecutive_429 = handle_rate_limit(consecutive_429, api)
                    continue  # Retry same veteran

                delete_veteran(vet['first_name'], vet['last_name'])

    except KeyboardInterrupt:
        print("\n🛑 Stopped by user")
    finally:
        browser.close()
        p, s, n, u = stats["processed"], stats["success"], stats["not_approved"], stats["unable"]
        print(f"\n{'='*60}")
        print(f"📊 SUMMARY")
        print(f"{'='*60}")
        print(f"   Processed:    {p}")
        print(f"   Success:      {s}")
        print(f"   Not Approved: {n}")
        print(f"   IP Banned:    {u}")
        print(f"   Failed:       {p - s - n - u}")
        print(f"{'='*60}")


if __name__ == "__main__":
    main()
