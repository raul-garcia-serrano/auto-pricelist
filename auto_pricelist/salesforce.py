"""Salesforce automation: create a Direct Quote for the customer and launch IQ."""
from __future__ import annotations

import time
from typing import Callable

from auto_pricelist import browser
from auto_pricelist.config import QUOTE_TYPE, SALESFORCE_URL

Chooser = Callable[[str, str, list[str]], "str | None"]
SSO_BUTTON = "Log in with B&R Single Sign-on (SSO)"


class SalesforceError(RuntimeError):
    pass


class Salesforce:
    def __init__(self, base_url: str = SALESFORCE_URL):
        from playwright.sync_api import sync_playwright

        self.base_url = base_url.rstrip("/") + "/"
        browser.ensure_edge(self.base_url)
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.connect_over_cdp(f"http://127.0.0.1:{browser.CDP_PORT}")
        context = self._browser.contexts[0]
        self.page = next((p for p in context.pages if "force.com" in p.url), None) or context.new_page()
        self.page.bring_to_front()
        self.on_login: Callable[[], None] | None = None

    def close(self) -> None:
        # Only detach from Edge; the browser window stays open for the user.
        try:
            self._pw.stop()
        except Exception:
            pass

    def _goto_home(self, timeout: float = 240) -> None:
        """Open Salesforce Lightning, passing the login page with the B&R SSO button if the session expired."""
        page = self.page
        if "lightning.force.com" not in page.url:
            page.goto(self.base_url)
        search = page.get_by_role("button", name="Search")
        sso = page.get_by_role("button", name=SSO_BUTTON).or_(page.get_by_role("link", name=SSO_BUTTON))
        sso_clicked = 0.0
        end = time.time() + timeout
        while time.time() < end:
            try:
                if "lightning.force.com" in page.url and search.count() and search.first.is_visible():
                    return
                if sso.count() and sso.first.is_visible() and time.time() - sso_clicked > 20:
                    sso.first.click()
                    sso_clicked = time.time()
                    if self.on_login:
                        self.on_login()
            except Exception:
                pass  # page navigating
            page.wait_for_timeout(1000)
        raise SalesforceError("Salesforce: login not completed. Sign in in the Edge window and try again.")

    def open_account(self, customer: str, choose: Chooser, texts: dict[str, str]) -> str:
        """Search the customer number and open its Account page. Returns the account name."""
        self._goto_home()
        page = self.page
        page.get_by_role("button", name="Search").first.click()
        box = page.get_by_role("searchbox").first
        box.fill(customer)
        box.press("Enter")
        page.wait_for_url("**/one/one.app**", timeout=30_000)

        links = page.locator("tr", has_text=customer).locator("a[href*='/lightning/r/001']")
        try:
            links.first.wait_for(timeout=20_000)
        except Exception:
            raise SalesforceError(texts["no_account"])
        candidates = {}
        for i in range(links.count()):
            a = links.nth(i)
            candidates.setdefault(a.inner_text().strip(), a)
        name = next(iter(candidates))
        if len(candidates) > 1:
            name = choose(texts["account_title"], texts["account_text"], list(candidates))
            if not name:
                raise SalesforceError(texts["cancelled"])
        candidates[name].click()
        page.wait_for_url("**/lightning/r/Account/**", timeout=30_000)
        page.get_by_role("button", name="Create Direct Quote").wait_for(timeout=30_000)
        return name

    def _pick(self, select_name: str, preferred: Callable[[str], bool], fallback: Callable[[str], bool],
              choose: Chooser, title: str, text: str, cancelled: str) -> str:
        select = self.page.locator(f"select[name={select_name}]:visible")
        select.wait_for(timeout=30_000)
        options = [o.strip() for o in select.locator("option").all_inner_texts() if o.strip() != "--None--"]
        for rule in (preferred, fallback):
            matches = [o for o in options if rule(o)]
            if len(matches) == 1:
                select.select_option(label=matches[0])
                self.page.wait_for_timeout(800)
                return matches[0]
            if len(matches) > 1:
                options = matches
                break
        chosen = choose(title, text, options)
        if not chosen:
            raise SalesforceError(cancelled)
        select.select_option(label=chosen)
        self.page.wait_for_timeout(800)
        return chosen

    def create_direct_quote(self, customer: str, choose: Chooser, texts: dict[str, str]) -> None:
        page = self.page
        page.get_by_role("button", name="Create Direct Quote").click()
        tag = f"({customer})"
        self._pick("Price_Agreement",
                   preferred=lambda o: tag in o and "ES" in o, fallback=lambda o: tag in o,
                   choose=choose, title=texts["pa_title"], text=texts["pa_text"], cancelled=texts["cancelled"])
        self._pick("OEM_Partner_Business",
                   preferred=lambda o: tag in o and "ES" in o, fallback=lambda o: tag in o,
                   choose=choose, title=texts["oem_title"], text=texts["oem_text"], cancelled=texts["cancelled"])
        self._select("Quote_Type", QUOTE_TYPE)
        self._submit_quote()

    def _selected(self, select_name: str) -> str:
        return self.page.locator(f"select[name={select_name}]:visible").evaluate(
            "e => e.selectedIndex >= 0 ? e.options[e.selectedIndex].text.trim() : ''")

    def _select(self, select_name: str, label: str) -> None:
        self.page.locator(f"select[name={select_name}]:visible").select_option(label=label)
        self.page.wait_for_timeout(800)  # the form reloads dependent fields after each change

    def _submit_quote(self, attempts: int = 3) -> None:
        """Click «Create Quote» until the popup switches to «Open IQ».

        The first click is sometimes swallowed while the form is still re-rendering after the selects.
        """
        page = self.page
        expected = {name: self._selected(name) for name in ("Price_Agreement", "OEM_Partner_Business", "Quote_Type")}
        open_iq = page.get_by_role("button", name="Open IQ")
        for _ in range(attempts):
            page.wait_for_timeout(1500)
            if open_iq.count():
                return
            for name, label in expected.items():
                if label and self._selected(name) != label:
                    self._select(name, label)
            create = page.get_by_role("button", name="Create Quote")
            if create.count() == 0:
                break
            create.first.click()
            try:
                open_iq.wait_for(timeout=30_000)
                return
            except Exception:
                errors = page.locator(".slds-has-error, .slds-form-element__help, [role=alert]")
                if errors.count():
                    message = " / ".join(t.strip() for t in errors.all_inner_texts() if t.strip())
                    if message:
                        raise SalesforceError(f"Salesforce: {message}")
        open_iq.wait_for(timeout=60_000)

    def open_iq(self, timeout: float = 30) -> None:
        """Press «Open IQ» and accept Edge's external-protocol prompt for camosCRMstart."""
        self.page.get_by_role("button", name="Open IQ").click()
        accept_protocol_prompt(timeout)
        # «Open IQ» leaves an empty about:blank tab behind; close it so Salesforce stays in front.
        for p in list(self.page.context.pages):
            if p is not self.page and p.url in ("about:blank", ""):
                try:
                    p.close()
                except Exception:
                    pass
        self.page.bring_to_front()


def accept_protocol_prompt(timeout: float = 30) -> None:
    """Edge shows «This site is trying to open camosCRMstart.exe» (browser UI, not DOM)."""
    from pywinauto import Desktop

    end = time.time() + timeout
    while time.time() < end:
        for win in Desktop(backend="uia").windows(class_name="Chrome_WidgetWin_1"):
            try:
                texts = [t.window_text() for t in win.descendants(control_type="Text")]
                if not any("camosCRMstart" in t for t in texts):
                    continue
                buttons = [b for b in win.descendants(control_type="Button")
                           if b.window_text() in ("Open", "Abrir")]
                if buttons:
                    win.set_focus()
                    buttons[0].click_input()  # invoke() does not work on this prompt
                    return
            except Exception:
                continue
        time.sleep(0.5)
    raise SalesforceError("Edge prompt to open camosCRMstart.exe not found.")
