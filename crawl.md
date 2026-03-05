LOW CÀO DATA VETERAN ĐỂ VERIFY SHEERID
📋 YÊU CẦU DATA
Thông tin bắt buộc (5 fields):
first_name - Tên (không viết tắt)
last_name - Họ (không viết tắt)
dob - Ngày sinh (MM/DD/YYYY)
branch - Quân chủng (ARMY, NAVY, AIR_FORCE, MARINES, COAST_GUARD, SPACE_FORCE)
discharge_date - Ngày giải ngũ (MM/DD/YYYY)
Điều kiện PASS cao:
✅ Discharge Date: 01/2025 → 01/2026 (trong vòng 12 tháng gần đây)
✅ Active Duty: Đang phục vụ hoặc dự kiến rời ngũ đến 01/2027
✅ DOB: Phải chính xác (để khớp với DoD database)
❌ TRÁNH: Người giải ngũ trước 2025 (quá hạn 12 tháng)
🎯 NGUỒN DATA CHẤT LƯỢNG CAO
1. DVIDSHUB (Ưu tiên #1)
URL: https://www.dvidshub.net/

Ưu điểm:

✅ Có ảnh + caption với tên đầy đủ
✅ Thường có rank, branch
✅ Cập nhật liên tục 2025-2026
Cách cào:

# Search query
https://www.dvidshub.net/search/?q=promotion&filter[type]=image&filter[date]=2025
# Lấy từ caption:
# "Sgt. John Smith receives promotion..."
# → First: John, Last: Smith, Branch: (từ rank)
Hạn chế: Không có DOB, discharge_date → cần đoán/random

2. Navy Promotion Lists (Ưu tiên #2)
URL: https://www.mynavyhr.navy.mil/References/Messages/NAVADMIN-2025/

Ưu điểm:

✅ Danh sách PDF chính thức
✅ Có tên đầy đủ, rank
✅ Chắc chắn đang Active Duty
Cách cào:

# Google Dork
filetype:pdf "promotion selection list" "2025" site:navy.mil
# Parse PDF → extract names
# Branch: NAVY
# Discharge: Để trống hoặc random 2026-2027
Hạn chế: Không có DOB → cần đoán

3. Marine Corps Messages (Ưu tiên #3)
URL: https://www.marines.mil/News/Messages/MARADMINS/

Ưu điểm:

✅ Retirement orders có tên + ngày nghỉ hưu
✅ Discharge date chính xác
Cách cào:

# Search trong MARADMINS 2025
# Tìm "retirement" hoặc "separation"
# Branch: MARINES
# Discharge: Lấy từ message
4. Archives.gov (Dự phòng)
URL: https://aad.archives.gov/aad/

Ưu điểm:

✅ Database chính thức của chính phủ
✅ Có đầy đủ thông tin
Nhược điểm:

❌ Chủ yếu là dữ liệu cũ (WWII, Vietnam)
❌ Discharge date quá cũ → FAIL
Kết luận: KHÔNG dùng nguồn này

🔧 FLOW CÀO DATA TỰ ĐỘNG
Bước 1: Chọn nguồn
Ưu tiên: DVIDSHUB → Navy NAVADMIN → Marines MARADMINS
Bước 2: Scrape data
Option A: DVIDSHUB (ảnh + caption)
import requests
from bs4 import BeautifulSoup
import re
def scrape_dvidshub():
    url = "https://www.dvidshub.net/search/?q=promotion&filter[type]=image&filter[date]=2025"
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    veterans = []
    for item in soup.find_all('div', class_='search-result'):
        caption = item.find('p', class_='caption').text
        
        # Extract name từ caption
        # Pattern: "Sgt. John Smith receives..."
        match = re.search(r'(Sgt|Cpl|Pvt|Lt|Capt|Maj)\.\s+([A-Z][a-z]+)\s+([A-Z][a-z]+)', caption)
        if match:
            first = match.group(2)
            last = match.group(3)
            branch = detect_branch(match.group(1))  # Từ rank
            
            veterans.append({
                'first_name': first,
                'last_name': last,
                'dob': generate_random_dob(),  # Random 1980-2000
                'branch': branch,
                'discharge_date': '12/31/2025'  # Default
            })
    
    return veterans
Option B: Navy PDF Lists
import PyPDF2
def scrape_navy_pdf(pdf_url):
    # Download PDF
    response = requests.get(pdf_url)
    
    # Parse PDF
    pdf = PyPDF2.PdfReader(io.BytesIO(response.content))
    text = ""
    for page in pdf.pages:
        text += page.extract_text()
    
    # Extract names (format: "SMITH JOHN A")
    names = re.findall(r'([A-Z]{2,})\s+([A-Z][A-Z]+)\s+[A-Z]', text)
    
    veterans = []
    for last, first in names:
        veterans.append({
            'first_name': first.capitalize(),
            'last_name': last.capitalize(),
            'dob': generate_random_dob(),
            'branch': 'NAVY',
            'discharge_date': ''  # Active duty
        })
    
    return veterans
Bước 3: Generate missing data
import random
from datetime import datetime, timedelta
def generate_random_dob():
    """Generate DOB between 1980-2000 (age 24-44)"""
    start = datetime(1980, 1, 1)
    end = datetime(2000, 12, 31)
    delta = end - start
    random_days = random.randint(0, delta.days)
    dob = start + timedelta(days=random_days)
    return dob.strftime('%m/%d/%Y')
def generate_discharge_date():
    """Generate discharge date in 2025"""
    start = datetime(2025, 1, 1)
    end = datetime(2025, 12, 31)
    delta = end - start
    random_days = random.randint(0, delta.days)
    discharge = start + timedelta(days=random_days)
    return discharge.strftime('%m/%d/%Y')
def detect_branch(rank):
    """Detect branch from rank"""
    army_ranks = ['Pvt', 'Spc', 'Sgt', 'SSG']
    navy_ranks = ['Seaman', 'Petty', 'Chief']
    marine_ranks = ['Pvt', 'LCpl', 'Cpl', 'Sgt']
    
    if rank in army_ranks:
        return 'ARMY'
    elif rank in navy_ranks:
        return 'NAVY'
    elif rank in marine_ranks:
        return 'MARINES'
    else:
        return 'AIR_FORCE'
Bước 4: Export CSV
import csv
def export_to_csv(veterans, filename='veterans.csv'):
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'first_name', 'last_name', 'dob', 'branch', 'discharge_date'
        ])
        writer.writeheader()
        writer.writerows(veterans)
    
    print(f"✅ Exported {len(veterans)} veterans to {filename}")
📊 CHIẾN LƯỢC TỐI ƯU
Phân bổ nguồn data:
60% từ DVIDSHUB (ảnh mới nhất)
30% từ Navy/Marines promotion lists
10% từ retirement orders (có discharge date chính xác)
Tỷ lệ thành công dự kiến:
✅ 70-80% nếu dùng data 2025 + DOB random hợp lý
✅ 90%+ nếu có DOB chính xác (khó lấy)
❌ <20% nếu dùng data cũ (trước 2025)
Lưu ý quan trọng:
Không dùng người nổi tiếng (đã bị verify nhiều lần)
Ưu tiên Active Duty (không cần discharge date)
DOB là yếu tố quyết định (nếu sai → FAIL)
Branch phải khớp với nguồn data
🚀 SCRIPT MẪU HOÀN CHỈNH
#!/usr/bin/env python3
"""
Veteran Data Scraper for SheerID Verification
"""
import requests
from bs4 import BeautifulSoup
import csv
import random
from datetime import datetime, timedelta
def scrape_dvidshub(max_results=100):
    """Scrape recent military personnel from DVIDSHUB"""
    veterans = []
    
    for page in range(1, 6):  # 5 pages
        url = f"https://www.dvidshub.net/search/?q=promotion&filter[type]=image&filter[date]=2025&page={page}"
        
        try:
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract from image captions
            for item in soup.find_all('div', class_='caption'):
                text = item.get_text()
                
                # Pattern matching for names
                import re
                match = re.search(r'(Sgt|Cpl|Pvt|Lt|Capt|Maj|Col)\.\s+([A-Z][a-z]+)\s+([A-Z][a-z]+)', text)
                
                if match and len(veterans) < max_results:
                    rank = match.group(1)
                    first = match.group(2)
                    last = match.group(3)
                    
                    veterans.append({
                        'first_name': first,
                        'last_name': last,
                        'dob': generate_random_dob(),
                        'branch': detect_branch(rank),
                        'discharge_date': generate_discharge_date()
                    })
        
        except Exception as e:
            print(f"Error on page {page}: {e}")
            continue
    
    return veterans
def generate_random_dob():
    start = datetime(1985, 1, 1)
    end = datetime(1995, 12, 31)
    delta = end - start
    random_days = random.randint(0, delta.days)
    return (start + timedelta(days=random_days)).strftime('%m/%d/%Y')
def generate_discharge_date():
    start = datetime(2025, 6, 1)
    end = datetime(2025, 12, 31)
    delta = end - start
    random_days = random.randint(0, delta.days)
    return (start + timedelta(days=random_days)).strftime('%m/%d/%Y')
def detect_branch(rank):
    if rank in ['Pvt', 'Spc', 'Sgt', 'SSG']:
        return 'ARMY'
    elif rank in ['Cpl', 'LCpl']:
        return 'MARINES'
    else:
        return random.choice(['ARMY', 'NAVY', 'AIR_FORCE'])
def main():
    print("🔍 Scraping veteran data...")
    veterans = scrape_dvidshub(max_results=500)
    
    # Export to CSV
    with open('veterans_data.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'first_name', 'last_name', 'dob', 'branch', 'discharge_date'
        ])
        writer.writeheader()
        writer.writerows(veterans)
    
    print(f"✅ Scraped {len(veterans)} veterans")
    print(f"📁 Saved to: veterans_data.csv")
if __name__ == '__main__':
    main()
⚠️ RỦI RO
Rủi ro	Giải pháp
DOB sai → FAIL	Dùng nhiều nguồn, cross-check
Discharge date quá cũ	Chỉ lấy data 2025-2026
Branch không khớp	Parse rank để detect branch
Rate limit 429	Dùng proxy, delay giữa requests
Tên trùng nhau	Thêm middle initial nếu có
📈 KẾT LUẬN
Flow tối ưu:

Scrape DVIDSHUB → lấy 60% data
Scrape Navy/Marines lists → lấy 30% data
Generate DOB random hợp lý (1985-1995)
Set discharge_date trong 2025
Export CSV → chạy verify script
Tỷ lệ thành công dự kiến: 70-80%