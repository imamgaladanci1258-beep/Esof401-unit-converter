"""Pure conversion logic. No web framework here, so it is easy to test."""

# Every factor converts one unit into the base unit of its category.
FACTORS = {
    "length": {"m": 1.0, "km": 1000.0, "cm": 0.01, "mi": 1609.344, "ft": 0.3048, "in": 0.0254},
    "weight": {"kg": 1.0, "g": 0.001, "lb": 0.45359237, "oz": 0.028349523125},
}
TEMPERATURES = ("c", "f", "k")


class ConversionError(ValueError):
    """The user asked for a conversion that is not possible."""


def supported_units():
    units = {category: sorted(factors) for category, factors in FACTORS.items()}
    units["temperature"] = sorted(TEMPERATURES)
    return units


def convert(value, source, target):
    source, target = source.lower(), target.lower()
    if source in TEMPERATURES and target in TEMPERATURES:
        return _convert_temperature(value, source, target)
    for factors in FACTORS.values():
        if source in factors and target in factors:
            return value * factors[source] / factors[target]
    raise ConversionError(f"cannot convert from '{source}' to '{target}'")


def _convert_temperature(value, source, target):
    to_celsius = {"c": lambda v: v, "f": lambda v: (v - 32) * 5 / 9, "k": lambda v: v - 273.15}
    from_celsius = {"c": lambda v: v, "f": lambda v: v * 9 / 5 + 32, "k": lambda v: v + 273.15}
    celsius = to_celsius[source](value)
    if celsius < -273.15 - 1e-9:
        raise ConversionError("temperature is below absolute zero")
    return from_celsius[target](celsius)
