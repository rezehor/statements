from decimal import Decimal
from django.db import models
from django.db.models import Sum, Case, When, F, DecimalField, Value
from django.db.models.functions import TruncMonth, Coalesce


def report_turnover_by_year_month(period_begin, period_end) -> dict:
    # TODO: TASK → make report using 1 database query without any math in python
    queryset = (
        StatementItem.objects
        .filter(statement__date__range=[period_begin, period_end])
        .annotate(month=TruncMonth('statement__date'))
        .values('month', 'currency')
        .annotate(
            incomes=Coalesce(
                Sum(
                    Case(
                        When(amount__gt=0, then=F('amount')),
                        output_field=DecimalField(),
                    )
                ),
                Value(Decimal('0'), output_field=DecimalField()),
            ),
            expenses=Coalesce(
                -Sum(
                    Case(
                        When(amount__lt=0, then=F('amount')),
                        output_field=DecimalField(),
                    )
                ),
                Value(Decimal('0'), output_field=DecimalField()),
            ),
        )
    )

    report = {}
    for row in queryset:
        year_month = row['month'].strftime('%Y-%m')
        currency = row['currency']
        incomes = row['incomes']
        expenses = row['expenses']
        if year_month not in report:
            report[year_month] = {'incomes': {}, 'expenses': {}}
        if incomes:
            report[year_month]['incomes'][currency] = float(incomes)
        if expenses:
            report[year_month]['expenses'][currency] = float(expenses)
    return report


class Account(models.Model):
    name = models.CharField(max_length=100)
    currency = models.CharField(max_length=3)
    # TODO: TASK → add field balance that will update automatically
    balance = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    def __str__(self):
        return f'{self.name}[{self.currency}]'


class Statement(models.Model):
    account = models.ForeignKey(Account, on_delete=models.PROTECT)
    date = models.DateField()
    # TODO: TASK → make sure that account and date is unique on database level

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['account', 'date'],
                name='unique_account_date'
            )
        ]

    def __str__(self):
        return f'{self.account} → {self.date}'


class StatementItem(models.Model):
    statement = models.ForeignKey(Statement, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3)
    title = models.CharField(max_length=100)
    # TODO:  TASK → add field comments (type text)
    comments = models.TextField(blank=True, null=True)

    def __str__(self):
        return f'[{self.statement}] {self.amount} {self.currency} → {self.title}'
