import sys
import smtplib
import socket
import dns.resolver


SMTP_TIMEOUT = 10
SMTP_FROM = "check@example.com"

#извлекает домен из email-адреса
def extract_domain(email: str) -> str | None:
    parts = email.strip().split("@")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return None
    return parts[1]


#возвращает список MX-серверов домена, отсортированных по приоритету
def get_mx_records(domain: str) -> list[str]:
    try:
        records = dns.resolver.resolve(domain, "MX")
        return [str(r.exchange).rstrip(".") for r in sorted(records, key=lambda r: r.preference)]
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.exception.DNSException):
        return []

#проверяет, существует ли домен
def domain_exists(domain: str) -> bool:
    try:
        dns.resolver.resolve(domain, "A")
        return True
    except dns.resolver.NXDOMAIN:
        return False
    except dns.exception.DNSException:
        #нет A-записи, но домен может существовать — проверим через MX
        try:
            dns.resolver.resolve(domain, "MX")
            return True
        except dns.exception.DNSException:
            return False

#проводит SMTP handshake и проверяет существование пользователя
def smtp_check(email: str, mx_host: str) -> tuple[bool, str]:
    try:
        with smtplib.SMTP(timeout=SMTP_TIMEOUT) as smtp:
            smtp.connect(mx_host, 25)
            smtp.ehlo_or_helo_if_needed()
            smtp.mail(SMTP_FROM)
            code, message = smtp.rcpt(email)

            if code == 250:
                return True, "пользователь существует"
            elif code == 550:
                return False, "пользователь не существует"
            else:
                return True, f"сервер ответил: {code}"

    except smtplib.SMTPConnectError:
        return True, "не удалось подключиться к SMTP (порт закрыт)"
    except smtplib.SMTPServerDisconnected:
        return True, "сервер разорвал соединение"
    except socket.timeout:
        return True, "таймаут соединения"
    except OSError:
        return True, "сетевая ошибка"

#основная функция проверки одного email
def check_email(email: str) -> str:
    domain = extract_domain(email)

    if not domain:
        return "некорректный формат email"

    if not domain_exists(domain):
        return "домен отсутствует"

    mx_records = get_mx_records(domain)

    if not mx_records:
        return "MX-записи отсутствуют или некорректны"

#SMTP-проверка через первый (приоритетный) MX-сервер
    success, detail = smtp_check(email, mx_records[0])

    if success:
        return f"домен валиден ({detail})"
    else:
        return f"домен валиден, но {detail}"

#читает список email-адресов из файла
def read_emails(filepath: str) -> list[str]:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Файл не найден: {filepath}")
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование: python email_checker.py emails.txt")
        sys.exit(1)

    emails = read_emails(sys.argv[1])

    if not emails:
        print("Список email пустой.")
        sys.exit(1)

    print(f"\nПроверяем {len(emails)} адрес(ов)...\n")
    print(f"{'Email':<35} {'Статус'}")
    print("-" * 70)

    for email in emails:
        status = check_email(email)
        print(f"{email:<35} {status}")

    print()
