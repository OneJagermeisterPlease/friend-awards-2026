from access_helpers import allow
from login_helpers import configure, login


def make_telegram_login(monkeypatch):
    configure(monkeypatch)

    def enter(client, subject, destination="/nominations"):
        response = login(client, subject, username=allow(subject), first_name="Участник")
        assert response.status_code == 200, response.text
        return destination if destination.startswith("/nominations") else "/nominations"

    return enter
