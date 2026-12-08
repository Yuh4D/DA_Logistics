# =============================================================================
#  Chạy web phân khúc khách hàng RFM — U&I Logistics
#  Cách dùng: bấm chuột phải tệp này → "Run with PowerShell"
#             hoặc trong PowerShell:  .\run.ps1
# =============================================================================
$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot
$env:PYTHONIOENCODING = 'utf-8'

$cong = if ($env:RFM_PORT) { [int]$env:RFM_PORT } else { 8000 }
$diaChi = "http://127.0.0.1:$cong"

Write-Host ''
Write-Host '  U&I Logistics — Phân khúc khách hàng RFM' -ForegroundColor DarkGreen
Write-Host '  ----------------------------------------' -ForegroundColor DarkGray

# 1. Kiểm tra Python
try {
    $phienBan = python --version 2>&1
    Write-Host "  Python: $phienBan"
} catch {
    Write-Host '  Không tìm thấy Python. Cài Python 3.12+ từ python.org rồi chạy lại.' -ForegroundColor Red
    Read-Host 'Nhấn Enter để đóng'
    exit 1
}

# 2. Kiểm tra thư viện, cài nếu thiếu
#    Các lệnh bên dưới là chương trình ngoài: PowerShell 5.1 coi mọi dòng stderr của chúng
#    là lỗi, nên tạm hạ ErrorActionPreference để không dừng script vì log bình thường.
$ErrorActionPreference = 'Continue'
$thuVienThieu = python -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ['fastapi','uvicorn','openpyxl','sklearn','multipart','xlrd']) else 1)" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host '  Đang cài thư viện cần thiết (lần đầu có thể mất 1–2 phút)…' -ForegroundColor Yellow
    python -m pip install --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host '  Cài thư viện thất bại. Chạy tay: python -m pip install -r requirements.txt' -ForegroundColor Red
        Read-Host 'Nhấn Enter để đóng'
        exit 1
    }
}

# 3. Nếu chưa có dữ liệu thì nạp hai kỳ mẫu để mở là thấy ngay
$ErrorActionPreference = 'Continue'
if (-not (Test-Path (Join-Path $PSScriptRoot 'app.db'))) {
    Write-Host '  Chưa có dữ liệu. Nạp hai kỳ mẫu cho buổi demo…' -ForegroundColor Yellow
    python tools/seed_demo.py
}

# 4. Mở trình duyệt sau khi máy chủ sẵn sàng (chạy nền, có tham số truyền vào)
$moTrinhDuyet = {
    param($url)
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Milliseconds 500
        try {
            $null = Invoke-WebRequest -Uri "$url/health" -UseBasicParsing -TimeoutSec 1
            Start-Process $url
            return
        } catch { }
    }
}

Write-Host ''
Write-Host "  Địa chỉ: $diaChi" -ForegroundColor Green
Write-Host '  Tài liệu API tự sinh: ' -NoNewline; Write-Host "$diaChi/docs" -ForegroundColor Green
Write-Host '  Dừng máy chủ: nhấn Ctrl + C trong cửa sổ này.' -ForegroundColor DarkGray
Write-Host ''

if (-not $env:RFM_NO_BROWSER) {
    Start-Job -ScriptBlock $moTrinhDuyet -ArgumentList $diaChi | Out-Null
}
python -m uvicorn app.main:app --host 127.0.0.1 --port $cong --log-level info
