import re
import pytest
from page.main_page import MainPage


@pytest.mark.mobile
@pytest.mark.smoke
def test_mobile_main_page_loads(mobile_page, settings):
    MainPage(mobile_page, settings.base_url, settings.default_timeout_ms).goto()
    assert "fstravel.com" in mobile_page.url
    assert mobile_page.viewport_size == {"width": 375, "height": 812}


@pytest.mark.mobile
def test_mobile_menu_visible(mobile_page, settings):
    MainPage(mobile_page, settings.base_url, settings.default_timeout_ms).goto()
    burger = mobile_page.locator(
        "button.hamburger, "
        "button[aria-label*='меню' i], "
        "button[aria-label*='menu' i]"
    ).first
    assert burger.is_visible()