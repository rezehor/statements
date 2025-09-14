from django.db.models.expressions import F
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from statements.models import StatementItem, Account


@receiver(post_save, sender=StatementItem)
def update_balance_on_save(sender, instance, created, **kwargs):
    delta = instance.amount if created else 0
    if delta:
        Account.objects.filter(pk=instance.statement.account_id).update(
            balance=F('balance') + delta
        )


@receiver(post_delete, sender=StatementItem)
def update_balance_on_delete(sender, instance, **kwargs):
    Account.objects.filter(pk=instance.statement.account_id).update(
        balance=F('balance') - instance.amount
    )
