from unittest.mock import patch

from ynab.configuration import Configuration
from ynab.models.hybrid_transaction import HybridTransaction
from ynab.models.transaction_cleared_status import TransactionClearedStatus

from ynamazon.ynab_memo import YNAB_MEMO_LIMIT
from ynamazon.ynab_transactions import update_ynab_transaction


def test_update_ynab_transaction_truncates_long_single_line_memo() -> None:
    transaction = HybridTransaction.model_construct(
        id="transaction-id",
        amount=-1000,
        memo="",
        cleared=TransactionClearedStatus.CLEARED,
        approved=False,
        account_id="account-id",
        payee_id="old-payee-id",
        deleted=False,
        type="transaction",
        account_name="Credit Card",
    )
    order_marker = " | Order #111-0886910-2195428"
    memo = ("Very long Amazon item title " * 40) + order_marker

    with patch("ynamazon.ynab_transactions._update_transaction_api") as mock_update:
        update_ynab_transaction(
            transaction=transaction,
            memo=memo,
            payee_id="payee-id",
            configuration=Configuration(access_token="test-token"),
            budget_id="budget-id",
        )

    data = mock_update.call_args.args[3]
    assert len(data.transaction.memo) <= YNAB_MEMO_LIMIT
    assert data.transaction.memo.endswith(order_marker)
