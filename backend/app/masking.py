"""Replace personal data before it is logged or sent to OpenAI. Names are not detected."""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
# 10 digits with optional country code; spaces or hyphens allowed.
PHONE = re.compile(r"(?<!\w)(\+\d{1,3}[\s-]?)?(\d[\s-]?){9}\d(?!\w)")
EMPLOYEE_ID = re.compile(r"\bVX\d{5}\b", re.IGNORECASE)
# "password is X", "pwd: X", "otp 123456". Only values containing a digit or symbol, so
# ordinary phrases such as "password is not working" are left alone.
SECRET = re.compile(r"\b(password|passwd|pwd|otp)(\s*(?:is|:|=|hai)?\s*)(?=\S*[\d@#$!%^&*])\S{4,}", re.IGNORECASE)


def mask(text: str) -> str:
    text = SECRET.sub(r"\1\2[SECRET]", text)
    text = EMPLOYEE_ID.sub("[EMPLOYEE_ID]", EMAIL.sub("[EMAIL]", text))
    return PHONE.sub("[PHONE]", text)
