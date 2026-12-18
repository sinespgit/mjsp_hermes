import numpy as np
import time

# "%d-%m-%Y_%H:%M:%S"
def datetime_to_int(datetimes, f="%Y-%m-%d %H:%M:%S"):
    ints = np.array(
        [
            time.mktime(time.strptime(s, f)) if s is not None else np.nan
            for s in datetimes
        ]
    )
    print(ints)
    return ints

default_fmts = ["%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"]

def datetime_to_int_general(datetimes): 
    for f in default_fmts:
        try:
            ints = datetime_to_int(datetimes, f)
            return ints
        except:
            continue
    raise ValueError("Could not convert datetimes to integers")


def to_unix_timestamp(value) -> float:
    """
    Converte um valor de tempo para unix timestamp (float).
    Aceita número (unix timestamp, formato antigo do SQLite), `datetime` ou string
    de data/hora do MariaDB (ex.: "2026-12-17T21:57:42.566979" ou "2026-12-17 21:57:42").
    Retorna `nan` para `None`.
    """
    import datetime as _dt

    if value is None:
        return float("nan")
    if isinstance(value, (int, float, np.integer, np.floating)):
        return float(value)
    if isinstance(value, _dt.datetime):
        return value.timestamp()
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            pass
        try:
            return _dt.datetime.fromisoformat(value).timestamp()
        except ValueError:
            pass
        for f in default_fmts:
            try:
                return time.mktime(time.strptime(value, f))
            except ValueError:
                continue
    raise ValueError(f"Could not convert {value!r} to unix timestamp")


def get_hostname() -> str:
    import socket

    return socket.gethostname()