"""Keep bank credits consistent with the rent ledger.

If a payment linked to a bank credit is deleted in the ledger (by hand, or by another module),
the credit goes back to "unmatched" so the landlord sees it again, with a note in its history.
"""

from django.db.models.signals import pre_delete
from django.dispatch import receiver

from ledger.models import Payment

from .models import BankTransaction, TransactionEvent


@receiver(pre_delete, sender=Payment, dispatch_uid="banking_release_deleted_payment")
def release_bank_transaction(sender, instance, **kwargs):
    for txn in BankTransaction.objects.filter(payment_id=instance.pk):
        BankTransaction.objects.filter(pk=txn.pk).update(
            status=BankTransaction.Status.UNMATCHED,
            payment_created=False,
            split_house=False,
            match_rule="",
            match_confidence=0,
            match_reason="The payment was deleted in the rent ledger.",
            matched_at=None,
            matched_by=None,
        )
        TransactionEvent.objects.create(
            transaction=txn,
            action=TransactionEvent.Action.PAYMENT_DELETED,
            note=f"Payment of €{instance.amount} received {instance.received_on:%d %b %Y} was deleted.",
        )
