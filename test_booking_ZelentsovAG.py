import booking
import pytest
from unittest.mock import patch

@pytest.mark.parametrize("base_price, discount, count, expected", [
    (100, 10, 2, 180.0),
    (100, 0, 2, 200.0),
    (100, 10, 0, 0.0),
    (100, -10, 2, 200.0),
    (100, 110, 2, 0.0),
    (1e10, 10, 2, 1.8e10),
    (-100, 10, 2, ValueError),
])
def test_calc_price_basic(base_price, discount, count, expected):
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            booking.calc_price(base_price, discount, count)
    else:
        result = booking.calc_price(base_price, discount, count)
        assert result == expected

@pytest.mark.parametrize("event_id, seats_requested, expected", [
    (1, 10, True),
    (1, 20, True),
    (2, 10, False),
    (1, 0, ValueError),
    (4, 10, ValueError),
])
def test_check_availability(event_id, seats_requested, expected):
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            booking.check_availability(event_id, seats_requested)
    else:
        result = booking.check_availability(event_id, seats_requested)
        assert result == expected

@pytest.mark.parametrize("event_id, promo_code, expected", [
    (1, "SALE10", True),
    (49, "SALE10", True),
    (1, "INVALID", ValueError),
    (1, "EXPIRED_PROMO", False),
    (1, "USED_UP", False),
])
def test_apply_promo_code(event_id, promo_code, expected):
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            booking.apply_promo_code(event_id, promo_code)
    else:
        result = booking.apply_promo_code(event_id, promo_code)
        assert result == expected

@pytest.mark.parametrize("event_id, seats_requested, expected", [
    (1, 2, "BOOK-1-2-"),
    (56, 2, "BOOK-56-2-"),
    (1, 0, ValueError),
    (-1,5, ValueError),
    (1,-5, ValueError),
    (-1,-5, ValueError)
])
def test_generate_booking_ref(event_id, seats_requested, expected):
    if isinstance(expected, type) and issubclass(expected, Exception):
        with pytest.raises(expected):
            booking.generate_booking_ref(event_id, seats_requested)
    else:
        result = booking.generate_booking_ref(event_id, seats_requested)
        assert result.startswith(expected)
        assert len(result) > 10

def test_generate_booking_ref_uniqueness():
    ref1 = booking.generate_booking_ref(1, 2)
    ref2 = booking.generate_booking_ref(1, 2)
    assert ref1 != ref2

@patch('booking.smtplib.SMTP')
@pytest.mark.parametrize("email, expected", [
    ("test@example.com", True),
    ("fail@example.com", True),
])
def test_send_notification_email_success(mock_smtp, email, expected):
    result = booking.send_notification_email(email, "test details")
    
    mock_smtp.assert_called_once_with('localhost', timeout=5)
    mock_smtp.return_value.sendmail.assert_called_once_with("noreply@booking.com", email, 'Детали вашего бронирования:\ntest details')
    mock_smtp.return_value.quit.assert_called_once()
    assert result is True


@patch('booking.smtplib.SMTP')
def test_send_notification_email_network_error(mock_smtp):
    mock_smtp.side_effect = ConnectionError("Network down")
    result = booking.send_notification_email("test@example.com", "test details")
    assert result is False


@patch('booking.smtplib.SMTP')
def test_send_notification_email_unexpected_error(mock_smtp):
    mock_smtp.side_effect = Exception("Unexpected error")
    result = booking.send_notification_email("test@example.com", "test details")
    assert result is False
