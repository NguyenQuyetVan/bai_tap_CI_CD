"""Cấu hình dùng chung cho toàn bộ test Selenium (Bài 2 & Bài 3).

Chạy từng test case lẻ bằng lệnh (ví dụ chỉ chạy TC_LG_01):
    pytest selenium/test_login.py -v -k TC_LG_01

Chạy toàn bộ 1 file khi cần:
    pytest selenium/test_login.py -v
"""
import os
import subprocess
import time
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000")
PASSWORD = "Lab@12345"
# Thời gian dừng màn hình Chrome sau mỗi test case (giây) để dễ quan sát / chụp ảnh
STEP_PAUSE = float(os.getenv("STEP_PAUSE", "2.5"))
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def tid(value: str):
    """Tìm phần tử theo thuộc tính data-testid."""
    return (By.CSS_SELECTOR, f'[data-testid="{value}"]')


def safe_click(drv, element):
    """Cuộn phần tử ra giữa màn hình tức thời (tránh lỗi smooth-scroll của Bootstrap) rồi click."""
    drv.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", element)
    element.click()


def make_driver():
    options = webdriver.ChromeOptions()
    if os.getenv("HEADLESS") == "1":
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1366,900")
    options.add_argument("--lang=vi")
    return webdriver.Chrome(options=options)


@pytest.fixture(scope="module")
def _browser():
    drv = make_driver()
    drv.implicitly_wait(2)
    yield drv
    drv.quit()


@pytest.fixture
def driver(_browser):
    """Xóa sạch toàn bộ cookie trước mỗi test case và dừng nhẹ cuối test để dễ nhìn."""
    _browser.get(f"{BASE_URL}/login")
    _browser.delete_all_cookies()
    yield _browser
    if os.getenv("HEADLESS") != "1" and STEP_PAUSE > 0:
        time.sleep(STEP_PAUSE)


def mark_before_submit(drv):
    """Đánh dấu trang hiện tại trước khi gửi form để chờ trang mới tải xong."""
    drv.execute_script("window.__old_page = true;")


def wait_after_submit(drv, timeout: int = 10):
    """Chờ cho đến khi trang mới sau khi submit đã tải xong hoàn toàn."""
    WebDriverWait(drv, timeout).until(
        lambda d: d.execute_script("return !window.__old_page && document.readyState === 'complete';")
    )


def login(drv, username: str, password: str = PASSWORD, remember: bool = False, use_enter: bool = False):
    """Mở /login, điền form và gửi, chờ trang phản hồi tải xong hoàn toàn."""
    drv.get(f"{BASE_URL}/login")
    if "/login" not in drv.current_url:
        drv.delete_all_cookies()
        drv.get(f"{BASE_URL}/login")
    user_box = drv.find_element(*tid("login-username"))
    pass_box = drv.find_element(*tid("login-password"))
    user_box.clear()
    if username:
        user_box.send_keys(username)
    pass_box.clear()
    if password:
        pass_box.send_keys(password)
    if remember:
        box = drv.find_element(By.NAME, "remember")
        if not box.is_selected():
            box.click()
    mark_before_submit(drv)
    if use_enter:
        pass_box.send_keys(Keys.RETURN)
    else:
        drv.find_element(*tid("login-submit")).click()
    wait_after_submit(drv)


def login_error_text(drv) -> str:
    """Lấy nội dung thông báo lỗi trên trang đăng nhập ('' nếu không có)."""
    items = drv.find_elements(*tid("login-error"))
    return items[0].text.strip() if items else ""


@pytest.fixture(scope="session", autouse=True)
def reset_failed_login_counters():
    """Đặt lại bộ đếm đăng nhập sai về 0 ngầm bằng PHP (không mở cửa sổ Chrome phụ)."""
    php_code = (
        "require 'vendor/autoload.php';"
        "$app = require 'bootstrap/app.php';"
        "$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();"
        "App\\Models\\User::query()->update(['failed_login_count' => 0, 'locked_until' => null]);"
    )
    try:
        subprocess.run(
            ["php", "-r", php_code],
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=False,
        )
    except Exception:
        pass
    yield


def run_single_case_menu(test_file: str, prefix: str, total: int):
    """Menu chọn chạy từng Test Case một khi bấm nút Play trong VS Code."""
    print("\n" + "=" * 62)
    print(f" CHẾ ĐỘ CHẠY TỪNG TEST CASE MỘT ({prefix}01 -> {prefix}{total:02d})")
    print("=" * 62)
    print(f" - Nhập số thứ tự (1..{total}) hoặc mã đầy đủ (VD: {prefix}01) để chạy ĐÚNG 1 case.")
    print(" - Nhập 'all' nếu muốn chạy hết, nhập 'q' để thoát.")
    print("-" * 62)
    while True:
        choice = input("👉 Nhập Test Case bạn muốn chạy: ").strip()
        if not choice or choice.lower() in ("q", "quit", "exit"):
            print("Đã thoát.")
            break
        if choice.lower() == "all":
            pytest.main([test_file, "-v", "--tb=short"])
            continue
        if choice.isdigit():
            case_code = f"{prefix}{int(choice):02d}"
        else:
            case_code = choice.upper()
        print(f"\n>>> Đang chạy riêng 1 Test Case: {case_code} ...\n")
        pytest.main([test_file, "-v", "--tb=short", "-k", case_code])
        print("-" * 62)
