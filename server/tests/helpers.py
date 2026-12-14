ADVISOR = ("meera@garage.demo", "advisor123")
MECHANIC = ("imran@garage.demo", "mechanic123")
OWNER = ("ravi@garage.demo", "owner123")


def login(c, creds=ADVISOR):
    r = c.post("/api/auth/login", json={"email": creds[0], "password": creds[1]})
    assert r.status_code == 200, r.text
    return r


def ensure(c, creds=ADVISOR):
    """Log in only if this client has no live session (logging in is deliberately slow)."""
    if c.get("/api/auth/me").status_code != 200:
        login(c, creds)
