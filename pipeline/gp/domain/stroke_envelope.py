_LEAD_IN = 0.15
_LEAD_IN_START = 0.5


def envelope(i: int, n: int, cyclic: bool, taper: float) -> float:
    if cyclic or taper <= 0.0 or n < 2:
        return 1.0
    t = i / (n - 1)
    lead = _LEAD_IN_START + (1.0 - _LEAD_IN_START) * min(t / _LEAD_IN, 1.0)
    falloff = 1.0 - taper * t
    return max(min(lead, falloff), 0.05)
