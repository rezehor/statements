import csv
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models.aggregates import Sum
from statements.models import Account, Statement, StatementItem


def statement_import(file_handler) -> int:
    idx = 0
    # TODO: TASK → in case of errors database must not change
    # TODO: TASK → optimize database queries during import
    with transaction.atomic():
        reader = csv.DictReader(file_handler)

        accounts_cache = {}
        statements_cache = {}
        items_to_create = []

        for row in reader:
            if row['account'] not in accounts_cache:
                account, _ = Account.objects.get_or_create(
                    name=row['account'],
                    defaults={'currency': row['currency']}
                )
                accounts_cache[row['account']] = account
            account = accounts_cache[row['account']]

            if account.currency != row['currency']:
                raise ValidationError('Invalid currency currency ')

            statement_key = (account.id, row['date'])
            if statement_key not in statements_cache:
                statement, _ = Statement.objects.get_or_create(
                    account=account,
                    date=row['date'],
                )
                statements_cache[statement_key] = statement
            statement = statements_cache[statement_key]

            items_to_create.append(
                StatementItem(
                    statement=statement,
                    amount=row['amount'],
                    currency=row['currency'],
                    title=row.get('title', ''),
                    comments=row.get('comments', ''),
                )
            )
            idx += 1

        StatementItem.objects.bulk_create(items_to_create, batch_size=30000)

        account_ids = {item.statement.account_id for item in items_to_create}
        for account_id in account_ids:
            total_amount = (
                    StatementItem.objects
                    .filter(statement__account_id=account_id)
                    .aggregate(total=Sum('amount'))['total']
                    or Decimal('0')
            )
            Account.objects.filter(id=account_id).update(balance=total_amount)

    return idx
