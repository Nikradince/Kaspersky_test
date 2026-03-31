import io
import pytest
from openpyxl import load_workbook
from fastapi.testclient import TestClient

from processor import normalize, process_file
from excel import create_excel
from main import app

client = TestClient(app)


def test_normalize_same_lemma():
    assert normalize("жителем") == normalize("житель")
    assert normalize("городе") == normalize("город")
    assert normalize("бежал") == normalize("бежать")


def test_normalize_lowercase():
    assert normalize("Москва") == normalize("москва")


def make_file(*lines: str) -> io.BytesIO:
    return io.BytesIO("\n".join(lines).encode("utf-8"))


def test_process_single_word():
    global_count, line_counts = process_file(make_file("привет"))
    assert global_count["привет"] == 1
    assert line_counts["привет"] == [1]


def test_process_same_lemma():
    global_count, _ = process_file(make_file("житель жителем"))
    assert global_count["житель"] == 2


def test_process_ignores_punctuation():
    global_count, _ = process_file(make_file("привет, мир!"))
    assert "," not in global_count
    assert "!" not in global_count


def test_process_ignores_digits():
    global_count, _ = process_file(make_file("версия 3 финал"))
    assert "3" not in global_count


def test_process_multiple_lines():
    global_count, line_counts = process_file(make_file(
        "кот кот",
        "кот собака",
        "собака",
    ))
    assert global_count["кот"] == 3
    assert line_counts["кот"] == [2, 1, 0]

    assert global_count["собака"] == 2
    assert line_counts["собака"] == [0, 1, 1]


def test_process_line_counts_length():
    lines = ["слово раз", "слово два три", "четыре"]
    global_count, line_counts = process_file(make_file(*lines))
    for word in global_count:
        assert len(line_counts[word]) == len(lines)


def test_process_total_equals_sum():
    global_count, line_counts = process_file(make_file(
        "кот кот", "кот собака", "собака"
    ))
    for word in global_count:
        assert global_count[word] == sum(line_counts[word])


def test_process_empty_file():
    global_count, line_counts = process_file(make_file(""))
    assert global_count == {}



def load_rows(global_count, line_counts):
    stream = create_excel(global_count, line_counts)
    wb = load_workbook(stream, read_only=True)
    return [[cell.value for cell in row] for row in wb.active.rows]


def test_excel_header():
    rows = load_rows({}, {})
    assert rows[0] == ["word", "total_count", "line_counts"]


def test_excel_data():
    rows = load_rows({"кот": 3}, {"кот": [2, 1, 0]})
    assert rows[1] == ["кот", 3, "2,1,0"]


def test_excel_sorted():
    rows = load_rows({"я": 1, "а": 1}, {"я": [1], "а": [1]})
    words = [r[0] for r in rows[1:]]
    assert words == sorted(words)


def upload(content: str, filename: str = "test.txt"):
    return client.post(
        "/public/report/export",
        files={"file": (filename, io.BytesIO(content.encode("utf-8")), "text/plain")},
    )


def test_api_returns_200():
    assert upload("привет мир").status_code == 200


def test_api_content_type():
    response = upload("привет мир")
    assert "spreadsheetml" in response.headers["content-type"]


def test_api_rejects_non_txt():
    response = client.post(
        "/public/report/export",
        files={"file": ("data.csv", io.BytesIO(b"a,b"), "text/csv")},
    )
    assert response.status_code == 400


def test_api_excel_content():
    response = upload("кот кот\nкот собака")
    wb = load_workbook(io.BytesIO(response.content), read_only=True)
    rows = {row[0].value: row for row in wb.active.rows}
    assert rows["кот"][1].value == 3
    assert rows["кот"][2].value == "2,1"


def test_api_empty_file():
    response = upload("")
    assert response.status_code == 200
    wb = load_workbook(io.BytesIO(response.content), read_only=True)
    rows = list(wb.active.rows)
    assert len(rows) == 1