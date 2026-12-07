from project import db, app
import re

# Validation patterns for SQL injection and XSS/JS payloads
SQL_INJECTION_PATTERN = re.compile(
    r"(--|;|\b(SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|UNION|EXEC|TRUNCATE)\b)",
    re.IGNORECASE
)
JS_INJECTION_PATTERN = re.compile(
    r"(<[^>]+>|javascript:|alert\(|onerror=|onload=)",
    re.IGNORECASE
)


def _validate_text(value, field, max_length, required=False, screen_payloads=False):
    if value is None:
        if required:
            raise ValueError(f"{field} is required")
        return None
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")
    if required and not value.strip():
        raise ValueError(f"{field} cannot be empty")
    if len(value) > max_length:
        raise ValueError(f"{field} cannot exceed {max_length} characters")
    if screen_payloads and SQL_INJECTION_PATTERN.search(value):
        raise ValueError(f"Potential SQL injection detected in {field.lower()}")
    if screen_payloads and JS_INJECTION_PATTERN.search(value):
        raise ValueError(f"Potential JavaScript injection detected in {field.lower()}")
    return value


def _validate_year(value):
    # bool is an int subclass, so reject it before the int check
    if isinstance(value, bool):
        raise TypeError("Year published must be an integer")
    if isinstance(value, int):
        year = value
    elif isinstance(value, str) and (
        value.isdigit() or (value.startswith('-') and value[1:].isdigit())
    ):
        year = int(value)
    else:
        raise TypeError("Year published must be an integer")
    if year < -4000 or year > 2100:
        raise ValueError("Year published is outside valid range")
    return year


# Book model
class Book(db.Model):
    __tablename__ = 'books'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, index=True)
    author = db.Column(db.String(64))
    year_published = db.Column(db.Integer) 
    book_type = db.Column(db.String(20))
    status = db.Column(db.String(20), default='available')

    def __init__(self, name, author, year_published, book_type, status='available'):
        self.name = _validate_text(name, "Book name", 64, required=True, screen_payloads=True)
        self.author = _validate_text(author, "Author", 64, screen_payloads=True)
        self.year_published = _validate_year(year_published)
        self.book_type = _validate_text(book_type, "Book type", 20)
        self.status = _validate_text(status, "Status", 20) or 'available'

    def __repr__(self):
        return f"Book(ID: {self.id}, Name: {self.name}, Author: {self.author}, Year Published: {self.year_published}, Type: {self.book_type}, Status: {self.status})"


with app.app_context():
    db.create_all()
