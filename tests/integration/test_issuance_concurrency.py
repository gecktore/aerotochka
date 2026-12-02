"""Задание «со звёздочкой»: лимит не пробивается при одновременной выдаче.

10 потоков одновременно выдают лицензии 10 разным покупателям. У каждого
потока своё соединение с базой — для SQLite это то же самое, что разные
процессы. Должно пройти ровно 3 выдачи, остальные — DAILY_LIMIT_REACHED,
и ни одной ошибки «database is locked».
"""

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from app.application.dto import CustomerCreate
from app.application.use_cases.customers import CustomerUseCases
from app.application.use_cases.licenses import LicenseUseCases
from app.domain.enums import FlightRank
from app.domain.errors import DailyLimitReached
from app.infrastructure.unit_of_work import SqlAlchemyUnitOfWork

THREADS = 10
LIMIT = 3


def test_parallel_issuance_respects_daily_limit(session_factory, clock):
    customers = CustomerUseCases(SqlAlchemyUnitOfWork(session_factory), clock)
    customer_ids = [
        customers.create(CustomerCreate(
            full_name=f"Покупатель {i}", phone=f"+7900000{i:04d}", birth_date=date(1990, 1, 1),
        )).id
        for i in range(THREADS)
    ]

    start = threading.Barrier(THREADS)  # все потоки стартуют одновременно

    def issue(customer_id):
        use_cases = LicenseUseCases(SqlAlchemyUnitOfWork(session_factory), clock, LIMIT)
        start.wait()
        try:
            use_cases.issue(customer_id, FlightRank.ROOKIE)
            return "issued"
        except DailyLimitReached:
            return "limit"

    with ThreadPoolExecutor(THREADS) as pool:
        results = list(pool.map(issue, customer_ids))  # другие ошибки упадут здесь

    assert results.count("issued") == LIMIT
    assert results.count("limit") == THREADS - LIMIT
