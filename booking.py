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
        return float('inf')


def check_availability(event_id: int, seats_requested: int) -> bool:
    """
    Проверяет наличие свободных мест.
    При нехватке мест возвращает False, иначе — True.
    """
    if seats_requested <= 0:
        raise ValueError("Количество запрашиваемых мест должно быть больше 0")
        
    # Мок-заглушка обращения к БД для получения оставшихся билетов
    available_tickets_db = {
        1: 50,
        2: 0,
        3: 5
    }
    
    available = available_tickets_db.get(event_id)
    if available is None:
        raise ValueError("Событие не найдено")
    
    return available >= seats_requested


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
    random_suffix = str(uuid.uuid4()).split('-')[0].upper()
    ref = f"BOOK-{user_id}-{event_id}-{random_suffix}"
    
    _generated_refs.add(ref)
    return ref


def send_notification_email(email: str, booking_details: dict) -> bool:
    """
    Отправляет уведомление на почту при успешном бронировании/оплате.
    """
    if not email or "@" not in email:
        return False
        
    body = f"Детали вашего бронирования:\n{booking_details}"
    
    try:
        server = smtplib.SMTP('localhost', timeout=5)
        server.sendmail("noreply@booking.com", email, body)
        server.quit()
        return True
    except (smtplib.SMTPException, ConnectionError, OSError) as e:
        print(f"Ошибка при отправке письма на {email}: недоступность почтового сервера или проблема с сетью ({e})")
        return False
    except Exception as e:
        print(f"Непредвиденная ошибка при отправке письма на {email}: {e}")
        return False
