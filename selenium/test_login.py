"""BÀI 2 - PHẦN 1: Kiểm thử tự động chức năng ĐĂNG NHẬP (/login) bằng Selenium.

Truy vết yêu cầu: LG01 -> LG07 trong SRS_BAI_2_DangNhap_GiayXacNhan.docx
Kỹ thuật: Phân vùng tương đương (EP), Giá trị biên (BVA: 0, 1, 50, 51 ký tự),
          Bảng quyết định (Username x Password x Remember), Đoán lỗi.
"""
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from conftest import BASE_URL, PASSWORD, login, login_error_text, run_single_case_menu, tid

MSG_USER_REQUIRED = "Vui lòng nhập thông tin username"
MSG_PASS_REQUIRED = "Vui lòng nhập thông tin password"
MSG_USER_MAX = "Username có nhiều nhất 50 ký tự"
MSG_PASS_MAX = "Password có nhiều nhất 50 ký tự"
MSG_INVALID = "Thông tin đăng nhập không hợp lệ."


def still_on_login(drv) -> bool:
    return "/login" in drv.current_url


# ---------------------------------------------------------------- LG01, LG02, LG03
# (mã TC, username, password, thông báo mong đợi)
INPUT_CASES = [
    ("TC_LG_01", "", PASSWORD, MSG_USER_REQUIRED),            # Username rỗng (biên 0 ký tự)
    ("TC_LG_02", "sv001", "", MSG_PASS_REQUIRED),             # Password rỗng (biên 0 ký tự)
    ("TC_LG_03", "", "", MSG_USER_REQUIRED),                  # Bỏ trống cả hai
    ("TC_LG_04", "a" * 51, PASSWORD, MSG_USER_MAX),           # Username 51 ký tự (biên trên + 1)
    ("TC_LG_05", "sv001", "a" * 51, MSG_PASS_MAX),            # Password 51 ký tự (biên trên + 1)
    ("TC_LG_06", "x" * 50, PASSWORD, MSG_INVALID),            # Username 50 ký tự: hợp lệ độ dài, không tồn tại -> LG05
    ("TC_LG_07", "sv003", "b" * 50, MSG_INVALID),             # Password 50 ký tự: hợp lệ độ dài, sai MK -> LG05
]


@pytest.mark.parametrize("case_id,username,password,expected", INPUT_CASES, ids=[c[0] for c in INPUT_CASES])
def test_kiem_tra_du_lieu_nhap(driver, case_id, username, password, expected):
    login(driver, username, password)
    assert still_on_login(driver), f"{case_id}: không được chuyển khỏi trang /login"
    assert login_error_text(driver) == expected


# ---------------------------------------------------------------- LG04
def test_TC_LG_08_dang_nhap_dung_username(driver):
    login(driver, "sv001")
    assert driver.current_url.rstrip("/").endswith("/dashboard")


def test_TC_LG_09_dang_nhap_dung_bang_email(driver):
    login(driver, "sv001@stl.test")
    assert driver.current_url.rstrip("/").endswith("/dashboard")


def test_TC_LG_10_gui_form_bang_phim_enter(driver):
    login(driver, "sv001", use_enter=True)
    assert driver.current_url.rstrip("/").endswith("/dashboard")


# ---------------------------------------------------------------- LG05
def test_TC_LG_11_username_1_ky_tu_bien_duoi_khong_ton_tai(driver):
    # Biên dưới 1 ký tự hợp lệ về độ dài, không tồn tại -> phải hiển thị thông báo chung LG05
    login(driver, "z")
    assert still_on_login(driver)
    assert login_error_text(driver) == MSG_INVALID


def test_TC_LG_12_username_khong_ton_tai(driver):
    login(driver, "khongtontai999")
    assert still_on_login(driver)
    assert login_error_text(driver) == MSG_INVALID


def test_TC_LG_13_sai_mat_khau(driver):
    login(driver, "sv002", "SaiMatKhau@1")
    assert still_on_login(driver)
    assert login_error_text(driver) == MSG_INVALID


def test_TC_LG_14_sai_mat_khau_khong_tao_phien(driver):
    login(driver, "sv002", "SaiMatKhau@2")
    driver.get(f"{BASE_URL}/dashboard")
    assert still_on_login(driver), "Sai mật khẩu nhưng vẫn vào được /dashboard"


# ---------------------------------------------------------------- LG06
def _clear_session_cookies(drv):
    """Giả lập phiên hiện tại đã đóng/hết hạn, chỉ giữ lại cookie remember_web (nếu có)."""
    for cookie in list(drv.get_cookies()):
        name = cookie["name"]
        if not name.startswith("remember_web"):
            drv.delete_cookie(name)


def test_TC_LG_15_ghi_nho_phien_tiep_tuc_khi_mat_cookie_phien(driver):
    login(driver, "sv001", remember=True)
    assert any(c["name"].startswith("remember_web") for c in driver.get_cookies()), "Không tạo cookie ghi nhớ"
    _clear_session_cookies(driver)
    driver.get(f"{BASE_URL}/dashboard")
    assert driver.current_url.rstrip("/").endswith("/dashboard")


def test_TC_LG_16_khong_chon_ghi_nho_thi_khong_co_cookie_remember(driver):
    login(driver, "sv001", remember=False)
    assert not any(c["name"].startswith("remember_web") for c in driver.get_cookies())
    _clear_session_cookies(driver)
    driver.get(f"{BASE_URL}/dashboard")
    assert still_on_login(driver)


def test_TC_LG_17_da_dang_xuat_thi_cookie_ghi_nho_khong_con_hieu_luc(driver):
    login(driver, "sv001", remember=True)
    logout_btn = driver.find_element(By.CSS_SELECTOR, "button.logout")
    logout_btn.click()
    WebDriverWait(driver, 10).until(EC.url_contains("/login"))
    assert not any(c["name"].startswith("remember_web") for c in driver.get_cookies())
    driver.get(f"{BASE_URL}/dashboard")
    assert still_on_login(driver)


# ---------------------------------------------------------------- LG07
def test_TC_LG_18_o_password_che_ky_tu(driver):
    driver.get(f"{BASE_URL}/login")
    assert driver.find_element(*tid("login-password")).get_attribute("type") == "password"


def test_TC_LG_19_mat_khau_khong_lo_tren_url_form_thong_bao(driver):
    secret = "BiMat@2026xyz"
    login(driver, "sv002", secret)
    assert secret not in driver.current_url
    assert driver.find_element(*tid("login-password")).get_attribute("value") == ""
    assert secret not in login_error_text(driver)
    assert secret not in driver.page_source


if __name__ == "__main__":
    run_single_case_menu(__file__, "TC_LG_", 19)
