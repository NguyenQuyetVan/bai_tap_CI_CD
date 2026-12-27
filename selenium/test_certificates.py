"""BÀI 2 - PHẦN 2: Kiểm thử tự động chức năng GIẤY XÁC NHẬN SINH VIÊN (/certificates) bằng Selenium.

Truy vết yêu cầu: CE01 -> CE07, GN01 -> GN03 trong SRS_BAI_2_DangNhap_GiayXacNhan.docx
Kỹ thuật: Phân vùng tương đương (EP), Giá trị biên (BVA: độ dài 9, 10, 500, 501; số bản 0, 1, 5, 6),
          Bảng quyết định, Chuyển đổi trạng thái (pending -> cancelled -> đăng ký lại).
"""
import subprocess
import time

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from conftest import (
    BASE_URL,
    PROJECT_ROOT,
    STEP_PAUSE,
    login,
    mark_before_submit,
    run_single_case_menu,
    safe_click,
    tid,
    wait_after_submit,
)


def reset_test_certificate_rows():
    """Xóa các bản ghi thử nghiệm mới sinh (id > 18) để mỗi test case chạy lẻ luôn độc lập 100%."""
    php_code = (
        "require 'vendor/autoload.php';"
        "$app = require 'bootstrap/app.php';"
        "$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();"
        "App\\Models\\CertificateRequest::query()->where('id', '>', 18)->delete();"
    )
    subprocess.run(
        ["php", "-r", php_code],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=10,
        check=False,
    )


@pytest.fixture(autouse=True)
def clean_cert_data():
    reset_test_certificate_rows()
    yield


def open_certificates_as(drv, username: str = "sv005"):
    """Đăng nhập sinh viên và mở trang /certificates."""
    login(drv, username)
    drv.get(f"{BASE_URL}/certificates")
    WebDriverWait(drv, 10).until(EC.presence_of_element_located(tid("certificate-request-form")))


def fill_certificate_form(
    drv,
    cert_type: str = "enrollment",
    purpose: str = "personal_file",
    other_purpose: str | None = None,
    quantity: str = "2",
    email: str = "sv005@stl.test",
    delivery: str = "office",
    confirm: bool = True,
):
    """Điền form đăng ký giấy xác nhận trên giao diện."""
    Select(drv.find_element(*tid("certificate-type"))).select_by_value(cert_type)
    Select(drv.find_element(*tid("purpose"))).select_by_value(purpose)

    if purpose == "other" and other_purpose is not None:
        other_box = drv.find_element(*tid("other-purpose"))
        WebDriverWait(drv, 5).until(lambda d: other_box.is_enabled())
        other_box.clear()
        other_box.send_keys(other_purpose)

    qty_box = drv.find_element(*tid("quantity"))
    qty_box.clear()
    if quantity != "":
        qty_box.send_keys(str(quantity))

    email_box = drv.find_element(*tid("contact-email"))
    email_box.clear()
    if email != "":
        email_box.send_keys(email)

    if delivery == "office":
        safe_click(drv, drv.find_element(*tid("delivery-office")))
    elif delivery == "email":
        safe_click(drv, drv.find_element(*tid("delivery-email")))

    chk = drv.find_element(*tid("confirm-information"))
    if chk.is_selected() != confirm:
        safe_click(drv, chk)


def submit_certificate_form(drv):
    mark_before_submit(drv)
    safe_click(drv, drv.find_element(*tid("submit-request")))
    wait_after_submit(drv)


def field_error_code(drv, error_testid: str) -> str:
    els = drv.find_elements(*tid(error_testid))
    return (els[0].get_attribute("data-code") or "").strip() if els else ""


def banner_code(drv, testid_name: str) -> str:
    els = drv.find_elements(*tid(testid_name))
    return (els[0].get_attribute("data-code") or "").strip() if els else ""


# ================================================================ CE01 & Giao diện ban đầu
def test_TC_CE_01_chua_dang_nhap_bi_chan_truy_cap(driver):
    """CE01: Chưa đăng nhập truy cập /certificates phải chuyển về /login."""
    driver.get(f"{BASE_URL}/certificates")
    assert "/login" in driver.current_url


def test_TC_CE_02_hien_thi_ma_sv_ho_ten_chi_doc_va_trang_thai_ban_dau(driver):
    """Mục 2.1: Mã SV, họ tên lấy từ tài khoản hiện tại (readonly); các lựa chọn ban đầu chưa chọn."""
    open_certificates_as(driver, "sv005")
    code_input = driver.find_element(*tid("student-code"))
    name_input = driver.find_element(*tid("student-name"))
    assert code_input.get_attribute("value") == "SV005"
    assert code_input.get_attribute("readonly") is not None
    assert name_input.get_attribute("readonly") is not None
    assert Select(driver.find_element(*tid("certificate-type"))).first_selected_option.get_attribute("value") == ""
    assert Select(driver.find_element(*tid("purpose"))).first_selected_option.get_attribute("value") == ""
    assert not driver.find_element(*tid("delivery-office")).is_selected()
    assert not driver.find_element(*tid("delivery-email")).is_selected()
    assert not driver.find_element(*tid("confirm-information")).is_selected()


def test_TC_CE_03_server_bo_qua_student_id_gia_mao_tu_trinh_duyet(driver):
    """CE01: Chèn student_id của SV khác trên form, server vẫn phải gắn phiếu cho SV đang đăng nhập."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, cert_type="enrollment")
    driver.execute_script(
        "const i = document.createElement('input');"
        "i.type='hidden'; i.name='student_id'; i.value='1';"
        "document.getElementById('certificate-request-form').appendChild(i);"
    )
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"
    first_row = driver.find_elements(*tid("request-row"))[0]
    created_code = first_row.get_attribute("data-request-code")

    # Đăng nhập sang sv001 kiểm tra không có phiếu vừa tạo (GN03, CE01)
    open_certificates_as(driver, "sv001")
    sv001_codes = [r.get_attribute("data-request-code") for r in driver.find_elements(*tid("request-row"))]
    assert created_code not in sv001_codes


# ================================================================ CE02: Kiểm tra từng trường bắt buộc & sai giá trị
def test_TC_CE_04_bo_trong_loai_giay(driver):
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, cert_type="")
    submit_certificate_form(driver)
    assert field_error_code(driver, "certificate-type-error") == "CERT_TYPE_REQUIRED"


def test_TC_CE_05_loai_giay_sai_gia_tri(driver):
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, cert_type="enrollment")
    driver.execute_script("document.querySelector('[data-testid=\"certificate-type\"] option[value=\"enrollment\"]').value = 'fake_type';")
    submit_certificate_form(driver)
    assert field_error_code(driver, "certificate-type-error") == "CERT_TYPE_INVALID"


def test_TC_CE_06_bo_trong_muc_dich(driver):
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, purpose="")
    submit_certificate_form(driver)
    assert field_error_code(driver, "purpose-error") == "CERT_PURPOSE_REQUIRED"


def test_TC_CE_07_muc_dich_sai_gia_tri(driver):
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, purpose="personal_file")
    driver.execute_script("document.querySelector('[data-testid=\"purpose\"] option[value=\"personal_file\"]').value = 'fake_purpose';")
    submit_certificate_form(driver)
    assert field_error_code(driver, "purpose-error") == "CERT_PURPOSE_INVALID"


# ================================================================ CE02: Nội dung mục đích khác (biên 9, 10, 500, 501 + trim)
def test_TC_CE_08_muc_dich_khac_chi_nhap_khoang_trang(driver):
    """Mục 2.1 & CE02: Chọn other nhưng chỉ gõ khoảng trắng -> sau khi trim thành rỗng -> CERT_OTHER_PURPOSE_REQUIRED."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, purpose="other", other_purpose="          ")
    submit_certificate_form(driver)
    assert field_error_code(driver, "other-purpose-error") == "CERT_OTHER_PURPOSE_REQUIRED"


def test_TC_CE_09_muc_dich_khac_9_ky_tu_can_bien_duoi(driver):
    """BVA (Biên dưới - 1 = 9 ký tự sau khi trim): Phải bị từ chối với CERT_OTHER_PURPOSE_LENGTH."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, purpose="other", other_purpose="  123456789  ")
    submit_certificate_form(driver)
    assert field_error_code(driver, "other-purpose-error") == "CERT_OTHER_PURPOSE_LENGTH", (
        "LỖI PHÁT HIỆN (CE02): Nhập 9 ký tự (< 10 ký tự tối thiểu) nhưng hệ thống không báo CERT_OTHER_PURPOSE_LENGTH mà lại cho tạo phiếu!"
    )


def test_TC_CE_10_muc_dich_khac_10_ky_tu_bien_duoi_hop_le(driver):
    """BVA (Biên dưới hợp lệ = 10 ký tự Unicode sau khi bỏ khoảng trắng 2 đầu): Tạo thành công."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, purpose="other", other_purpose="  Xin giấy A  ")  # 'Xin giấy A' = 10 ký tự
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"


def test_TC_CE_11_muc_dich_khac_500_ky_tu_bien_tren_hop_le(driver):
    """BVA (Biên trên hợp lệ = 500 ký tự): Tạo thành công."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, cert_type="transcript", purpose="other", other_purpose="N" * 500)
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"


def test_TC_CE_12_muc_dich_khac_501_ky_tu_vuot_bien_tren(driver):
    """BVA (Biên trên + 1 = 501 ký tự): Bị từ chối với CERT_OTHER_PURPOSE_LENGTH."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, purpose="other", other_purpose="N" * 501)
    submit_certificate_form(driver)
    assert field_error_code(driver, "other-purpose-error") == "CERT_OTHER_PURPOSE_LENGTH", (
        "LỖI PHÁT HIỆN (CE02): Nhập 9 ký tự (< 10 ký tự tối thiểu) nhưng hệ thống không báo CERT_OTHER_PURPOSE_LENGTH mà lại cho tạo phiếu!"
    )


def test_TC_CE_13_doi_khoi_muc_dich_other_khong_luu_noi_dung_khac(driver):
    """Mục 2.1: Nhập nội dung khác rồi đổi Mục đích sang 'employment', nội dung khác không được lưu."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, purpose="other", other_purpose="Nội dung thử nghiệm không được phép lưu")
    Select(driver.find_element(*tid("purpose"))).select_by_value("employment")
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"
    first_purpose = driver.find_elements(*tid("request-row"))[0].find_element(*tid("request-purpose")).text
    assert "Nội dung thử nghiệm" not in first_purpose


# ================================================================ CE02: Số lượng bản (biên 0, 1, 5, 6, rỗng)
def test_TC_CE_14_bo_trong_so_luong_ban(driver):
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, quantity="")
    submit_certificate_form(driver)
    assert field_error_code(driver, "quantity-error") == "CERT_QUANTITY_REQUIRED"


def test_TC_CE_15_so_luong_ban_bang_0_can_bien_duoi(driver):
    """BVA (Biên dưới - 1 = 0): Phải bị từ chối với CERT_QUANTITY_INVALID."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, quantity="0")
    submit_certificate_form(driver)
    assert field_error_code(driver, "quantity-error") == "CERT_QUANTITY_INVALID", (
        "LỖI PHÁT HIỆN (CE02): Nhập số lượng 6 bản (> 5 bản tối đa) nhưng hệ thống không báo CERT_QUANTITY_INVALID mà lại cho tạo phiếu!"
    )


def test_TC_CE_16_so_luong_ban_bien_1_va_bien_5_hop_le(driver):
    """BVA (Biên hợp lệ 1 bản và 5 bản): Đều tạo thành công."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, cert_type="enrollment", quantity="1")
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"

    fill_certificate_form(driver, cert_type="tuition", quantity="5")
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"


def test_TC_CE_17_so_luong_ban_bang_6_vuot_bien_tren(driver):
    """BVA (Biên trên + 1 = 6 bản): Phải bị từ chối với CERT_QUANTITY_INVALID."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, quantity="6")
    submit_certificate_form(driver)
    assert field_error_code(driver, "quantity-error") == "CERT_QUANTITY_INVALID", (
        "LỖI PHÁT HIỆN (CE02): Nhập số lượng 6 bản (> 5 bản tối đa) nhưng hệ thống không báo CERT_QUANTITY_INVALID mà lại cho tạo phiếu!"
    )


# ================================================================ CE02, CE03: Email, Hình thức nhận, Checkbox, Giữ dữ liệu & Nút Nhập lại
def test_TC_CE_18_bo_trong_va_sai_dinh_dang_email(driver):
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, email="")
    submit_certificate_form(driver)
    assert field_error_code(driver, "contact-email-error") == "CERT_EMAIL_REQUIRED"

    fill_certificate_form(driver, email="email-khong-hop-le")
    submit_certificate_form(driver)
    assert field_error_code(driver, "contact-email-error") == "CERT_EMAIL_INVALID"


def test_TC_CE_19_chua_chon_hinh_thuc_nhan(driver):
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, delivery="")
    submit_certificate_form(driver)
    assert field_error_code(driver, "delivery-method-error") == "CERT_DELIVERY_REQUIRED"


def test_TC_CE_20_chua_tich_xac_nhan_giu_nguyen_du_lieu_va_khong_tao_ban_ghi(driver):
    """CE02 & CE03: Thiếu checkbox báo CERT_CONFIRM_REQUIRED, giữ lại dữ liệu đã nhập, không sinh bản ghi mới."""
    open_certificates_as(driver, "sv005")
    before_count = len(driver.find_elements(*tid("request-row")))
    fill_certificate_form(
        driver,
        cert_type="tuition",
        purpose="student_loan",
        quantity="3",
        email="giuldl@stl.test",
        delivery="email",
        confirm=False,
    )
    submit_certificate_form(driver)
    assert field_error_code(driver, "confirm-information-error") == "CERT_CONFIRM_REQUIRED"
    assert Select(driver.find_element(*tid("certificate-type"))).first_selected_option.get_attribute("value") == "tuition"
    assert Select(driver.find_element(*tid("purpose"))).first_selected_option.get_attribute("value") == "student_loan"
    assert driver.find_element(*tid("quantity")).get_attribute("value") == "3"
    assert driver.find_element(*tid("contact-email")).get_attribute("value") == "giuldl@stl.test"
    assert driver.find_element(*tid("delivery-email")).is_selected()
    assert len(driver.find_elements(*tid("request-row"))) == before_count


def test_TC_CE_21_nut_nhap_lai_dat_form_ve_ban_dau_khong_doi_lich_su(driver):
    """Mục 2.1: Bấm nút Nhập lại reset form về trạng thái ban đầu và giữ nguyên lịch sử."""
    open_certificates_as(driver, "sv005")
    before_count = len(driver.find_elements(*tid("request-row")))
    fill_certificate_form(driver, cert_type="transcript", purpose="other", other_purpose="Xin bảng điểm bổ sung")
    safe_click(driver, driver.find_element(*tid("reset-form")))
    assert Select(driver.find_element(*tid("certificate-type"))).first_selected_option.get_attribute("value") == ""
    assert Select(driver.find_element(*tid("purpose"))).first_selected_option.get_attribute("value") == ""
    assert not driver.find_element(*tid("confirm-information")).is_selected()
    assert len(driver.find_elements(*tid("request-row"))) == before_count
    assert not driver.find_element(By.ID, "other-purpose-field").is_displayed(), (
        "LỖI PHÁT HIỆN (Mục 2.1): Bấm nút 'Nhập lại' sau khi chọn mục đích 'Khác' nhưng ô 'Nội dung mục đích khác' không ẩn về trạng thái ban đầu!"
    )


# ================================================================ CE03, CE04, CE05, GN03: Tạo mới, Chặn trùng pending, Lịch sử & Cô lập
def test_TC_CE_22_tao_yeu_cau_hop_le_hien_thi_dau_bang_lich_su(driver):
    """CE03 & CE05: Tạo hợp lệ -> trạng thái pending (Chờ xử lý), báo CERT_REQUEST_CREATED, đứng đầu lịch sử."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(
        driver,
        cert_type="enrollment",
        purpose="employment",
        quantity="2",
        email="tuyendung@stl.test",
        delivery="email",
        confirm=True,
    )
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"
    top_row = driver.find_elements(*tid("request-row"))[0]
    assert top_row.get_attribute("data-status") == "pending"
    assert "Chờ xử lý" in top_row.find_element(*tid("request-status")).text
    assert top_row.find_element(*tid("request-quantity")).text.strip() == "2"
    assert top_row.find_element(*tid("request-contact-email")).text.strip() == "tuyendung@stl.test"


def test_TC_CE_23_chan_gui_trung_yeu_cau_pending_cung_loai_giay(driver):
    """CE04: Đã có 1 yêu cầu pending cho 'enrollment', gửi tiếp 'enrollment' bị từ chối CERT_REQUEST_DUPLICATE."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, cert_type="enrollment")
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"

    fill_certificate_form(driver, cert_type="enrollment", quantity="1")
    submit_certificate_form(driver)
    assert banner_code(driver, "error-message") == "CERT_REQUEST_DUPLICATE"


def test_TC_CE_24_co_lap_lich_su_giua_hai_sinh_vien(driver):
    """CE05 & GN03: Lịch sử của sv001 (CERT-TEST-001) không xuất hiện trong tài khoản sv002."""
    open_certificates_as(driver, "sv002")
    codes = [r.get_attribute("data-request-code") for r in driver.find_elements(*tid("request-row"))]
    assert "CERT-TEST-002" in codes
    assert "CERT-TEST-001" not in codes


# ================================================================ CE06, CE07: Hủy yêu cầu (Không / Đồng ý / Không còn pending / Của SV khác -> 404)
def test_TC_CE_25_hop_thoai_huy_chon_khong_giu_nguyen_pending(driver):
    """CE07: Bấm Hủy yêu cầu -> chọn 'Không' -> không đổi dữ liệu, vẫn là pending."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, cert_type="tuition")
    submit_certificate_form(driver)
    top_row = driver.find_elements(*tid("request-row"))[0]
    req_code = top_row.get_attribute("data-request-code")

    safe_click(driver, top_row.find_element(*tid("cancel-request-button")))
    safe_click(driver, WebDriverWait(driver, 5).until(EC.visibility_of_element_located(tid("dismiss-cancel-button"))))

    driver.get(f"{BASE_URL}/certificates")
    row_after = driver.find_element(By.CSS_SELECTOR, f'tr[data-request-code="{req_code}"]')
    assert row_after.get_attribute("data-status") == "pending"


def test_TC_CE_26_huy_thanh_cong_chuyen_cancelled_va_dang_ky_lai_duoc(driver):
    """CE06: Chọn 'Đồng ý hủy' -> chuyển sang cancelled (Đã hủy), báo CERT_REQUEST_CANCELLED, đăng ký lại cùng loại giấy được."""
    open_certificates_as(driver, "sv005")
    fill_certificate_form(driver, cert_type="transcript")
    submit_certificate_form(driver)
    top_row = driver.find_elements(*tid("request-row"))[0]
    req_code = top_row.get_attribute("data-request-code")

    safe_click(driver, top_row.find_element(*tid("cancel-request-button")))
    confirm_btn = WebDriverWait(driver, 5).until(EC.visibility_of_element_located(tid("confirm-cancel-button")))
    mark_before_submit(driver)
    safe_click(driver, confirm_btn)
    wait_after_submit(driver)

    assert banner_code(driver, "success-message") == "CERT_REQUEST_CANCELLED"
    cancelled_row = driver.find_element(By.CSS_SELECTOR, f'tr[data-request-code="{req_code}"]')
    assert cancelled_row.get_attribute("data-status") == "cancelled"
    assert "Đã hủy" in cancelled_row.find_element(*tid("request-status")).text

    # Đăng ký lại cùng loại giấy 'transcript' phải thành công
    fill_certificate_form(driver, cert_type="transcript", quantity="3")
    submit_certificate_form(driver)
    assert banner_code(driver, "success-message") == "CERT_REQUEST_CREATED"


def test_TC_CE_27_tu_choi_huy_yeu_cau_khong_con_pending(driver):
    """CE07: Yêu cầu của chính SV nhưng trạng thái completed (CERT-TEST-001, id=1 của sv001) bị từ chối CERT_CANCEL_NOT_ALLOWED."""
    open_certificates_as(driver, "sv001")
    row = driver.find_element(By.CSS_SELECTOR, 'tr[data-request-code="CERT-TEST-001"]')
    assert row.find_elements(*tid("cancel-request-button")) == []

    # Gửi yêu cầu DELETE trực tiếp từ phiên trình duyệt của sv001 tới phiếu id=1
    mark_before_submit(driver)
    driver.execute_script(
        "const f = document.getElementById('cancel-certificate-form');"
        "f.action = '/certificates/1';"
        "f.submit();"
    )
    wait_after_submit(driver)
    assert banner_code(driver, "error-message") == "CERT_CANCEL_NOT_ALLOWED"


def test_TC_CE_28_huy_yeu_cau_cua_sinh_vien_khac_tra_ve_404(driver):
    """CE07: Đang đăng nhập sv001 nhưng gửi yêu cầu hủy phiếu id=2 của sv002 -> Server phải trả về 404."""
    open_certificates_as(driver, "sv001")
    status_code = driver.execute_async_script(
        "const done = arguments[arguments.length - 1];"
        "const token = document.querySelector('meta[name=\"csrf-token\"]').content;"
        "const body = new URLSearchParams({'_token': token, '_method': 'DELETE'});"
        "fetch('/certificates/2', {method: 'POST', body, headers: {'Accept': 'text/html'}})"
        ".then(r => done(r.status));"
    )
    assert status_code == 404


if __name__ == "__main__":
    if STEP_PAUSE > 0:
        time.sleep(0)
    run_single_case_menu(__file__, "TC_CE_", 28)
