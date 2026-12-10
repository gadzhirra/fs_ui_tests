from playwright.sync_api import Page, expect, TimeoutError as PWTimeout


import re

from page import LoginPage
from page.base_page import BasePage


class MainPage(BasePage):
    """Page Object главной страницы https://fstravel.com/."""

    PATH = "/"

    def __init__(self, page: Page, base_url: str, timeout_ms: int = 15000):
        super().__init__(page, base_url, timeout_ms)

        # Шапка и профиль пользователя
        self.logo = page.get_by_role("link").filter(has=page.get_by_alt_text("logo"))
        self.profile_icon = page.locator("div.profile-menu__icon-wrapper .account-icon").first
        self.account_avatar = page.locator(".v-account-img")

        # Поисковая форма
        self.hero_heading = page.get_by_role("heading", name="Умный выбор для яркого отдыха")
        self.tours_tab = page.get_by_role("tab", name="Туры").first
        self.hotels_tab = page.get_by_role("tab", name="Отели", exact=True).first
        self.exotic_tours_tab = page.get_by_role("tab", name="Экс. туры").first
        self.departure_input = page.get_by_role("textbox", name="Откуда")
        self.destination_input = page.get_by_role("textbox", name="Город, отель или страна")
        self.search_button = page.get_by_role("button", name="Найти").first

        # Контентные блоки главной страницы
        self.actions_heading = page.get_by_role("heading", name="Подборка акций")
        self.more_actions_link = page.get_by_role("link", name="Больше акций")
        self.destinations_heading = page.get_by_role("heading", name="Популярные направления")
        self.turkey_destination = page.locator('a[href*="/turkey"]').first

        # Меню авторизованного пользователя
        self.profile_link = page.get_by_role("link", name="Профиль")

    def goto(self) -> "MainPage":
        """Открывает главную страницу сайта."""
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.hero_heading.wait_for(state="visible", timeout=self.timeout_ms)
        return self

    def open_login(self) -> "LoginPage":
        """Переходит на страницу входа. Учитывает открытие auth2 в popup."""
        # Попытка №1 — popup
        try:
            with self.page.context.expect_page(timeout=3000) as popup_info:
                self.profile_icon.click()
            target = popup_info.value
        except PWTimeout:
            # Попытка №2 — навигация в текущем фрейме
            self.profile_icon.click()
            target = self.page

        target.wait_for_load_state("domcontentloaded")
        target.wait_for_url(
            re.compile(r"https://auth2\.fstravel\.com/login"),
            timeout=self.timeout_ms,
            wait_until="domcontentloaded",  # SPA-страница не всегда доходит до load
        )
        return LoginPage(target, self.base_url, self.timeout_ms)

    def switch_to_hotels_tab(self) -> "MainPage":
        for _ in range(3):
            self.hotels_tab.click()
            try:
                expect(self.hotels_tab).to_have_attribute("aria-selected", "true", timeout=2000)
                return self
            except AssertionError:
                self.page.wait_for_timeout(500)
        expect(self.hotels_tab).to_have_attribute("aria-selected", "true")  # финальное падение с понятным логом
        return self

    def assert_hotels_tab_active(self) -> None:
        expect(self.hotels_tab).to_have_attribute("aria-selected", "true")
        expect(self.tours_tab).to_have_attribute("aria-selected", "false")

    def search_hotels(self) -> None:
        self.search_button.click()
        expect(self.page).to_have_url(re.compile(r"searchhotel"))

    def switch_to_tours_tab(self) -> "MainPage":
        """Переключает форму поиска на вкладку «Туры»."""
        self.tours_tab.click()
        return self

    def open_profile(self) -> "ProfilePage":
        self.profile_icon.click()
        expect(self.profile_link).to_be_visible(timeout=self.timeout_ms)
        self.profile_link.click()
        self.wait_for_dom()
        from page.profile_page import ProfilePage
        return ProfilePage(self.page, self.base_url, self.timeout_ms)


    def assert_main_page_loaded(self) -> None:
        """Проверяет ключевые элементы главной страницы."""
        expect(self.page).to_have_title("Главная")
        expect(self.hero_heading).to_be_visible()
        expect(self.search_button).to_be_visible()
        expect(self.actions_heading).to_be_visible()
        expect(self.destinations_heading).to_be_visible()

    def assert_profile_icon_visible(self) -> None:
        """Проверяет видимость иконки входа в профиль (десктопная вёрстка)."""
        expect(self.profile_icon).to_be_visible()

    def assert_switch_to_hotel_works(self) -> None:
        expect(self.page).to_have_url(f"{self.base_url.rstrip('/')}/searchhotel")
