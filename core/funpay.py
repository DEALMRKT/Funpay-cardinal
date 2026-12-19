import os

def funpay_status():
    key = os.getenv("GOLDEN_KEY", "").strip()
    return {
        "key_configured": bool(key),
        "connection": "not_connected",
        "message": "Ключ задан. Подключение появится после настройки совместимого адаптера FunPay."
    }
