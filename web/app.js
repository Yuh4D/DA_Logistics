/* ==========================================================================
   U&I Logistics — Phân khúc khách hàng RFM
   Toàn bộ số liệu trên màn hình lấy từ API; không có số viết tay.
   ========================================================================== */
'use strict';

/* ---------------------------------------------------------------- tiện ích */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));

const COT_NHOM = ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s4)', 'var(--brand-mid)'];

const nf = (v, d = 0) =>
  v === null || v === undefined || Number.isNaN(v)
    ? '—'
    : new Intl.NumberFormat('vi-VN', { minimumFractionDigits: d, maximumFractionDigits: d }).format(v);

function fmtTien(v) {
  if (v === null || v === undefined) return '—';
  const a = Math.abs(v);
  if (a >= 1e9) return nf(v / 1e9, 2) + ' tỷ';
  if (a >= 1e6) return nf(v / 1e6, 1) + ' triệu';
  return nf(v) + ' đ';
}

const fmtDong = (v) => (v === null || v === undefined ? '—' : nf(v) + ' đ');
const fmtPct = (v, d = 1) => (v === null || v === undefined ? '—' : nf(v, d) + '%');
const fmtDiem = (v) => (v === null || v === undefined ? '—' : nf(v, 1));

function fmtNgay(iso) {
  if (!iso) return '—';
  const [y, m, d] = String(iso).slice(0, 10).split('-');
  return `${d}/${m}/${y}`;
}
function fmtNgayNgan(iso) {
  if (!iso) return '—';
  const [, m, d] = String(iso).slice(0, 10).split('-');
  return `${d}/${m}`;
}
function fmtLuc(iso) {
  if (!iso) return '—';
  const s = String(iso);
  return `${fmtNgay(s)} ${s.slice(11, 16)}`.trim();
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function mauNhom(i) {
  return COT_NHOM[((i % COT_NHOM.length) + COT_NHOM.length) % COT_NHOM.length];
}

/** Nhãn nhóm rút gọn cho bảng dày đặc; vẫn giữ tên đầy đủ ở thẻ và tiêu đề ma trận. */
function tenNgan(ten) {
  if (!ten) return '—';
  const ngan = String(ten)
    .replace(/^Khách hàng /, '')
    .replace(/^Có nguy cơ/, 'Nguy cơ')
    .replace(/^Nhóm /, '')
    .trim();
  return ngan.charAt(0).toLocaleUpperCase('vi') + ngan.slice(1);
}

function deltaHtml(chenh, donVi = '', totKhiGiam = false, digits = 2) {
  if (chenh === null || chenh === undefined) return '<span class="delta flat">—</span>';
  if (Math.abs(chenh) < Math.pow(10, -digits) / 2) return '<span class="delta flat">không đổi</span>';
  const tot = totKhiGiam ? chenh < 0 : chenh > 0;
  const sign = chenh > 0 ? '+' : '−';
  return `<span class="delta ${tot ? 'up' : 'down'}">${sign}${nf(Math.abs(chenh), digits)}${donVi}</span>`;
}

function toast(msg, loi = false) {
  const el = $('#toast');
  el.textContent = msg;
  el.classList.toggle('err', !!loi);
  el.classList.add('on');
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove('on'), loi ? 5200 : 3000);
}

function alertBox(kind, title, noiDung) {
  const tag = { info: 'Thông tin', warn: 'Lưu ý', danger: 'Lỗi', ok: 'Xong' }[kind] || 'Thông tin';
  return `<div class="alert ${kind}"><span class="tag">${tag}</span><div>${
    title ? `<strong>${esc(title)}</strong> ` : ''
  }${noiDung || ''}</div></div>`;
}

function hienThongBao(danhSach) {
  const el = $('#alerts');
  el.innerHTML = (danhSach || []).join('');
}

function pageHead(id, tieuDe, moTa, actions = '') {
  return `<div class="page-head">
    <div class="grow"><h1 id="${id}">${tieuDe}</h1><p>${moTa}</p></div>
    ${actions ? `<div class="actions">${actions}</div>` : ''}
  </div>`;
}

/* ------------------------------------------------------------------ gọi API */
class LoiApi extends Error {
  constructor(thongBao, maLoi, chiTiet) {
    super(thongBao);
    this.maLoi = maLoi;
    this.chiTiet = chiTiet || {};
  }
}

async function api(duongDan, tuyChon = {}) {
  const opts = { ...tuyChon };
  if (opts.json !== undefined) {
    opts.method = opts.method || 'POST';
    opts.headers = { ...(opts.headers || {}), 'Content-Type': 'application/json' };
    opts.body = JSON.stringify(opts.json);
    delete opts.json;
  }
  let res;
  try {
    res = await fetch('/api' + duongDan, opts);
  } catch (e) {
    throw new LoiApi('Không kết nối được máy chủ. Kiểm tra cửa sổ chạy máy chủ còn mở không.', 'MAT_KET_NOI');
  }
  let body = null;
  try {
    body = await res.json();
  } catch (e) {
    /* file nhị phân hoặc rỗng */
  }
  if (!res.ok) {
    throw new LoiApi(body && body.thong_bao ? body.thong_bao : `Máy chủ trả lỗi ${res.status}.`, body && body.ma_loi, body && body.chi_tiet);
  }
  return body;
}

/* ---------------------------------------------------------------- trạng thái */
const state = {
  ky: [],
  kyId: null,
  view: 'tong-quan',
  soSanh: { voi: null },
  khachHang: { nhom: '', q: '', trang: 1, moiTrang: 25, sapXep: 'm' },
  taiLieu: { file: null, kiemTra: null },
};

const VIEWS = ['tong-quan', 'phan-nhom', 'khach-hang', 'chon-k', 'so-sanh', 'tai-du-lieu', 'luu-tru'];
const TEN_VIEW = {
  'tong-quan': 'Tổng quan kỳ',
  'phan-nhom': 'Phân nhóm khách hàng',
  'khach-hang': 'Danh sách khách hàng',
  'chon-k': 'Chọn số cụm K',
  'so-sanh': 'So sánh giữa các kỳ',
  'tai-du-lieu': 'Quản lý dữ liệu / Tải dữ liệu',
  'luu-tru': 'Lưu trữ & lịch sử',
};

function kyHienTai() {
  return state.ky.find((k) => k.id === state.kyId) || null;
}

/* --------------------------------------------------------------- điều hướng */
function docHash() {
  const raw = location.hash.replace(/^#\/?/, '');
  const [ten, qs] = raw.split('?');
  const view = VIEWS.includes(ten) ? ten : 'tong-quan';
  const thamSo = new URLSearchParams(qs || '');
  return { view, thamSo };
}

/** Điều hướng: nếu hash không đổi thì vẽ lại ngay, tránh gọi API hai lần. */
function diChuyen(view, thamSo = {}) {
  const qs = new URLSearchParams(thamSo).toString();
  const hash = `#/${view}${qs ? '?' + qs : ''}`;
  if (location.hash === hash) dieuHuong();
  else location.hash = hash;
}

/** Cập nhật hash mà không kích hoạt điều hướng (dùng khi đã tự vẽ lại). */
function thayHash(view, thamSo = {}) {
  const qs = new URLSearchParams(thamSo).toString();
  history.replaceState(null, '', `#/${view}${qs ? '?' + qs : ''}`);
}

async function dieuHuong() {
  const { view, thamSo } = docHash();
  state.view = view;

  const kyTuHash = Number(thamSo.get('ky'));
  if (kyTuHash && state.ky.some((k) => k.id === kyTuHash)) state.kyId = kyTuHash;
  if (thamSo.has('voi')) state.soSanh.voi = Number(thamSo.get('voi')) || null;

  $$('.rail nav button').forEach((b) => b.setAttribute('aria-current', String(b.dataset.view === view)));
  $$('.view').forEach((v) => {
    v.hidden = v.id !== 'view-' + view;
  });
  $('#ky-select').value = state.kyId ?? '';
  window.scrollTo({ top: 0, behavior: 'auto' });
  hienThongBao([]);

  const dich = $('#view-' + view);
  if (view === 'tai-du-lieu' || view === 'luu-tru') {
    if (dich.dataset.daVe !== '1') dich.innerHTML = '<div class="loading">Đang tải…</div>';
  } else if (!kyHienTai()) {
    dich.innerHTML = manRong();
    return;
  } else {
    dich.innerHTML = '<div class="loading">Đang tải…</div>';
  }

  try {
    if (view === 'tong-quan') await renderTongQuan(dich);
    else if (view === 'phan-nhom') await renderPhanNhom(dich);
    else if (view === 'khach-hang') await renderKhachHang(dich);
    else if (view === 'chon-k') await renderChonK(dich);
    else if (view === 'so-sanh') await renderSoSanh(dich);
    else if (view === 'tai-du-lieu') await renderTaiDuLieu(dich);
    else if (view === 'luu-tru') await renderLuuTru(dich);
  } catch (e) {
    dich.innerHTML = pageHead('h-' + view, TEN_VIEW[view], '') + alertBox('danger', 'Không tải được dữ liệu', esc(e.message));
  }
}

function manRong() {
  return `<div class="empty">
    <h2>Chưa có kỳ phân tích nào</h2>
    <p>Hệ thống cần một file giao dịch (Excel hoặc CSV) để tính RFM và phân nhóm bằng K-Means.
    Bắt đầu bằng cách tải dữ liệu lên — có sẵn file mẫu nếu bạn chưa có dữ liệu.</p>
    <a class="btn" href="#/tai-du-lieu">Tải dữ liệu đầu tiên</a>
  </div>`;
}

/* --------------------------------------------------------------- nạp danh sách */
async function taiDanhSachKy() {
  const data = await api('/ky');
  state.ky = data.du_lieu || [];
  const daCo = state.ky.some((k) => k.id === state.kyId);
  if (!daCo) state.kyId = state.ky.length ? state.ky[0].id : null;
  capNhatChonKy();
  capNhatRail();
  return state.ky;
}

function capNhatChonKy() {
  const sel = $('#ky-select');
  sel.innerHTML = state.ky.length
    ? state.ky.map((k) => `<option value="${k.id}">${esc(k.nhan)} · ${fmtNgayNgan(k.ngay_bat_dau)}–${fmtNgayNgan(k.ngay_ket_thuc)}/${k.ngay_ket_thuc.slice(0, 4)}</option>`).join('')
    : '<option value="">Chưa có kỳ</option>';
  sel.value = state.kyId ?? '';
  sel.disabled = !state.ky.length;
}

function capNhatRail() {
  const ky = kyHienTai();
  const el = $('#rail-period');
  const stamp = $('#rail-stamp');
  if (!ky) {
    el.innerHTML = '<strong>Chưa có kỳ</strong>Tải dữ liệu để bắt đầu';
    stamp.textContent = 'Mọi con số tính từ file đã nộp';
    return;
  }
  el.innerHTML = `<strong>${esc(ky.nhan)}</strong>
    Kỳ ${fmtNgayNgan(ky.ngay_bat_dau)} – ${fmtNgay(ky.ngay_ket_thuc)}<br>
    Ngày chốt RFM ${fmtNgay(ky.ngay_phan_tich)} · K = ${ky.k}`;
  stamp.textContent = `Lưu lúc ${fmtLuc(ky.tao_luc)} · ${ky.so_khach} khách · ${fmtTien(ky.tong_doanh_thu)}`;
}

/* ==========================================================================
   MÀN 1 — TỔNG QUAN KỲ
   ========================================================================== */
async function renderTongQuan(dich) {
  const kyId = state.kyId;
  const [tq, kh] = await Promise.all([
    api(`/ky/${kyId}/tong-quan`),
    api(`/ky/${kyId}/khach-hang?nhom=khong_phat_sinh&moi_trang=1`),
  ]);
  const ky = tq.ky;
  const th = tq.tong_hop;
  const nhom = tq.nhom;
  const ls = tq.lam_sach || {};
  const sil = (ky.k_scan || []).find((x) => x.k === ky.k);

  const actions = `
    <a class="btn" href="/api/ky/${ky.id}/export.xlsx">Xuất Excel kết quả</a>
    ${ky.co_file_goc ? `<a class="btn ghost" href="/api/ky/${ky.id}/file-goc">Tải file gốc</a>` : ''}
    <a class="btn ghost" href="#/so-sanh?ky=${ky.id}">So sánh kỳ</a>`;

  const theLyDo = (ls.theo_ly_do || []).filter((x) => x.so_dong > 0);
  const soKhac = (ls.theo_ly_do || []).reduce((a, b) => a + b.so_dong, 0) - theLyDo.reduce((a, b) => a + b.so_dong, 0);

  dich.innerHTML =
    pageHead(
      'h-tong-quan',
      `Tổng quan kỳ ${esc(ky.ten)}`,
      `Dữ liệu ${fmtNgay(ky.ngay_bat_dau)} – ${fmtNgay(ky.ngay_ket_thuc)} · ngày chốt RFM ${fmtNgay(ky.ngay_phan_tich)} · phân nhóm K-Means với K = ${ky.k}.`,
      actions
    ) +
    `<div class="kpis">
      <div class="kpi">
        <div class="label">Khách hàng phân cụm</div>
        <div class="value num">${nf(th.so_khach)} <small>khách</small></div>
        <div class="foot">Từ ${nf(ls.so_khach_trong_file ?? th.so_khach)} mã khách có trong file</div>
      </div>
      <div class="kpi">
        <div class="label">Lô hàng hoàn tất</div>
        <div class="value num">${nf(th.so_lo)} <small>lô</small></div>
        <div class="foot">Loại ${nf(ls.dong_bi_loai ?? 0)} / ${nf(ls.tong_dong_tho ?? th.so_lo)} dòng thô</div>
      </div>
      <div class="kpi">
        <div class="label">Doanh thu thuần</div>
        <div class="value num">${nf(th.tong_doanh_thu / 1e9, 2)} <small>tỷ đồng</small></div>
        <div class="foot">Chưa VAT · bình quân ${fmtTien(th.m_tb)}/khách</div>
      </div>
      <div class="kpi">
        <div class="label">Số nhóm</div>
        <div class="value num">${ky.k} <small>nhóm</small></div>
        <div class="foot">${sil ? `Silhouette ${nf(sil.silhouette, 3)} tại K = ${ky.k}` : 'Chưa có chỉ số Silhouette'}</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="sheet">
        <div class="sheet-head"><h2>Kết quả làm sạch dữ liệu</h2><span class="hint">${esc(ls.ten_file || ky.file_nguon || '')}</span></div>
        <div class="sheet-body tight table-wrap">
          <table>
            <thead><tr><th>Bước</th><th class="num">Dòng</th><th>Ghi chú</th></tr></thead>
            <tbody>
              <tr><td>Dữ liệu thô trong file</td><td class="num">${nf(ls.tong_dong_tho ?? ky.tong_dong_tho)}</td><td class="faint">Mỗi dòng là một lô hàng</td></tr>
              ${theLyDo
                .map(
                  (x) => `<tr><td>Loại: ${esc(x.ly_do.toLowerCase())}</td><td class="num">−${nf(x.so_dong)}</td>
                  <td class="faint">${moTaLyDo(x.ma)}</td></tr>`
                )
                .join('')}
              ${soKhac > 0 ? `<tr><td>Loại: khác</td><td class="num">−${nf(soKhac)}</td><td class="faint">Xem chi tiết ở màn Tải dữ liệu</td></tr>` : ''}
              ${
                th.so_khach_khong_phat_sinh
                  ? `<tr><td>Khách không còn lô hợp lệ</td><td class="num">—</td>
                     <td class="faint">${nf(th.so_khach_khong_phat_sinh)} khách vẫn theo dõi, không phân cụm</td></tr>`
                  : ''
              }
            </tbody>
            <tfoot class="tfoot"><tr>
              <td><strong>Dữ liệu dùng để phân tích</strong></td>
              <td class="num"><strong>${nf(ls.dong_hop_le ?? ky.dong_hop_le)}</strong></td>
              <td>${fmtTien(th.tong_doanh_thu)} · ${nf(th.so_khach)} khách</td>
            </tr></tfoot>
          </table>
        </div>
      </div>

      <div class="sheet">
        <div class="sheet-head"><h2>Cơ cấu theo nhóm</h2><span class="hint">số khách</span></div>
        <div class="sheet-body">
          <div class="donut-wrap">
            ${chartDonut(nhom)}
            <ul class="legend">
              ${nhom
                .map(
                  (n, i) => `<li><span class="swatch" style="background:${mauNhom(i)}"></span>
                  <span class="label">${esc(n.ten)}</span>
                  <span class="bar">${nf(n.so_kh)} khách<span class="faint"> · ${fmtPct(n.ty_trong_dt)} DT</span></span></li>`
                )
                .join('')}
            </ul>
          </div>
          <div class="chart-note">Nhóm lớn nhất theo doanh thu nắm ${fmtPct(Math.max(...nhom.map((n) => n.ty_trong_dt)))} tổng doanh thu thuần của kỳ.</div>
        </div>
      </div>
    </div>

    <div class="sheet">
      <div class="sheet-head"><h2>Ba chỉ số RFM bình quân</h2><span class="hint">toàn bộ ${nf(th.so_khach)} khách hàng</span></div>
      <div class="sheet-body">
        ${chartRfmBars(th, tq)}
        <div class="chart-note">R = số ngày kể từ lô hoàn thành gần nhất, tính đến ngày chốt RFM (càng nhỏ càng tốt).
        F = số lô trong kỳ. M = tổng doanh thu thuần trong kỳ. Thanh dài theo giá trị lớn nhất của chính kỳ này.</div>
      </div>
    </div>

    ${
      kh.tong
        ? `<div class="sheet">
            <div class="sheet-head"><h2>Khách không phát sinh giao dịch trong kỳ</h2>
              <span class="hint">${nf(kh.tong)} khách · vẫn theo dõi, không đưa vào K-Means</span>
              <span class="spacer"></span>
              <a class="btn ghost sm" href="#/khach-hang?ky=${ky.id}&nhom=khong_phat_sinh">Xem danh sách</a></div>
            <div class="sheet-body tight table-wrap">
              <table><thead><tr><th>Mã KH</th><th>Khách hàng</th><th>Phụ trách</th><th class="num">Dòng trong file</th><th>Lý do</th></tr></thead>
                <tbody>${tq.khong_phat_sinh
                  .slice(0, 6)
                  .map(
                    (k) => `<tr><td class="mono">${esc(k.ma)}</td><td>${esc(k.ten)}</td><td class="muted">${esc(k.nhan_vien || '—')}</td>
                    <td class="num">${nf(k.so_dong_tho)}</td><td class="muted">${esc(k.ly_do || '—')}</td></tr>`
                  )
                  .join('')}</tbody></table>
            </div>
          </div>`
        : ''
    }

    <div class="sheet">
      <div class="sheet-head"><h2>Thông tin kỳ &amp; file nguồn</h2><span class="hint">dùng để đối chiếu khi cần</span></div>
      <div class="sheet-body">
        <div class="grid-2" style="gap:0 32px">
          <div>
            ${dongChiTiet('Tên kỳ', esc(ky.ten))}
            ${dongChiTiet('Phiên bản', 'v' + ky.phien_ban)}
            ${dongChiTiet('Khoảng thời gian', `${fmtNgay(ky.ngay_bat_dau)} – ${fmtNgay(ky.ngay_ket_thuc)}`)}
            ${dongChiTiet('Ngày chốt RFM', fmtNgay(ky.ngay_phan_tich))}
            ${dongChiTiet('Số cụm K', String(ky.k))}
          </div>
          <div>
            ${dongChiTiet('File nguồn', esc(ky.file_nguon || '—'))}
            ${dongChiTiet('Mã kiểm tra file (SHA-256)', esc((ky.file_sha256 || '').slice(0, 16)) + '…')}
            ${dongChiTiet('Thời điểm lưu', fmtLuc(ky.tao_luc))}
            ${dongChiTiet('Số dòng thô / hợp lệ', `${nf(ky.tong_dong_tho)} / ${nf(ky.dong_hop_le)}`)}
            ${ky.ghi_chu ? dongChiTiet('Ghi chú', esc(ky.ghi_chu)) : ''}
          </div>
        </div>
      </div>
    </div>`;
}

function moTaLyDo(ma) {
  return (
    {
      sai_ky: 'Cột “Kỳ báo cáo” khác kỳ đang chọn',
      chua_hoan_tat: 'Trạng thái đơn không phải “Hoàn tất”',
      ngoai_khoang: 'Ngày hoàn thành nằm ngoài khoảng thời gian của kỳ',
      trung_ma: 'Mã vận đơn đã xuất hiện ở dòng hợp lệ trước đó',
      thieu_so_lieu: 'Thiếu mã khách, ngày hoàn thành hoặc doanh thu không dương',
      ma_noi_bo: 'Mã khách nằm trong danh sách nội bộ / thử nghiệm',
    }[ma] || ''
  );
}

function dongChiTiet(k, v) {
  return `<div class="detail-row"><span class="k">${esc(k)}</span><span class="v">${v}</span></div>`;
}

function chartDonut(nhom) {
  const tong = nhom.reduce((a, b) => a + b.so_kh, 0) || 1;
  let acc = 0;
  const stops = nhom.map((n, i) => {
    const start = acc;
    acc += (n.so_kh / tong) * 360;
    return `${mauNhom(i)} ${start}deg ${acc}deg`;
  });
  return `<div class="donut" role="img" aria-label="Tỷ lệ khách hàng theo nhóm" style="background:conic-gradient(${stops.join(',')})">
    <div class="core"><b class="num">${nf(tong)}</b><span>khách hàng</span></div></div>`;
}

function chartRfmBars(th) {
  const dong = [
    {
      nhan: 'R · ngày kể từ lô gần nhất',
      v: th.r_tb,
      max: Math.max(th.r_max ?? 1, 1),
      text: `${nf(th.r_tb, 1)} ngày`,
      khoang: `nhỏ nhất ${nf(th.r_min)} · lớn nhất ${nf(th.r_max)} ngày`,
    },
    {
      nhan: 'F · số lô mỗi khách',
      v: th.f_tb,
      max: Math.max(th.f_max ?? 1, 1),
      text: `${nf(th.f_tb, 1)} lô`,
      khoang: `nhỏ nhất ${nf(th.f_min)} · lớn nhất ${nf(th.f_max)} lô`,
    },
    {
      nhan: 'M · doanh thu mỗi khách',
      v: th.m_tb,
      max: Math.max(th.m_max ?? 1, 1),
      text: fmtTien(th.m_tb),
      khoang: `${fmtTien(th.m_min)} – ${fmtTien(th.m_max)}`,
    },
  ];
  return `<div class="bars">${dong
    .map(
      (d) => `<div class="bar-row">
      <span class="muted">${d.nhan}<div class="chart-note" style="margin:1px 0 0">${d.khoang}</div></span>
      <span class="track"><i class="fill" style="width:${Math.max(2, Math.min(100, (d.v / d.max) * 100)).toFixed(1)}%"></i></span>
      <span class="val">${d.text}</span>
    </div>`
    )
    .join('')}</div>`;
}

/* ==========================================================================
   MÀN 2 — PHÂN NHÓM
   ========================================================================== */
const GOI_Y = {
  1: 'Cán bộ phụ trách riêng, họp đánh giá định kỳ, ưu tiên chào bán thêm dịch vụ và hợp đồng dài hạn.',
  2: 'Dư địa tăng trưởng lớn nhất: chào bán chéo, ưu đãi theo sản lượng, rút ngắn chu kỳ mua.',
  3: 'Liên hệ tìm nguyên nhân giảm giao dịch, triển khai chương trình tái kích hoạt.',
  4: 'Chăm sóc chi phí thấp qua email / bản tin dịch vụ; chỉ đầu tư sâu khi có tín hiệu quay lại.',
};

async function renderPhanNhom(dich) {
  const tq = await api(`/ky/${state.kyId}/tong-quan`);
  const ky = tq.ky;
  const nhom = tq.nhom;
  const th = tq.tong_hop;
  const coGoiY = ky.k === 4;

  dich.innerHTML =
    pageHead(
      'h-phan-nhom',
      'Phân nhóm khách hàng',
      `K-Means chỉ trả về số cụm, không trả về tên. Tên nhóm được gán theo thứ tự doanh thu bình quân giảm dần trong chính kỳ ${esc(ky.ten)}.`,
      `<a class="btn" href="/api/ky/${ky.id}/export.xlsx">Xuất Excel kết quả</a>`
    ) +
    `<div class="segments">${nhom
      .map(
        (n, i) => `<article class="seg">
        <div class="top">
          <span class="name"><span class="swatch" style="background:${mauNhom(i)}"></span>${esc(n.ten)}</span>
          <span class="count num">${nf(n.so_kh)}<small>khách</small></span>
        </div>
        <div class="metrics">
          <div class="metric"><b class="num">${nf(n.r_tb, 1)}</b><span>R · ngày</span></div>
          <div class="metric"><b class="num">${nf(n.f_tb, 1)}</b><span>F · lô</span></div>
          <div class="metric"><b class="num">${fmtTien(n.m_tb)}</b><span>M · doanh thu/khách</span></div>
        </div>
        <div class="share"><i style="width:${Math.max(1, n.ty_trong_dt)}%;background:${mauNhom(i)}"></i></div>
        <div class="chart-note">${fmtPct((n.so_kh / th.so_khach) * 100)} khách · ${fmtPct(n.ty_trong_dt)} doanh thu</div>
        ${coGoiY ? `<p class="care">${esc(GOI_Y[n.so_thu_tu] || '')}</p>` : ''}
      </article>`
      )
      .join('')}</div>

    <div class="sheet">
      <div class="sheet-head"><h2>Đặc điểm từng nhóm</h2><span class="hint">K = ${ky.k} · ngày chốt ${fmtNgay(ky.ngay_phan_tich)}</span></div>
      <div class="sheet-body tight table-wrap">
        <table>
          <thead><tr>
            <th class="num">Hạng</th><th>Nhóm</th><th class="num">Số KH</th>
            <th class="num">R TB (ngày)</th><th class="num">F TB (lô)</th>
            <th class="num">M TB</th><th class="num">Doanh thu</th><th class="num">Tỷ trọng DT</th>
          </tr></thead>
          <tbody>${nhom
            .map(
              (n, i) => `<tr>
              <td class="num">${n.so_thu_tu}</td>
              <td><span class="swatch" style="background:${mauNhom(i)}"></span>${esc(n.ten)}</td>
              <td class="num">${nf(n.so_kh)}</td>
              <td class="num">${nf(n.r_tb, 1)}</td>
              <td class="num">${nf(n.f_tb, 1)}</td>
              <td class="num">${fmtTien(n.m_tb)}</td>
              <td class="num">${fmtTien(n.doanh_thu)}</td>
              <td class="num">${fmtPct(n.ty_trong_dt)}</td>
            </tr>`
            )
            .join('')}</tbody>
          <tfoot class="tfoot"><tr>
            <td></td><td><strong>Tổng</strong></td><td class="num"><strong>${nf(th.so_khach)}</strong></td>
            <td class="num">${nf(th.r_tb, 1)}</td><td class="num">${nf(th.f_tb, 1)}</td>
            <td class="num">${fmtTien(th.m_tb)}</td><td class="num">${fmtTien(th.tong_doanh_thu)}</td><td class="num">100%</td>
          </tr></tfoot>
        </table>
      </div>
    </div>

    <div class="sheet">
      <div class="sheet-head"><h2>Tỷ trọng doanh thu theo nhóm</h2><span class="hint">so với tổng ${fmtTien(th.tong_doanh_thu)}</span></div>
      <div class="sheet-body">
        <div class="bars">${nhom
          .map(
            (n, i) => `<div class="bar-row">
            <span class="muted"><span class="swatch" style="background:${mauNhom(i)}"></span>${esc(n.ten)}</span>
            <span class="track"><i class="fill" style="width:${Math.max(1, n.ty_trong_dt)}%;background:${mauNhom(i)}"></i></span>
            <span class="val">${fmtPct(n.ty_trong_dt)}</span></div>`
          )
          .join('')}</div>
      </div>
    </div>

    ${
      coGoiY
        ? `<div class="sheet">
        <div class="sheet-head"><h2>Gợi ý chăm sóc theo nhóm</h2>
          <span class="hint">nội dung do nhóm báo cáo biên soạn, không do hệ thống sinh</span></div>
        <div class="sheet-body">${nhom
          .map(
            (n, i) => `<div style="display:grid;grid-template-columns:240px 1fr;gap:16px;padding:12px 0;border-bottom:1px solid var(--line)">
            <div><span class="swatch" style="background:${mauNhom(i)}"></span><strong>${esc(n.ten)}</strong>
              <div class="chart-note">${nf(n.so_kh)} khách · ${fmtPct(n.ty_trong_dt)} doanh thu</div></div>
            <div class="muted">${esc(GOI_Y[n.so_thu_tu] || '')}</div></div>`
          )
          .join('')}</div>
      </div>`
        : ''
    }`;
}

/* ==========================================================================
   MÀN 3 — DANH SÁCH KHÁCH HÀNG
   ========================================================================== */
async function renderKhachHang(dich) {
  const kyId = state.kyId;
  const ky = kyHienTai();
  const f = state.khachHang;
  const params = new URLSearchParams({ trang: f.trang, moi_trang: f.moiTrang, sap_xep: f.sapXep });
  if (f.nhom) params.set('nhom', f.nhom);
  if (f.q) params.set('q', f.q);
  const du = await api(`/ky/${kyId}/khach-hang?${params}`);
  const tq = await api(`/ky/${kyId}/tong-quan`);
  const nhom = tq.nhom;
  const soKhong = tq.tong_hop.so_khach_khong_phat_sinh;

  const chips = [
    { gt: '', ten: 'Tất cả', so: ky.so_khach },
    ...nhom.map((n, i) => ({ gt: String(n.so_thu_tu), ten: tenNgan(n.ten), tenDay: n.ten, so: n.so_kh, mau: mauNhom(i) })),
    ...(soKhong ? [{ gt: 'khong_phat_sinh', ten: 'Không phát sinh', so: soKhong, mau: 'var(--faint)' }] : []),
  ];

  const tongTrang = Math.max(1, Math.ceil(du.tong / du.moi_trang));

  dich.innerHTML =
    pageHead(
      'h-khach-hang',
      'Danh sách khách hàng',
      `Chỉ số R, F, M của từng khách trong kỳ ${esc(ky.ten)} và nhãn nhóm tương ứng. Bấm vào tiêu đề cột để đổi cách sắp xếp.`,
      `<a class="btn" href="/api/ky/${kyId}/export.xlsx">Xuất Excel đủ cột</a>`
    ) +
    `<div class="sheet">
      <div class="toolbar multi">
        <div class="row">
          <label class="search">
            <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="6.8" cy="6.8" r="4.6" stroke="currentColor" stroke-width="1.5"/><path d="M10.4 10.4 14 14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
            <input id="q-kh" type="search" placeholder="Tìm theo mã, tên doanh nghiệp hoặc nhân viên" value="${esc(f.q)}" aria-label="Tìm khách hàng">
          </label>
          <span class="spacer"></span>
          <span class="count">${nf(du.tong)} khách${f.q ? ' khớp tìm kiếm' : ''}</span>
          <label class="period-pick"><span class="faint">Hiển thị</span>
            <select id="moi-trang" aria-label="Số dòng mỗi trang" style="width:auto">
              ${[25, 50, 100].map((n) => `<option value="${n}" ${Number(f.moiTrang) === n ? 'selected' : ''}>${n}</option>`).join('')}
            </select>
          </label>
        </div>
        <div class="row">
          <div class="chips" id="loc-nhom" role="group" aria-label="Lọc theo nhóm">
            ${chips
              .map(
                (c) => `<button class="fchip" type="button" data-nhom="${c.gt}" aria-pressed="${String(f.nhom) === c.gt}"
                title="${esc(c.tenDay || c.ten)}">
                ${c.mau ? `<span class="swatch" style="background:${c.mau}"></span>` : ''}${esc(c.ten)} <span class="faint">${nf(c.so)}</span></button>`
              )
              .join('')}
          </div>
        </div>
      </div>
      <div class="sheet-body tight table-wrap">
        <table>
          <thead><tr>
            <th class="col-ma">Mã KH</th>
            <th class="col-ten">Doanh nghiệp</th>
            <th class="col-nv">Phụ trách</th>
            <th class="num" data-sap="r" style="cursor:pointer" title="Sắp xếp theo R">R (ngày)</th>
            <th class="num" data-sap="f" style="cursor:pointer" title="Sắp xếp theo F">F (lô)</th>
            <th class="num" data-sap="m" style="cursor:pointer" title="Sắp xếp theo doanh thu">M (triệu đ)</th>
            <th class="num" data-sap="diem" style="cursor:pointer" title="Sắp xếp theo điểm RFM">Điểm RFM</th>
            <th>Nhóm</th>
            <th>Cảnh báo</th>
          </tr></thead>
          <tbody>
            ${
              du.du_lieu.length
                ? du.du_lieu
                    .map((c) => {
                      const idx = (c.nhom_thu_tu || 1) - 1;
                      const laKhong = c.nhom === 'Không phát sinh';
                      return `<tr>
                        <td class="mono col-ma">${esc(c.ma)}</td>
                        <td class="col-ten">${esc(c.ten)}</td>
                        <td class="muted col-nv">${esc(c.nhan_vien || '—')}</td>
                        <td class="num">${laKhong ? '—' : nf(c.r)}</td>
                        <td class="num">${laKhong ? '—' : nf(c.f)}</td>
                        <td class="num">${laKhong ? '—' : nf(c.m / 1e6, 1)}</td>
                        <td class="num">${laKhong ? '—' : fmtDiem(c.diem_tong)}</td>
                        <td class="col-nhom" title="${esc(c.nhom)}"><span class="swatch" style="background:${laKhong ? 'var(--faint)' : mauNhom(idx)}"></span>${esc(laKhong ? c.nhom : tenNgan(c.nhom))}</td>
                        <td class="faint">${esc(c.canh_bao || '')}</td>
                      </tr>`;
                    })
                    .join('')
                : `<tr><td colspan="9" class="faint" style="padding:30px 12px;text-align:center">
                    Không có khách hàng khớp bộ lọc. Xoá từ khoá hoặc chọn “Tất cả”.</td></tr>`
            }
          </tbody>
        </table>
      </div>
      ${
        du.tong > du.moi_trang
          ? `<div class="pager">
              <span class="count">Trang ${du.trang} / ${tongTrang}</span>
              <div class="pages">${nutPhanTrang(du.trang, tongTrang)}</div>
            </div>`
          : ''
      }
    </div>`;

  // sự kiện
  const oTim = $('#q-kh');
  let hen;
  oTim.addEventListener('input', () => {
    clearTimeout(hen);
    hen = setTimeout(() => {
      state.khachHang.q = oTim.value.trim();
      state.khachHang.trang = 1;
      renderKhachHang(dich);
    }, 260);
  });
  $('#loc-nhom').addEventListener('click', (e) => {
    const b = e.target.closest('.fchip');
    if (!b) return;
    state.khachHang.nhom = b.dataset.nhom;
    state.khachHang.trang = 1;
    renderKhachHang(dich);
  });
  $('#moi-trang').addEventListener('change', (e) => {
    state.khachHang.moiTrang = Number(e.target.value);
    state.khachHang.trang = 1;
    renderKhachHang(dich);
  });
  $$('th[data-sap]').forEach((th) =>
    th.addEventListener('click', () => {
      state.khachHang.sapXep = th.dataset.sap;
      state.khachHang.trang = 1;
      renderKhachHang(dich);
    })
  );
  $$('.pager button[data-trang]').forEach((b) =>
    b.addEventListener('click', () => {
      state.khachHang.trang = Number(b.dataset.trang);
      renderKhachHang(dich);
    })
  );
}

function nutPhanTrang(trang, tong) {
  const ds = new Set([1, tong, trang - 1, trang, trang + 1]);
  const so = [...ds].filter((x) => x >= 1 && x <= tong).sort((a, b) => a - b);
  let html = `<button type="button" data-trang="${trang - 1}" ${trang <= 1 ? 'disabled' : ''} aria-label="Trang trước">‹</button>`;
  let truoc = 0;
  for (const s of so) {
    if (truoc && s - truoc > 1) html += `<button type="button" disabled>…</button>`;
    html += `<button type="button" data-trang="${s}" ${s === trang ? 'aria-current="true"' : ''}>${s}</button>`;
    truoc = s;
  }
  html += `<button type="button" data-trang="${trang + 1}" ${trang >= tong ? 'disabled' : ''} aria-label="Trang sau">›</button>`;
  return html;
}

/* ==========================================================================
   MÀN 4 — CHỌN SỐ CỤM K
   ========================================================================== */
async function renderChonK(dich) {
  const du = await api(`/ky/${state.kyId}/quyet-dinh-k`);
  const ky = kyHienTai();
  const ds = du.du_lieu || [];
  const dangDung = ds.find((x) => x.k === du.k_dang_dung) || null;
  const totNhat = ds.reduce((a, b) => (a && a.silhouette >= b.silhouette ? a : b), null);

  dich.innerHTML =
    pageHead(
      'h-chon-k',
      'Chọn số cụm K',
      `Hệ thống chạy thử K từ ${ds.length ? ds[0].k : 2} đến ${ds.length ? ds[ds.length - 1].k : 6} trên chính dữ liệu của kỳ ${esc(ky.ten)} và đánh giá bằng WCSS (Elbow) và hệ số Silhouette.`,
      `<a class="btn ghost" href="#/tai-du-lieu">Tải lại dữ liệu với K khác</a>`
    ) +
    `<div class="sheet">
      <div class="sheet-head"><h2>Kết quả đánh giá các giá trị K</h2>
        <span class="hint">WCSS càng thấp càng gọn · Silhouette càng cao càng tách biệt</span></div>
      <div class="sheet-body tight table-wrap">
        <table>
          <thead><tr><th class="num">K</th><th class="num">WCSS</th><th class="num">Giảm so với K trước</th>
            <th class="num">Silhouette</th><th>Ghi chú</th></tr></thead>
          <tbody>${ds
            .map(
              (x) => `<tr ${x.k === du.k_dang_dung ? 'style="background:var(--brand-soft)"' : ''}>
              <td class="num"><strong>${x.k}</strong></td>
              <td class="num">${nf(x.wcss, 1)}</td>
              <td class="num">${x.giam_wcss_pct === null || x.giam_wcss_pct === undefined ? '—' : nf(x.giam_wcss_pct, 1) + '%'}</td>
              <td class="num">${x.silhouette === null || x.silhouette === undefined ? '—' : nf(x.silhouette, 3)}</td>
              <td class="muted">${x.k === du.k_dang_dung ? 'Đang dùng trong kỳ này' : x === totNhat && ds.length > 1 ? 'Silhouette cao nhất' : ''}</td>
            </tr>`
            )
            .join('')}</tbody>
        </table>
      </div>
    </div>

    <div class="chart-grid" style="margin-top:18px">
      <div class="sheet">
        <div class="sheet-head"><h2>Biểu đồ Elbow</h2><span class="hint">WCSS theo K</span></div>
        <div class="sheet-body">${veBieuDoDuong(ds, du.k_dang_dung)}</div>
      </div>
      <div class="sheet">
        <div class="sheet-head"><h2>Hệ số Silhouette</h2><span class="hint">theo K</span></div>
        <div class="sheet-body">${veBieuDoCot(ds, du.k_dang_dung)}</div>
      </div>
    </div>

    <div class="sheet" style="margin-top:18px">
      <div class="sheet-head"><h2>Đọc kết quả</h2></div>
      <div class="sheet-body">
        <p style="margin:0 0 10px">Kỳ này đang dùng <strong>K = ${du.k_dang_dung}</strong> trên ${nf(du.so_khach)} khách hàng${
          dangDung && dangDung.silhouette !== null ? `, Silhouette đạt ${nf(dangDung.silhouette, 3)}` : ''
        }${dangDung && dangDung.giam_wcss_pct !== null ? ` và WCSS giảm ${nf(dangDung.giam_wcss_pct, 1)}% so với K = ${dangDung.k - 1}` : ''}.</p>
        <p style="margin:0;color:var(--muted)">${
          totNhat && totNhat.k !== du.k_dang_dung
            ? `Silhouette cao nhất ở K = ${totNhat.k} (${nf(totNhat.silhouette, 3)}). Phương pháp của báo cáo cố định K = 4 để bốn nhóm khớp với ma trận dịch chuyển và chính sách chăm sóc, nên kỳ này đang dùng K = ${du.k_dang_dung}.`
            : `K = ${du.k_dang_dung} cũng là giá trị có Silhouette cao nhất trong dải đã quét, nên lựa chọn hiện tại là hợp lý về mặt tách cụm.`
        } Muốn đổi số cụm, hãy tải lại dữ liệu của kỳ và chọn K khác ở bước khai báo — kết quả cũ vẫn được giữ làm phiên bản trước.</p>
      </div>
    </div>`;
}

const W = 520;
const H = 236;
const PAD = { l: 48, r: 16, t: 18, b: 38 };

function truc(buoc, maxGiaTri, y) {
  let html = '';
  for (let g = 0; g <= maxGiaTri; g += buoc) {
    const yy = y(g);
    html += `<line x1="${PAD.l}" y1="${yy.toFixed(1)}" x2="${W - PAD.r}" y2="${yy.toFixed(1)}" stroke="#E7ECEA"/>
      <text x="${PAD.l - 8}" y="${(yy + 3.5).toFixed(1)}" text-anchor="end" font-size="10" fill="#8A9895">${nf(g, g < 10 && g % 1 !== 0 ? 1 : 0)}</text>`;
  }
  return html;
}

function veBieuDoDuong(ds, kDung) {
  if (!ds.length) return '<p class="faint">Chưa có dữ liệu quét K.</p>';
  const maxW = Math.max(...ds.map((d) => d.wcss)) * 1.12 || 1;
  const buoc = maxW > 400 ? 100 : maxW > 120 ? 50 : 20;
  const x = (i) => PAD.l + (i / Math.max(1, ds.length - 1)) * (W - PAD.l - PAD.r);
  const y = (v) => PAD.t + (1 - v / maxW) * (H - PAD.t - PAD.b);
  const pts = ds.map((d, i) => `${x(i).toFixed(1)},${y(d.wcss).toFixed(1)}`).join(' ');
  const cham = ds
    .map(
      (d, i) =>
        `<circle cx="${x(i).toFixed(1)}" cy="${y(d.wcss).toFixed(1)}" r="${d.k === kDung ? 4.5 : 3}" fill="${d.k === kDung ? '#14544E' : '#4F7D6E'}"/>`
    )
    .join('');
  const nhan = ds
    .map((d, i) => `<text x="${x(i).toFixed(1)}" y="${H - 14}" text-anchor="middle" font-size="10.5" fill="#5D6F6C">${d.k}</text>`)
    .join('');
  const chuThich = ds
    .filter((d) => d.k === kDung)
    .map((d) => {
      const i = ds.indexOf(d);
      return `<text x="${x(i).toFixed(1)}" y="${(y(d.wcss) - 11).toFixed(1)}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#14544E">K = ${d.k}</text>`;
    })
    .join('');
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="WCSS giảm dần theo số cụm K">
    ${truc(buoc, maxW - (maxW % buoc), y)}
    <polyline points="${pts}" fill="none" stroke="#14544E" stroke-width="2" stroke-linejoin="round"/>
    ${cham}${nhan}${chuThich}
    <text x="${(W - PAD.r + PAD.l) / 2}" y="${H - 1}" text-anchor="middle" font-size="10" fill="#8A9895">Số cụm K</text>
  </svg>`;
}

function veBieuDoCot(ds, kDung) {
  if (!ds.length) return '<p class="faint">Chưa có dữ liệu quét K.</p>';
  const co = ds.filter((d) => d.silhouette !== null && d.silhouette !== undefined);
  if (!co.length) return '<p class="faint">Không tính được Silhouette cho dữ liệu này.</p>';
  const maxS = Math.max(0.6, Math.max(...co.map((d) => d.silhouette)) * 1.2);
  const y = (v) => PAD.t + (1 - v / maxS) * (H - PAD.t - PAD.b);
  const bw = (W - PAD.l - PAD.r) / ds.length;
  const cot = ds
    .map((d, i) => {
      if (d.silhouette === null || d.silhouette === undefined) return '';
      const cx = PAD.l + i * bw + bw / 2;
      const top = y(d.silhouette);
      const w = Math.min(46, bw * 0.5);
      return `<rect x="${(cx - w / 2).toFixed(1)}" y="${top.toFixed(1)}" width="${w.toFixed(1)}" height="${(y(0) - top).toFixed(1)}"
        rx="2" fill="${d.k === kDung ? '#14544E' : '#8FB3A9'}"/>
        <text x="${cx.toFixed(1)}" y="${(top - 6).toFixed(1)}" text-anchor="middle" font-size="10.5" fill="#0F1D1C">${nf(d.silhouette, 3)}</text>
        <text x="${cx.toFixed(1)}" y="${H - 14}" text-anchor="middle" font-size="10.5" fill="#5D6F6C">${d.k}</text>`;
    })
    .join('');
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Hệ số Silhouette theo số cụm K">
    ${truc(maxS / 3, maxS * 0.999, y)}${cot}
    <text x="${PAD.l - 8}" y="${(H - PAD.b + 14).toFixed(1)}" text-anchor="end" font-size="9.5" fill="#8A9895"></text>
    <text x="${(W - PAD.r + PAD.l) / 2}" y="${H - 1}" text-anchor="middle" font-size="10" fill="#8A9895">Số cụm K</text>
  </svg>`;
}

/* ==========================================================================
   MÀN 5 — SO SÁNH GIỮA CÁC KỲ
   ========================================================================== */
async function renderSoSanh(dich) {
  if (state.ky.length < 2) {
    dich.innerHTML =
      pageHead('h-so-sanh', 'So sánh giữa các kỳ', 'Cần ít nhất hai kỳ đã phân tích để so sánh.') +
      `<div class="empty">
        <h2>Chưa đủ hai kỳ để so sánh</h2>
        <p>Hệ thống đối chiếu hai kỳ do bạn chọn, chỉ tính những khách hàng có mã ở cả hai kỳ.
        Hãy tải thêm dữ liệu cho kỳ tiếp theo rồi quay lại màn này.</p>
        <a class="btn" href="#/tai-du-lieu">Tải dữ liệu kỳ mới</a>
      </div>`;
    return;
  }

  const kyNay = kyHienTai();
  const chonTruoc = state.soSanh.voi;
  const dsKhac = state.ky.filter((k) => k.id !== state.kyId);
  if (!chonTruoc || !dsKhac.some((k) => k.id === chonTruoc)) {
    // Gợi ý: kỳ gần nhất có ngày kết thúc sớm hơn kỳ đang xem.
    const goiY = dsKhac
      .filter((k) => k.ngay_ket_thuc < kyNay.ngay_ket_thuc)
      .sort((a, b) => (a.ngay_ket_thuc < b.ngay_ket_thuc ? 1 : -1))[0];
    state.soSanh.voi = (goiY || dsKhac[0]).id;
  }

  const ss = await api(`/ky/${state.kyId}/so-sanh?voi=${state.soSanh.voi}`);
  const th = ss.thong_ke;
  const tb = ss.trung_binh;

  const uuTien = { R: 'nhỏ hơn tốt hơn', F: 'lớn hơn tốt hơn', M: 'lớn hơn tốt hơn', RFM: 'lớn hơn tốt hơn' };

  dich.innerHTML =
    pageHead(
      'h-so-sanh',
      'So sánh giữa các kỳ',
      `Chọn hai kỳ bất kỳ. Hệ thống đối chiếu trên đúng những khách hàng có mã ở cả hai kỳ, và luôn lập lại phân nhóm với K = ${ss.k_so_sanh} cho cả hai bên.`,
      `<a class="btn" href="/api/ky/${state.kyId}/so-sanh/export.xlsx?voi=${state.soSanh.voi}">Xuất Excel kết quả so sánh</a>`
    ) +
    `<div class="sheet no-print">
      <div class="sheet-body">
        <div class="form-grid" style="align-items:end">
          <label class="field"><span>Kỳ hiện tại</span>
            <select id="ss-nay">
              ${state.ky.map((k) => `<option value="${k.id}" ${k.id === state.kyId ? 'selected' : ''}>${esc(k.nhan)} · ${fmtNgay(k.ngay_ket_thuc)}</option>`).join('')}
            </select>
          </label>
          <label class="field"><span>Kỳ muốn so sánh</span>
            <select id="ss-voi">
              ${state.ky
                .filter((k) => k.id !== state.kyId)
                .map((k) => `<option value="${k.id}" ${k.id === state.soSanh.voi ? 'selected' : ''}>${esc(k.nhan)} · ${fmtNgay(k.ngay_ket_thuc)}</option>`)
                .join('')}
            </select>
          </label>
        </div>
        <div class="chart-note" style="margin-top:10px">So sánh ${esc(ss.ky_truoc.nhan)} → ${esc(ss.ky_nay.nhan)} ·
          ${nf(ss.chung.so_khach_chung)} khách có mặt ở cả hai kỳ.</div>
      </div>
    </div>

    <div class="alerts" style="margin-top:18px">${ss.canh_bao.map((c) => alertBox('warn', '', esc(c))).join('')}</div>

    <div class="tiles">
      <div class="tile"><div class="label">Khách có ở cả hai kỳ</div><div class="value num">${nf(th.tong_khach_chung)}<small>khách</small></div></div>
      <div class="tile"><div class="label">Giữ nguyên nhóm</div><div class="value num">${nf(th.giu_nguyen)}<small>khách</small></div></div>
      <div class="tile pos"><div class="label">Thăng hạng</div><div class="value num">${nf(th.thang_hang)}<small>khách</small></div></div>
      <div class="tile neg"><div class="label">Tụt hạng</div><div class="value num">${nf(th.tut_hang)}<small>khách</small></div></div>
    </div>

    <div class="grid-2" style="margin-top:18px">
      <div class="sheet">
        <div class="sheet-head"><h2>RFM bình quân hai kỳ</h2>
          <span class="hint">tính trên ${nf(ss.chung.so_khach_chung)} khách chung</span></div>
        <div class="sheet-body tight table-wrap">
          <table>
            <thead><tr><th>Chỉ số</th><th class="num">${esc(ss.ky_truoc.nhan)}</th>
              <th class="num">${esc(ss.ky_nay.nhan)}</th><th class="num">Tăng / giảm</th><th>Đọc</th></tr></thead>
            <tbody>${tb
              .map((r) => {
                const dinhDang = (v) => (r.chi_so === 'M' ? fmtTien(v) : nf(v, 2));
                const nhan = r.chi_so === 'RFM' ? 'Điểm RFM tổng hợp' : r.chi_so;
                return `<tr>
                  <td class="col-ten"><strong>${nhan}</strong><div class="chart-note" style="margin:2px 0 0">${esc(r.nhan)}</div></td>
                  <td class="num">${dinhDang(r.truoc)}</td>
                  <td class="num">${dinhDang(r.nay)}</td>
                  <td class="num">${deltaHtml(r.chenh, '', r.chi_so === 'R', r.chi_so === 'M' ? 0 : 2)}</td>
                  <td class="muted">${r.huong === 'bang' ? 'Không đổi' : r.tot_hon ? 'Tích cực' : 'Cần theo dõi'}</td>
                </tr>`;
              })
              .join('')}</tbody>
          </table>
        </div>
        <div class="chart-note" style="padding:0 18px 14px">${uuTien.R} với R; F và M ngược lại.</div>
      </div>

      <div class="sheet">
        <div class="sheet-head"><h2>Tổng hợp từng kỳ</h2><span class="hint">toàn bộ khách của mỗi kỳ</span></div>
        <div class="sheet-body tight table-wrap">
          <table>
            <thead><tr><th>Chỉ tiêu</th><th class="num">${esc(ss.ky_truoc.nhan)}</th><th class="num">${esc(ss.ky_nay.nhan)}</th><th class="num">Chênh</th></tr></thead>
            <tbody>
              ${dongTongHop('Số khách hàng', ss.tong_hop.truoc.so_khach, ss.tong_hop.nay.so_khach, (v) => nf(v))}
              ${dongTongHop('Số lô hàng', ss.tong_hop.truoc.so_lo, ss.tong_hop.nay.so_lo, (v) => nf(v))}
              ${dongTongHop('Doanh thu thuần', ss.tong_hop.truoc.tong_doanh_thu, ss.tong_hop.nay.tong_doanh_thu, fmtTien)}
              ${dongTongHop('R trung bình (ngày)', ss.tong_hop.truoc.r_tb, ss.tong_hop.nay.r_tb, (v) => nf(v, 2), true)}
              ${dongTongHop('F trung bình (lô)', ss.tong_hop.truoc.f_tb, ss.tong_hop.nay.f_tb, (v) => nf(v, 2))}
              ${dongTongHop('M trung bình', ss.tong_hop.truoc.m_tb, ss.tong_hop.nay.m_tb, fmtTien)}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="sheet">
      <div class="sheet-head"><h2>Ma trận dịch chuyển ${ss.k_so_sanh}×${ss.k_so_sanh}</h2>
        <span class="hint">hàng: nhóm ở ${esc(ss.ky_truoc.nhan)} · cột: nhóm ở ${esc(ss.ky_nay.nhan)}</span></div>
      <div class="sheet-body scroll">${veMaTran(ss)}</div>
      <div class="chart-note" style="padding:0 18px 14px">
        Ô trên đường chéo là khách giữ nguyên nhóm. Chỉ tính ${nf(ss.chung.so_khach_chung)} khách có mã ở cả hai kỳ${
          ss.chung.so_chi_ky_nay || ss.chung.so_chi_ky_truoc
            ? `; ${nf(ss.chung.so_chi_ky_truoc)} khách chỉ có ở kỳ trước và ${nf(ss.chung.so_chi_ky_nay)} khách chỉ có ở kỳ này được ghi riêng ở hàng/cột ngoài.`
            : '.'
        }
      </div>
    </div>

    <div class="sheet">
      <div class="sheet-head"><h2>Khách hàng thay đổi nhóm</h2>
        <span class="hint">${nf(ss.doi_nhom.length)} khách · nhóm trước = ${esc(ss.ky_truoc.nhan)}, nhóm này = ${esc(ss.ky_nay.nhan)}</span>
        <span class="spacer"></span>
        <div class="chips" id="loc-doi-nhom" role="group" aria-label="Lọc khách đổi nhóm">
          <button class="fchip" type="button" data-loc="" aria-pressed="true">Tất cả</button>
          <button class="fchip" type="button" data-loc="Thăng hạng" aria-pressed="false">Thăng hạng</button>
          <button class="fchip" type="button" data-loc="Tụt hạng" aria-pressed="false">Tụt hạng</button>
        </div>
      </div>
      <div class="sheet-body tight table-wrap">
        <table>
          <thead><tr>
            <th class="col-ma">Mã KH</th><th class="col-ten">Doanh nghiệp</th><th class="col-nv">Phụ trách</th>
            <th>Nhóm kỳ trước</th><th>Nhóm kỳ này</th><th>Biến động</th>
            <th class="num">R (trước → nay)</th><th class="num">F (trước → nay)</th><th class="num">M (triệu đ)</th>
          </tr></thead>
          <tbody id="bang-doi-nhom">${dongDoiNhom(ss.doi_nhom, '')}</tbody>
        </table>
      </div>
      ${
        ss.doi_nhom.length === 0
          ? '<div class="chart-note" style="padding:0 18px 14px">Không có khách nào đổi nhóm giữa hai kỳ này.</div>'
          : ''
      }
    </div>

    ${
      ss.chung.chi_ky_truoc.length || ss.chung.chi_ky_nay.length
        ? `<div class="grid-2">
            <div class="sheet">
              <div class="sheet-head"><h2>Khách chỉ có ở kỳ trước</h2><span class="hint">không so sánh nhóm</span></div>
              <div class="sheet-body tight table-wrap">
                <table><thead><tr><th>Mã KH</th><th>Khách hàng</th><th>Nhóm ${esc(ss.ky_truoc.nhan)}</th><th class="num">M</th></tr></thead>
                <tbody>${ss.chung.chi_ky_truoc
                  .slice(0, 20)
                  .map(
                    (c) => `<tr><td class="mono col-ma">${esc(c.ma)}</td><td>${esc(c.ten)}</td>
                    <td class="muted col-nhom" title="${esc(c.nhom || '')}">${esc(c.nhom ? tenNgan(c.nhom) : '—')}</td><td class="num">${c.m ? fmtTien(c.m) : '—'}</td></tr>`
                  )
                  .join('') || '<tr><td colspan="4" class="faint">Không có</td></tr>'}</tbody></table>
              </div>
            </div>
            <div class="sheet">
              <div class="sheet-head"><h2>Khách chỉ có ở kỳ này</h2><span class="hint">mới phát sinh</span></div>
              <div class="sheet-body tight table-wrap">
                <table><thead><tr><th>Mã KH</th><th>Khách hàng</th><th>Nhóm ${esc(ss.ky_nay.nhan)}</th><th class="num">M</th></tr></thead>
                <tbody>${ss.chung.chi_ky_nay
                  .slice(0, 20)
                  .map(
                    (c) => `<tr><td class="mono col-ma">${esc(c.ma)}</td><td>${esc(c.ten)}</td>
                    <td class="muted col-nhom" title="${esc(c.nhom || '')}">${esc(c.nhom ? tenNgan(c.nhom) : '—')}</td><td class="num">${c.m ? fmtTien(c.m) : '—'}</td></tr>`
                  )
                  .join('') || '<tr><td colspan="4" class="faint">Không có</td></tr>'}</tbody></table>
              </div>
            </div>
          </div>`
        : ''
    }`;

  $('#ss-nay').addEventListener('change', (e) => {
    state.kyId = Number(e.target.value);
    state.soSanh.voi = null;
    capNhatChonKy();
    capNhatRail();
    diChuyen('so-sanh', { ky: state.kyId });
  });
  $('#ss-voi').addEventListener('change', (e) => {
    state.soSanh.voi = Number(e.target.value);
    thayHash('so-sanh', { ky: state.kyId, voi: state.soSanh.voi });
    renderSoSanh(dich);
  });
  $('#loc-doi-nhom').addEventListener('click', (e) => {
    const b = e.target.closest('.fchip');
    if (!b) return;
    $$('#loc-doi-nhom .fchip').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    $('#bang-doi-nhom').innerHTML = dongDoiNhom(ss.doi_nhom, b.dataset.loc);
  });
}

function dongTongHop(nhan, truoc, nay, dinhDang, totKhiGiam = false) {
  return `<tr><td>${nhan}</td><td class="num">${dinhDang(truoc)}</td><td class="num">${dinhDang(nay)}</td>
    <td class="num">${deltaHtml(nay - truoc, '', totKhiGiam)}</td></tr>`;
}

function dongDoiNhom(ds, loc) {
  const locDs = loc ? ds.filter((d) => d.bien_dong === loc) : ds;
  if (!locDs.length) return `<tr><td colspan="9" class="faint" style="padding:22px 12px;text-align:center">Không có khách nào trong nhóm này.</td></tr>`;
  return locDs
    .map(
      (d) => `<tr>
      <td class="mono col-ma">${esc(d.ma)}</td>
      <td class="col-ten">${esc(d.ten)}</td>
      <td class="muted col-nv">${esc(d.nhan_vien || '—')}</td>
      <td class="muted col-nhom" title="${esc(d.nhom_truoc || '')}">${esc(d.nhom_truoc ? tenNgan(d.nhom_truoc) : '—')}</td>
      <td class="col-nhom" title="${esc(d.nhom_nay || '')}">${esc(d.nhom_nay ? tenNgan(d.nhom_nay) : '—')}</td>
      <td>${d.bien_dong === 'Thăng hạng'
        ? '<span class="badge pos">▲ Thăng hạng</span>'
        : '<span class="badge neg">▼ Tụt hạng</span>'}</td>
      <td class="num">${nf(d.r_truoc)} → ${nf(d.r_nay)}</td>
      <td class="num">${nf(d.f_truoc)} → ${nf(d.f_nay)}</td>
      <td class="num">${nf(d.m_truoc / 1e6, 1)} → ${nf(d.m_nay / 1e6, 1)}</td>
    </tr>`
    )
    .join('');
}

function veMaTran(ss) {
  const mt = ss.ma_tran;
  const maxO = Math.max(1, ...mt.o.flat());
  const coChiKyNay = ss.chung.chi_ky_nay.length > 0;
  const coChiKyTruoc = ss.chung.chi_ky_truoc.length > 0;

  const head = mt.cot.map((c) => `<th>${esc(c.ten)}</th>`).join('');
  const body = mt.hang
    .map((h, i) => {
      const o = mt.o[i]
        .map((v, j) => {
          const alpha = v === 0 ? 0 : 0.1 + (v / maxO) * 0.5;
          const bg = `rgba(20,84,78,${alpha.toFixed(2)})`;
          const mau = alpha > 0.32 ? '#fff' : 'var(--ink)';
          return `<td class="${i === j ? 'diag' : ''} ${v === 0 ? 'zero' : ''}" style="background:${bg};color:${mau}">${v}</td>`;
        })
        .join('');
      return `<tr><th class="rowhead">${esc(h.ten)}</th>${o}<td class="sum">${nf(mt.tong_hang[i])}</td></tr>`;
    })
    .join('');

  // dòng "chỉ có ở kỳ này"
  const phanBoChiNay = mt.cot.map((c) => ss.chung.chi_ky_nay.filter((x) => x.nhom === c.ten).length);
  const dongChiNay = coChiKyNay
    ? `<tr><th class="rowhead muted" style="font-weight:400;font-style:italic">Chỉ có ở kỳ này</th>
        ${phanBoChiNay.map((v) => `<td class="out">${v || '—'}</td>`).join('')}
        <td class="sum">${nf(ss.chung.so_chi_ky_nay)}</td></tr>`
    : '';

  const cotChiTruoc = coChiKyTruoc
    ? `<th class="muted" style="font-style:italic">Chỉ có ở kỳ trước</th>`
    : '';
  const oChiTruoc = mt.hang.map(
    (h) => `<td class="out">${ss.chung.chi_ky_truoc.filter((x) => x.nhom === h.ten).length || '—'}</td>`
  );

  const bodyFull = mt.hang
    .map((h, i) => {
      const o = mt.o[i]
        .map((v, j) => {
          const alpha = v === 0 ? 0 : 0.1 + (v / maxO) * 0.5;
          const bg = `rgba(20,84,78,${alpha.toFixed(2)})`;
          const mau = alpha > 0.32 ? '#fff' : 'var(--ink)';
          return `<td class="${i === j ? 'diag' : ''} ${v === 0 ? 'zero' : ''}" style="background:${bg};color:${mau}">${v}</td>`;
        })
        .join('');
      return `<tr><th class="rowhead">${esc(h.ten)}</th>${o}${coChiKyTruoc ? oChiTruoc[i] : ''}<td class="sum">${nf(mt.tong_hang[i])}</td></tr>`;
    })
    .join('');

  return `<table class="matrix">
    <thead><tr><th></th>${head}${cotChiTruoc}<th class="sum">Tổng kỳ trước</th></tr></thead>
    <tbody>${bodyFull}${dongChiNay}</tbody>
    <tfoot><tr><th class="rowhead muted" style="font-weight:400">Tổng kỳ này</th>
      ${mt.tong_cot.map((t) => `<td class="sum">${t}</td>`).join('')}
      ${coChiKyTruoc ? `<td class="sum">${nf(ss.chung.so_chi_ky_truoc)}</td>` : ''}
      <td class="sum">${nf(ss.chung.so_khach_chung)}</td></tr></tfoot>
  </table>`;
}

/* ==========================================================================
   MÀN 6 — TẢI DỮ LIỆU
   ========================================================================== */
async function renderTaiDuLieu(dich) {
  const homNay = await api('/danh-muc/ngay-hom-nay').catch(() => null);
  const goiY = homNay
    ? homNay.goi_y
    : { ngay_bat_dau: '', ngay_ket_thuc: '', ngay_phan_tich: '' };

  dich.dataset.daVe = '1';
  dich.innerHTML =
    pageHead(
      'h-tai-du-lieu',
      'Quản lý dữ liệu / Tải dữ liệu',
      'Tải file giao dịch của kỳ lên, xem trước kết quả làm sạch, rồi xác nhận để hệ thống tính RFM và phân nhóm bằng K-Means. Kết quả được lưu thành một kỳ riêng, không ghi đè kỳ cũ.',
      ''
    ) +
    `<div class="steps" id="buoc">
      <div class="step" data-buoc="1" data-state="now"><span class="dot">1</span> Chọn file &amp; khai báo kỳ</div>
      <div class="step" data-buoc="2"><span class="dot">2</span> Kiểm tra dữ liệu đã làm sạch</div>
      <div class="step" data-buoc="3"><span class="dot">3</span> Xác nhận &amp; lưu kết quả</div>
    </div>
    <div id="khung-tai-lieu"></div>`;

  veBuocTaiLieu(1);
  veFormTaiLieu(goiY);
}

function veBuocTaiLieu(buocDangO) {
  $$('#buoc .step').forEach((el) => {
    const so = Number(el.dataset.buoc);
    el.dataset.state = so < buocDangO ? 'done' : so === buocDangO ? 'now' : '';
  });
}

function veFormTaiLieu(goiY) {
  const khung = $('#khung-tai-lieu');
  const f = state.taiLieu.file;
  khung.innerHTML = `
    <div class="sheet">
      <div class="sheet-head"><h2>Bước 1 — Chọn file và khai báo kỳ</h2>
        <span class="hint">nhận .xlsx · .xls · .csv · tối đa 25 MB</span></div>
      <div class="sheet-body">
        <label class="drop" id="vung-tha" tabindex="0">
          <input type="file" id="chon-file" accept=".xlsx,.xls,.xlsm,.csv">
          <strong>Kéo file vào đây, hoặc bấm để chọn file</strong>
          <span>File giao dịch của một kỳ: mỗi dòng là một lô hàng đã hoàn tất.</span>
          <div class="file-name" id="ten-file">${f ? esc(f.name) + ' · ' + nf(f.size) + ' byte' : ''}</div>
        </label>

        <div class="form-grid" style="margin-top:18px">
          <label class="field"><span>Tên kỳ phân tích <span class="req">*</span></span>
            <input type="text" id="f-ten-ky" list="ds-ten-ky" placeholder="Ví dụ: Kỳ 09–11/2026" value="${esc(localStorage.getItem('rfm_ten_ky') || '')}">
            <datalist id="ds-ten-ky">${state.ky.map((k) => `<option value="${esc(k.ten)}"></option>`).join('')}</datalist>
            <div class="field-hint">Chọn một kỳ đã có để chạy lại thành phiên bản mới, hoặc gõ tên kỳ mới. Tên phải trùng cột “Kỳ báo cáo” trong file.</div>
          </label>
          <label class="field"><span>Số cụm K <span class="req">*</span></span>
            <select id="f-k">
              ${[2, 3, 4, 5, 6].map((k) => `<option value="${k}" ${k === 4 ? 'selected' : ''}>K = ${k}${k === 4 ? ' (mặc định của phương pháp)' : ''}</option>`).join('')}
            </select>
          </label>
          <label class="field"><span>Ngày bắt đầu kỳ <span class="req">*</span></span>
            <input type="date" id="f-bat-dau" value="${esc(goiY.ngay_bat_dau)}">
          </label>
          <label class="field"><span>Ngày kết thúc kỳ <span class="req">*</span></span>
            <input type="date" id="f-ket-thuc" value="${esc(goiY.ngay_ket_thuc)}">
          </label>
          <label class="field"><span>Ngày chốt RFM <span class="req">*</span></span>
            <input type="date" id="f-phan-tich" value="${esc(goiY.ngay_phan_tich)}">
            <div class="field-hint">R = số ngày từ ngày này lùi về lô hoàn thành gần nhất.</div>
          </label>
          <label class="field"><span>Ghi chú cho kỳ (không bắt buộc)</span>
            <input type="text" id="f-ghi-chu" placeholder="Ví dụ: số liệu chốt ngày 05/12, đã đối chiếu kế toán">
          </label>
        </div>

        <div class="alerts" id="loi-tai-lieu" style="margin:16px 0 0"></div>

        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:18px;align-items:center">
          <button class="btn" type="button" id="nut-kiem-tra">Kiểm tra dữ liệu</button>
          <a class="btn ghost" id="nut-tai-mau" href="#">Tải file Excel mẫu</a>
          <span class="count" id="trang-thai-tai-lieu"></span>
        </div>
      </div>
    </div>

    <details class="sheet" style="margin-top:18px">
      <summary style="padding:13px 18px;cursor:pointer;font-size:14px;font-weight:600">Quy định dữ liệu đầu vào — bấm để xem</summary>
      <div class="sheet-body tight table-wrap">
        <table>
          <thead><tr><th>Tên cột</th><th>Bắt buộc</th><th>Quy định</th></tr></thead>
          <tbody>
            ${[
              ['Mã khách hàng', 'Có', 'Khoá gộp khách. Không để trống, ví dụ KH001.'],
              ['Tên khách hàng', 'Có', 'Tên doanh nghiệp hiển thị trên web.'],
              ['Nhân viên phụ trách', 'Có', 'Dùng để lọc và phân công chăm sóc.'],
              ['Kỳ báo cáo', 'Có', 'Phải trùng tên kỳ đang chọn, ví dụ Kỳ 09–11/2026.'],
              ['Mã vận đơn', 'Có', 'Mỗi lô một mã. Trùng mã thì giữ dòng đầu tiên, các dòng sau bị loại và báo số lượng.'],
              ['Ngày hoàn thành', 'Có', 'Nhận yyyy-mm-dd hoặc dd/mm/yyyy. Nằm ngoài khoảng thời gian của kỳ thì bị loại.'],
              ['Nhóm dịch vụ', 'Có', 'Ví dụ Vận tải container nội địa, Kho bãi & Phân phối.'],
              ['Doanh thu thuần (VNĐ)', 'Có', 'Số nguyên đồng, chưa VAT. Không nhận số âm hoặc bằng 0.'],
              ['Trạng thái đơn', 'Có', 'Chỉ dòng “Hoàn tất” được tính.'],
              ['Ghi chú làm sạch dữ liệu', 'Không', 'Chỉ để ghi chú, hệ thống không dựa vào cột này để tính.'],
            ]
              .map(
                ([cot, bb, qd]) => `<tr><td><strong>${cot}</strong></td>
                <td>${bb === 'Có' ? '<span class="badge">Bắt buộc</span>' : '<span class="badge gray">Không bắt buộc</span>'}</td>
                <td class="muted">${qd}</td></tr>`
              )
              .join('')}
          </tbody>
        </table>
      </div>
      <div class="sheet-body" style="border-top:1px solid var(--line)">
        <div class="chart-note" style="margin:0">Hệ thống tự dò dòng tiêu đề nên vẫn chấp nhận file có vài dòng tiêu đề trang trí phía trên,
        và tự bỏ qua dòng “Tổng cộng” ở cuối bảng. Thứ tự cột không quan trọng, tên cột thì phải đúng.</div>
      </div>
    </details>`;

  // sự kiện
  const oFile = $('#chon-file');
  const vung = $('#vung-tha');
  const datFile = (file) => {
    state.taiLieu.file = file || null;
    $('#ten-file').textContent = file ? `${file.name} · ${nf(file.size)} byte` : '';
    $('#loi-tai-lieu').innerHTML = '';
  };
  oFile.addEventListener('change', (e) => datFile(e.target.files[0]));
  ['dragenter', 'dragover'].forEach((ev) =>
    vung.addEventListener(ev, (e) => {
      e.preventDefault();
      vung.classList.add('drag');
    })
  );
  ['dragleave', 'drop'].forEach((ev) =>
    vung.addEventListener(ev, (e) => {
      e.preventDefault();
      vung.classList.remove('drag');
    })
  );
  vung.addEventListener('drop', (e) => {
    const file = e.dataTransfer.files[0];
    if (file) datFile(file);
  });
  vung.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      oFile.click();
    }
  });
  $('#f-ten-ky').addEventListener('change', (e) => localStorage.setItem('rfm_ten_ky', e.target.value.trim()));
  $('#nut-tai-mau').addEventListener('click', (e) => {
    e.preventDefault();
    const p = new URLSearchParams();
    const ten = $('#f-ten-ky').value.trim();
    if (ten) p.set('ten_ky', ten);
    if ($('#f-bat-dau').value) p.set('ngay_bat_dau', $('#f-bat-dau').value);
    if ($('#f-ket-thuc').value) p.set('ngay_ket_thuc', $('#f-ket-thuc').value);
    window.location.href = '/api/mau-tai-lieu.xlsx?' + p.toString();
  });
  $('#nut-kiem-tra').addEventListener('click', () => kiemTraTaiLieu());
}

async function kiemTraTaiLieu() {
  const file = state.taiLieu.file;
  const loi = $('#loi-tai-lieu');
  const nut = $('#nut-kiem-tra');
  const tenKy = $('#f-ten-ky').value.trim();
  const batDau = $('#f-bat-dau').value;
  const ketThuc = $('#f-ket-thuc').value;
  const phanTich = $('#f-phan-tich').value;

  const vanDe = [];
  if (!file) vanDe.push('Chưa chọn file dữ liệu.');
  if (!tenKy) vanDe.push('Chưa đặt tên kỳ phân tích.');
  if (!batDau || !ketThuc || !phanTich) vanDe.push('Cần nhập đủ ba mốc ngày: bắt đầu, kết thúc, ngày chốt RFM.');
  if (batDau && ketThuc && batDau > ketThuc) vanDe.push('Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.');
  if (ketThuc && phanTich && phanTich < ketThuc) vanDe.push('Ngày chốt RFM phải bằng hoặc sau ngày kết thúc kỳ.');
  if (vanDe.length) {
    loi.innerHTML = alertBox('danger', 'Chưa tải được', '<ul>' + vanDe.map((v) => `<li>${esc(v)}</li>`).join('') + '</ul>');
    return;
  }

  nut.disabled = true;
  const trangThai = $('#trang-thai-tai-lieu');
  if (trangThai) trangThai.textContent = 'Đang đọc và kiểm tra file…';
  const fd = new FormData();
  fd.append('file', file);
  fd.append('ten_ky', tenKy);
  fd.append('ngay_bat_dau', batDau);
  fd.append('ngay_ket_thuc', ketThuc);
  fd.append('ngay_phan_tich', phanTich);
  fd.append('k', $('#f-k').value);
  fd.append('ghi_chu', $('#f-ghi-chu').value);
  try {
    const kq = await api('/tai-lieu/kiem-tra', { method: 'POST', body: fd });
    state.taiLieu.kiemTra = kq;
    veBuocTaiLieu(2);
    veKetQuaKiemTra(kq);
  } catch (e) {
    loi.innerHTML = alertBox('danger', 'Dữ liệu chưa hợp lệ', esc(e.message) + moTaLoiChiTiet(e.chiTiet));
    toast('Không thể kiểm tra file: ' + e.message, true);
  } finally {
    nut.disabled = false;
    if (trangThai && trangThai.isConnected) trangThai.textContent = '';
  }
}

function moTaLoiChiTiet(ct) {
  if (!ct) return '';
  if (ct.thieu_cot && ct.thieu_cot.length) {
    return `<ul>${ct.thieu_cot.map((c) => `<li>Thiếu cột: <strong>${esc(c)}</strong></li>`).join('')}</ul>`;
  }
  if (ct.ky_trong_file) {
    return `<ul><li>Kỳ trong file: ${ct.ky_trong_file.map(esc).join(', ')}</li><li>Kỳ đang chọn: ${esc(ct.ten_ky || '')}</li></ul>`;
  }
  if (ct.theo_ly_do) {
    return `<ul>${ct.theo_ly_do
      .filter((x) => x.so_dong)
      .map((x) => `<li>${esc(x.ly_do)}: ${nf(x.so_dong)} dòng</li>`)
      .join('')}</ul>`;
  }
  return '';
}

function veKetQuaKiemTra(kq) {
  const khung = $('#khung-tai-lieu');
  const ls = kq.lam_sach;
  const du = kq.du_kien;
  const bieu = du.nhom
    .map((n, i) => `<span class="badge" style="background:${mauNhom(i)}18;color:${mauNhom(i)}">
      ${esc(n.ten)} · ${n.so_kh}</span>`)
    .join(' ');

  khung.innerHTML = `
    <div class="sheet">
      <div class="sheet-head"><h2>Bước 2 — Kiểm tra dữ liệu đã làm sạch</h2>
        <span class="hint">${esc(kq.ten_file)} · ${nf(kq.dung_luong)} byte</span></div>
      <div class="sheet-body">
        <div class="tiles">
          <div class="tile"><div class="label">Dòng thô trong file</div><div class="value num">${nf(ls.tong_dong_tho)}</div>
            <div class="chart-note">đọc từ sheet “${esc(ls.sheet || '—')}”, dòng tiêu đề ${nf(ls.dong_tieu_de)}</div></div>
          <div class="tile"><div class="label">Dòng hợp lệ</div><div class="value num">${nf(ls.dong_hop_le)}</div>
            <div class="chart-note">sẽ dùng để tính RFM</div></div>
          <div class="tile ${ls.dong_bi_loai ? 'neg' : ''}"><div class="label">Dòng bị loại</div><div class="value num">${nf(ls.dong_bi_loai)}</div>
            <div class="chart-note">${ls.dong_bi_loai ? 'xem lý do bên dưới' : 'không có dòng lỗi'}</div></div>
          <div class="tile"><div class="label">Khách hàng phân cụm</div><div class="value num">${nf(du.so_khach)}</div>
            <div class="chart-note">${nf(du.so_lo)} lô · ${fmtTien(du.tong_doanh_thu)}</div></div>
        </div>

        <div class="alerts" style="margin:18px 0 0">
          ${kq.canh_bao_chung.map((c) => alertBox('warn', '', esc(c))).join('')}
        </div>
      </div>
    </div>

    <div class="grid-2">
      <div class="sheet">
        <div class="sheet-head"><h2>Vì sao dòng bị loại</h2><span class="hint">mỗi dòng chỉ tính ở lý do đầu tiên khớp</span></div>
        <div class="sheet-body tight table-wrap">
          <table><thead><tr><th>Lý do</th><th class="num">Số dòng</th><th class="num">Tỷ lệ</th></tr></thead>
            <tbody>${ls.theo_ly_do
              .map(
                (x) => `<tr><td>${esc(x.ly_do)}</td><td class="num">${nf(x.so_dong)}</td>
                <td class="num muted">${ls.tong_dong_tho ? fmtPct((x.so_dong / ls.tong_dong_tho) * 100) : '—'}</td></tr>`
              )
              .join('')}</tbody>
          </table>
        </div>
        <div class="chart-note" style="padding:0 18px 14px">
          ${nf(ls.so_dong_trang)} dòng trống và ${nf(ls.so_dong_tong_cong)} dòng tổng cộng đã được bỏ qua khi đọc file.
        </div>
      </div>

      <div class="sheet">
        <div class="sheet-head"><h2>Phân nhóm dự kiến với K = ${kq.k}</h2><span class="hint">chạy thử, chưa lưu</span></div>
        <div class="sheet-body">
          <div class="pill-list">${bieu}</div>
          <div class="hr"></div>
          <div class="detail-row"><span class="k">Tổng doanh thu thuần</span><span class="v">${fmtDong(du.tong_doanh_thu)}</span></div>
          <div class="detail-row"><span class="k">R trung bình</span><span class="v">${nf(du.r_tb, 2)} ngày</span></div>
          <div class="detail-row"><span class="k">F trung bình</span><span class="v">${nf(du.f_tb, 2)} lô</span></div>
          <div class="detail-row"><span class="k">M trung bình</span><span class="v">${fmtDong(du.m_tb)}</span></div>
          <div class="detail-row"><span class="k">Khách không phát sinh</span><span class="v">${nf(du.so_khach_khong_phat_sinh)} khách</span></div>
        </div>
      </div>
    </div>

    ${
      kq.xem_truoc_loai.length
        ? `<div class="sheet">
          <div class="sheet-head"><h2>Một số dòng bị loại</h2><span class="hint">${nf(ls.dong_bi_loai)} dòng · hiển thị ${kq.xem_truoc_loai.length} dòng đầu</span></div>
          <div class="sheet-body tight table-wrap">
            <table><thead><tr><th class="num">Dòng</th><th>Lý do</th><th>Mã KH</th><th>Mã vận đơn</th><th>Chi tiết</th></tr></thead>
              <tbody>${kq.xem_truoc_loai
                .map(
                  (d) => `<tr><td class="num">${nf(d.dong_so)}</td><td>${esc(d.ly_do)}</td>
                  <td class="mono">${esc(d.ma_khach || '—')}</td><td class="mono">${esc(d.ma_van_don || '—')}</td>
                  <td class="muted">${esc(d.chi_tiet || '')}</td></tr>`
                )
                .join('')}</tbody></table>
          </div>
        </div>`
        : ''
    }

    <div class="sheet">
      <div class="sheet-head"><h2>Một số dòng hợp lệ đã đọc</h2><span class="hint">${nf(ls.dong_hop_le)} dòng · hiển thị ${kq.xem_truoc_dong.length} dòng đầu</span></div>
      <div class="sheet-body tight table-wrap">
        <table><thead><tr><th class="num">Dòng</th><th>Mã KH</th><th>Khách hàng</th><th>Nhân viên</th>
          <th>Mã vận đơn</th><th>Ngày hoàn thành</th><th class="num">Doanh thu</th></tr></thead>
          <tbody>${kq.xem_truoc_dong
            .map(
              (d) => `<tr><td class="num">${nf(d.dong_so)}</td><td class="mono">${esc(d.ma_khach)}</td>
              <td>${esc(d.ten_khach)}</td><td class="muted">${esc(d.nhan_vien || '—')}</td>
              <td class="mono">${esc(d.ma_van_don)}</td><td>${fmtNgay(d.ngay)}</td>
              <td class="num">${fmtDong(d.doanh_thu)}</td></tr>`
            )
            .join('')}</tbody></table>
      </div>
    </div>

    <div class="sheet">
      <div class="sheet-head"><h2>Bước 3 — Xác nhận lưu kết quả</h2>
        <span class="hint">kỳ “${esc(kq.ten_ky)}” · ${fmtNgay(kq.ngay_bat_dau)} – ${fmtNgay(kq.ngay_ket_thuc)} · chốt ${fmtNgay(kq.ngay_phan_tich)}</span></div>
      <div class="sheet-body">
        ${
          kq.phien_ban_hien_co.length
            ? `<div class="alert warn" style="margin-bottom:14px"><span class="tag">Đã có</span><div>
              <strong>Kỳ “${esc(kq.ten_ky)}” đã có ${kq.phien_ban_hien_co.length} phiên bản.</strong>
              Kết quả cũ không bị ghi đè trừ khi bạn chọn thay thế.
              <ul>${kq.phien_ban_hien_co
                .map((p) => `<li>v${p.phien_ban} · lưu ${esc(fmtLuc(p.tao_luc))} · ${nf(p.so_khach)} khách · ${fmtTien(p.tong_doanh_thu)}</li>`)
                .join('')}</ul>
            </div></div>`
            : ''
        }
        <div class="choices" id="che-do-luu">
          <label class="choice">
            <input type="radio" name="che-do" value="phien_ban_moi" checked>
            <div><div class="t">Tạo phiên bản mới${kq.phien_ban_hien_co.length ? ` (v${kq.phien_ban_hien_co[kq.phien_ban_hien_co.length - 1].phien_ban + 1})` : ''}</div>
              <div class="d">Giữ nguyên kết quả cũ, thêm một bản ghi mới cho kỳ này. Cách này an toàn khi bạn chạy lại để đối chiếu.</div></div>
          </label>
          ${
            kq.phien_ban_hien_co.length
              ? `<label class="choice">
                  <input type="radio" name="che-do" value="thay_the">
                  <div><div class="t">Thay thế phiên bản mới nhất (v${kq.phien_ban_hien_co[kq.phien_ban_hien_co.length - 1].phien_ban})</div>
                    <div class="d">Xoá bản ghi mới nhất của kỳ này rồi ghi lại kết quả vừa tính. Chỉ chọn khi chắc chắn bản cũ bị sai.</div></div>
                </label>`
              : ''
          }
        </div>

        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:18px;align-items:center">
          <button class="btn" type="button" id="nut-xac-nhan">Xác nhận phân tích &amp; lưu kỳ</button>
          <button class="btn ghost" type="button" id="nut-quay-lai">Quay lại sửa khai báo</button>
          <span class="count" id="trang-thai-luu"></span>
        </div>
      </div>
    </div>`;

  $('#nut-quay-lai').addEventListener('click', async () => {
    veBuocTaiLieu(1);
    const homNay = await api('/danh-muc/ngay-hom-nay').catch(() => null);
    veFormTaiLieu(homNay ? homNay.goi_y : { ngay_bat_dau: '', ngay_ket_thuc: '', ngay_phan_tich: '' });
    $('#f-ten-ky').value = kq.ten_ky;
    $('#f-bat-dau').value = kq.ngay_bat_dau;
    $('#f-ket-thuc').value = kq.ngay_ket_thuc;
    $('#f-phan-tich').value = kq.ngay_phan_tich;
    $('#f-k').value = String(kq.k);
  });

  $('#nut-xac-nhan').addEventListener('click', async () => {
    const nut = $('#nut-xac-nhan');
    const cheDo = ($('input[name="che-do"]:checked') || {}).value || 'phien_ban_moi';
    nut.disabled = true;
    nut.textContent = 'Đang phân tích…';
    $('#trang-thai-luu').textContent = 'Đang chạy K-Means và lưu kết quả…';
    try {
      const kqLuu = await api('/tai-lieu/xac-nhan', { json: { token: kq.token, che_do: cheDo } });
      state.taiLieu = { file: null, kiemTra: null };
      await taiDanhSachKy();
      state.kyId = kqLuu.ky.id;
      capNhatChonKy();
      capNhatRail();
      veBuocTaiLieu(4);
      $('#khung-tai-lieu').innerHTML = `
        <div class="sheet">
          <div class="sheet-head"><h2>Đã lưu kết quả kỳ ${esc(kqLuu.ky.ten)}</h2>
            <span class="hint">phiên bản v${kqLuu.ky.phien_ban} · lưu lúc ${esc(fmtLuc(kqLuu.ky.tao_luc))}</span></div>
          <div class="sheet-body">
            ${alertBox('ok', 'Phân tích hoàn tất', `Đã phân ${nf(kqLuu.tong_hop.so_khach)} khách vào ${kqLuu.nhom.length} nhóm, tổng doanh thu ${fmtDong(
              kqLuu.tong_hop.tong_doanh_thu
            )}. Kết quả đã được lưu độc lập với các kỳ khác.`)}
            <div class="tiles" style="margin:16px 0 0">
              <div class="tile"><div class="label">Khách hàng</div><div class="value num">${nf(kqLuu.tong_hop.so_khach)}</div></div>
              <div class="tile"><div class="label">Lô hàng</div><div class="value num">${nf(kqLuu.tong_hop.so_lo)}</div></div>
              <div class="tile"><div class="label">Doanh thu</div><div class="value num" style="font-size:20px">${fmtTien(kqLuu.tong_hop.tong_doanh_thu)}</div></div>
              <div class="tile"><div class="label">Số nhóm</div><div class="value num">${kqLuu.nhom.length}</div></div>
            </div>
            <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:18px">
              <a class="btn" href="#/tong-quan?ky=${kqLuu.ky.id}">Xem tổng quan kỳ</a>
              <a class="btn ghost" href="#/so-sanh?ky=${kqLuu.ky.id}">So sánh với kỳ khác</a>
              <a class="btn ghost" href="/api/ky/${kqLuu.ky.id}/export.xlsx">Tải Excel kết quả</a>
              <button class="btn ghost" type="button" id="tai-tiep">Tải dữ liệu kỳ khác</button>
            </div>
          </div>
        </div>`;
      $('#tai-tiep').addEventListener('click', () => {
        renderTaiDuLieu($('#view-tai-du-lieu'));
      });
      toast('Đã lưu kết quả kỳ ' + kqLuu.ky.ten);
    } catch (e) {
      nut.disabled = false;
      nut.textContent = 'Xác nhận phân tích & lưu kỳ';
      $('#trang-thai-luu').textContent = '';
      $('#khung-tai-lieu').insertAdjacentHTML('afterbegin', alertBox('danger', 'Không lưu được', esc(e.message)));
      toast('Lưu thất bại: ' + e.message, true);
    }
  });
}

/* ==========================================================================
   MÀN 7 — LƯU TRỮ & LỊCH SỬ
   ========================================================================== */
async function renderLuuTru(dich) {
  await taiDanhSachKy();
  const ds = state.ky;
  dich.dataset.daVe = '1';

  dich.innerHTML =
    pageHead(
      'h-luu-tru',
      'Lưu trữ & lịch sử phân tích',
      'Mỗi kỳ được lưu thành một bản ghi riêng kèm file gốc, kết quả làm sạch, chỉ số RFM và kết quả phân nhóm. Chạy lại một kỳ sẽ tạo phiên bản mới chứ không ghi đè.',
      `<a class="btn" href="#/tai-du-lieu">Tải dữ liệu kỳ mới</a>`
    ) +
    (ds.length
      ? `<div class="sheet">
          <div class="sheet-head"><h2>Các kỳ đã lưu</h2><span class="hint">${nf(ds.length)} bản ghi · mới nhất ở trên</span></div>
          <div class="sheet-body tight table-wrap">
            <table>
              <thead><tr>
                <th>Kỳ</th><th>Khoảng thời gian</th><th class="num">K</th>
                <th class="num">Khách</th><th class="num">Lô</th><th class="num">Doanh thu</th>
                <th>File nguồn</th><th>Lưu lúc</th><th></th>
              </tr></thead>
              <tbody>${ds
                .map(
                  (k) => `<tr>
                  <td><strong>${esc(k.ten)}</strong> <span class="badge ${k.phien_ban > 1 ? 'warn' : 'gray'}">v${k.phien_ban}</span>
                    ${k.ghi_chu ? `<div class="chart-note note-clamp" style="margin:2px 0 0" title="${esc(k.ghi_chu)}">${esc(k.ghi_chu)}</div>` : ''}</td>
                  <td class="nowrap">${fmtNgayNgan(k.ngay_bat_dau)} – ${fmtNgay(k.ngay_ket_thuc)}<div class="chart-note" style="margin:0">chốt ${fmtNgay(k.ngay_phan_tich)}</div></td>
                  <td class="num">${k.k}</td>
                  <td class="num">${nf(k.so_khach)}</td>
                  <td class="num">${nf(k.so_lo)}</td>
                  <td class="num">${fmtTien(k.tong_doanh_thu)}</td>
                  <td class="muted" style="max-width:220px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(k.file_nguon || '—')}</td>
                  <td class="muted nowrap">${fmtLuc(k.tao_luc)}</td>
                  <td class="nowrap" style="text-align:right">
                    <button class="btn ghost sm" data-xem="${k.id}">Xem</button>
                    <a class="btn ghost sm" href="/api/ky/${k.id}/export.xlsx">Excel</a>
                    ${k.co_file_goc ? `<a class="btn ghost sm" href="/api/ky/${k.id}/file-goc">File gốc</a>` : ''}
                    <button class="btn ghost sm" data-so-sanh="${k.id}">So sánh</button>
                    <button class="btn ghost danger sm" data-xoa="${k.id}">Xoá</button>
                  </td>
                </tr>`
                )
                .join('')}</tbody>
            </table>
          </div>
        </div>

        <div class="sheet">
          <div class="sheet-head"><h2>Quy tắc lưu trữ</h2></div>
          <div class="sheet-body">
            <ul class="checklist">
              <li><span class="tick">✓</span><div><strong>Mỗi kỳ một bản ghi riêng.</strong> Số liệu của kỳ này không phụ thuộc kỳ khác; so sánh chỉ đọc lại hai bản ghi đã lưu.</div></li>
              <li><span class="tick">✓</span><div><strong>Không ghi đè âm thầm.</strong> Chạy lại cùng tên kỳ sẽ tạo phiên bản v2, v3…; muốn thay bản mới nhất phải chọn rõ ở bước xác nhận.</div></li>
              <li><span class="tick">✓</span><div><strong>Lưu kèm file gốc.</strong> File dữ liệu bạn nộp được giữ nguyên trong thư mục <span class="kbd">data/uploads</span> để tải lại và đối chiếu.</div></li>
              <li><span class="tick">✓</span><div><strong>Xuất lại được.</strong> Mỗi kỳ xuất được một workbook gồm tổng quan, RFM từng khách, bảng làm sạch, bảng chọn K và danh sách khách không phát sinh.</div></li>
            </ul>
          </div>
        </div>`
      : `<div class="empty">
          <h2>Chưa có kỳ nào được lưu</h2>
          <p>Sau khi bạn xác nhận phân tích, kết quả sẽ xuất hiện ở đây kèm file gốc và nút tải Excel.</p>
          <a class="btn" href="#/tai-du-lieu">Tải dữ liệu</a>
        </div>`);

  $$('[data-xem]').forEach((b) =>
    b.addEventListener('click', () => {
      state.kyId = Number(b.dataset.xem);
      capNhatChonKy();
      capNhatRail();
      diChuyen('tong-quan', { ky: state.kyId });
    })
  );
  $$('[data-so-sanh]').forEach((b) =>
    b.addEventListener('click', () => {
      state.kyId = Number(b.dataset.soSanh);
      state.soSanh.voi = null;
      capNhatChonKy();
      capNhatRail();
      diChuyen('so-sanh', { ky: state.kyId });
    })
  );
  $$('[data-xoa]').forEach((b) =>
    b.addEventListener('click', async () => {
      const id = Number(b.dataset.xoa);
      const ky = state.ky.find((k) => k.id === id);
      if (!ky) return;
      const dongY = await hoiDap(
        'Xoá kỳ đã lưu?',
        `Bản ghi “${ky.nhan}” (${fmtNgay(ky.ngay_bat_dau)} – ${fmtNgay(ky.ngay_ket_thuc)}) cùng toàn bộ chỉ số RFM và file gốc đã lưu sẽ bị xoá. Thao tác này không thể hoàn tác.`,
        'Xoá kỳ'
      );
      if (!dongY) return;
      try {
        await api(`/ky/${id}`, { method: 'DELETE' });
        if (state.kyId === id) state.kyId = null;
        await taiDanhSachKy();
        toast('Đã xoá kỳ ' + ky.nhan);
        renderLuuTru(dich);
      } catch (e) {
        toast('Không xoá được: ' + e.message, true);
      }
    })
  );
}

function hoiDap(tieuDe, noiDung, nhanNut = 'Đồng ý') {
  return new Promise((resolve) => {
    const dlg = $('#hoi-dap');
    $('#hoi-dap-title').textContent = tieuDe;
    $('#hoi-dap-body').innerHTML = noiDung;
    const nutDongY = $('[data-dlg="dong-y"]');
    nutDongY.textContent = nhanNut;
    const ketThuc = (kq) => {
      dlg.close();
      dlg.removeEventListener('close', onClose);
      nutDongY.removeEventListener('click', onYes);
      $('[data-dlg="huy"]').removeEventListener('click', onNo);
      resolve(kq);
    };
    const onYes = () => ketThuc(true);
    const onNo = () => ketThuc(false);
    const onClose = () => ketThuc(false);
    nutDongY.addEventListener('click', onYes);
    $('[data-dlg="huy"]').addEventListener('click', onNo);
    dlg.addEventListener('close', onClose);
    dlg.showModal();
  });
}

/* ==========================================================================
   KHỞI ĐỘNG
   ========================================================================== */
function ganSuKien() {
  $$('.rail nav button').forEach((b) =>
    b.addEventListener('click', () => {
      if (b.dataset.view === 'so-sanh') state.soSanh.voi = null;
      diChuyen(b.dataset.view, state.kyId ? { ky: state.kyId } : {});
    })
  );
  $('#ky-select').addEventListener('change', (e) => {
    state.kyId = Number(e.target.value) || null;
    state.soSanh.voi = null;
    state.khachHang.trang = 1;
    state.khachHang.nhom = '';
    capNhatRail();
    diChuyen(state.view, state.kyId ? { ky: state.kyId } : {});
  });
  window.addEventListener('hashchange', dieuHuong);
}

(async function khoiDong() {
  try {
    await taiDanhSachKy();
  } catch (e) {
    $('#alerts').innerHTML = alertBox('danger', 'Không kết nối được máy chủ', esc(e.message));
  }
  ganSuKien();
  await dieuHuong();
})();
