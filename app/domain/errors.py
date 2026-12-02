"""Ошибки предметной области.

Домен не знает про HTTP. Он только говорит, что пошло не так:
- NotFoundError     — объекта нет (слой presentation превратит это в 404);
- BusinessRuleError — нарушено бизнес-правило или уникальность (станет 409).

У каждой ошибки есть машинный `code` из api.md и понятное человеку `message`.
"""


class DomainError(Exception):
    code: str = "DOMAIN_ERROR"
    default_message: str = "Ошибка предметной области"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class NotFoundError(DomainError):
    """Объекта нет → 404."""


class BusinessRuleError(DomainError):
    """Запрос корректный, но нарушает правило → 409."""


# ---------- 404 ----------

class DroneNotFound(NotFoundError):
    code = "DRONE_NOT_FOUND"
    default_message = "Дрон не найден"


class PartNotFound(NotFoundError):
    code = "PART_NOT_FOUND"
    default_message = "Запчасть не найдена"


class CustomerNotFound(NotFoundError):
    code = "CUSTOMER_NOT_FOUND"
    default_message = "Покупатель не найден"


class LicenseNotFound(NotFoundError):
    code = "LICENSE_NOT_FOUND"
    default_message = "Лицензия не найдена"


# ---------- 409: уникальность ----------

class SkuAlreadyExists(BusinessRuleError):
    code = "SKU_ALREADY_EXISTS"
    default_message = "Дрон с таким sku уже есть"


class PhoneAlreadyExists(BusinessRuleError):
    code = "PHONE_ALREADY_EXISTS"
    default_message = "Покупатель с таким телефоном уже есть"


# ---------- 409: дроны ----------

class DroneNotAvailable(BusinessRuleError):
    code = "DRONE_NOT_AVAILABLE"
    default_message = "Дрон недоступен для покупки"


class DroneSold(BusinessRuleError):
    code = "DRONE_SOLD"
    default_message = "Проданный дрон изменять нельзя"


class InvalidDroneStatus(BusinessRuleError):
    code = "INVALID_DRONE_STATUS"
    default_message = "Статус можно менять только между in_stock и withdrawn"


# ---------- 409: покупка и лицензия покупателя ----------

class NoLicense(BusinessRuleError):
    code = "NO_LICENSE"
    default_message = "У покупателя нет действующей лицензии"


class LicenseSuspended(BusinessRuleError):
    code = "LICENSE_SUSPENDED"
    default_message = "Лицензия покупателя приостановлена"


class LicenseExpired(BusinessRuleError):
    code = "LICENSE_EXPIRED"
    default_message = "Лицензия покупателя истекла"


class LicenseRankTooLow(BusinessRuleError):
    code = "LICENSE_RANK_TOO_LOW"
    default_message = "Ранг лицензии ниже ранга дрона"


# ---------- 409: запчасти ----------

class PartPurposeMismatch(BusinessRuleError):
    code = "PART_PURPOSE_MISMATCH"
    default_message = "Тип запчасти не совпадает с типом дрона"


class PartAlreadyAttached(BusinessRuleError):
    code = "PART_ALREADY_ATTACHED"
    default_message = "Запчасть уже привязана к другому дрону"


# ---------- 409: выдача лицензий ----------

class DailyLimitReached(BusinessRuleError):
    code = "DAILY_LIMIT_REACHED"
    default_message = "За сегодня уже выдано максимальное число лицензий"


class CustomerUnderage(BusinessRuleError):
    code = "CUSTOMER_UNDERAGE"
    default_message = "Покупателю нет 18 лет на дату выдачи лицензии"


class ActiveLicenseExists(BusinessRuleError):
    code = "ACTIVE_LICENSE_EXISTS"
    default_message = "У покупателя уже есть действующая лицензия того же или более высокого ранга"


class InvalidLicenseTransition(BusinessRuleError):
    code = "INVALID_LICENSE_TRANSITION"
    default_message = "Из текущего статуса лицензии этот переход невозможен"


# ---------- 409: продление (наш дизайн, см. docs/license.md) ----------

class RenewalTooEarly(BusinessRuleError):
    code = "RENEWAL_TOO_EARLY"
    default_message = "Продлить лицензию можно не раньше чем за 30 дней до окончания срока"


class RenewalPeriodExpired(BusinessRuleError):
    code = "RENEWAL_PERIOD_EXPIRED"
    default_message = "Срок для продления истёк — нужна новая лицензия"
