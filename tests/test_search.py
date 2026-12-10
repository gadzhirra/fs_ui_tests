import re
import pytest
from playwright.sync_api import expect


@pytest.mark.search
def test_switch_to_exotic_tab(main_page):
    main_page.goto()
    main_page.exotic_tours_tab.click()
    expect(main_page.exotic_tours_tab).to_have_attribute("aria-selected", "true")


@pytest.mark.search
@pytest.mark.regression
def test_search_hotels_opens_results(main_page):
    main_page.goto()
    main_page.switch_to_hotels_tab()
    main_page.destination_input.fill("Москва")
    main_page.search_button.click()
    expect(main_page.page).to_have_url(re.compile(r"searchhotel"), timeout=20000)