"""
Тесты для модуля

Как запускать тесты:
1. Убедитесь, что установлен pytest (pip install pytest)
2. Запустите тесты из командной строки в директории проекта:
   pytest test_booking_ZelentsovAG.py
3. Для получения более подробного вывода (verbose) используйте:
   pytest -v test_booking_ZelentsovAG.py
"""

import pytest
from unittest.mock import patch
import uuid
import smtplib


def calc_price(base_price: float, discount: float, count: int) -> float:
    """
    Рассчитывает итоговую сумму за count билетов с учетом базовой цены и возможной скидки.
    Учесть граничные случаи (количество билетов = 0, отрицательная скидка, большие числа).
    """
    if count <= 0:
        return 0.0
    if base_price < 0:
        raise ValueError("Базовая цена не может быть отрицательной")

    # Отрицательная скидка приравнивается к нулю
    if discount < 0:
        discount = 0.0
    # Скидка больше 100% приравнивается к 100%
    if discount > 100:
        discount = 100.0

    try:
        total = base_price * count
        final_price = total * (1 - discount / 100.0)
        return float(final_price)
    except OverflowError:
        # Обработка переполнения для очень больших чисел
        return float("inf")


@pytest.mark.parametrize(
    "base_price, discount, count, expected",
    [
        (100, 10, 2, 180.0),
        (100, 0, 2, 200.0),
        (100, 10, 0, 0.0),
        (100, -10, 2, 200.0),
        (100, 110, 2, 0.0),
        (1e10, 10, 2, 1.8e10),
        (-100, 10, 2, ValueError),
    ],
)
def test_calc_price_basic(base_price, discount, count, expected):
    """
    Проверяет функцию calc_price с различными комбинациями цены, скидки и количества.
    Проверяются обычные расчеты, нулевые значения, отрицательная скидка (игнорируется),
    скидка больше 100% (цена становится 0), большие числа и отрицательная базовая цена (вызывает ValueError).
    """
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            calc_price(base_price, discount, count)
    else:
        result = calc_price(base_price, discount, count)
        assert result == expected


def check_availability(event_id: int, seats_requested: int) -> bool:
    """
    Проверяет наличие свободных мест.
    При нехватке мест возвращает False, иначе — True.
    """
    if seats_requested <= 0:
        raise ValueError("Количество запрашиваемых мест должно быть больше 0")

    # Мок-заглушка обращения к БД для получения оставшихся билетов
    available_tickets_db = {1: 50, 2: 0, 3: 5}

    available = available_tickets_db.get(event_id)
    if available is None:
        raise ValueError("Событие не найдено")

    return available >= seats_requested


@pytest.mark.parametrize(
    "event_id, seats_requested, expected",
    [
        (1, 10, True),
        (1, 20, True),
        (2, 10, False),
        (1, 0, ValueError),
        (4, 10, ValueError),
    ],
)
def test_check_availability(event_id, seats_requested, expected):
    """
    Проверяет функцию check_availability для проверки доступности мест на мероприятии.
    Проверяет наличие достаточного количества мест, нехватку мест, запрос 0 мест (вызывает ValueError)
    и несуществующее событие (вызывает ValueError).
    """
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            check_availability(event_id, seats_requested)
    else:
        result = check_availability(event_id, seats_requested)
        assert result == expected


# Мок-репозиторий промокодов
_MOCK_PROMO_DB = {
    "SALE10": {"active": True, "limit": 100, "used": 50},
    "EXPIRED_PROMO": {"active": False, "limit": 100, "used": 10},
    "USED_UP": {"active": True, "limit": 5, "used": 5},
}


def apply_promo_code(order_id: int, promo_code: str) -> bool:
    """
    Применяет промокод к заказу, если он действителен.
    """
    promo = _MOCK_PROMO_DB.get(promo_code)

    if not promo:
        raise ValueError("Промокод не найден")

    if not promo["active"]:
        return False

    if promo["used"] >= promo["limit"]:
        return False

    promo["used"] += 1
    return True


@pytest.mark.parametrize(
    "event_id, promo_code, expected",
    [
        (1, "SALE10", True),
        (49, "SALE10", True),
        (1, "INVALID", ValueError),
        (1, "EXPIRED_PROMO", False),
        (1, "USED_UP", False),
    ],
)
def test_apply_promo_code(event_id, promo_code, expected):
    """
    Проверяет функцию apply_promo_code для применения промокода к событию.
    Проверяется успешное применение валидного промокода, несуществующий промокод (вызывает ValueError),
    а также промокоды с истекшим сроком действия или исчерпанным лимитом.
    """
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            apply_promo_code(event_id, promo_code)
    else:
        result = apply_promo_code(event_id, promo_code)
        assert result == expected


# Множество для хранения уже сгенерированных референсов (имитация уникальности в БД)
_generated_refs = set()


def generate_booking_ref(user_id: int, event_id: int) -> str:
    """
    Генерирует уникальный код/референс бронирования на основе идентификаторов пользователя и события.
    """
    global _generated_refs
    if user_id <= 0 or event_id <= 0:
        raise ValueError("Идентификаторы пользователя и события должны быть больше 0")
    # Генерируем случайный суффикс
    random_suffix = str(uuid.uuid4()).split("-")[0].upper()
    ref = f"BOOK-{user_id}-{event_id}-{random_suffix}"

    _generated_refs.add(ref)
    return ref


@pytest.mark.parametrize(
    "event_id, seats_requested, expected",
    [
        (1, 2, "BOOK-1-2-"),
        (56, 2, "BOOK-56-2-"),
        (1, 0, ValueError),
        (-1, 5, ValueError),
        (1, -5, ValueError),
        (-1, -5, ValueError),
    ],
)
def test_generate_booking_ref(event_id, seats_requested, expected):
    """
    Проверяет функцию generate_booking_ref для генерации уникального номера бронирования.
    Убеждается, что референс начинается с ожидаемого префикса и имеет достаточную длину.
    Также проверяет валидацию входных данных (отрицательные значения, 0 мест), вызывающую ValueError.
    """
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            generate_booking_ref(event_id, seats_requested)
    else:
        result = generate_booking_ref(event_id, seats_requested)
        assert result.startswith(expected)
        assert len(result) > 10


def test_generate_booking_ref_uniqueness():
    """
    Проверяет уникальность генерируемых номеров бронирования в generate_booking_ref.
    Генерирует два референса для одинаковых входных данных и проверяет, что они различаются.
    """
    ref1 = generate_booking_ref(1, 2)
    ref2 = generate_booking_ref(1, 2)
    assert ref1 != ref2


def send_notification_email(email: str, booking_details: dict) -> bool:
    """
    Отправляет уведомление на почту при успешном бронировании/оплате.
    """
    if not email or "@" not in email:
        return False

    body = f"Детали вашего бронирования:\n{booking_details}"

    try:
        server = smtplib.SMTP("localhost", timeout=5)
        server.sendmail("noreply@booking.com", email, body)
        server.quit()
        return True
    except (smtplib.SMTPException, ConnectionError, OSError) as e:
        print(
            f"Ошибка при отправке письма на {email}: недоступность почтового сервера или проблема с сетью ({e})"
        )
        return False
    except Exception as e:
        print(f"Непредвиденная ошибка при отправке письма на {email}: {e}")
        return False


@patch("smtplib.SMTP")
@pytest.mark.parametrize(
    "email, expected",
    [
        ("test@example.com", True),
        ("fail@example.com", True),
    ],
)
def test_send_notification_email_success(mock_smtp, email, expected):
    """
    Проверяет функцию send_notification_email на успешную отправку письма.
    Делаем mock для smtplib.SMTP, чтобы не отправлять реальные письма.
    Проверяет правильность вызова методов SMTP клиента (соединение, sendmail с правильными аргументами, quit)
    и возвращаемое значение (True при успехе).
    """
    result = send_notification_email(email, "test details")

    mock_smtp.assert_called_once_with("localhost", timeout=5)
    mock_smtp.return_value.sendmail.assert_called_once_with(
        "noreply@booking.com", email, "Детали вашего бронирования:\ntest details"
    )
    mock_smtp.return_value.quit.assert_called_once()
    assert result is True


@patch("smtplib.SMTP")
def test_send_notification_email_network_error(mock_smtp):
    """
    Проверяет поведение send_notification_email при сбое сети (ConnectionError).
    Имитирует ошибку соединения при инициализации SMTP клиента и проверяет,
    что функция корректно обрабатывает исключение и возвращает False.
    """
    mock_smtp.side_effect = ConnectionError("Network down")
    result = send_notification_email("test@example.com", "test details")
    assert result is False


@patch("smtplib.SMTP")
def test_send_notification_email_unexpected_error(mock_smtp):
    """
    Проверяет поведение send_notification_email при других неожиданных исключениях.
    Имитирует непредвиденную ошибку (Exception) и проверяет,
    что функция возвращает False.
    """
    mock_smtp.side_effect = Exception("Unexpected error")
    result = send_notification_email("test@example.com", "test details")
    assert result is False
