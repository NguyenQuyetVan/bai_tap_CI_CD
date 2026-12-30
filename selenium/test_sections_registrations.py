"""BÀI 3 - PHẦN 2: Kiểm thử tự động TÌM KIẾM, ĐĂNG KÝ & HỦY LỚP HỌC PHẦN (/sections, /registrations, /billing).

Truy vết yêu cầu: CS01 -> CS03 và RG01 -> RG07 trong SRS_BAI_3_HO_SO_VA_HOC_PHAN.docx
Kỹ thuật: Phân vùng tương đương (EP), Giá trị biên (BVA: sĩ số max-1 = 1/2, max = 2/2; tín chỉ > 30),
          Chuyển đổi trạng thái (Chưa ĐK -> Đã ĐK active -> Đã hủy cancelled -> Hủy lần 2),
          Bảng quyết định & Đoán lỗi (gửi request vượt khóa giao diện khi lớp đầy).
"""
import re
import subprocess

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from conftest import (
    BASE_URL,
    PASSWORD,
    PROJECT_ROOT,
    login,
    mark_before_submit,
    run_single_case_menu,
    safe_click,
    wait_after_submit,
)


DEFAULT_PW_HASH = "$2y$12$bx6RYQIdswQC7Jr5YUbHDO2Esyfldf0YIXyChN5ZmCyA56wggXLYi"
MYSQL_EXE = r"C:\xampp\mysql\bin\mysql.exe"


def reset_sections_and_registrations_state():
    """Khôi phục siêu tốc (<0.05s) dữ liệu gốc của sv001..sv006, bảng registrations, course_sections, terms và invoices."""
    sql = f"""
    SET FOREIGN_KEY_CHECKS = 0;
    UPDATE users SET email = CONCAT(username, '@stl.test'), password = '{DEFAULT_PW_HASH}', failed_login_count = 0, locked_until = NULL WHERE id IN (1,2,3,4,5,6,9);
    UPDATE students SET email = 'sv001@stl.test', phone = '0991234567', address = 'Thành phố Hồ Chí Minh', credit_balance = 0 WHERE id = 1;
    DELETE FROM registrations WHERE id > 18;
    UPDATE registrations SET status = 'active', cancelled_at = NULL WHERE id <= 18;
    DELETE FROM course_sections WHERE id > 9;
    DELETE FROM terms WHERE id > 1;
    UPDATE terms SET open_at = '2026-10-01 00:00:00', close_at = '2027-02-01 00:00:00', cancel_deadline = '2027-01-15 00:00:00', is_active = 1 WHERE id = 1;
    UPDATE invoices SET base_amount = 6750000, credit_balance = 0, total_amount = 6750000, status = 'unpaid' WHERE student_id = 1 AND term_id = 1;
    UPDATE invoices SET base_amount = 7200000, credit_balance = 100000, total_amount = 7100000, status = 'unpaid' WHERE student_id = 2 AND term_id = 1;
    UPDATE invoices SET base_amount = 6750000, credit_balance = 0, total_amount = 6750000, status = 'unpaid' WHERE student_id = 3 AND term_id = 1;
    UPDATE invoices SET base_amount = 8100000, credit_balance = 0, total_amount = 8100000, status = 'unpaid' WHERE student_id = 4 AND term_id = 1;
    UPDATE invoices SET base_amount = 5400000, credit_balance = 0, total_amount = 5400000, status = 'unpaid' WHERE student_id = 5 AND term_id = 1;
    UPDATE invoices SET base_amount = 1350000, credit_balance = 0, total_amount = 1350000, status = 'unpaid' WHERE student_id = 6 AND term_id = 1;
    UPDATE invoices SET base_amount = 0, credit_balance = 0, total_amount = 0, status = 'paid' WHERE student_id = 7 AND term_id = 1;
    SET FOREIGN_KEY_CHECKS = 1;
    """
    subprocess.run(
        [MYSQL_EXE, "-u", "root", "--default-character-set=utf8mb4", "software_testing_lab_selenium", "-e", sql],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=10,
        check=False,
    )


@pytest.fixture(autouse=True)
def clean_registration_db():
    reset_sections_and_registrations_state()
    yield
    reset_sections_and_registrations_state()


def create_non_open_sections_for_test() -> tuple[int, int]:
    """Tạo tạm 1 lớp chưa công bố (draft) và 1 lớp thuộc học kỳ cũ không hoạt động, trả về (draft_id, old_term_sec_id)."""
    php_code = (
        "require 'vendor/autoload.php';"
        "$app = require 'bootstrap/app.php';"
        "$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();"
        "$draft = App\\Models\\CourseSection::create(["
        "  'section_code' => 'DRAFT-99', 'course_id' => 7, 'term_id' => 1, 'capacity' => 30,"
        "  'weekday' => 3, 'start_time' => '15:00:00', 'end_time' => '17:00:00', 'room' => 'D01', 'status' => 'draft'"
        "]);"
        "$oldTerm = App\\Models\\Term::create(["
        "  'code' => 'HK2-2025', 'name' => 'Học kỳ cũ 2025', 'open_at' => '2025-01-01 00:00:00',"
        "  'close_at' => '2025-05-01 00:00:00', 'cancel_deadline' => '2025-04-01 00:00:00', 'is_active' => false"
        "]);"
        "$oldSec = App\\Models\\CourseSection::create(["
        "  'section_code' => 'OLD-99', 'course_id' => 7, 'term_id' => $oldTerm->id, 'capacity' => 30,"
        "  'weekday' => 4, 'start_time' => '15:00:00', 'end_time' => '17:00:00', 'room' => 'O01', 'status' => 'published'"
        "]);"
        "echo $draft->id . ',' . $oldSec->id;"
    )
    out = subprocess.check_output(["php", "-r", php_code], cwd=str(PROJECT_ROOT), text=True, timeout=10).strip()
    d_id, o_id = out.split(",")
    return int(d_id), int(o_id)


def find_section_row(drv, section_code: str):
    """Tìm dòng <tr> của một mã lớp trên trang /sections hoặc /registrations."""
    for row in drv.find_elements(By.CSS_SELECTOR, "table tbody tr"):
        codes = row.find_elements(By.CSS_SELECTOR, ".course-code")
        if codes and codes[0].text.strip() == section_code:
            return row
    return None


def get_invoice_total_vnd(drv) -> int:
    """Đọc tổng tiền phải trả trên trang /billing (ví dụ '6.750.000 VND' -> 6750000)."""
    drv.get(f"{BASE_URL}/billing")
    raw = drv.find_element(By.CSS_SELECTOR, ".invoice-total strong").text
    digits = re.sub(r"[^\d]", "", raw)
    return int(digits) if digits else 0


def post_from_browser(drv, action_path: str, method: str = "POST", extra_fields: dict | None = None):
    """Gửi form POST/DELETE trực tiếp từ phiên trình duyệt hiện tại (kiểm chứng hậu kiểm trên máy chủ)."""
    fields = dict(extra_fields or {})
    if method != "POST":
        fields["_method"] = method
    mark_before_submit(drv)
    drv.execute_script(
        "const token = document.querySelector('meta[name=\"csrf-token\"]').content;"
        "const f = document.createElement('form'); f.method = 'POST'; f.action = arguments[0];"
        "const t = document.createElement('input'); t.type = 'hidden'; t.name = '_token'; t.value = token; f.appendChild(t);"
        "for (const [k, v] of Object.entries(arguments[1])) {"
        "  const i = document.createElement('input'); i.type = 'hidden'; i.name = k; i.value = v; f.appendChild(i);"
        "}"
        "document.body.appendChild(f); f.submit();",
        action_path,
        fields,
    )
    wait_after_submit(drv)


# ================================================================ CS01, CS02, CS03: Tìm kiếm & Hiển thị lớp học phần (/sections)
def test_TC_RG_01_chua_dang_nhap_bi_chan_vao_sections_va_registrations(driver):
    """Mục 3 & 4: Chưa đăng nhập không truy cập được /sections và /registrations."""
    driver.get(f"{BASE_URL}/sections")
    assert "/login" in driver.current_url
    driver.get(f"{BASE_URL}/registrations")
    assert "/login" in driver.current_url


def test_TC_RG_02_chi_liet_ke_lop_da_cong_bo_cua_hoc_ky_dang_hoat_dong(driver):
    """CS01: Tạo lớp draft và lớp thuộc học kỳ cũ -> trang /sections chỉ hiện lớp published của học kỳ đang hoạt động."""
    create_non_open_sections_for_test()
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/sections")
    assert find_section_row(driver, "HP101") is not None
    assert find_section_row(driver, "DRAFT-99") is None
    assert find_section_row(driver, "OLD-99") is None


def test_TC_RG_03_hien_thi_ten_hoc_ky_mot_lan_va_du_thong_tin_lop_si_so_hieu_luc(driver):
    """CS01: Tên học kỳ hiển thị đúng 1 lần tại tiêu đề; mỗi lớp hiện đủ mã lớp, mã/tên môn, lịch, tín chỉ, sĩ số, trạng thái."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/sections")
    main_text = driver.find_element(By.TAG_NAME, "main").text
    assert main_text.count("Học kỳ 1 năm học 2026–2027") == 1

    row = find_section_row(driver, "HP101")
    assert row is not None
    row_text = row.text
    for expected in ("HP101", "Kiểm thử phần mềm", "Thứ 3", "08:00–10:00", "3", "1/2", "Còn chỗ"):
        assert expected in row_text


def test_TC_RG_04_tim_kiem_theo_ma_lop_BG104_01(driver):
    """CS02: Tìm theo mã lớp 'BG104-01' -> chỉ trả về đúng lớp phù hợp."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/sections")
    q_box = driver.find_element(By.NAME, "q")
    q_box.clear()
    q_box.send_keys("BG104-01")
    mark_before_submit(driver)
    safe_click(driver, driver.find_element(By.CSS_SELECTOR, ".search-form button[type='submit']"))
    wait_after_submit(driver)

    codes = [el.text.strip() for el in driver.find_elements(By.CSS_SELECTOR, "table tbody .course-code")]
    assert codes == ["BG104-01"]


def test_TC_RG_05_tim_kiem_theo_ma_mon_va_ten_mon(driver):
    """CS02: Tìm theo mã môn ('HP201') và theo tên môn ('hiệu năng') đều chỉ trả về lớp khớp."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/sections?q=HP201")
    codes = [el.text.strip() for el in driver.find_elements(By.CSS_SELECTOR, "table tbody .course-code")]
    assert codes == ["HP201"]

    driver.get(f"{BASE_URL}/sections?q=hiệu năng")
    codes = [el.text.strip() for el in driver.find_elements(By.CSS_SELECTOR, "table tbody .course-code")]
    assert codes == ["HP301"]


def test_TC_RG_06_tim_tu_khoa_khong_khop_va_bam_xoa_loc_ve_danh_sach_ban_dau(driver):
    """CS02: Từ khóa không khớp hiện danh sách rỗng; bấm 'Xóa lọc' khôi phục toàn bộ 9 lớp ban đầu."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/sections")
    initial_count = len(driver.find_elements(By.CSS_SELECTOR, "table tbody .course-code"))

    driver.get(f"{BASE_URL}/sections?q=KHONG_TON_TAI_XYZ")
    assert len(driver.find_elements(By.CSS_SELECTOR, "table tbody .course-code")) == 0

    mark_before_submit(driver)
    safe_click(driver, driver.find_element(By.LINK_TEXT, "Xóa lọc"))
    wait_after_submit(driver)
    assert len(driver.find_elements(By.CSS_SELECTOR, "table tbody .course-code")) == initial_count


def test_TC_RG_07_lop_da_day_hien_thi_da_day_va_khoa_nut_dang_ky_tren_giao_dien(driver):
    """CS03: Lớp HP102 đạt sĩ số tối đa (2/2) -> hiển thị 'Đã đầy' và nút Đăng ký bị disabled."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/sections")
    row = find_section_row(driver, "HP102")
    assert row is not None
    assert "2/2" in row.text and "Đã đầy" in row.text
    btn = row.find_element(By.CSS_SELECTOR, "button[type='submit']")
    assert btn.get_attribute("disabled") is not None


# ================================================================ RG01, RG02, RG03, RG07: Kiểm tra từ chối từ máy chủ
def test_TC_RG_08_tu_choi_dang_ky_lop_chua_cong_bo_hoac_hoc_ky_khong_hoat_dong(driver):
    """RG01 & RG07: Gửi yêu cầu đăng ký cho lớp draft hoặc lớp học kỳ cũ -> server từ chối kèm thông báo nguyên nhân."""
    draft_id, old_sec_id = create_non_open_sections_for_test()
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/sections")

    post_from_browser(driver, f"/sections/{draft_id}/register")
    err1 = driver.find_element(By.CSS_SELECTOR, "main .alert.alert-danger").text
    assert "REG_NOT_PUBLISHED" in err1 or "chưa được công bố" in err1

    post_from_browser(driver, f"/sections/{old_sec_id}/register")
    err2 = driver.find_element(By.CSS_SELECTOR, "main .alert.alert-danger").text
    assert "REG_TERM_INACTIVE" in err2 or "không phải học kỳ" in err2


def test_TC_RG_09_may_chu_phai_tu_choi_khi_lop_da_day_du_yeu_cau_van_gui_tu_trinh_duyet(driver):
    """RG02: Lớp HP102 đã đầy (2/2), gỡ disabled gửi yêu cầu từ trình duyệt -> Server phải từ chối, không tăng sĩ số/hóa đơn!"""
    login(driver, "sv001", PASSWORD)
    invoice_before = get_invoice_total_vnd(driver)

    driver.get(f"{BASE_URL}/sections")
    row = find_section_row(driver, "HP102")
    btn = row.find_element(By.CSS_SELECTOR, "button[type='submit']")
    driver.execute_script("arguments[0].removeAttribute('disabled');", btn)
    mark_before_submit(driver)
    safe_click(driver, btn)
    wait_after_submit(driver)

    has_err = len(driver.find_elements(By.CSS_SELECTOR, "main .alert.alert-danger")) > 0
    row_after = find_section_row(driver, "HP102")
    still_2_of_2 = "2/2" in row_after.text
    invoice_after = get_invoice_total_vnd(driver)

    assert has_err and still_2_of_2 and invoice_after == invoice_before, (
        f"LỖI PHÁT HIỆN (RG02): Lớp HP102 đã đầy (2/2), nhưng khi gửi yêu cầu từ trình duyệt thì Server KHÔNG từ chối "
        f"mà vẫn tạo bản ghi đăng ký, làm sĩ số vọt lên vượt trần và tăng hóa đơn từ {invoice_before:,} lên {invoice_after:,} VND!"
    )


def test_TC_RG_10_chan_dang_ky_lap_lai_cung_mot_lop_khong_tang_si_so_va_hoa_don(driver):
    """RG03 & RG07: SV001 đã có đăng ký hiệu lực cho BG101-01 (id=1), gửi lặp lại bị từ chối, sĩ số & hóa đơn giữ nguyên."""
    login(driver, "sv001", PASSWORD)
    invoice_before = get_invoice_total_vnd(driver)
    driver.get(f"{BASE_URL}/sections")
    cap_before = find_section_row(driver, "BG101-01").text

    post_from_browser(driver, "/sections/1/register")
    err = driver.find_element(By.CSS_SELECTOR, "main .alert.alert-danger").text
    assert "REG_DUPLICATE" in err or "đã đăng ký" in err
    assert find_section_row(driver, "BG101-01").text == cap_before
    assert get_invoice_total_vnd(driver) == invoice_before


def test_TC_RG_11_tu_choi_dang_ky_khi_trung_lich_hoc_kem_thong_bao_nguyen_nhan(driver):
    """RG07: SV001 đã học Thứ 2 (08:00–10:00), đăng ký HP301 (Thứ 2, 09:00–11:00) bị từ chối nêu rõ trùng lịch."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/sections")
    row = find_section_row(driver, "HP301")
    mark_before_submit(driver)
    safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    wait_after_submit(driver)

    err = driver.find_element(By.CSS_SELECTOR, "main .alert.alert-danger").text
    assert "REG_SCHEDULE_CONFLICT" in err or "trùng" in err.lower()


def test_TC_RG_12_tu_choi_dang_ky_khi_chua_dat_hoc_phan_tien_quyet(driver):
    """RG07: SV003 trượt môn tiên quyết PRE101, bấm đăng ký HP201 bị từ chối nêu rõ thiếu tiên quyết."""
    login(driver, "sv003", PASSWORD)
    driver.get(f"{BASE_URL}/sections")
    row = find_section_row(driver, "HP201")
    mark_before_submit(driver)
    safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    wait_after_submit(driver)

    err = driver.find_element(By.CSS_SELECTOR, "main .alert.alert-danger").text
    assert "REG_PREREQUISITE" in err or "tiên quyết" in err.lower()


def test_TC_RG_13_tu_choi_dang_ky_khi_vuot_gioi_han_30_tin_chi(driver):
    """RG07 (BVA > 30 TC): SV004 đang có 18 TC -> đăng ký thêm lên 28 TC hợp lệ -> thêm 3 TC nữa (31 TC) bị chặn."""
    login(driver, "sv004", PASSWORD)
    for code in ("BG103-01", "BG104-01", "HP101"):  # +3 +4 +3 = +10 -> 28 TC
        driver.get(f"{BASE_URL}/sections")
        row = find_section_row(driver, code)
        mark_before_submit(driver)
        safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
        wait_after_submit(driver)
        assert len(driver.find_elements(By.CSS_SELECTOR, "main .alert.alert-success")) > 0

    # Đang 28 TC, đăng ký tiếp HP201 (3 TC -> 31 TC > 30) phải bị từ chối
    driver.get(f"{BASE_URL}/sections")
    row = find_section_row(driver, "HP201")
    mark_before_submit(driver)
    safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    wait_after_submit(driver)

    err = driver.find_element(By.CSS_SELECTOR, "main .alert.alert-danger").text
    assert "REG_CREDIT_LIMIT" in err or "30" in err


# ================================================================ RG04, RG05, RG06: Đăng ký hợp lệ, Hóa đơn & Hủy đăng ký
def test_TC_RG_14_dang_ky_hop_le_tang_si_so_hien_mon_dang_ky_cap_nhat_hoa_don_va_giu_sau_f5(driver):
    """RG04: SV001 (15 TC = 6.750.000đ) đăng ký HP101 (3 TC, 1/2) -> sĩ số lên 2/2, hiện ở /registrations, hóa đơn lên 8.100.000đ."""
    login(driver, "sv001", PASSWORD)
    assert get_invoice_total_vnd(driver) == 6_750_000

    driver.get(f"{BASE_URL}/sections")
    row = find_section_row(driver, "HP101")
    assert "1/2" in row.text
    mark_before_submit(driver)
    safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    wait_after_submit(driver)
    assert len(driver.find_elements(By.CSS_SELECTOR, "main .alert.alert-success")) > 0

    # Tải lại trang /sections kiểm tra sĩ số tăng lên 2/2 và giữ nguyên
    driver.get(f"{BASE_URL}/sections")
    assert "2/2" in find_section_row(driver, "HP101").text

    # Xuất hiện trong Môn học đăng ký (/registrations) với trạng thái ACTIVE
    driver.get(f"{BASE_URL}/registrations")
    reg_row = find_section_row(driver, "HP101")
    assert reg_row is not None and "ACTIVE" in reg_row.text

    # Hóa đơn học phí cập nhật tăng thêm 3 * 450.000 = 1.350.000 -> 8.100.000 VND
    assert get_invoice_total_vnd(driver) == 8_100_000


def test_TC_RG_15_sinh_vien_chua_co_mon_nao_dang_ky_lop_moi_phai_cap_nhat_hoa_don(driver):
    """RG04: Sinh viên 030240240021 ban đầu 0 môn (hóa đơn 0đ) đăng ký BG103-01 (3 TC) -> hóa đơn phải cập nhật lên 1.350.000đ."""
    login(driver, "030240240021", PASSWORD)
    assert get_invoice_total_vnd(driver) == 0

    driver.get(f"{BASE_URL}/sections")
    row = find_section_row(driver, "BG103-01")
    mark_before_submit(driver)
    safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    wait_after_submit(driver)
    assert len(driver.find_elements(By.CSS_SELECTOR, "main .alert.alert-success")) > 0

    new_total = get_invoice_total_vnd(driver)
    assert new_total == 1_350_000, (
        f"LỖI PHÁT HIỆN (RG04): Sinh viên có hóa đơn đầu kỳ 0đ (trạng thái 'paid') khi đăng ký mới lớp 3 tín chỉ (1.350.000đ) "
        f"thì hóa đơn KHÔNG được cập nhật mà vẫn kẹt ở {new_total:,} VND!"
    )


def test_TC_RG_16_trang_mon_hoc_dang_ky_hien_ten_hoc_ky_1_lan_va_chi_hien_hoc_ky_hoat_dong(driver):
    """RG05: Trang /registrations hiện tên học kỳ hoạt động đúng 1 lần ở tiêu đề và không lẫn đăng ký của học kỳ khác."""
    _, old_sec_id = create_non_open_sections_for_test()
    # Chèn thêm 1 đăng ký ở học kỳ cũ cho SV001 trong DB để kiểm chứng trang chỉ lọc học kỳ đang hoạt động
    php_code = (
        "require 'vendor/autoload.php';"
        "$app = require 'bootstrap/app.php';"
        "$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();"
        f"App\\Models\\Registration::create(['student_id' => 1, 'section_id' => {old_sec_id}, 'status' => 'active']);"
    )
    subprocess.run(["php", "-r", php_code], cwd=str(PROJECT_ROOT), check=False, timeout=10)

    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/registrations")
    main_text = driver.find_element(By.TAG_NAME, "main").text
    assert main_text.count("Học kỳ 1 năm học 2026–2027") == 1
    assert find_section_row(driver, "BG101-01") is not None
    assert find_section_row(driver, "OLD-99") is None


def test_TC_RG_17_huy_dang_ky_chon_cancel_tren_hop_thoai_khong_huy_lop(driver):
    """Chuyển trạng thái: Bấm 'Hủy đăng ký' nhưng chọn Cancel (Dismiss) trên hộp thoại confirm -> lớp vẫn ACTIVE."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/registrations")
    row = find_section_row(driver, "BG103-01")
    safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    WebDriverWait(driver, 5).until(EC.alert_is_present()).dismiss()

    driver.get(f"{BASE_URL}/registrations")
    assert "ACTIVE" in find_section_row(driver, "BG103-01").text


def test_TC_RG_18_huy_dang_ky_thanh_cong_giam_si_so_va_cap_nhat_giam_hoa_don(driver):
    """RG06 & CS01: SV001 hủy BG103-01 (3 TC, sĩ số 2/99) -> sang CANCELLED, sĩ số giảm còn 1/99, hóa đơn giảm còn 5.400.000đ."""
    login(driver, "sv001", PASSWORD)
    assert get_invoice_total_vnd(driver) == 6_750_000

    driver.get(f"{BASE_URL}/registrations")
    row = find_section_row(driver, "BG103-01")
    mark_before_submit(driver)
    safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    WebDriverWait(driver, 5).until(EC.alert_is_present()).accept()
    wait_after_submit(driver)

    assert len(driver.find_elements(By.CSS_SELECTOR, "main .alert.alert-success")) > 0
    assert "CANCELLED" in find_section_row(driver, "BG103-01").text

    # Sĩ số hiệu lực của BG103-01 giảm từ 2/99 xuống 1/99
    driver.get(f"{BASE_URL}/sections")
    assert "1/99" in find_section_row(driver, "BG103-01").text

    # Hóa đơn giảm từ 6.750.000 xuống 5.400.000 VND
    assert get_invoice_total_vnd(driver) == 5_400_000


def test_TC_RG_19_dang_ky_da_huy_khong_the_huy_lan_thu_hai(driver):
    """RG06 & RG07: Đăng ký đã hủy (id=3 của SV001 sau khi hủy) không còn nút Hủy và gửi DELETE lần 2 bị từ chối rõ nguyên nhân."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/registrations")
    row = find_section_row(driver, "BG103-01")
    mark_before_submit(driver)
    safe_click(driver, row.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    WebDriverWait(driver, 5).until(EC.alert_is_present()).accept()
    wait_after_submit(driver)

    row_after = find_section_row(driver, "BG103-01")
    assert row_after.find_elements(By.CSS_SELECTOR, "button[type='submit']") == []

    # Gửi yêu cầu hủy lần 2 lên server cho bản ghi id=3
    post_from_browser(driver, "/registrations/3", method="DELETE")
    err = driver.find_element(By.CSS_SELECTOR, "main .alert.alert-danger").text
    assert "REG_ALREADY_CANCELLED" in err or "đã được hủy" in err


def test_TC_RG_20_chan_huy_dang_ky_cua_sinh_vien_khac(driver):
    """Mục 4 & RG07: SV001 cố gửi yêu cầu hủy bản ghi đăng ký id=4 (của SV002) -> bị từ chối kèm thông báo REG_FORBIDDEN."""
    login(driver, "sv001", PASSWORD)
    driver.get(f"{BASE_URL}/registrations")
    post_from_browser(driver, "/registrations/4", method="DELETE")
    err = driver.find_element(By.CSS_SELECTOR, "main .alert.alert-danger").text
    assert "REG_FORBIDDEN" in err or "không có quyền" in err


if __name__ == "__main__":
    run_single_case_menu(__file__, "TC_RG_", 20)
