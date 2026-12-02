"""Разрешение на уведомления (Android 13+): спрашиваем после первой оплаты, отказ ничего не ломает."""
import allure
import pytest
from selenium.common.exceptions import TimeoutException

from framework import device
from pages.base import BasePage
from pages.screens import SuccessPage
from suites.test_checkout import cart_with

PERMISSION = "android.permission.POST_NOTIFICATIONS"
ALLOW = "com.android.permissioncontroller:id/permission_allow_button"
DENY = "com.android.permissioncontroller:id/permission_deny_button"
DIALOG = "com.android.permissioncontroller:id/grant_dialog"
GRANT_ACTIVITY = "GrantPermissionsActivity"
BUG_011 = "docs/qa/bug-reports/BUG-011-permission-dialog-repeats-in-ci.md"


def _bug_011(what: str):
    pytest.fail(f"BUG-011: {what}. Фокус ввода: {device.focused_window()!r}; "
                f"запусков {GRANT_ACTIVITY}: {device.activity_starts(GRANT_ACTIVITY)}. Подробности — {BUG_011}",
                pytrace=False)


def answer_permission(app, button: str):
    """Ответ на системный диалог разрешения так, как отвечает человек: дождаться, когда диалог встал, нажать,
    убедиться, что он закрылся и не вернулся.

    «Встал» — кнопка на месте в двух замерах подряд, а фокус ввода у GrantPermissionsActivity. На эмуляторе CI
    с программной отрисовкой переход окна диалога зависает (BLASTSyncEngine … never received commit callback):
    диалог уже виден в дереве элементов, но касания ещё получает окно приложения под ним, и нажатие уходит
    в кнопку экрана успеха (BUG-011). Нажатия не повторяются: если диалог не встал, не закрылся или появился
    снова, тест падает с описанием, что именно произошло.
    """
    page = BasePage(app.driver)
    last = None

    def settled(_):
        nonlocal last
        found = page.els(button)
        bounds = found[0].get_attribute("bounds") if found else None
        ready = bounds is not None and bounds == last and GRANT_ACTIVITY in device.focused_window()
        last = bounds
        return ready

    try:
        page.wait(15).until(settled)
    except TimeoutException:
        _bug_011(f"диалог разрешения не встал за 15 с (кнопка: {last})")
    starts = device.activity_starts(GRANT_ACTIVITY)
    if starts > 1:
        _bug_011("приложение запросило разрешение больше одного раза ещё до ответа")
    page.tap(button)
    try:
        page.gone(DIALOG, 10)
    except TimeoutException:
        _bug_011("после нажатия диалог не закрылся за 10 с — нажатие не дошло до диалога")
    if page.visible(DIALOG, 3):
        if device.activity_starts(GRANT_ACTIVITY) > starts:
            _bug_011("диалог появился повторно: приложение запросило разрешение ещё раз")
        _bug_011("диалог появился повторно: система показала тот же диалог снова, нового запуска activity не было")


def pay_new_order(app, pid: int = 2):
    """Первая покупка с запуска приложения"""
    cart_with(app, pid).checkout().wait_open().pay()


def _pay_more(app, pid):
    """Ещё одна покупка в уже запущенном приложении"""
    catalog = app.nav.catalog().wait_loaded()
    catalog.add_to_cart(pid)
    app.nav.cart().wait_quote().checkout().wait_open().pay()


@allure.feature("Разрешения")
@pytest.mark.permissions
class TestNotificationsPermission:
    def test_not_asked_before_purchase(self, app):
        app.start_logged_in()
        assert not BasePage(app.driver).visible(ALLOW, 3)

    def test_allow_then_notification_on_next_payment(self, app):
        pay_new_order(app)
        answer_permission(app, ALLOW)
        assert SuccessPage(app.driver).is_open()
        assert device.permission_granted(PERMISSION)
        BasePage(app.driver).tap("continue_shopping_button")
        _pay_more(app, 7)
        assert SuccessPage(app.driver).is_open()
        BasePage(app.driver).wait(10).until(lambda _: device.notifications())

    def test_deny_keeps_app_working(self, app):
        pay_new_order(app)
        answer_permission(app, DENY)
        assert SuccessPage(app.driver).is_open()
        assert not device.permission_granted(PERMISSION)
        assert device.notifications() == []

    def test_already_granted_no_dialog(self, app):
        app.start_logged_in()
        device.grant(PERMISSION)
        _pay_more(app, 2)
        assert SuccessPage(app.driver).is_open()
        assert not BasePage(app.driver).visible(ALLOW, 2)
