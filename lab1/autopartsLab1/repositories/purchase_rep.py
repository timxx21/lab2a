from .base import PartRepository
from .db_connection import DBConnection
from ..purchase import Purchase
from ..dto import ShortPartDTO, _DTO_TOKEN


class PurchaseRepDB:
    def __init__(self, connection: DBConnection):
        self._conn = connection

    def select_by_id(self, id_: int) -> dict | None:
        return self._conn.fetch_one(
            """
            SELECT p.id, p.supplier_id, p.part_id, p.purchase_date, p.quantity,
                   s.name AS supplier_name, pt.name AS part_name, pt.article AS part_article,
                   (p.quantity * pt.price) AS total_cost
            FROM purchases p
            JOIN suppliers s ON p.supplier_id = s.id
            JOIN parts pt ON p.part_id = pt.id
            WHERE p.id = %s
            """,
            (id_,)
        )

    def select_page(self, limit: int, offset: int) -> list[dict]:
        return self._conn.fetch_all(
            """
            SELECT p.id, p.supplier_id, p.part_id, p.purchase_date, p.quantity,
                   s.name AS supplier_name, pt.name AS part_name, pt.article AS part_article,
                   (p.quantity * pt.price) AS total_cost
            FROM purchases p
            JOIN suppliers s ON p.supplier_id = s.id
            JOIN parts pt ON p.part_id = pt.id
            ORDER BY p.id DESC
            LIMIT %s OFFSET %s
            """,
            (limit, offset)
        )

    def insert(self, record: dict) -> int:
        return self._conn.execute_commit(
            "INSERT INTO purchases (supplier_id, part_id, purchase_date, quantity) VALUES (%s, %s, %s, %s)",
            (record["supplier_id"], record["part_id"], record["purchase_date"], record["quantity"])
        )

    def insert_with_id(self, id_: int, record: dict) -> int:
        return self._conn.execute_commit(
            "INSERT INTO purchases (id, supplier_id, part_id, purchase_date, quantity) VALUES (%s, %s, %s, %s, %s)",
            (id_, record["supplier_id"], record["part_id"], record["purchase_date"], record["quantity"])
        )

    def update_record(self, id_: int, record: dict) -> None:
        self._conn.execute_commit(
            "UPDATE purchases SET supplier_id=%s, part_id=%s, purchase_date=%s, quantity=%s WHERE id=%s",
            (record["supplier_id"], record["part_id"], record["purchase_date"], record["quantity"], id_)
        )

    def delete_record(self, id_: int) -> None:
        self._conn.execute_commit("DELETE FROM purchases WHERE id=%s", (id_,))

    def count(self) -> int:
        row = self._conn.fetch_one("SELECT COUNT(*) AS cnt FROM purchases")
        return int(row["cnt"]) if row else 0


class PurchaseRepDBAdapter(PartRepository):
    def __init__(self, db_rep: PurchaseRepDB):
        self._db = db_rep

    @staticmethod
    def _to_row(p: Purchase) -> dict:
        return {
            "supplier_id": p.supplier_id,
            "part_id": p.part_id,
            "purchase_date": p.purchase_date,
            "quantity": p.quantity,
        }

    def get_by_id(self, id_: int) -> Purchase:
        row = self._db.select_by_id(id_)
        if row is None:
            raise KeyError(f"Purchase id={id_} not found")
        return Purchase.from_dict(row)

    def get_full_by_id(self, id_: int) -> dict:
        row = self._db.select_by_id(id_)
        if row is None:
            raise KeyError(f"Purchase id={id_} not found")
        return row

    def get_k_n_short_list(self, k: int, n: int) -> list[ShortPartDTO]:
        rows = self._db.select_page(k, (n - 1) * k)
        res = []
        for r in rows:
            data = {
                "id": r["id"],
                "supplier_name": r["supplier_name"],
                "part_name": f"{r['part_name']} ({r['part_article']})",
                "purchase_date": str(r["purchase_date"]),
                "quantity": int(r["quantity"]),
                "total_cost": float(r["total_cost"]),
            }
            res.append(ShortPartDTO(tuple(data.keys()), data, _token=_DTO_TOKEN))
        return res

    def add(self, part: Purchase) -> int:
        return self._db.insert(self._to_row(part))

    def add_with_id(self, id_: int, part: Purchase) -> int:
        return self._db.insert_with_id(id_, self._to_row(part))

    def update(self, id_: int, part: Purchase) -> None:
        self._db.update_record(id_, self._to_row(part))

    def delete(self, id_: int) -> None:
        self._db.delete_record(id_)

    def get_count(self) -> int:
        return self._db.count()
