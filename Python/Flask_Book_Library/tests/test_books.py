import unittest

from project.books.models import Book


class BookTests(unittest.TestCase):
    def test_creates_book_with_valid_data(self):
        book = Book("Dune", "Frank Herbert", 1965, "Sci-Fi")

        self.assertEqual(book.name, "Dune")
        self.assertEqual(book.author, "Frank Herbert")
        self.assertEqual(book.year_published, 1965)
        self.assertEqual(book.book_type, "Sci-Fi")
        self.assertEqual(book.status, "available")

    def test_accepts_explicit_status(self):
        book = Book("Dune", "Frank Herbert", 1965, "Sci-Fi", "loaned")

        self.assertEqual(book.status, "loaned")

    def test_rejects_missing_name(self):
        with self.assertRaises(ValueError):
            Book(None, "Frank Herbert", 1965, "Sci-Fi")

    def test_rejects_name_longer_than_column_limit(self):
        with self.assertRaises(ValueError):
            Book("B" * 65, "Frank Herbert", 1965, "Sci-Fi")

    def test_rejects_sql_injection_payload(self):
        with self.assertRaises(ValueError):
            Book("'; DROP TABLE books; --", "Author", 2024, "Novel")

    def test_rejects_javascript_payload(self):
        with self.assertRaises(ValueError):
            Book("<script>alert(1)</script>", "Author", 2024, "Novel")

    def test_rejects_publication_year_outside_valid_range(self):
        with self.assertRaises(ValueError):
            Book("Future", "Author", 10**100, "Novel")

    def test_rejects_extremely_long_author(self):
        with self.assertRaises(ValueError):
            Book("Title", "A" * 100000, 2024, "Novel")


if __name__ == "__main__":
    unittest.main()
