# utils.py

def format_price(value):
    """
    Форматирует цену с разделением тысяч и двумя знаками после запятой.
    Пример: 25999.5 -> '25 999.50'
    """
    if value is None:
        return "-"
    try:
        return f"{value:,.2f}".replace(",", " ")
    except (TypeError, ValueError):
        return "-"
