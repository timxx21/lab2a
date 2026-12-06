from .base import PartRepository
from .db_connection import DBConnection
from ..supplier import Supplier
from ..dto import ShortPartDTO, _DTO_TOKEN


class SupplierRepDB:
    def __init__(self, connection: DBConnection):
        self._conn = connection

    def select_by_id(self, id_: int) -> dict | None:
        return self._conn.fetch_one(
            "SELECT id, name, address, phone, email, inn, contact_person FROM suppliers WHERE id = %s",
            (id_,)
        )

    def select_page(self, limit: int, offset: int) -> list[dict]:
        return self._conn.fetch_all(
            "SELECT id, name, address, phone, email, inn, contact_person FROM suppliers ORDER BY id LIMIT %s OFFSET %s",
            (limit, offset)
        )

    def insert(self, record: dict) -> int:
        return self._conn.execute_commit(
            "INSERT INTO suppliers (name, address, phone, email, inn, contact_person) VALUES (%s, %s, %s, %s, %s, %s)",
            (record["name"], record["address"], record["phone"], record["email"], record["inn"], record["contact_person"])
        )

    def insert_with_id(self, id_: int, record: dict) -> int:
        return self._conn.execute_commit(
            "INSERT INTO suppliers (id, name, address, phone, email, inn, contact_person) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (id_, record["name"], record["address"], record["phone"], record["email"], record["inn"], record["contact_person"])
        )

    def update_record(self, id_: int, record: dict) -> None:
        self._conn.execute_commit(
            "UPDATE suppliers SET name=%s, address=%s, phone=%s, email=%s, inn=%s, contact_person=%s WHERE id=%s",
            (record["name"], record["address"], record["phone"], record["email"], record["inn"], record["contact_person"], id_)
        )

    def delete_record(self, id_: int) -> None:
        self._conn.execute_commit("DELETE FROM suppliers WHERE id=%s", (id_,))

    def count(self) -> int:
        row = self._conn.fetch_one("SELECT COUNT(*) AS cnt FROM suppliers")
        return int(row["cnt"]) if row else 0


class SupplierRepDBAdapter(PartRepository):
    def __init__(self, db_rep: SupplierRepDB):
        self._db = db_rep

    @staticmethod
    def _to_row(s: Supplier) -> dict:
        return {
            "name": s.name,
            "address": s.address,
            "phone": s.phone,
            "email": s.email,
            "inn": s.inn,
            "contact_person": s.contact_person,
        }

    def get_by_id(self, id_: int) -> Supplier:
        row = self._db.select_by_id(id_)
        if row is None:
            raise KeyError(f"Supplier id={id_} not found")
        return Supplier.from_dict(row)

    def get_k_n_short_list(self, k: int, n: int) -> list[ShortPartDTO]:
        rows = self._db.select_page(k, (n - 1) * k)
        res = []
        for r in rows:
            data = {
                "id": r["id"],
                "name": r["name"],
                "inn": r["inn"],
                "phone": r["phone"],
                "contact_person": r["contact_person"],
            }
            res.append(ShortPartDTO(tuple(data.keys()), data, _token=_DTO_TOKEN))
        return res

    def add(self, part: Supplier) -> int:
        return self._db.insert(self._to_row(part))

    def add_with_id(self, id_: int, part: Supplier) -> int:
        return self._db.insert_with_id(id_, self._to_row(part))

    def update(self, id_: int, part: Supplier) -> None:
        self._db.update_record(id_, self._to_row(part))

    def delete(self, id_: int) -> None:
        self._db.delete_record(id_)

    def get_count(self) -> int:
        return self._db.count()
