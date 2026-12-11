"""Generate a deterministic, fully fictional demo dataset.

All organisations, BINs and suppliers are invented. The dataset lets the
app run without a goszakup.gov.kz API token.

Usage: python scripts/generate_sample_data.py
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

REGIONS = ["Астана", "Алматы", "Шымкент", "Карагандинская обл.", "Актюбинская обл.",
           "Атырауская обл.", "ВКО", "Павлодарская обл.", "Костанайская обл.", "Мангистауская обл."]
METHODS = ["Открытый конкурс", "Запрос ценовых предложений", "Аукцион", "Из одного источника"]
STATUSES = ["Опубликован", "Прием заявок", "Рассмотрение заявок", "Завершен", "Отменен"]
CATEGORIES = {
    "Товары": ["Компьютерное оборудование", "Мебель офисная", "Медицинские изделия",
               "Продукты питания для школ", "ГСМ (бензин АИ-92)", "Канцелярские товары"],
    "Работы": ["Капитальный ремонт школы", "Ремонт автодороги", "Благоустройство парка",
               "Строительство детского сада"],
    "Услуги": ["Услуги охраны", "Услуги по уборке помещений", "Техническое обслуживание ПО",
               "Организация питания", "Услуги связи и интернета"],
}
CUSTOMERS = [
    ("ГУ «Отдел образования (демо)»", "990140000001"),
    ("ГУ «Управление здравоохранения (демо)»", "990140000002"),
    ("ГУ «Отдел ЖКХ и дорог (демо)»", "990140000003"),
    ("КГП «Городская поликлиника №1 (демо)»", "990140000004"),
    ("ГУ «Аппарат акима района (демо)»", "990140000005"),
    ("РГУ «Департамент госдоходов (демо)»", "990140000006"),
]
SUPPLIERS = [
    ("ТОО «Демо-Снаб»", "100540000101"),
    ("ТОО «Альфа Строй (демо)»", "100540000102"),
    ("ТОО «Медтех KZ (демо)»", "100540000103"),
    ("ИП «Сериков (демо)»", "800101300104"),
    ("ТОО «IT Сервис Плюс (демо)»", "100540000105"),
    ("ТОО «Жол Курылыс (демо)»", "100540000106"),
    ("ТОО «Таза Орта (демо)»", "100540000107"),
]

AMOUNT_RANGE = {"Товары": (300_000, 60_000_000), "Работы": (5_000_000, 900_000_000),
                "Услуги": (200_000, 40_000_000)}


def main() -> None:
    tenders, contracts = [], []
    start = date(2026, 1, 10)
    for i in range(1, 121):
        kind = random.choice(list(CATEGORIES))
        subject = random.choice(CATEGORIES[kind])
        cust_name, cust_bin = random.choice(CUSTOMERS)
        lo, hi = AMOUNT_RANGE[kind]
        amount = round(random.uniform(lo, hi), -3)
        pub = start + timedelta(days=random.randint(0, 320))
        status = random.choices(STATUSES, weights=[2, 3, 2, 6, 1])[0]
        tender = {
            "id": 1000 + i,
            "number": f"DEMO-{pub.year}-{i:05d}-1",
            "title": f"{subject} для нужд {cust_name.split('«')[1].rstrip('»').replace(' (демо)', '')}",
            "category": kind,
            "subject": subject,
            "method": random.choice(METHODS),
            "status": status,
            "amount": amount,
            "currency": "KZT",
            "region": random.choice(REGIONS),
            "customer_name": cust_name,
            "customer_bin": cust_bin,
            "publish_date": pub.isoformat(),
            "end_date": (pub + timedelta(days=random.randint(7, 25))).isoformat(),
            "lots_count": random.randint(1, 5),
            "source_url": None,
        }
        tenders.append(tender)
        if status == "Завершен":
            sup_name, sup_bin = random.choice(SUPPLIERS)
            discount = random.uniform(0.0, 0.25)
            contracts.append({
                "id": 5000 + i,
                "number": f"DEMO-C-{i:05d}",
                "tender_id": tender["id"],
                "title": tender["title"],
                "category": kind,
                "customer_name": cust_name,
                "customer_bin": cust_bin,
                "supplier_name": sup_name,
                "supplier_bin": sup_bin,
                "planned_amount": amount,
                "amount": round(amount * (1 - discount), -3),
                "currency": "KZT",
                "region": tender["region"],
                "method": tender["method"],
                "sign_date": (date.fromisoformat(tender["end_date"]) + timedelta(days=random.randint(3, 20))).isoformat(),
                "status": random.choice(["Действует", "Исполнен", "Исполнен", "Расторгнут"]),
            })
    out = Path(__file__).resolve().parent.parent / "data" / "sample_data.json"
    out.write_text(json.dumps({"tenders": tenders, "contracts": contracts}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"Wrote {len(tenders)} tenders, {len(contracts)} contracts -> {out}")


if __name__ == "__main__":
    main()
