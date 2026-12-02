"""Юнит-тесты сущности License: срок действия и переходы статусов."""

from datetime import date, datetime
from uuid import uuid4

import pytest

from app.domain.entities.license import License
from app.domain.enums import FlightRank, LicenseStatus
from app.domain.errors import InvalidLicenseTransition, RenewalPeriodExpired, RenewalTooEarly
from app.infrastructure.clock import MOSCOW_TZ

ISSUED = datetime(2026, 11, 13, 12, 0, tzinfo=MOSCOW_TZ)


def make_license(issued_at: datetime = ISSUED) -> License:
    return License.issue(uuid4(), FlightRank.PRO, "drl_test", issued_at)


def test_issue_sets_active_and_one_year_validity():
    lic = make_license()
    assert lic.status == LicenseStatus.ACTIVE
    assert lic.valid_until == date(2027, 11, 13)


def test_issue_on_feb_29_is_valid_until_feb_28():
    lic = make_license(datetime(2028, 2, 29, 10, 0, tzinfo=MOSCOW_TZ))
    assert lic.valid_until == date(2029, 2, 28)


def test_valid_until_is_the_last_day():
    lic = make_license()
    assert lic.is_active(date(2027, 11, 13))
    assert lic.effective_status(date(2027, 11, 14)) == LicenseStatus.EXPIRED


def test_suspended_license_also_expires():
    lic = make_license()
    lic.suspend(date(2027, 1, 1))
    assert lic.effective_status(date(2028, 1, 1)) == LicenseStatus.EXPIRED


def test_revoked_stays_revoked_after_expiry():
    lic = make_license()
    lic.revoke("нарушение", date(2027, 1, 1))
    assert lic.effective_status(date(2030, 1, 1)) == LicenseStatus.REVOKED
    assert lic.revoke_reason == "нарушение"


def test_suspend_and_resume():
    lic = make_license()
    today = date(2027, 1, 1)
    lic.suspend(today)
    assert lic.status == LicenseStatus.SUSPENDED
    lic.resume(today)
    assert lic.status == LicenseStatus.ACTIVE


@pytest.mark.parametrize("action", ["suspend", "resume"])
def test_invalid_transitions_from_revoked(action):
    lic = make_license()
    today = date(2027, 1, 1)
    lic.revoke("причина", today)
    with pytest.raises(InvalidLicenseTransition):
        getattr(lic, action)(today)


def test_cannot_resume_expired():
    lic = make_license()
    lic.suspend(date(2027, 1, 1))
    with pytest.raises(InvalidLicenseTransition):
        lic.resume(date(2028, 1, 1))


def test_cannot_revoke_twice_or_expired():
    lic = make_license()
    with pytest.raises(InvalidLicenseTransition):
        lic.revoke("поздно", date(2028, 1, 1))  # уже истекла
    lic.revoke("первый раз", date(2027, 1, 1))
    with pytest.raises(InvalidLicenseTransition):
        lic.revoke("второй раз", date(2027, 1, 1))


# ---------- продление ----------

def test_renew_too_early():
    lic = make_license()  # действует до 2027-11-13
    with pytest.raises(RenewalTooEarly):
        lic.renew(date(2027, 10, 13))  # за 31 день


def test_renew_active_in_window_keeps_remaining_days():
    lic = make_license()
    lic.renew(date(2027, 10, 14))  # ровно за 30 дней — уже можно
    assert lic.valid_until == date(2028, 11, 13)
    assert lic.status == LicenseStatus.ACTIVE


def test_renew_expired_within_grace_counts_from_today():
    lic = make_license()
    lic.renew(date(2027, 12, 13))  # истекла 30 дней назад — ещё можно
    assert lic.valid_until == date(2028, 12, 13)
    assert lic.is_active(date(2027, 12, 13))


def test_renew_expired_after_grace():
    lic = make_license()
    with pytest.raises(RenewalPeriodExpired):
        lic.renew(date(2027, 12, 14))


@pytest.mark.parametrize("prepare", [
    lambda lic: lic.suspend(date(2027, 11, 1)),
    lambda lic: lic.revoke("причина", date(2027, 11, 1)),
])
def test_cannot_renew_suspended_or_revoked(prepare):
    lic = make_license()
    prepare(lic)
    with pytest.raises(InvalidLicenseTransition):
        lic.renew(date(2027, 11, 1))
