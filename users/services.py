import requests
from django.conf import settings


def _headers():
    return {
        "Authorization": f"Bearer {settings.STRIPE_SECRET_KEY}",
    }


def create_product(name):
    response = requests.post(
        f"{settings.STRIPE_API_URL}/products",
        headers=_headers(),
        data={"name": name},
    )
    response.raise_for_status()
    return response.json()


def create_price(amount, product_id):
    response = requests.post(
        f"{settings.STRIPE_API_URL}/prices",
        headers=_headers(),
        data={
            "unit_amount": int(amount * 100),
            "currency": "rub",
            "product": product_id,
        },
    )
    response.raise_for_status()
    return response.json()


def create_checkout_session(price_id):
    response = requests.post(
        f"{settings.STRIPE_API_URL}/checkout/sessions",
        headers=_headers(),
        data={
            "mode": "payment",
            "line_items[0][price]": price_id,
            "line_items[0][quantity]": 1,
            "success_url": settings.STRIPE_SUCCESS_URL,
            "cancel_url": settings.STRIPE_CANCEL_URL,
        },
    )
    response.raise_for_status()
    return response.json()


def retrieve_checkout_session(session_id):
    response = requests.get(
        f"{settings.STRIPE_API_URL}/checkout/sessions/{session_id}",
        headers=_headers(),
    )
    response.raise_for_status()
    return response.json()
