from report import print_summary


def test_print_summary_of_the_real_file(capsys):
    counts = {"read": 1200, "duplicates": 36, "bad_quantity": 10, "written": 1154}
    print_summary(counts)
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "read          1,200",
        "duplicates       36",
        "bad_quantity     10",
        "written       1,154",
    ]
