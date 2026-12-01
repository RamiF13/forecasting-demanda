
def wmape(y_real, y_pred):
    """Recibe las ventas reales y las predichas, y devuelve el WMAPE como un número."""
    return (y_real - y_pred).abs().sum() / y_real.sum()

def bias(y_real, y_pred):
    """Recibe las ventas reales y las predichas, y devuelve el bias relativo. Negativo indica que el modelo subestima."""
    return (y_pred - y_real).sum() / y_real.sum()