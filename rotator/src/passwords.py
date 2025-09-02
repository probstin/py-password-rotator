import random, string

LOW = string.ascii_lowercase
UP = string.ascii_uppercase
DIG = string.digits
SPEC = "!#$%^&*()-_=+[]{};:,.?/\\~"  # '@' excluded


def classify(ch: str) -> str:
    if ch in LOW:
        return "L"
    if ch in UP:
        return "U"
    if ch in DIG:
        return "D"
    return "S"


def generate_password(length: int = 16) -> str:
    length = max(12, length)
    classes = [LOW, UP, DIG, SPEC]
    pwd = [random.choice(c) for c in classes]
    while len(pwd) < length:
        cset = random.choice(classes)
        ch = random.choice(cset)
        if ch == "@":  # just in case
            continue
        if len(pwd) >= 2:
            c1 = classify(pwd[-1])
            c2 = classify(pwd[-2])
            c3 = classify(ch)
            if c1 == c2 == c3:
                continue
        pwd.append(ch)
    random.shuffle(pwd)
    # ensure diversity
    if not any(c in pwd for c in LOW):
        pwd[0] = random.choice(LOW)
    if not any(c in pwd for c in UP):
        pwd[1] = random.choice(UP)
    if not any(c in pwd for c in DIG):
        pwd[2] = random.choice(DIG)
    if not any(c in pwd for c in SPEC):
        pwd[3] = random.choice(SPEC)
    return "".join(pwd)
