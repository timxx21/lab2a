import re


class Supplier:
    def __init__(self, name: str, address: str, phone: str,
                 email: str, inn: str, contact_person: str):
        self._name = self.validate_nonempty(name, "Название компании")
        self._address = self.validate_nonempty(address, "Адрес")
        self._phone = self.validate_phone(phone)
        self._email = self.validate_email(email)
        self._inn = self.validate_inn(inn)
        self._contact_person = self.validate_nonempty(contact_person, "Контактное лицо")

    @staticmethod
    def validate_nonempty(value, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} не может быть пустым")
        return value.strip()

    @staticmethod
    def validate_phone(value) -> str:
        v = Supplier.validate_nonempty(value, "Телефон")
        if not re.match(r"^[\d+\-()\s]{7,20}$", v):
            raise ValueError("Некорректный формат телефона")
        return v

    @staticmethod
    def validate_email(value) -> str:
        v = Supplier.validate_nonempty(value, "Email")
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
            raise ValueError("Некорректный формат Email")
        return v

    @staticmethod
    def validate_inn(value) -> str:
        v = Supplier.validate_nonempty(value, "ИНН")
        if not v.isdigit() or len(v) not in (10, 12):
            raise ValueError("ИНН должен состоять из 10 или 12 цифр")
        return v

    @property
    def name(self) -> str:
        return self._name

    @property
    def address(self) -> str:
        return self._address

    @property
    def phone(self) -> str:
        return self._phone

    @property
    def email(self) -> str:
        return self._email

    @property
    def inn(self) -> str:
        return self._inn

    @property
    def contact_person(self) -> str:
        return self._contact_person

    @classmethod
    def from_dict(cls, data: dict) -> "Supplier":
        return cls(
            name=data["name"],
            address=data["address"],
            phone=data["phone"],
            email=data["email"],
            inn=data["inn"],
            contact_person=data["contact_person"]
        )

    def __str__(self) -> str:
        return f"Supplier(name={self._name}, inn={self._inn}, contact={self._contact_person})"
