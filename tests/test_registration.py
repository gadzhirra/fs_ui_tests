import pytest
from playwright.sync_api import expect
import re
from config.settings import Settings
from page.main_page import MainPage



@pytest.mark.registration
def test_open_registration_page(main_page, settings):
    login_page = main_page.goto().open_login()
    login_page.register_link.click()
    expect(login_page.page).to_have_url(
        re.compile(r"auth2\.fstravel\.com/(signup|registration)"),
        timeout=settings.default_timeout_ms,
    )
    expect(
        login_page.page.get_by_role("heading", name=re.compile(r"Регистрац"))
    ).to_be_visible()