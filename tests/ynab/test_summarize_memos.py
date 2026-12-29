"""Tests for single-line AI memo summarization and YNAB-only backfill."""

from datetime import date
from unittest.mock import MagicMock, patch

from ynab.configuration import Configuration
from ynab.models.hybrid_transaction import HybridTransaction
from ynab.models.payee import Payee
from ynab.models.transaction_cleared_status import TransactionClearedStatus

from ynamazon.main import _render_memo_diff, summarize_existing_memos
from ynamazon.settings import settings
from ynamazon.ynab_memo import YNAB_MEMO_LIMIT, is_amazon_memo, process_memo
from ynamazon.ynab_transactions import TempYnabTransaction, TempYnabTransactions


def _make_transaction(tx_id: str, tx_date: date, memo: str | None) -> TempYnabTransaction:
    hybrid = HybridTransaction.model_construct(
        id=tx_id,
        var_date=tx_date,
        amount=-25000,
        memo=memo,
        cleared=TransactionClearedStatus.CLEARED,
        approved=True,
        account_id="acct-1",
        payee_id="payee-amazon",
        deleted=False,
        type="transaction",
        account_name="Checking",
    )
    return TempYnabTransaction.model_validate(hybrid.to_dict())


def test_process_memo_summarizes_single_line_memo_and_preserves_order_marker(monkeypatch) -> None:
    monkeypatch.setattr(settings, "use_ai_summarization", True)
    memo = (
        "COWAY AP-1512HH Air Purifier Filter Replacement, Fresh Starter Pack ($29.99), "
        "Chemical Guys ACC138 Dilution Bottle 3 Pack ($12.99) | Order #111-1234567-1234567"
    )

    with patch("ynamazon.ynab_memo.generate_ai_summary") as mock_gen:
        mock_gen.return_value = "Coway Air Purifier Filter, Dilution Bottles (3)"
        result = process_memo(memo)

    assert result == "Coway Air Purifier Filter, Dilution Bottles (3) | Order #111-1234567-1234567"
    mock_gen.assert_called_once()
    called_items = mock_gen.call_args.kwargs["items"]
    assert called_items == [
        "COWAY AP-1512HH Air Purifier Filter Replacement, Fresh Starter Pack ($29.99)",
        "Chemical Guys ACC138 Dilution Bottle 3 Pack ($12.99)",
    ]


def test_process_memo_preserves_partial_prefix_on_single_line_memo(monkeypatch) -> None:
    monkeypatch.setattr(settings, "use_ai_summarization", True)
    memo = (
        "[Partial - order total $99.99] Very Long Product Title With Extra Words ($24.99) "
        "| Order #111-7654321-0000001"
    )

    with patch("ynamazon.ynab_memo.generate_ai_summary") as mock_gen:
        mock_gen.return_value = "Concise Product"
        result = process_memo(memo)

    assert result == "[Partial - order total $99.99] Concise Product | Order #111-7654321-0000001"


def test_process_memo_truncates_long_single_line_memo_when_ai_disabled(monkeypatch) -> None:
    monkeypatch.setattr(settings, "use_ai_summarization", False)
    marker = " | Order #111-0886910-2195428"
    memo = ("Very long Amazon item title " * 30) + marker

    result = process_memo(memo)

    assert len(result) <= YNAB_MEMO_LIMIT
    assert result.endswith(marker)


def test_is_amazon_memo() -> None:
    assert is_amazon_memo("Item ($10.00) | Order #111-1234567-1234567")
    assert is_amazon_memo(
        "Item\nhttps://www.amazon.com/gp/your-account/order-details?orderID=111-1234567-1234567"
    )
    assert not is_amazon_memo("Manual birthday gift note")


def test_summarize_existing_memos_filters_and_dry_run() -> None:
    payee = Payee.model_construct(id="payee-amazon", name="Amazon", deleted=False)
    txs = TempYnabTransactions(
        [
            _make_transaction("tx-empty", date(2026, 12, 20), None),
            _make_transaction("tx-manual", date(2026, 12, 20), "Manual note " * 15),
            _make_transaction("tx-short", date(2026, 12, 20), "Mug | Order #111-1111111-1111111"),
            _make_transaction(
                "tx-old",
                date(2025, 1, 1),
                ("Old verbose product description " * 5) + " | Order #111-2222222-2222222",
            ),
            _make_transaction(
                "tx-eligible-1",
                date(2026, 12, 10),
                ("First verbose Amazon item title " * 5) + " | Order #111-3333333-3333333",
            ),
            _make_transaction(
                "tx-eligible-2",
                date(2026, 12, 25),
                ("Second verbose Amazon item title " * 5) + " | Order #111-4444444-4444444",
            ),
        ]
    )

    mock_payees = MagicMock()
    mock_payees.get_named_payee.return_value = payee

    with (
        patch("ynamazon.main.Payees.get_by_budget", return_value=mock_payees),
        patch("ynamazon.main.TempYnabTransactions.get_by_payee", return_value=txs),
        patch("ynamazon.main.process_memo", return_value="Short item | Order #111-4444444-4444444"),
        patch("ynamazon.main.update_ynab_transaction") as mock_update,
    ):
        result = summarize_existing_memos(
            ynab_config=Configuration(access_token="test-token"),
            budget_id="budget-1",
            since=date(2026, 1, 1),
            min_length=80,
            limit=1,
            dry_run=True,
        )

    assert result.ynab_count == 1
    assert result.matched == 1
    assert result.updated == 0
    assert result.skipped == 1
    mock_update.assert_not_called()


def test_summarize_existing_memos_updates_when_non_interactive() -> None:
    payee = Payee.model_construct(id="payee-amazon", name="Amazon", deleted=False)
    tx = _make_transaction(
        "tx-1",
        date(2026, 12, 25),
        ("Verbose Amazon item description " * 5) + " | Order #111-5555555-5555555",
    )
    mock_payees = MagicMock()
    mock_payees.get_named_payee.return_value = payee

    with (
        patch("ynamazon.main.Payees.get_by_budget", return_value=mock_payees),
        patch(
            "ynamazon.main.TempYnabTransactions.get_by_payee",
            return_value=TempYnabTransactions([tx]),
        ),
        patch(
            "ynamazon.main.process_memo",
            return_value="Concise item | Order #111-5555555-5555555",
        ),
        patch("ynamazon.main.update_ynab_transaction") as mock_update,
    ):
        result = summarize_existing_memos(
            ynab_config=Configuration(access_token="test-token"),
            budget_id="budget-1",
            min_length=80,
            dry_run=False,
            non_interactive=True,
        )

    assert result.updated == 1
    assert result.skipped == 0
    mock_update.assert_called_once()
    assert mock_update.call_args.kwargs["memo"] == "Concise item | Order #111-5555555-5555555"


def test_render_memo_diff_separates_single_line_memos() -> None:
    diff = _render_memo_diff("Old long memo | Order #123", "Short memo | Order #123")
    lines = diff.splitlines()
    assert "-Old long memo | Order #123" in lines
    assert "+Short memo | Order #123" in lines


def test_summarize_existing_memos_sleeps_between_requests() -> None:
    payee = Payee.model_construct(id="payee-amazon", name="Amazon", deleted=False)
    txs = TempYnabTransactions(
        [
            _make_transaction(
                "tx-1",
                date(2026, 12, 24),
                ("First verbose Amazon item description " * 5) + " | Order #111-1111111-1111111",
            ),
            _make_transaction(
                "tx-2",
                date(2026, 12, 25),
                ("Second verbose Amazon item description " * 5) + " | Order #111-2222222-2222222",
            ),
        ]
    )
    mock_payees = MagicMock()
    mock_payees.get_named_payee.return_value = payee

    with (
        patch("ynamazon.main.Payees.get_by_budget", return_value=mock_payees),
        patch("ynamazon.main.TempYnabTransactions.get_by_payee", return_value=txs),
        patch("ynamazon.main.process_memo", return_value="Short item | Order #111-1111111-1111111"),
        patch("ynamazon.main.time.monotonic", side_effect=[100.0, 101.5, 104.5]),
        patch("ynamazon.main.time.sleep") as mock_sleep,
    ):
        summarize_existing_memos(
            ynab_config=Configuration(access_token="test-token"),
            budget_id="budget-1",
            min_length=80,
            delay=4.5,
            dry_run=True,
        )

    mock_sleep.assert_called_once_with(3.0)


def test_summarize_existing_memos_skips_sleep_when_elapsed_exceeds_delay() -> None:
    payee = Payee.model_construct(id="payee-amazon", name="Amazon", deleted=False)
    txs = TempYnabTransactions(
        [
            _make_transaction(
                "tx-1",
                date(2026, 12, 24),
                ("First verbose Amazon item description " * 5) + " | Order #111-1111111-1111111",
            ),
            _make_transaction(
                "tx-2",
                date(2026, 12, 25),
                ("Second verbose Amazon item description " * 5) + " | Order #111-2222222-2222222",
            ),
        ]
    )
    mock_payees = MagicMock()
    mock_payees.get_named_payee.return_value = payee

    with (
        patch("ynamazon.main.Payees.get_by_budget", return_value=mock_payees),
        patch("ynamazon.main.TempYnabTransactions.get_by_payee", return_value=txs),
        patch("ynamazon.main.process_memo", return_value="Short item | Order #111-1111111-1111111"),
        patch("ynamazon.main.time.monotonic", side_effect=[100.0, 106.0, 106.0]),
        patch("ynamazon.main.time.sleep") as mock_sleep,
    ):
        summarize_existing_memos(
            ynab_config=Configuration(access_token="test-token"),
            budget_id="budget-1",
            min_length=80,
            delay=4.5,
            dry_run=True,
        )

    mock_sleep.assert_not_called()


def test_generate_ai_summary_retries_on_transient_errors(monkeypatch) -> None:
    from pydantic import SecretStr

    from ynamazon.ynab_memo import generate_ai_summary

    monkeypatch.setattr(settings, "openai_api_key", SecretStr("test-key"))
    monkeypatch.setattr(settings, "openai_model", "gemini-3.5-flash-lite")

    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Short summary"))]

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = [
        ConnectionError("temporary blip"),
        mock_response,
    ]

    with (
        patch("ynamazon.ynab_memo._create_openai_client", return_value=mock_client),
        patch("ynamazon.ynab_memo.time.sleep") as mock_sleep,
    ):
        result = generate_ai_summary(
            items=["Some verbose Amazon item"],
            order_url="| Order #111-1234567-1234567",
        )

    assert result == "Short summary"
    assert mock_client.chat.completions.create.call_count == 2
    mock_sleep.assert_called_once_with(2.0)


def test_summarize_existing_memos_filters_by_since_and_until() -> None:
    payee = Payee.model_construct(id="payee-amazon", name="Amazon", deleted=False)
    txs = TempYnabTransactions(
        [
            _make_transaction(
                "tx-before",
                date(2026, 9, 15),
                ("Before range verbose item description " * 4) + " | Order #111-1111111-1111111",
            ),
            _make_transaction(
                "tx-in-range",
                date(2026, 10, 20),
                ("In range verbose item description " * 4) + " | Order #111-2222222-2222222",
            ),
            _make_transaction(
                "tx-after",
                date(2026, 12, 1),
                ("After range verbose item description " * 4) + " | Order #111-3333333-3333333",
            ),
        ]
    )
    mock_payees = MagicMock()
    mock_payees.get_named_payee.return_value = payee

    with (
        patch("ynamazon.main.Payees.get_by_budget", return_value=mock_payees),
        patch("ynamazon.main.TempYnabTransactions.get_by_payee", return_value=txs),
        patch(
            "ynamazon.main.process_memo",
            return_value="Short item | Order #111-2222222-2222222",
        ),
        patch("ynamazon.main.update_ynab_transaction") as mock_update,
    ):
        result = summarize_existing_memos(
            ynab_config=Configuration(access_token="test-token"),
            budget_id="budget-1",
            since=date(2026, 10, 1),
            until=date(2026, 11, 15),
            min_length=80,
            dry_run=False,
            non_interactive=True,
        )

    assert result.ynab_count == 1
    assert result.updated == 1
    mock_update.assert_called_once()
    assert mock_update.call_args.kwargs["transaction"].id == "tx-in-range"
