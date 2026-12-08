# =============================================================================
#  Chia sẻ web RFM cho người khác xem thử
#
#  Cách 1 — cùng một mạng Wi-Fi/LAN (không cần Internet):
#      .\chia-se.ps1
#      → in ra địa chỉ dạng http://192.168.x.x:8000, gửi cho bạn cùng mạng.
#
#  Cách 2 — bạn ở xa, khác mạng (cần Internet):
#      .\chia-se.ps1 -Internet
#      → tạo một link công khai https://….trycloudflare.com kèm mật khẩu.
#      Link chỉ sống khi cửa sổ này còn mở.
#
#  Tham số:
#      -Port 8010        đổi cổng (mặc định 8000)
#      -MatKhau abc123   đặt mật khẩu cố định cho chế độ -Internet
# =============================================================================
param(
    [switch]$Internet,
    [int]$Port = 8000,
    [string]$MatKhau = ""
)

$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot
$env:PYTHONIOENCODING = 'utf-8'

Write-Host ''
Write-Host '  U&I Logistics — Chia sẻ web RFM để xem thử' -ForegroundColor DarkGreen
Write-Host '  ------------------------------------------' -ForegroundColor DarkGray

# --- 1. Kiểm tra Python và thư viện -----------------------------------------
$ErrorActionPreference = 'Continue'
try {
    $phienBan = python --version 2>&1
    Write-Host "  Python: $phienBan"
} catch {
    Write-Host '  Không tìm thấy Python. Cài Python 3.12+ từ python.org rồi chạy lại.' -ForegroundColor Red
    Read-Host 'Nhấn Enter để đóng'
    exit 1
}

$null = python -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ['fastapi','uvicorn','openpyxl','sklearn','multipart','xlrd']) else 1)"
if ($LASTEXITCODE -ne 0) {
    Write-Host '  Đang cài thư viện cần thiết (lần đầu có thể mất 1–2 phút)…' -ForegroundColor Yellow
    python -m pip install --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host '  Cài thư viện thất bại. Chạy tay: python -m pip install -r requirements.txt' -ForegroundColor Red
        Read-Host 'Nhấn Enter để đóng'
        exit 1
    }
}

# --- 2. Nếu chưa có dữ liệu thì nạp hai kỳ mẫu ------------------------------
if (-not (Test-Path (Join-Path $PSScriptRoot 'app.db'))) {
    Write-Host '  Chưa có dữ liệu. Nạp hai kỳ mẫu cho buổi demo…' -ForegroundColor Yellow
    python tools/seed_demo.py
}

# --- 3. Chọn chế độ ---------------------------------------------------------
function Lay-DiaChiLan {
    $ds = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |
        Select-Object -ExpandProperty IPAddress
    return $ds
}

$diaChiNghe = '127.0.0.1'
if (-not $Internet) {
    # Cùng mạng: mở cho mọi máy trong LAN truy cập
    $diaChiNghe = '0.0.0.0'
    Write-Host ''
    Write-Host '  Chế độ: CÙNG MẠNG (Wi-Fi / LAN)' -ForegroundColor Cyan
    Write-Host '  Bạn của bạn phải dùng chung một mạng Wi-Fi với máy này.' -ForegroundColor DarkGray
}

$server = $null
$cfJob = $null
$publicUrl = ""
$matKhauDung = ""

try {
    # --- 4a. Chế độ Internet: chuẩn bị cloudflared + mật khẩu ---------------
    if ($Internet) {
        Write-Host ''
        Write-Host '  Chế độ: QUA INTERNET (đường hầm Cloudflare)' -ForegroundColor Cyan

        $exe = Join-Path $PSScriptRoot 'tools\bin\cloudflared.exe'
        if (-not (Test-Path $exe)) {
            Write-Host '  Chưa có cloudflared — tải về lần đầu (khoảng 53 MB, một lần duy nhất)…' -ForegroundColor Yellow
            New-Item -ItemType Directory -Force -Path (Split-Path $exe) | Out-Null
            $canTai = 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe'
            try {
                Invoke-WebRequest -Uri $canTai -OutFile $exe -UseBasicParsing -TimeoutSec 300
            } catch {
                Write-Host '  Tải cloudflared thất bại. Kiểm tra mạng rồi thử lại.' -ForegroundColor Red
                Read-Host 'Nhấn Enter để đóng'
                exit 1
            }
            Write-Host '  Đã tải xong cloudflared.' -ForegroundColor Green
        }

        if ([string]::IsNullOrWhiteSpace($MatKhau)) {
            # Mật khẩu dễ đọc, dễ đọc qua điện thoại
            $kyTu = 'abcdefghjkmnpqrstuvwxyz23456789'
            $MatKhau = -join (1..8 | ForEach-Object { $kyTu[(Get-Random -Maximum $kyTu.Length)] })
        }
        $matKhauDung = $MatKhau
        $env:RFM_SHARE_TOKEN = $matKhauDung
        Write-Host "  Mật khẩu mở trang: $matKhauDung" -ForegroundColor Green
    }

    # --- 4b. Khởi động máy chủ ---------------------------------------------
    Write-Host ''
    Write-Host "  Đang khởi động máy chủ ở cổng $Port…" -ForegroundColor DarkGray
    $server = Start-Process -FilePath 'python' `
        -ArgumentList @('-m', 'uvicorn', 'app.main:app', '--host', $diaChiNghe, '--port', "$Port", '--log-level', 'warning') `
        -NoNewWindow -PassThru

    $diaChiNoiBo = "http://127.0.0.1:$Port"
    $sanSang = $false
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Milliseconds 500
        try {
            $null = Invoke-WebRequest -Uri "$diaChiNoiBo/health" -UseBasicParsing -TimeoutSec 1
            $sanSang = $true
            break
        } catch { }
        if ($server.HasExited) { break }
    }
    if (-not $sanSang) {
        Write-Host '  Máy chủ không khởi động được. Xem dòng lỗi phía trên.' -ForegroundColor Red
        exit 1
    }

    # --- 5. In địa chỉ cho người nhận --------------------------------------
    if (-not $Internet) {
        $diaChi = Lay-DiaChiLan
        Write-Host ''
        Write-Host '  Gửi địa chỉ này cho bạn của bạn:' -ForegroundColor Green
        if ($diaChi.Count -gt 0) {
            foreach ($ip in $diaChi) { Write-Host "      http://$ip`:$Port" -ForegroundColor White }
        } else {
            Write-Host "      $diaChiNoiBo" -ForegroundColor White
        }
        Write-Host ''
        Write-Host '  Lần đầu, Windows có thể hiện hộp thoại tường lửa — bấm "Allow access".' -ForegroundColor Yellow
        Write-Host '  Nếu bạn của bạn vẫn không mở được, chạy lệnh sau bằng quyền Administrator:' -ForegroundColor DarkGray
        Write-Host "      New-NetFirewallRule -DisplayName 'U&I RFM' -Direction Inbound -Protocol TCP -LocalPort $Port -Action Allow" -ForegroundColor DarkGray
        Write-Host ''
        Write-Host '  Dừng chia sẻ: nhấn Ctrl + C trong cửa sổ này.' -ForegroundColor DarkGray
        Write-Host ''
        try { Set-Clipboard -Value ("http://" + ($diaChi | Select-Object -First 1) + ":" + $Port) } catch { }
        Wait-Process -Id $server.Id
    } else {
        # --- 6. Tạo đường hầm công khai ------------------------------------
        Write-Host '  Đang mở đường hầm công khai…' -ForegroundColor DarkGray
        $cfJob = Start-Job -ScriptBlock {
            param($exe, $url)
            & $exe tunnel --url $url --no-autoupdate 2>&1
        } -ArgumentList $exe, $diaChiNoiBo

        for ($i = 0; $i -lt 90; $i++) {
            Start-Sleep -Milliseconds 700
            $dauRa = Receive-Job -Job $cfJob -Keep -ErrorAction SilentlyContinue
            $mau = [regex]::Match(($dauRa -join "`n"), 'https://[a-z0-9-]+\.trycloudflare\.com')
            if ($mau.Success) { $publicUrl = $mau.Value; break }
            if ($cfJob.State -eq 'Failed' -or $cfJob.State -eq 'Completed') { break }
        }

        if ([string]::IsNullOrWhiteSpace($publicUrl)) {
            Write-Host '  Không tạo được link công khai. Kiểm tra mạng, hoặc dùng cách cùng mạng (.\chia-se.ps1).' -ForegroundColor Red
            Receive-Job -Job $cfJob -ErrorAction SilentlyContinue | Select-Object -Last 5
            exit 1
        }

        Write-Host ''
        Write-Host '  ================================================================' -ForegroundColor Green
        Write-Host '   GỬI CHO BẠN CỦA BẠN HAI DÒNG DƯỚI ĐÂY' -ForegroundColor Green
        Write-Host ''
        Write-Host "     Link:      $publicUrl" -ForegroundColor White
        Write-Host "     Mật khẩu:  $matKhauDung" -ForegroundColor White
        Write-Host ''
        Write-Host '   Trình duyệt sẽ hỏi tên đăng nhập — nhập gì cũng được, mật khẩu ở trên.' -ForegroundColor DarkGray
        Write-Host '  ================================================================' -ForegroundColor Green
        Write-Host ''
        Write-Host '  Link chỉ sống khi cửa sổ này còn mở. Xem xong hãy nhấn Ctrl + C để tắt.' -ForegroundColor Yellow
        Write-Host '  Web chưa có phân quyền theo vai trò — chỉ nên chia sẻ dữ liệu mẫu/đã làm sạch.' -ForegroundColor DarkGray
        Write-Host ''
        try { Set-Clipboard -Value $publicUrl } catch { }

        Wait-Job -Job $cfJob | Out-Null
    }
} finally {
    Write-Host ''
    Write-Host '  Đang dừng chia sẻ…' -ForegroundColor DarkGray
    if ($cfJob) {
        Stop-Job -Job $cfJob -ErrorAction SilentlyContinue
        Remove-Job -Job $cfJob -Force -ErrorAction SilentlyContinue
    }
    if ($server -and -not $server.HasExited) {
        Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue
    }
    $env:RFM_SHARE_TOKEN = $null
    Write-Host '  Đã dừng. Link chia sẻ không còn hiệu lực.' -ForegroundColor DarkGray
}
