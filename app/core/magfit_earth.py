from math import cos, isfinite, radians, sin
from pymavlink.mavextra import get_mag_field_ef

def field_ned(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Enlem ve boylam sayı olmalıdır.") from exc
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Enlem veya boylam geçerli aralığın dışında.")
    field = get_mag_field_ef(lat, lon)
    if field is None or not all(v is not None and isfinite(v) for v in field):
        raise ValueError("Bu koordinatlar için manyetik alan verisi yok.")
    d, i, b = radians(field[0]), radians(field[1]), field[2] * 1000
    return b * cos(i) * cos(d), b * cos(i) * sin(d), b * sin(i)