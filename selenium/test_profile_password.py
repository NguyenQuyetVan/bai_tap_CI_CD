"""BÀI 3 - PHẦN 1: Kiểm thử tự động HỒ SƠ CÁ NHÂN & ĐỔI MẬT KHẨU (/profile) bằng Selenium.

Truy vết yêu cầu: PF01 -> PF09 và PW01 -> PW03 trong SRS_BAI_3_HO_SO_VA_HOC_PHAN.docx
Kỹ thuật: Phân vùng tương đương (EP), Giá trị biên (BVA: email 254/255, SĐT 9/10/11 số,
          tên khẩn cấp 100/101, địa chỉ 255/256, mật khẩu 7/8/64/65),
          Bảng quyết định (liên hệ ưu tiên, cặp khẩn cấp, lưu nguyên tử), Đoán lỗi (IDOR).
"""
import subprocess

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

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


def reset_sv004_profile_and_password():
    """Khôi phục siêu tốc dữ liệu gốc của sv004 trước/sau mỗi test case để chạy lẻ từng case luôn độc lập 100%."""
    sql = f"""
    UPDATE users SET name = 'Phạm Gia Dũng', email = 'sv004@stl.test', password = '{DEFAULT_PW_HASH}', failed_login_count = 0, locked_until = NULL WHERE username = 'sv004';
    UPDATE students SET student_code = 'SV004', full_name = 'Phạm Gia Dũng', dob = '2005-05-15',
        department = 'Công nghệ thông tin', cohort = 'K2023', credit_balance = 0,
        email = 'sv004@stl.test', phone = '0964567890', address = 'Thành phố Hồ Chí Minh',
        preferred_contact_method = 'email', emergency_contact_name = NULL, emergency_contact_phone = NULL
    WHERE id = 4;
    """
    subprocess.run(
        [MYSQL_EXE, "-u", "root", "--default-character-set=utf8mb4", "software_testing_lab_selenium", "-e", sql],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=10,
        check=False,
    )


@pytest.fixture(autouse=True)
def clean_sv004():
    reset_sv004_profile_and_password()
    yield
    reset_sv004_profile_and_password()


def open_profile(drv, username: str = "sv004"):
    login(drv, username, PASSWORD)
    drv.get(f"{BASE_URL}/profile")
    WebDriverWait(drv, 10).until(EC.presence_of_element_located((By.ID, "contact-email")))


def set_input_value(drv, element, value: str, bypass_maxlength: bool = False):
    """Điền giá trị vào input/textarea; mở khóa maxlength khi cần kiểm thử biên trên + 1 ở phía server."""
    if bypass_maxlength:
        drv.execute_script("arguments[0].removeAttribute('maxlength');", element)
    element.clear()
    if value != "":
        element.send_keys(value)


def submit_profile_form(
    drv,
    preferred: str = "email",
    email: str = "sv004@stl.test",
    phone: str = "0964567890",
    address: str = "Thành phố Hồ Chí Minh",
    emg_name: str = "",
    emg_phone: str = "",
    bypass_maxlength: bool = False,
):
    """Điền form thông tin liên hệ trên /profile và gửi lên server (tắt HTML5 tooltip để kiểm chứng server)."""
    form = drv.find_element(By.CSS_SELECTOR, "form[action$='/profile']")
    drv.execute_script("arguments[0].noValidate = true;", form)

    sel = drv.find_element(By.ID, "preferred-contact-method")
    existing_values = [o.get_attribute("value") for o in sel.find_elements(By.TAG_NAME, "option")]
    if preferred not in existing_values:
        drv.execute_script(
            "const o = document.createElement('option'); o.value = arguments[1]; o.text = arguments[1]; arguments[0].appendChild(o);",
            sel,
            preferred,
        )
    Select(sel).select_by_value(preferred)

    set_input_value(drv, drv.find_element(By.ID, "contact-email"), email, bypass_maxlength)
    set_input_value(drv, drv.find_element(By.ID, "contact-phone"), phone, bypass_maxlength)
    set_input_value(drv, drv.find_element(By.NAME, "address"), address, bypass_maxlength)
    set_input_value(drv, drv.find_element(By.NAME, "emergency_contact_name"), emg_name, bypass_maxlength)
    set_input_value(drv, drv.find_element(By.NAME, "emergency_contact_phone"), emg_phone, bypass_maxlength)

    mark_before_submit(drv)
    safe_click(drv, form.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    wait_after_submit(drv)


def submit_password_form(drv, current_pw: str, new_pw: str, confirm_pw: str):
    form = drv.find_element(By.CSS_SELECTOR, "form[action$='/profile/password']")
    drv.execute_script("arguments[0].noValidate = true;", form)
    set_input_value(drv, form.find_element(By.NAME, "current_password"), current_pw)
    set_input_value(drv, form.find_element(By.NAME, "password"), new_pw)
    set_input_value(drv, form.find_element(By.NAME, "password_confirmation"), confirm_pw)
    mark_before_submit(drv)
    safe_click(drv, form.find_element(By.CSS_SELECTOR, "button[type='submit']"))
    wait_after_submit(drv)


def has_success_alert(drv) -> bool:
    return len(drv.find_elements(By.CSS_SELECTOR, "main .alert.alert-success")) > 0


def has_error_alert(drv) -> bool:
    return len(drv.find_elements(By.CSS_SELECTOR, "main .alert.alert-danger")) > 0


def error_alert_text(drv) -> str:
    els = drv.find_elements(By.CSS_SELECTOR, "main .alert.alert-danger")
    return els[0].text.strip() if els else ""


# ================================================================ PF01 & PF02: Phân quyền & Dữ liệu chỉ đọc
def test_TC_PF_01_chua_dang_nhap_bi_chan_vao_profile(driver):
    """PF01: Chưa đăng nhập truy cập /profile bị chuyển về /login."""
    driver.get(f"{BASE_URL}/profile")
    assert "/login" in driver.current_url


def test_TC_PF_02_khong_lo_ho_so_sv_khac_khi_truyen_student_code_tren_url(driver):
    """PF01: Đang đăng nhập sv004, truyền ?student_code=SV001 trên URL không được làm lộ hồ sơ SV001."""
    login(driver, "sv004", PASSWORD)
    driver.get(f"{BASE_URL}/profile?student_code=SV001")
    page_text = driver.find_element(By.TAG_NAME, "main").text
    assert "Nguyễn Minh An" not in page_text and "SV001" not in page_text, (
        "LỖI PHÁT HIỆN (PF01 - IDOR): Truyền ?student_code=SV001 trên URL làm lộ toàn bộ hồ sơ của sinh viên khác (Nguyễn Minh An)!"
    )


def test_TC_PF_03_hien_thi_day_du_6_truong_chi_doc_va_thong_tin_lien_he(driver):
    """PF02: Hiển thị đúng Mã SV, Họ tên, Ngày sinh, Khoa, Khóa học, Số dư học phí và thông tin liên hệ đã lưu."""
    open_profile(driver, "sv004")
    readonly_text = driver.find_element(By.CSS_SELECTOR, ".readonly-grid").text
    for expected in ("SV004", "Phạm Gia Dũng", "15/05/2005", "Công nghệ thông tin", "K2023", "0 đ"):
        assert expected in readonly_text
    assert driver.find_element(By.ID, "contact-email").get_attribute("value") == "sv004@stl.test"
    assert driver.find_element(By.ID, "contact-phone").get_attribute("value") == "0964567890"


def test_TC_PF_04_gui_yeu_cau_cap_nhat_khong_thay_doi_duoc_cac_truong_chi_doc(driver):
    """PF02: Cố chèn dữ liệu sửa Mã SV, Họ tên, Khoa, Số dư học phí vào request PATCH vẫn không đổi dữ liệu gốc."""
    open_profile(driver, "sv004")
    form = driver.find_element(By.CSS_SELECTOR, "form[action$='/profile']")
    driver.execute_script(
        "for (const [k, v] of [['student_code','SV999'],['full_name','Ten Gia'],['department','Khoa Gia'],['credit_balance','9999999']]) {"
        "  const i = document.createElement('input'); i.type='hidden'; i.name=k; i.value=v; arguments[0].appendChild(i);"
        "}",
        form,
    )
    submit_profile_form(driver, address="Địa chỉ mới hợp lệ")
    driver.get(f"{BASE_URL}/profile")
    readonly_text = driver.find_element(By.CSS_SELECTOR, ".readonly-grid").text
    assert "SV004" in readonly_text and "Phạm Gia Dũng" in readonly_text and "0 đ" in readonly_text
    assert "SV999" not in readonly_text and "Ten Gia" not in readonly_text


# ================================================================ PF03: Cập nhật hợp lệ, F5 giữ dữ liệu & Nhất quán Email đăng nhập
def test_TC_PF_05_cap_nhat_hop_le_giu_sau_tai_lai_va_dong_bo_email_dang_nhap(driver):
    """PF03: Cập nhật đủ 5 nhóm thông tin -> lưu sau F5 -> dùng email mới đăng nhập được ngay."""
    open_profile(driver, "sv004")
    submit_profile_form(
        driver,
        preferred="phone",
        email="sv004.updated@stl.test",
        phone="0912345678",
        address="123 Lê Lợi, Quận 1",
        emg_name="Phạm Văn Phụ Huynh",
        emg_phone="0987654321",
    )
    assert has_success_alert(driver)

    # Tải lại trang kiểm tra dữ liệu mới vẫn được lưu giữ
    driver.get(f"{BASE_URL}/profile")
    assert driver.find_element(By.ID, "contact-email").get_attribute("value") == "sv004.updated@stl.test"
    assert driver.find_element(By.ID, "contact-phone").get_attribute("value") == "0912345678"
    assert driver.find_element(By.NAME, "address").get_attribute("value") == "123 Lê Lợi, Quận 1"
    assert Select(driver.find_element(By.ID, "preferred-contact-method")).first_selected_option.get_attribute("value") == "phone"
    assert driver.find_element(By.NAME, "emergency_contact_name").get_attribute("value") == "Phạm Văn Phụ Huynh"
    assert driver.find_element(By.NAME, "emergency_contact_phone").get_attribute("value") == "0987654321"

    # Kiểm tra nhất quán email hồ sơ và tài khoản đăng nhập
    driver.delete_all_cookies()
    login(driver, "sv004.updated@stl.test", PASSWORD)
    assert driver.current_url.rstrip("/").endswith("/dashboard")


# ================================================================ PF04: Email (bắt buộc, định dạng, biên 254/255, duy nhất không phân biệt HOA/thường)
def test_TC_PF_06_email_bo_trong_hoac_sai_dinh_dang(driver):
    open_profile(driver, "sv004")
    submit_profile_form(driver, email="")
    assert has_error_alert(driver) and not has_success_alert(driver)

    submit_profile_form(driver, email="email-sai-dinh-dang")
    assert has_error_alert(driver) and not has_success_alert(driver)


def test_TC_PF_07_email_bien_254_ky_tu_hop_le_va_255_ky_tu_bi_chan(driver):
    """BVA trên độ dài Email (tối đa 254 ký tự): 254 ký tự hợp lệ, 255 ký tự bị từ chối."""
    open_profile(driver, "sv004")
    domain = "@stl.test"  # 9 ký tự
    email_254 = ("e" * (254 - len(domain))) + domain
    email_255 = ("e" * (255 - len(domain))) + domain

    submit_profile_form(driver, email=email_254)
    assert has_success_alert(driver)

    submit_profile_form(driver, email=email_255, bypass_maxlength=True)
    assert has_error_alert(driver) and not has_success_alert(driver)


def test_TC_PF_08_email_trung_chu_thuong_voi_sinh_vien_khac_bi_tu_choi(driver):
    open_profile(driver, "sv004")
    submit_profile_form(driver, email="sv001@stl.test")
    assert has_error_alert(driver) and not has_success_alert(driver)


def test_TC_PF_09_email_trung_nhung_viet_hoa_phai_bi_tu_choi(driver):
    """PF04: Email duy nhất giữa các SV không phân biệt chữ HOA/chữ thường (SV001@STL.TEST trùng sv001@stl.test)."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, email="SV001@STL.TEST")
    assert has_error_alert(driver) and not has_success_alert(driver), (
        "LỖI PHÁT HIỆN (PF04): Nhập email trùng với SV001 nhưng viết chữ HOA ('SV001@STL.TEST') hệ thống vẫn cho phép lưu thành công!"
    )


# ================================================================ PF05 & PF06: Số điện thoại & Phương thức liên hệ ưu tiên
def test_TC_PF_10_chon_uu_tien_email_cho_phep_de_trong_so_dien_thoai(driver):
    """PF05 & PF06: Khi ưu tiên là email, số điện thoại được phép để trống."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, preferred="email", phone="")
    assert has_success_alert(driver)
    driver.get(f"{BASE_URL}/profile")
    assert driver.find_element(By.ID, "contact-phone").get_attribute("value") == ""


def test_TC_PF_11_so_dien_thoai_9_chu_so_can_bien_duoi_phai_bi_tu_choi(driver):
    """BVA (PF05): SĐT phải gồm đúng 10 chữ số bắt đầu bằng 0 -> nhập 9 chữ số ('091234567') phải báo lỗi."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, phone="091234567")
    assert has_error_alert(driver) and not has_success_alert(driver), (
        "LỖI PHÁT HIỆN (PF05): Nhập số điện thoại chỉ có 9 chữ số ('091234567') nhưng hệ thống vẫn chấp nhận lưu thành công!"
    )


def test_TC_PF_12_so_dien_thoai_11_chu_so_hoac_khong_bat_dau_bang_0_hoac_chua_chu(driver):
    """PF05: SĐT 11 chữ số (biên trên + 1), 10 chữ số bắt đầu khác 0, hoặc chứa ký tự chữ đều bị từ chối."""
    open_profile(driver, "sv004")
    for bad_phone in ("09123456789", "8412345678", "09123abcde"):
        submit_profile_form(driver, phone=bad_phone, bypass_maxlength=True)
        assert has_error_alert(driver) and not has_success_alert(driver)


def test_TC_PF_13_chon_uu_tien_phone_nhung_de_trong_sdt_phai_bi_tu_choi(driver):
    """PF06: Khi chọn phương thức ưu tiên là 'phone', bắt buộc phải có số điện thoại liên hệ hợp lệ."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, preferred="phone", phone="")
    assert has_error_alert(driver) and not has_success_alert(driver), (
        "LỖI PHÁT HIỆN (PF06): Chọn liên hệ ưu tiên qua Điện thoại ('phone') nhưng bỏ trống SĐT, hệ thống vẫn lưu thành công!"
    )


def test_TC_PF_14_phuong_thuc_lien_he_uu_tien_ngoai_danh_muc_bi_tu_choi(driver):
    """PF06: Phương thức liên hệ ưu tiên chỉ được là 'email' hoặc 'phone'."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, preferred="sms")
    assert has_error_alert(driver) and not has_success_alert(driver)


# ================================================================ PF07: Người liên hệ khẩn cấp
def test_TC_PF_15_lien_he_khan_cap_cung_trong_hoac_cung_hop_le_bien_100_ky_tu(driver):
    """PF07: Cùng để trống hoặc cùng hợp lệ (Họ tên chạm biên trên 100 ký tự + SĐT 10 số bắt đầu 0) -> thành công."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, emg_name="", emg_phone="")
    assert has_success_alert(driver)

    submit_profile_form(driver, emg_name="N" * 100, emg_phone="0909123456")
    assert has_success_alert(driver)


def test_TC_PF_16_lien_he_khan_cap_ten_101_ky_tu_hoac_sdt_sai_dinh_dang(driver):
    """BVA (PF07): Họ tên khẩn cấp 101 ký tự (vượt biên 100) hoặc SĐT khẩn cấp không đủ 10 số -> từ chối."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, emg_name="N" * 101, emg_phone="0909123456", bypass_maxlength=True)
    assert has_error_alert(driver) and not has_success_alert(driver)

    submit_profile_form(driver, emg_name="Nguyễn Văn Thân", emg_phone="090912")
    assert has_error_alert(driver) and not has_success_alert(driver)


def test_TC_PF_17_lien_he_khan_cap_chi_nhap_1_trong_2_truong_phai_bi_tu_choi(driver):
    """PF07: Họ tên và SĐT khẩn cấp phải cùng có giá trị hoặc cùng để trống (nhập lẻ 1 trường phải báo lỗi)."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, emg_name="Nguyễn Văn Khẩn Cấp", emg_phone="")
    assert has_error_alert(driver) and not has_success_alert(driver), (
        "LỖI PHÁT HIỆN (PF07): Chỉ nhập Họ tên người liên hệ khẩn cấp mà bỏ trống SĐT khẩn cấp, hệ thống vẫn cho phép lưu!"
    )


# ================================================================ PF08 & PF09: Địa chỉ & Không lưu một phần khi có lỗi
def test_TC_PF_18_dia_chi_de_trong_bien_255_hop_le_va_256_bi_tu_choi(driver):
    """BVA (PF08): Địa chỉ để trống hoặc dài 255 ký tự hợp lệ; 256 ký tự bị từ chối."""
    open_profile(driver, "sv004")
    submit_profile_form(driver, address="")
    assert has_success_alert(driver)

    submit_profile_form(driver, address="D" * 255)
    assert has_success_alert(driver)

    submit_profile_form(driver, address="D" * 256, bypass_maxlength=True)
    assert has_error_alert(driver) and not has_success_alert(driver)


def test_TC_PF_19_khong_duoc_luu_mot_phan_khi_co_bat_ky_truong_nao_khong_hop_le(driver):
    """PF09: Gửi Email mới hợp lệ + Địa chỉ mới hợp lệ nhưng SĐT sai ('12345') -> không được lưu bất kỳ trường nào!"""
    open_profile(driver, "sv004")
    submit_profile_form(
        driver,
        email="khong_duoc_luu1@stl.test",
        address="Địa chỉ không được phép lưu",
        phone="12345",
    )
    assert has_error_alert(driver) and not has_success_alert(driver)

    driver.get(f"{BASE_URL}/profile")
    saved_email = driver.find_element(By.ID, "contact-email").get_attribute("value")
    saved_address = driver.find_element(By.NAME, "address").get_attribute("value")
    assert saved_email == "sv004@stl.test" and saved_address == "Thành phố Hồ Chí Minh", (
        f"LỖI PHÁT HIỆN (PF09 - Lưu một phần): Lần lưu bị lỗi SĐT nhưng hệ thống vẫn tự ý lưu Email='{saved_email}' và Địa chỉ='{saved_address}' vào CSDL!"
    )


# ================================================================ PW01, PW02, PW03: Đổi mật khẩu
def test_TC_PF_20_cac_o_doi_mat_khau_phai_che_ky_tu_nhap(driver):
    """Mục 2: Cả 3 ô mật khẩu trên trang hồ sơ phải có type='password'."""
    open_profile(driver, "sv004")
    pw_form = driver.find_element(By.CSS_SELECTOR, "form[action$='/profile/password']")
    for field_name in ("current_password", "password", "password_confirmation"):
        assert pw_form.find_element(By.NAME, field_name).get_attribute("type") == "password"


def test_TC_PF_21_nhap_sai_mat_khau_hien_tai_khong_doi_mat_khau(driver):
    """PW01: Sai mật khẩu hiện tại -> báo lỗi và mật khẩu đang dùng vẫn giữ nguyên."""
    open_profile(driver, "sv004")
    submit_password_form(driver, "SaiMatKhauCu1", "MatKhauMoi123", "MatKhauMoi123")
    assert has_error_alert(driver) and not has_success_alert(driver)

    driver.delete_all_cookies()
    login(driver, "sv004", PASSWORD)
    assert driver.current_url.rstrip("/").endswith("/dashboard")


def test_TC_PF_22_mat_khau_moi_7_ky_tu_hoac_thieu_chu_so_hoac_lech_xac_nhan(driver):
    """PW02: Mật khẩu mới 7 ký tự (< 8), chỉ chữ, chỉ số, hoặc lệch ô xác nhận đều bị từ chối."""
    open_profile(driver, "sv004")
    for new_pw, confirm_pw in [
        ("Abc1234", "Abc1234"),        # 7 ký tự (biên dưới - 1)
        ("Abcdefgh", "Abcdefgh"),      # 8 ký tự nhưng thiếu chữ số
        ("12345678", "12345678"),      # 8 ký tự nhưng thiếu chữ cái
        ("HopLe123", "KhacNhau123"),   # không khớp ô xác nhận
    ]:
        submit_password_form(driver, PASSWORD, new_pw, confirm_pw)
        assert has_error_alert(driver) and not has_success_alert(driver)


def test_TC_PF_23_mat_khau_moi_bien_8_ky_tu_va_bien_64_ky_tu_hop_le(driver):
    """BVA (PW02): Mật khẩu mới đúng biên dưới 8 ký tự và biên trên 64 ký tự (có chữ + số) -> đổi thành công."""
    open_profile(driver, "sv004")
    pw_8 = "Abcd1234"
    pw_64 = ("A" * 60) + "1234"

    submit_password_form(driver, PASSWORD, pw_8, pw_8)
    assert has_success_alert(driver)

    submit_password_form(driver, pw_8, pw_64, pw_64)
    assert has_success_alert(driver)


def test_TC_PF_24_mat_khau_moi_65_ky_tu_vuot_bien_tren_phai_bi_tu_choi(driver):
    """BVA (PW02): Mật khẩu mới dài từ 8 đến 64 ký tự -> nhập 65 ký tự (biên trên + 1) phải bị từ chối."""
    open_profile(driver, "sv004")
    pw_65 = ("A" * 61) + "1234"
    submit_password_form(driver, PASSWORD, pw_65, pw_65)
    assert has_error_alert(driver) and not has_success_alert(driver), (
        "LỖI PHÁT HIỆN (PW02): Mật khẩu mới dài 65 ký tự (> giới hạn tối đa 64 ký tự) nhưng hệ thống vẫn cho phép đổi thành công!"
    )


def test_TC_PF_25_mat_khau_moi_trung_mat_khau_hien_tai_phai_bi_tu_choi(driver):
    """PW02: Mật khẩu mới phải khác mật khẩu hiện tại."""
    open_profile(driver, "sv004")
    submit_password_form(driver, PASSWORD, PASSWORD, PASSWORD)
    assert has_error_alert(driver) and not has_success_alert(driver), (
        "LỖI PHÁT HIỆN (PW02): Nhập mật khẩu mới trùng y hệt mật khẩu hiện tại nhưng hệ thống không chặn mà vẫn báo đổi thành công!"
    )


def test_TC_PF_26_doi_mat_khau_thanh_cong_duy_tri_phien_va_vo_hieu_hoa_mat_khau_cu(driver):
    """PW03: Đổi thành công vẫn duy trì phiên hiện tại; đăng xuất xong mật khẩu cũ hết hiệu lực, mật khẩu mới dùng được."""
    open_profile(driver, "sv004")
    new_pw = "NewPass2026"
    submit_password_form(driver, PASSWORD, new_pw, new_pw)
    assert has_success_alert(driver)
    # Phiên hiện tại vẫn duy trì (tải lại /profile không bị đẩy ra /login)
    driver.get(f"{BASE_URL}/profile")
    assert "/profile" in driver.current_url

    # Đăng xuất: mật khẩu cũ không còn dùng được, mật khẩu mới đăng nhập thành công
    safe_click(driver, driver.find_element(By.CSS_SELECTOR, "button.logout"))
    WebDriverWait(driver, 10).until(EC.url_contains("/login"))

    login(driver, "sv004", PASSWORD)
    assert "/login" in driver.current_url

    login(driver, "sv004", new_pw)
    assert driver.current_url.rstrip("/").endswith("/dashboard")


if __name__ == "__main__":
    run_single_case_menu(__file__, "TC_PF_", 26)
