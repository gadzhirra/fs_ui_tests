from __future__ import annotations

from pathlib import Path

import re

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright, TimeoutError as PWTimeout

from config.settings import Settings, get_settings
from page.main_page import MainPage

BLOCKED_DOMAINS = ("flocktory.com", "flockapi", "adriver.ru", "doubleclick.net")
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
AUTH_STATE = Path(".auth/state.json")
ARTIFACTS = Path("artifacts")


def _block(route, request):
    if any(d in request.url for d in BLOCKED_DOMAINS):
        route.abort()
    else:
        route.continue_()



@pytest.fixture(scope="session")
def auth_state(browser: Browser, settings: Settings) -> str:
    if not settings.has_valid_credentials:
        pytest.skip("Нужны EMAIL и PASSWORD в .env")

    ctx = _make_context(browser, settings)
    page = ctx.new_page()
    page.goto(settings.base_url)

    login_page = MainPage(page, settings.base_url, settings.default_timeout_ms).goto().open_login()
    popup = login_page.page                     # auth2 popup
    login_page.login(settings.email, settings.password)

    # 1) popup должен вернуться на fstravel.com (oidc callback → fstravel.com)
    popup.wait_for_url(
        re.compile(r"^https://(www\.)?fstravel\.com"),
        timeout=settings.default_timeout_ms,
        wait_until="domcontentloaded",
    )

    # 2) дать popup закрыться и главной подхватить сессию
    try:
        popup.wait_for_event("close", timeout=7000)
    except PWTimeout:
        pass
    page.wait_for_timeout(1500)

    AUTH_STATE.parent.mkdir(exist_ok=True)
    ctx.storage_state(path=str(AUTH_STATE))
    ctx.close()
    return str(AUTH_STATE)



def _make_context(browser: Browser, settings: Settings, storage_state=None,
                  width=None, height=None, **kwargs) -> BrowserContext:
    ctx = browser.new_context(
        viewport={"width": width or settings.viewport_width,
                  "height": height or settings.viewport_height},
        locale="ru-RU",
        user_agent=USER_AGENT,
        storage_state=storage_state,
        **kwargs,
    )
    ctx.set_default_timeout(settings.default_timeout_ms)
    ctx.route("**/*", _block)
    ctx.on("page", lambda p: p.on("dialog", lambda d: d.dismiss()))
    return ctx


# ---------- session scope: один Playwright и один браузер на прогон ----------

@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


@pytest.fixture(scope="session")
def pw() -> Playwright:
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(pw: Playwright, settings: Settings) -> Browser:
    b = pw.chromium.launch(
        headless=settings.headless,
        args=["--headless=new"] if settings.headless else [],
    )
    yield b
    b.close()


@pytest.fixture(scope="session")
def auth_state(browser: Browser, settings: Settings) -> str:
    """Логинимся через UI ОДИН раз и сохраняем cookies/localStorage."""
    if not settings.has_valid_credentials:
        pytest.skip("Нужны EMAIL и PASSWORD в .env")
    ctx = _make_context(browser, settings)
    page = ctx.new_page()
    login = MainPage(page, settings.base_url, settings.default_timeout_ms).goto().open_login()
    login.login(settings.email, settings.password)
    # ВАЖНО: ждём именно основной домен, а не auth2.fstravel.com
    page.wait_for_url(re.compile(r"^https://(www\.)?fstravel\.com"),
                      timeout=settings.default_timeout_ms)
    AUTH_STATE.parent.mkdir(exist_ok=True)
    ctx.storage_state(path=str(AUTH_STATE))
    ctx.close()
    return str(AUTH_STATE)


# ---------- function scope: свежий контекст на тест ----------

@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    setattr(item, "rep_" + call.when, outcome.get_result())


def _screenshot_on_fail(request, page: Page):
    rep = getattr(request.node, "rep_call", None)
    if rep is not None and rep.failed:
        ARTIFACTS.mkdir(exist_ok=True)
        page.screenshot(path=str(ARTIFACTS / f"{request.node.name}.png"), full_page=True)


@pytest.fixture
def page(browser: Browser, settings: Settings, request) -> Page:
    ctx = _make_context(browser, settings)
    p = ctx.new_page()
    yield p
    _screenshot_on_fail(request, p)
    ctx.close()


@pytest.fixture
def auth_page(browser: Browser, settings: Settings, auth_state: str, request) -> Page:
    ctx = _make_context(browser, settings, storage_state=auth_state)
    p = ctx.new_page()
    yield p
    _screenshot_on_fail(request, p)
    ctx.close()


@pytest.fixture
def mobile_page(browser: Browser, settings: Settings, request) -> Page:
    ctx = _make_context(browser, settings, width=375, height=812,
                        is_mobile=True, has_touch=True)
    p = ctx.new_page()
    yield p
    _screenshot_on_fail(request, p)
    ctx.close()


@pytest.fixture
def main_page(page: Page, settings: Settings) -> MainPage:
    return MainPage(page, settings.base_url, settings.default_timeout_ms)


@pytest.fixture(scope="session")
def api(pw: Playwright, settings: Settings):
    """HTTP-клиент без браузера (редиректы вручную: max_redirects=0 в тестах)."""
    ctx = pw.request.new_context(
        base_url=settings.base_url,
        extra_http_headers={"Accept-Language": "ru-RU", "User-Agent": USER_AGENT},
    )
    yield ctx
    ctx.dispose()




def pytest_configure(config):
    for m in ("smoke", "login", "registration", "profile",
              "search", "mobile", "api", "regression"):
        config.addinivalue_line("markers", m)

def _screenshot_on_fail(request, page):
    rep = getattr(request.node, "rep_call", None)
    if rep is not None and rep.failed and not page.is_closed():
        ARTIFACTS.mkdir(exist_ok=True)
        try:
            page.screenshot(path=str(ARTIFACTS / f"{request.node.name}.png"), full_page=True)
        except Exception:
            pass