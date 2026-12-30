import re


def validate_accent(value):
    """Allow only hex colors with WCAG AA contrast against white."""
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("Choose a six-digit hex color.")
    channels = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in channels]
    luminance = sum(c * w for c, w in zip(linear, (.2126, .7152, .0722)))
    if 1.05 / (luminance + .05) < 4.5:
        raise ValueError("Choose a darker color for readable white text.")
    return value.lower()
