from datetime import date, datetime


class Purchase:
    def __init__(self, supplier_id: int, part_id: int, purchase_date: str | date, quantity: int):
        self._supplier_id = self.validate_positive_int(supplier_id, "Поставщик")
        self._part_id = self.validate_positive_int(part_id, "Запчасть")
        self._purchase_date = self.validate_date(purchase_date)
        self._quantity = self.validate_positive_int(quantity, "Количество")

    @staticmethod
    def validate_positive_int(value, field: str) -> int:
        try:
            v = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{field}: ожидается целое число")
        if v <= 0:
            raise ValueError(f"{field}: значение должно быть больше 0")
        return v

    @staticmethod
    def validate_date(value: str | date) -> str:
        if isinstance(value, date):
            parsed_date = value
        elif isinstance(value, str):
            text = value.strip()
            if not text:
                raise ValueError("Дата закупки не может быть пустой")
            try:
                parsed_date = datetime.strptime(text, "%Y-%m-%d").date()
            except ValueError:
                raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД")
        else:
            raise ValueError("Дата закупки должна быть строкой или датой")

        if parsed_date > date.today():
            raise ValueError(f"Дата закупки не может быть позже сегодняшнего дня ({date.today().strftime('%Y-%m-%d')})")

        return parsed_date.strftime("%Y-%m-%d")


    @property
    def supplier_id(self) -> int:
        return self._supplier_id

    @property
    def part_id(self) -> int:
        return self._part_id

    @property
    def purchase_date(self) -> str:
        return self._purchase_date

    @property
    def quantity(self) -> int:
        return self._quantity

    @classmethod
    def from_dict(cls, data: dict) -> "Purchase":
        return cls(
            supplier_id=data["supplier_id"],
            part_id=data["part_id"],
            purchase_date=data["purchase_date"],
            quantity=data["quantity"]
        )
