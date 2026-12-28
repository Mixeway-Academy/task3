"""Rozszerzony zestaw testów jednostkowych klasy Book (project/books/models.py).

Testy opisują OCZEKIWANE zachowanie klasy. Jeśli klasa przyjmuje niepoprawne
dane, odpowiedni test ma się nie udać - w ten sposób ujawnia lukę.

Uruchomienie (w katalogu Flask_Book_Library):
    python -m unittest discover -s tests -v
"""
import os
import sys
import unittest
from datetime import date

from sqlalchemy.exc import IntegrityError

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from project import app, db  # noqa: E402
from project.books.models import Book  # noqa: E402


XSS_PAYLOADS = [
    "<script>alert('XSS')</script>",
    "<ScRiPt>alert(1)</sCrIpT>",
    "<script src=//evil.example/x.js></script>",
    "<scr<script>ipt>alert(1)</scr</script>ipt>",
    "<img src=x onerror=alert(1)>",
    "<svg/onload=alert(1)>",
    "<body onload=alert(1)>",
    "<iframe src=javascript:alert(1)>",
    "<a href=\"javascript:alert(1)\">klik</a>",
    "\"><script>alert(1)</script>",
    "'><img src=x onerror=alert(1)>",
    "\" onmouseover=\"alert(1)",
    "javascript:alert(1)//",
    "Harry Potter<script>",
    "&lt;script&gt;alert(1)&lt;/script&gt;",
    "{{7*7}}",
    "${7*7}",
]


def make_book(**overrides):
    """Tworzy książkę z poprawnymi danymi, podmieniając wskazane pola."""
    data = {
        'name': 'Pan Tadeusz',
        'author': 'Adam Mickiewicz',
        'year_published': 1834,
        'book_type': '5days',
    }
    data.update(overrides)
    return Book(**data)


class BookTestCase(unittest.TestCase):
    def assertRejected(self, **overrides):
        """Klasa Book powinna odrzucić podane dane wyjątkiem ValueError."""
        with self.assertRaises(ValueError):
            make_book(**overrides)


class DatabaseTestMixin:
    """Testy z bazą działają w transakcji, która jest zawsze wycofywana."""

    def setUp(self):
        self.context = app.app_context()
        self.context.push()

    def tearDown(self):
        db.session.rollback()
        db.session.remove()
        self.context.pop()


class BookValidDataTests(BookTestCase):
    """Poprawne dane."""

    def test_creates_book_with_all_fields(self):
        book = make_book()
        self.assertEqual(book.name, 'Pan Tadeusz')
        self.assertEqual(book.author, 'Adam Mickiewicz')
        self.assertEqual(book.year_published, 1834)
        self.assertEqual(book.book_type, '5days')

    def test_default_status_is_available(self):
        self.assertEqual(make_book().status, 'available')

    def test_accepts_borrowed_status(self):
        self.assertEqual(make_book(status='borrowed').status, 'borrowed')

    def test_accepts_polish_characters(self):
        self.assertEqual(make_book(name='Zażółć gęślą jaźń').name, 'Zażółć gęślą jaźń')

    def test_accepts_cyrillic(self):
        self.assertEqual(make_book(name='Война и мир').name, 'Война и мир')

    def test_accepts_apostrophe_in_author(self):
        self.assertEqual(make_book(author="O'Brien").author, "O'Brien")

    def test_accepts_hyphen_and_dots_in_author(self):
        self.assertEqual(make_book(author='J.R.R. Kowalska-Nowak').author, 'J.R.R. Kowalska-Nowak')

    def test_accepts_punctuation_in_name(self):
        name = 'Catch-22: A Novel (1st edition)!'
        self.assertEqual(make_book(name=name).name, name)

    def test_accepts_type_2days(self):
        self.assertEqual(make_book(book_type='2days').book_type, '2days')

    def test_accepts_type_5days(self):
        self.assertEqual(make_book(book_type='5days').book_type, '5days')

    def test_accepts_type_10days(self):
        self.assertEqual(make_book(book_type='10days').book_type, '10days')

    def test_converts_year_from_text(self):
        self.assertEqual(make_book(year_published='1999').year_published, 1999)

    def test_accepts_current_year(self):
        year = date.today().year
        self.assertEqual(make_book(year_published=year).year_published, year)

    def test_strips_surrounding_spaces(self):
        self.assertEqual(make_book(name='  Dune  ').name, 'Dune')

    def test_valid_edit(self):
        book = make_book()
        book.name = 'Dziady'
        book.year_published = 1823
        self.assertEqual(book.name, 'Dziady')
        self.assertEqual(book.year_published, 1823)


class BookInvalidDataTests(BookTestCase):
    """Niepoprawne dane."""

    def test_rejects_empty_name(self):
        self.assertRejected(name='')

    def test_rejects_whitespace_name(self):
        self.assertRejected(name='   ')

    def test_rejects_none_name(self):
        self.assertRejected(name=None)

    def test_rejects_numeric_name(self):
        self.assertRejected(name=12345)

    def test_rejects_list_as_name(self):
        self.assertRejected(name=['Pan Tadeusz'])

    def test_rejects_empty_author(self):
        self.assertRejected(author='')

    def test_rejects_none_author(self):
        self.assertRejected(author=None)

    def test_rejects_forbidden_characters(self):
        for char in '<>";&/\\=`{}$@#%^*|~':
            with self.subTest(char=char):
                self.assertRejected(name=f'Pan{char}Tadeusz')

    def test_rejects_non_numeric_year(self):
        self.assertRejected(year_published='abc')

    def test_rejects_year_zero(self):
        self.assertRejected(year_published=0)

    def test_rejects_negative_year(self):
        self.assertRejected(year_published=-5)

    def test_rejects_future_year(self):
        self.assertRejected(year_published=date.today().year + 1)

    def test_rejects_boolean_year(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.assertRejected(year_published=value)

    def test_rejects_none_year(self):
        self.assertRejected(year_published=None)

    def test_rejects_unknown_book_type(self):
        for value in ('7days', '5DAYS', '', None):
            with self.subTest(value=value):
                self.assertRejected(book_type=value)

    def test_rejects_empty_status(self):
        self.assertRejected(status='')

    def test_rejects_none_status(self):
        self.assertRejected(status=None)


class BookSqlInjectionTests(DatabaseTestMixin, BookTestCase):
    """Próby wstrzyknięcia kodu SQL."""

    def test_rejects_tautology_in_name(self):
        self.assertRejected(name="' OR '1'='1")

    def test_rejects_drop_table_in_name(self):
        self.assertRejected(name="Dune'; DROP TABLE books; --")

    def test_rejects_union_select_in_name(self):
        self.assertRejected(name="x' UNION SELECT * FROM customers --")

    def test_rejects_stacked_update_in_author(self):
        self.assertRejected(author="x'; UPDATE books SET status='borrowed'; --")

    def test_rejects_comment_sequence_in_name(self):
        self.assertRejected(name="admin'--")

    def test_rejects_comment_sequence_in_author(self):
        self.assertRejected(author="admin'--")

    def test_rejects_time_based_injection_in_name(self):
        self.assertRejected(name="1' AND SLEEP(5) --")

    def test_rejects_time_based_injection_in_author(self):
        self.assertRejected(author="1' AND SLEEP(5) --")

    def test_rejects_injection_in_year(self):
        self.assertRejected(year_published='1999 OR 1=1')

    def test_rejects_injection_in_book_type(self):
        self.assertRejected(book_type="5days' OR '1'='1")

    def test_rejects_injection_in_status(self):
        self.assertRejected(status="available'; DROP TABLE books; --")

    def test_apostrophe_is_stored_literally(self):
        """Zapytania są parametryzowane, więc apostrof nie zmienia ich treści."""
        name = "Test O'Reilly's Book"
        db.session.add(make_book(name=name))
        db.session.flush()
        db.session.expire_all()
        self.assertEqual(Book.query.filter_by(name=name).one().name, name)


class BookJavaScriptInjectionTests(BookTestCase):
    """Próby wstrzyknięcia kodu JavaScript (XSS)."""

    def test_rejects_payloads_in_name(self):
        for payload in XSS_PAYLOADS:
            with self.subTest(payload=payload):
                self.assertRejected(name=payload)

    def test_rejects_payloads_in_author(self):
        for payload in XSS_PAYLOADS:
            with self.subTest(payload=payload):
                self.assertRejected(author=payload)

    def test_rejects_script_in_year(self):
        self.assertRejected(year_published='<script>alert(1)</script>')

    def test_rejects_script_in_book_type(self):
        self.assertRejected(book_type='<script>alert(1)</script>')

    def test_rejects_script_in_status(self):
        self.assertRejected(status='<script>alert(1)</script>')

    def test_rejects_payloads_when_editing_name(self):
        book = make_book()
        for payload in XSS_PAYLOADS:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    book.name = payload
                self.assertEqual(book.name, 'Pan Tadeusz')

    def test_rejects_payloads_when_editing_author(self):
        book = make_book()
        for payload in XSS_PAYLOADS:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    book.author = payload
                self.assertEqual(book.author, 'Adam Mickiewicz')

    def test_rejects_script_when_editing_status(self):
        book = make_book()
        with self.assertRaises(ValueError):
            book.status = '<script>alert(1)</script>'


class BookExtremeTests(DatabaseTestMixin, BookTestCase):
    """Dane ekstremalne i wartości graniczne."""

    def test_accepts_name_with_64_characters(self):
        self.assertEqual(len(make_book(name='a' * 64).name), 64)

    def test_rejects_name_with_65_characters(self):
        self.assertRejected(name='a' * 65)

    def test_rejects_author_with_65_characters(self):
        self.assertRejected(author='a' * 65)

    def test_rejects_name_with_million_characters(self):
        self.assertRejected(name='a' * 1_000_000)

    def test_rejects_status_with_10000_characters(self):
        self.assertRejected(status='a' * 10_000)

    def test_rejects_year_above_64_bit_range(self):
        self.assertRejected(year_published=2 ** 63)

    def test_rejects_enormous_year(self):
        self.assertRejected(year_published=10 ** 100)

    def test_rejects_infinity_and_nan_as_year(self):
        for value in (float('inf'), float('-inf'), float('nan')):
            with self.subTest(value=value):
                self.assertRejected(year_published=value)

    def test_rejects_null_byte(self):
        self.assertRejected(name='Pan\x00Tadeusz')

    def test_rejects_zero_width_space(self):
        self.assertRejected(name='Pan\u200bTadeusz')

    def test_rejects_emoji(self):
        self.assertRejected(name='Pan Tadeusz \U0001F600')

    def test_rejects_fullwidth_html_characters(self):
        """Znaki pełnej szerokości po normalizacji Unicode dają < i >."""
        self.assertRejected(name='\uff1cscript\uff1ealert(1)\uff1c/script\uff1e')

    def test_duplicate_name_is_rejected_by_database(self):
        name = 'Test duplikatu nazwy'
        db.session.add(make_book(name=name))
        db.session.flush()
        db.session.add(make_book(name=name))
        with self.assertRaises(IntegrityError):
            db.session.flush()

    def test_creates_1000_objects(self):
        books = [make_book(name=f'Book {i}') for i in range(1000)]
        self.assertEqual(len({book.name for book in books}), 1000)


if __name__ == '__main__':
    unittest.main()
