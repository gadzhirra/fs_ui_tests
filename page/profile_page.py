import re
from playwright.sync_api import Page, expect
from page.base_page import BasePage


class ProfilePage(BasePage):
    """Страница профиля авторизованного пользователя."""

    def __init__(self, page: Page, base_url: str, timeout_ms: int = 15000):
        super().__init__(page, base_url, timeout_ms)
        self.personal_info = page.get_by_text("Личная информация").first
        self.user_email    = page.get_by_text(re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")).first
        self.logout_button = page.get_by_role("button", name=re.compile(r"Выйти|Выход")).first

    def assert_loaded(self) -> "ProfilePage":
        expect(self.personal_info).to_be_visible(timeout=self.timeout_ms)
        return self

    def assert_email(self, email: str) -> "ProfilePage":
        expect(self.page.get_by_text(email)).to_be_visible(timeout=self.timeout_ms)
        return self

    def logout(self):
        self.logout_button.click()
        from page.main_page import MainPage
        self.page.wait_for_url(
            re.compile(r"^https://(www\.)?fstravel\.com/?$"),
            timeout=self.timeout_ms,
        )
        return MainPage(self.page, self.base_url, self.timeout_ms)