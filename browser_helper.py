# -*- coding: utf-8 -*-
"""
Browser Automation using undetected-chromedriver
Auto-detects Chrome version to avoid mismatch errors
"""

import re
import time
import os
import subprocess

COOKIES_FILE = "cookies.txt"


def get_chrome_version():
    """Auto-detect installed Chrome major version on Windows"""
    paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    for p in paths:
        if os.path.exists(p):
            try:
                r = subprocess.run(
                    ["powershell", "-Command", f'(Get-Item "{p}").VersionInfo.ProductVersion'],
                    capture_output=True, text=True, timeout=10
                )
                v = r.stdout.strip()
                if v:
                    major = int(v.split('.')[0])
                    print(f"   🔍 Chrome v{v} (major={major})")
                    return major
            except Exception:
                pass
    try:
        r = subprocess.run(
            ["reg", "query", r"HKEY_CURRENT_USER\Software\Google\Chrome\BLBeacon", "/v", "version"],
            capture_output=True, text=True, timeout=10
        )
        m = re.search(r'(\d+)\.\d+\.\d+\.\d+', r.stdout)
        if m:
            major = int(m.group(1))
            print(f"   🔍 Chrome v{m.group(0)} (major={major})")
            return major
    except Exception:
        pass
    return None


def parse_cookies(cookie_str):
    """Parse cookie string into Selenium format"""
    cookies = []
    for pair in cookie_str.split(';'):
        pair = pair.strip()
        if '=' in pair:
            name, value = pair.split('=', 1)
            if name.strip() and value.strip():
                cookies.append({"name": name.strip(), "value": value.strip(), "domain": ".chatgpt.com"})
    return cookies


def load_cookies():
    """Load cookies from file or prompt user"""
    if os.path.exists(COOKIES_FILE):
        print(f"\n🍪 Found cookies: {COOKIES_FILE}")
        print("   [1] Use existing  [2] Enter NEW")
        if input("👉 Choice (1/2): ").strip() != '2':
            with open(COOKIES_FILE, 'r', encoding='utf-8') as f:
                cookie_str = f.read().strip()
            if cookie_str:
                print("✅ Using existing cookies")
                return cookie_str

    print("\n📋 Paste ChatGPT cookies:")
    cookie_str = input("👉 Cookies: ").strip()
    if cookie_str:
        with open(COOKIES_FILE, 'w', encoding='utf-8') as f:
            f.write(cookie_str)
        print(f"💾 Saved to {COOKIES_FILE}")
    return cookie_str


class BrowserAutomation:
    """Stealth browser automation with undetected-chromedriver"""

    def __init__(self):
        self.driver = None

    def start(self, cookie_str):
        """Start Chrome, load cookies, return True/False"""
        try:
            import undetected_chromedriver as uc
        except ImportError:
            print("❌ Run: pip install undetected-chromedriver selenium")
            return False

        print("🌐 Starting Chrome...")
        chrome_major = get_chrome_version()
        options = uc.ChromeOptions()
        options.add_argument("--window-size=1080,800")

        try:
            self.driver = uc.Chrome(options=options, version_main=chrome_major) if chrome_major else uc.Chrome(options=options)
        except Exception as e:
            print(f"❌ Chrome failed: {str(e)}")
            return False

        self.driver.get("https://chatgpt.com/")
        time.sleep(2)

        # Clear browser data
        try:
            self.driver.delete_all_cookies()
            self.driver.execute_script("window.localStorage.clear(); window.sessionStorage.clear();")
        except:
            try: self.driver.delete_all_cookies()
            except: pass

        # Load cookies
        for c in parse_cookies(cookie_str):
            try: self.driver.add_cookie(c)
            except: pass

        print("✅ Browser ready")
        return True

    def is_alive(self):
        """Check if browser session is still valid"""
        try:
            _ = self.driver.current_url
            return True
        except:
            return False

    def close(self):
        """Close browser safely"""
        try:
            if self.driver:
                self.driver.quit()
        except:
            pass

    def get_verification_id(self):
        """Navigate to veterans-claim → extract verification ID
        Returns: (verification_id, referer_url) or (None, None)
        """
        print("\n🔄 Getting Verification ID...")
        if not self.is_alive():
            print("   ❌ Browser dead!")
            return None, None

        try:
            url = self.driver.current_url
            if "veterans-claim" not in url:
                self.driver.get("https://chatgpt.com/veterans-claim")

            from selenium.webdriver.common.by import By

            for i in range(30):
                title = self.driver.title.lower()
                url = self.driver.current_url

                if 'sheerid.com' in url:
                    m = re.search(r'verificationId=([a-f0-9]+)', url)
                    if m:
                        print(f"   ✅ ID: {m.group(1)}")
                        return m.group(1), url

                if 'just a moment' in title:
                    print(f"   ⏳ Cloudflare... ({i+1}/30)")
                    time.sleep(1)
                    continue

                try:
                    for btn in self.driver.find_elements(By.CSS_SELECTOR, "button.btn-primary"):
                        if btn.is_displayed() and 'Verify' in btn.text:
                            btn.click()
                            break
                except:
                    pass
                time.sleep(0.5)

            # Final check
            url = self.driver.current_url
            if 'sheerid.com' in url:
                m = re.search(r'verificationId=([a-f0-9]+)', url)
                if m:
                    print(f"   ✅ ID: {m.group(1)}")
                    return m.group(1), url

            print("   ❌ Could not get verification ID")
            return None, None
        except Exception as e:
            print(f"   ❌ Error: {str(e)[:100]}")
            return None, None

    def complete_email_verification(self, link):
        """Visit email verification link"""
        print(f"\n⚡ Opening verification link...")
        try:
            self.driver.get(link)
            time.sleep(2)
            from selenium.webdriver.common.by import By
            for btn in self.driver.find_elements(By.XPATH,
                "//button[contains(text(),'Finish')] | //button[contains(text(),'Verify')] | //button[contains(text(),'Continue')]"):
                if btn.is_displayed():
                    btn.click()
                    time.sleep(2)
                    break
            return True
        except Exception as e:
            print(f"   ❌ Error: {str(e)[:80]}")
            return False

    def check_verification_result(self):
        """Check page for verification result
        Returns: SUCCESS | NOT_APPROVED | UNABLE_TO_VERIFY | RATE_LIMITED | FAILED | UNKNOWN
        """
        print("\n🔍 Checking result...")
        time.sleep(1)
        try:
            from selenium.webdriver.common.by import By
            src = self.driver.page_source.lower()

            if any(x in src for x in ["you've been verified", "congratulations", "verified successfully"]):
                print("   🎉🎉🎉 SUCCESS - VERIFIED! 🎉🎉🎉")
                return "SUCCESS"
            if any(x in src for x in ["unable to verify", "could not verify"]):
                print("   ⚠️ UNABLE TO VERIFY - ĐỔI IP!")
                return "UNABLE_TO_VERIFY"
            if "not approved" in src:
                print("   ❌ NOT APPROVED - INFO SAI")
                self._click_try_again()
                return "NOT_APPROVED"
            if any(x in src for x in ["verificationlimitexceeded", "rate limit", "too many requests"]):
                print("   ❌ RATE LIMITED (429)")
                return "RATE_LIMITED"

            h1s = [h.text.strip().lower() for h in self.driver.find_elements(By.TAG_NAME, "h1") if h.text.strip()]
            if any("error" in h for h in h1s):
                print("   ❌ GENERIC ERROR")
                self._click_try_again()
                return "FAILED"

            print("   ⚠️ Status unclear")
            return "UNKNOWN"
        except Exception as e:
            print(f"   ❌ Error: {str(e)[:80]}")
            return "UNKNOWN"

    def _click_try_again(self):
        """Click Try Again button"""
        try:
            from selenium.webdriver.common.by import By
            el = self.driver.find_element(By.CSS_SELECTOR, "a.sid-btn.sid-btn--dark[href*='veterans-claim']")
            if el.is_displayed():
                el.click()
                time.sleep(1)
                return True
        except:
            try:
                from selenium.webdriver.common.by import By
                for el in self.driver.find_elements(By.XPATH, "//a[contains(.,'Try Again')] | //button[contains(.,'Try Again')]"):
                    if el.is_displayed():
                        el.click()
                        time.sleep(1)
                        return True
            except:
                pass
        return False
