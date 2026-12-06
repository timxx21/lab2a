from autopartsLab1 import DBConnection, PartRepDB, PartRepDBAdapter, PartRepJSON, CompositePartRepository

conn = DBConnection(host="localhost", user="root", password="pass", database="autoparts")
db_repo = PartRepDBAdapter(PartRepDB(conn))


file_repo = PartRepJSON("backup_parts.json")

composite = CompositePartRepository(db_repo, file_repo)

composite.export_to(source_repo=file_repo, target_repositories=[db_repo])
print("База данных успешно восстановлена из бэкапа!")
