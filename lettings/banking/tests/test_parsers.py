from datetime import date
from decimal import Decimal
from pathlib import Path

from django.test import SimpleTestCase

from banking import parsers
from banking.parsers import ColumnMap, NeedsColumnMap, StatementError, parse_amount, parse_date, parse_statement

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
D = Decimal


def sample(name) -> bytes:
    return (SAMPLES / name).read_bytes()


class BoiParserTests(SimpleTestCase):
    def test_boi_365_sample(self):
        result = parse_statement(sample("boi_365_recent_transactions.csv"), bank="boi")
        self.assertEqual(result.detected_format, "boi_365")
        self.assertEqual(result.label, "Bank of Ireland 365 Online CSV")
        self.assertEqual(result.rows_total, 7)  # the blank line is ignored
        self.assertEqual(len(result.credits), 4)
        self.assertEqual(result.debits_skipped, 3)
        self.assertEqual(result.invalid, [])
        first = result.credits[0]
        self.assertEqual(first.booking_date, date(2026, 11, 29))
        self.assertEqual(first.amount, D("650.00"))
        self.assertEqual(first.narrative, "365 ONLINE AOIFE BYRNE RK7M3QX")  # BOM stripped from the heading
        self.assertEqual(first.balance_after, D("9770.15"))
        self.assertEqual(first.counterparty_name, "AOIFE BYRNE")
        self.assertEqual(first.reference_text, "RK7M3QX")
        lodgement = result.credits[-1]
        self.assertEqual(lodgement.amount, D("1200.00"))  # "1,200.00" thousands separator
        self.assertEqual((result.first_date, result.last_date), (date(2026, 11, 28), date(2026, 12, 3)))

    def test_debits_are_dropped_not_returned(self):
        result = parse_statement(sample("boi_365_recent_transactions.csv"))
        narratives = " ".join(c.narrative for c in result.credits)
        for debit in ("LEESIDE", "PLUMBING", "HARDWARE"):
            self.assertNotIn(debit, narratives)
        self.assertTrue(all(c.amount > 0 for c in result.credits))

    def test_business_on_line_with_preamble_and_footer(self):
        result = parse_statement(sample("boi_bol_statement.csv"), bank="boi")
        self.assertEqual(result.detected_format, "boi_bol")
        self.assertEqual(len(result.credits), 2)
        self.assertEqual(result.debits_skipped, 2)
        self.assertEqual(len(result.invalid), 1)  # "Closing balance" footer
        mary = result.credits[1]
        self.assertEqual(mary.amount, D("1300.00"))  # "€1,300.00"
        self.assertEqual(mary.value_date, date(2026, 12, 2))
        self.assertEqual(mary.counterparty_name, "MARY WALSH")

    def test_business_on_line_hint_with_unknown_columns_asks_for_a_map(self):
        text = "Stmt,Info,Lodged\n01/12/2026,J MURPHY,650.00\n"
        with self.assertRaises(NeedsColumnMap) as ctx:
            parse_statement(text, fmt="boi_bol")
        self.assertIn("Business On Line", str(ctx.exception))


class GenericParserTests(SimpleTestCase):
    def test_unrecognised_headings_need_a_column_map(self):
        with self.assertRaises(NeedsColumnMap) as ctx:
            parse_statement(sample("generic_semicolon.csv"))
        need = ctx.exception
        self.assertEqual(need.headers, ["Txn day", "Info", "Sum", "Running total"])
        self.assertEqual(need.header_index, 1)  # below the "Exported ..." preamble line
        self.assertEqual(need.sample[0][1], "GIRO CREDIT M KELLY RM6PXD3")

    def test_column_map_with_signed_amounts_decimal_commas_and_month_names(self):
        column_map = ColumnMap(date=0, description=[1], amount=2, balance=3, header_index=1)
        result = parse_statement(sample("generic_semicolon.csv"), column_map=column_map)
        self.assertEqual(result.detected_format, "generic")
        self.assertEqual([c.amount for c in result.credits], [D("650.00"), D("1360.00")])
        self.assertEqual(result.credits[0].booking_date, date(2026, 12, 1))
        self.assertEqual(result.credits[0].balance_after, D("3210.40"))
        self.assertEqual(result.debits_skipped, 1)
        self.assertEqual(result.invalid, [(7, "no date")])  # the "Total" footer

    def test_wrong_column_map_is_explained(self):
        column_map = ColumnMap(date=1, description=[0], amount=2, header_index=1)
        with self.assertRaises(NeedsColumnMap) as ctx:
            parse_statement(sample("generic_semicolon.csv"), column_map=column_map)
        self.assertIn("couldn't read any dates", str(ctx.exception))

    def test_choosing_generic_always_shows_the_map_with_a_suggestion(self):
        with self.assertRaises(NeedsColumnMap) as ctx:
            parse_statement(sample("boi_365_recent_transactions.csv"), fmt="generic")
        self.assertEqual(ctx.exception.suggested.credit, 3)

    def test_common_bank_headings_are_recognised(self):
        aib_style = (
            "Posted Account,Posted Transactions Date,Description1,Description2,Description3,Debit Amount,Credit Amount,"
            "Balance,Posted Currency,Transaction Type\n"
            "93-11-52 12345678,01/12/2026,SEPA CREDIT,AOIFE BYRNE,RK7M3QX,,650.00,1650.00,EUR,Credit\n"
            "93-11-52 12345678,02/12/2026,DD,ENERGY CO,,80.00,,1570.00,EUR,Debit\n"
        )
        result = parse_statement(aib_style)
        self.assertEqual(result.detected_format, "csv")
        self.assertEqual(len(result.credits), 1)
        self.assertEqual(result.credits[0].narrative, "SEPA CREDIT AOIFE BYRNE RK7M3QX")

    def test_signed_amount_column_and_pending_rows(self):
        revolut_style = (
            "Type,Product,Started Date,Completed Date,Description,Amount,Fee,Currency,State,Balance\n"
            "TRANSFER,Current,2026-12-01 09:12:00,2026-12-01 09:13:00,Transfer from AOIFE BYRNE,650.00,0.00,EUR,COMPLETED,1650.00\n"
            "CARD_PAYMENT,Current,2026-12-02 10:00:00,2026-12-02 10:00:00,Coffee,-3.40,0.00,EUR,COMPLETED,1646.60\n"
            "TRANSFER,Current,2026-12-03 09:12:00,,Transfer from X,10.00,0.00,EUR,PENDING,\n"
        )
        result = parse_statement(revolut_style)
        self.assertEqual(len(result.credits), 1)
        self.assertEqual(result.credits[0].booking_date, date(2026, 12, 1))
        self.assertEqual(result.debits_skipped, 1)
        self.assertEqual(result.invalid, [(4, "not completed")])

    def test_remembered_map_applies_to_the_same_layout(self):
        remembered = {
            "headers": ["txn day", "info", "sum", "running total"],
            "map": ColumnMap(date=0, description=[1], amount=2, balance=3).to_dict(),
        }
        result = parse_statement(sample("generic_semicolon.csv"), remembered=remembered)
        self.assertEqual(result.detected_format, "saved_map")
        self.assertEqual(len(result.credits), 2)
        with self.assertRaises(NeedsColumnMap):  # a different layout still asks
            parse_statement("When,Who,Paid\n01/12/2026,X,5.00\n", remembered=remembered)

    def test_headerless_file_with_preamble(self):
        text = "Account 12345678\n01/12/2026,J MURPHY RK7M3QX,650.00\n02/12/2026,SHOP,-5.00\n"
        with self.assertRaises(NeedsColumnMap) as ctx:
            parse_statement(text)
        self.assertEqual(ctx.exception.header_index, -1)
        self.assertEqual(ctx.exception.headers, ["Column 1", "Column 2", "Column 3"])
        result = parse_statement(text, column_map=ColumnMap(date=0, description=[1], amount=2, header_index=-1))
        self.assertEqual(result.rows_total, 2)  # the preamble line isn't counted
        self.assertEqual(len(result.credits), 1)

    def test_preamble_with_dates_and_money_words_is_not_taken_for_headings(self):
        text = (
            "Statement date,05/12/2026,Credit interest,0.00\n"
            "Date,Details,Debit,Credit,Balance\n"
            '01/12/2026,"J MURPHY\nRK7M3QX",,650.00,1000.00\n'
        )
        result = parse_statement(text)
        self.assertEqual(result.detected_format, "boi_365")
        self.assertEqual(result.credits[0].narrative, "J MURPHY RK7M3QX")  # line break inside quotes

    def test_tab_delimited(self):
        text = "Date\tDetails\tDebit\tCredit\tBalance\n01/12/2026\tJ MURPHY\t\t650.00\t1000.00\n"
        result = parse_statement(text)
        self.assertEqual(result.detected_format, "boi_365")
        self.assertEqual(result.credits[0].amount, D("650.00"))


class EncodingTests(SimpleTestCase):
    def test_utf16_export(self):
        text = sample("boi_365_recent_transactions.csv").decode("utf-8-sig")
        result = parse_statement(text.encode("utf-16"))
        self.assertEqual(len(result.credits), 4)

    def test_windows_1252_export(self):
        text = "Date,Details,Debit,Credit,Balance\n01/12/2026,SEÁN Ó BRIAIN RENT,,650.00,1000.00\n"
        result = parse_statement(text.encode("cp1252"))
        self.assertEqual(result.credits[0].narrative, "SEÁN Ó BRIAIN RENT")

    def test_pdf_and_excel_are_refused_kindly(self):
        with self.assertRaisesMessage(StatementError, "PDF"):
            parse_statement(b"%PDF-1.7 ...")
        with self.assertRaisesMessage(StatementError, "Excel"):
            parse_statement(b"PK\x03\x04 ...")
        with self.assertRaisesMessage(StatementError, "empty"):
            parse_statement(b"\n\n")


class ValueParsingTests(SimpleTestCase):
    def test_amounts(self):
        cases = {
            "€1,234.56": D("1234.56"),
            "1.234,56": D("1234.56"),
            "1 234,56": D("1234.56"),
            "650,00": D("650.00"),
            "(12.00)": D("-12.00"),
            "12.00 DR": D("-12.00"),
            "EUR 1,300.00 CR": D("1300.00"),
            "-5": D("-5.00"),
            "−85.00": D("-85.00"),
            "12-": D("-12.00"),
            "": None,
            "n/a": None,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_amount(text), expected)

    def test_dates(self):
        cases = {
            "05/12/2026": date(2026, 12, 5),
            "05/12/26": date(2026, 12, 5),
            "2026-12-05": date(2026, 12, 5),
            "2026-12-05 10:23:45": date(2026, 12, 5),
            "05-Dec-2026": date(2026, 12, 5),
            "5 Sept 2026": date(2026, 9, 5),
            "31/02/2026": None,
            "Total": None,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_date(text), expected)

    def test_us_dates_only_when_chosen(self):
        self.assertEqual(parse_date("12/05/2026"), date(2026, 5, 12))
        self.assertEqual(parse_date("12/05/2026", "mm/dd/yyyy"), date(2026, 12, 5))

    def test_split_narrative(self):
        self.assertEqual(
            parsers.split_narrative("SEPA CREDIT TRANSFER J O'BRIEN RK7M3QX RENT DEC"), ("J O'BRIEN", "RK7M3QX")
        )
        self.assertEqual(parsers.split_narrative("TFR FROM P KELLY REF: ROOM 3"), ("P KELLY", "ROOM 3"))
        self.assertEqual(parsers.split_narrative("CASH LODGEMENT 1042"), ("", ""))


class FingerprintTests(SimpleTestCase):
    def test_fingerprints_are_stable_and_keep_identical_rows_apart(self):
        text = "Date,Details,Debit,Credit,Balance\n01/12/2026,J MURPHY,,650.00,\n01/12/2026,J MURPHY,,650.00,\n"
        first = parsers.fingerprints(parse_statement(text).credits)
        second = parsers.fingerprints(parse_statement(text).credits)
        self.assertEqual(first, second)
        self.assertNotEqual(first[0], first[1])

    def test_provider_ids_win(self):
        credit = parsers.ParsedTransaction(date(2026, 12, 1), D("650.00"), "J MURPHY", external_id="tx-1")
        moved = parsers.ParsedTransaction(date(2026, 12, 2), D("650.00"), "J MURPHY (edited)", external_id="tx-1")
        self.assertEqual(parsers.fingerprints([credit]), parsers.fingerprints([moved]))
