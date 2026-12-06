from http.server import BaseHTTPRequestHandler
import queue
from urllib.parse import urlparse, parse_qs, quote
import json
import socket
import mysql.connector

socket.setdefaulttimeout(10.0)

from autopartsLab1.observer import event_bus
from autopartsLab1 import (
    DBConnection, PartRepDB, PartRepDBAdapter, Part, FilterSortDecorator, Refresher,
    Supplier, SupplierRepDB, SupplierRepDBAdapter,
    Purchase, PurchaseRepDB, PurchaseRepDBAdapter,
)

from . import views


class EventController:
    """Контроллер для Server-Sent Events (SSE)"""

    def handle_sse(self, handler):
        handler.send_response(200)
        handler.send_header('Content-Type', 'text/event-stream')
        handler.send_header('Cache-Control', 'no-cache')
        handler.send_header('Connection', 'keep-alive')
        handler.end_headers()

        q = event_bus.subscribe()
        try:
            while True:
                try:
                    event = q.get(timeout=10.0)
                    msg = f"data: {json.dumps({'type': event})}\n\n"
                    handler.wfile.write(msg.encode('utf-8'))
                    handler.wfile.flush()
                except queue.Empty:
                    try:
                        handler.wfile.write(b": keep-alive\n\n")
                        handler.wfile.flush()
                    except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
                        break
        except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
            pass
        finally:
            event_bus.unsubscribe(q)


class AddController:
    def __init__(self, db_rep):
        self._db_rep = db_rep

    def show_form(self, handler, error=""):
        html = views.render_form(part=None, error=error, is_edit=False)
        self._send_html(handler, html)

    def handle_post(self, handler):
        content_length = int(handler.headers['Content-Length'])
        form = parse_qs(handler.rfile.read(content_length).decode('utf-8'))
        try:
            new_part = Part(
                article=form.get('article', [''])[0],
                name=form.get('name', [''])[0],
                price=float(form.get('price', [0])[0]),
                manufacturer=form.get('manufacturer', [''])[0],
                weight=float(form.get('weight', [0])[0]),
                warranty_months=int(form.get('warranty_months', [0])[0])
            )
            self._db_rep.add(new_part)
            self._send_html(handler, views.render_redirect("/"))
        except Exception as e:
            part_data = {k: form.get(k, [''])[0] for k in
                         ['article', 'name', 'price', 'manufacturer', 'weight', 'warranty_months']}
            self._send_html(handler, views.render_form(part_data, error=str(e), is_edit=False))

    def _send_html(self, handler, html, status=200):
        try:
            handler.send_response(status)
            handler.send_header('Content-type', 'text/html; charset=utf-8')
            handler.end_headers()
            handler.wfile.write(html.encode('utf-8'))
        except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
            pass


class EditController:
    def __init__(self, db_rep):
        self._db_rep = db_rep

    def show_form(self, handler, query):
        part_id = int(query.get('id', [0])[0])
        try:
            part = self._db_rep.get_by_id(part_id)
            part_dict = {
                'id': part_id, 'article': part.article, 'name': part.name,
                'price': part.price, 'manufacturer': part.manufacturer,
                'weight': part.weight, 'warranty_months': part.warranty_months
            }
            self._send_html(handler, views.render_form(part=part_dict, is_edit=True))
        except KeyError:
            handler.send_error(404, "Part not found")

    def handle_post(self, handler):
        content_length = int(handler.headers['Content-Length'])
        form = parse_qs(handler.rfile.read(content_length).decode('utf-8'))
        part_id = int(form.get('id', [0])[0])
        try:
            updated_part = Part(
                article=form.get('article', [''])[0],
                name=form.get('name', [''])[0],
                price=float(form.get('price', [0])[0]),
                manufacturer=form.get('manufacturer', [''])[0],
                weight=float(form.get('weight', [0])[0]),
                warranty_months=int(form.get('warranty_months', [0])[0])
            )
            self._db_rep.update(part_id, updated_part)
            self._send_html(handler, views.render_redirect("/"))
        except Exception as e:
            part_dict = {k: form.get(k, [''])[0] for k in
                         ['id', 'article', 'name', 'price', 'manufacturer', 'weight', 'warranty_months']}
            self._send_html(handler, views.render_form(part_dict, error=str(e), is_edit=True))

    def _send_html(self, handler, html, status=200):
        try:
            handler.send_response(status)
            handler.send_header('Content-type', 'text/html; charset=utf-8')
            handler.end_headers()
            handler.wfile.write(html.encode('utf-8'))
        except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
            pass


class DeleteController:
    def __init__(self, db_rep):
        self._db_rep = db_rep

    def handle_delete(self, handler, query):
        part_id = int(query.get('id', [0])[0])
        try:
            self._db_rep.delete(part_id)
            self._send_html(handler, views.render_redirect("/"))
        except mysql.connector.IntegrityError:
            msg = quote("Нельзя удалить запчасть: по ней оформлены закупки!")
            self._send_html(handler, views.render_redirect(f"/?err={msg}"))
        except KeyError:
            handler.send_error(404, "Part not found")

    def _send_html(self, handler, html, status=200):
        try:
            handler.send_response(status)
            handler.send_header('Content-type', 'text/html; charset=utf-8')
            handler.end_headers()
            handler.wfile.write(html.encode('utf-8'))
        except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
            pass


# ==================== КОНТРОЛЛЕР ПОСТАВЩИКОВ ====================

class SupplierController:
    def __init__(self, sup_rep: SupplierRepDBAdapter):
        self._rep = sup_rep

    def list_page(self, handler, query):
        search_q = query.get('q', [''])[0]
        sort_field = query.get('sort', [''])[0]
        err = query.get('err', [''])[0]

        active_rep = self._rep
        if search_q or sort_field:
            filter_fn = (lambda dto: search_q.lower() in dto['name'].lower()) if search_q else None
            active_rep = FilterSortDecorator(
                wrapped=active_rep,
                filter_fn=filter_fn,
                sort_key=sort_field if sort_field else None
            )

        count = active_rep.get_count()
        dtos = active_rep.get_k_n_short_list(max(count, 1), 1) if count > 0 else []
        html = views.render_suppliers_page(dtos, message=err, search_name=search_q, sort_field=sort_field)
        self._send_html(handler, html)

    def view_page(self, handler, query):
        sup_id = int(query.get('id', [0])[0])
        try:
            s = self._rep.get_by_id(sup_id)
            s_dict = {
                'id': sup_id, 'name': s.name, 'address': s.address,
                'phone': s.phone, 'email': s.email, 'inn': s.inn, 'contact_person': s.contact_person
            }
            self._send_html(handler, views.render_supplier_view(s_dict))
        except KeyError:
            handler.send_error(404, "Supplier not found")

    def show_form(self, handler, query, is_edit=False):
        if not is_edit:
            self._send_html(handler, views.render_supplier_form(is_edit=False))
            return
        sup_id = int(query.get('id', [0])[0])
        try:
            s = self._rep.get_by_id(sup_id)
            s_dict = {
                'id': sup_id, 'name': s.name, 'address': s.address,
                'phone': s.phone, 'email': s.email, 'inn': s.inn, 'contact_person': s.contact_person
            }
            self._send_html(handler, views.render_supplier_form(s_dict, is_edit=True))
        except KeyError:
            handler.send_error(404, "Supplier not found")

    def handle_post(self, handler, is_edit=False):
        content_length = int(handler.headers['Content-Length'])
        form = parse_qs(handler.rfile.read(content_length).decode('utf-8'))
        sup_id = int(form.get('id', [0])[0])
        try:
            supplier = Supplier(
                name=form.get('name', [''])[0],
                address=form.get('address', [''])[0],
                phone=form.get('phone', [''])[0],
                email=form.get('email', [''])[0],
                inn=form.get('inn', [''])[0],
                contact_person=form.get('contact_person', [''])[0],
            )
            if is_edit:
                self._rep.update(sup_id, supplier)
            else:
                self._rep.add(supplier)
            self._send_html(handler, views.render_redirect("/suppliers"))
        except Exception as e:
            s_dict = {k: form.get(k, [''])[0] for k in ['id', 'name', 'address', 'phone', 'email', 'inn', 'contact_person']}
            self._send_html(handler, views.render_supplier_form(s_dict, error=str(e), is_edit=is_edit))

    def handle_delete(self, handler, query):
        sup_id = int(query.get('id', [0])[0])
        try:
            self._rep.delete(sup_id)
            self._send_html(handler, views.render_redirect("/suppliers"))
        except mysql.connector.IntegrityError:
            msg = quote("Нельзя удалить поставщика: с ним связаны закупки!")
            self._send_html(handler, views.render_redirect(f"/suppliers?err={msg}"))

    def _send_html(self, handler, html, status=200):
        try:
            handler.send_response(status)
            handler.send_header('Content-type', 'text/html; charset=utf-8')
            handler.end_headers()
            handler.wfile.write(html.encode('utf-8'))
        except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
            pass


# ==================== КОНТРОЛЛЕР ЗАКУПОК ====================

class PurchaseController:
    def __init__(self, pur_rep: PurchaseRepDBAdapter, sup_rep: SupplierRepDBAdapter, part_rep: PartRepDBAdapter):
        self._rep = pur_rep
        self._sup_rep = sup_rep
        self._part_rep = part_rep

    def list_page(self, handler, query):
        min_cost = query.get('min_cost', [''])[0]
        sort_field = query.get('sort', [''])[0]

        active_rep = self._rep
        if min_cost or sort_field:
            filter_fn = (lambda dto: dto['total_cost'] >= float(min_cost)) if min_cost else None
            active_rep = FilterSortDecorator(
                wrapped=active_rep,
                filter_fn=filter_fn,
                sort_key=sort_field if sort_field else None
            )

        count = active_rep.get_count()
        dtos = active_rep.get_k_n_short_list(max(count, 1), 1) if count > 0 else []
        html = views.render_purchases_page(dtos, min_cost=min_cost, sort_field=sort_field)
        self._send_html(handler, html)

    def _get_dropdown_lists(self):
        s_cnt = self._sup_rep.get_count()
        suppliers = self._sup_rep.get_k_n_short_list(max(s_cnt, 1), 1) if s_cnt > 0 else []
        p_cnt = self._part_rep.get_count()
        parts = self._part_rep.get_k_n_short_list(max(p_cnt, 1), 1) if p_cnt > 0 else []
        return suppliers, parts

    def show_form(self, handler, query, is_edit=False):
        suppliers, parts = self._get_dropdown_lists()
        if not suppliers or not parts:
            msg = quote("Сначала добавьте хотя бы одного поставщика и одну запчасть!")
            self._send_html(handler, views.render_redirect(f"/suppliers?err={msg}"))
            return

        if not is_edit:
            self._send_html(handler, views.render_purchase_form(suppliers, parts, is_edit=False))
            return

        pur_id = int(query.get('id', [0])[0])
        try:
            row = self._rep.get_full_by_id(pur_id)
            p_dict = {
                'id': pur_id,
                'supplier_id': row['supplier_id'],
                'part_id': row['part_id'],
                'purchase_date': str(row['purchase_date']),
                'quantity': row['quantity']
            }
            self._send_html(handler, views.render_purchase_form(suppliers, parts, p_dict, is_edit=True))
        except KeyError:
            handler.send_error(404, "Purchase not found")

    def handle_post(self, handler, is_edit=False):
        content_length = int(handler.headers['Content-Length'])
        form = parse_qs(handler.rfile.read(content_length).decode('utf-8'))
        pur_id = int(form.get('id', [0])[0])
        try:
            purchase = Purchase(
                supplier_id=int(form.get('supplier_id', [0])[0]),
                part_id=int(form.get('part_id', [0])[0]),
                purchase_date=form.get('purchase_date', [''])[0],
                quantity=int(form.get('quantity', [0])[0]),
            )
            if is_edit:
                self._rep.update(pur_id, purchase)
            else:
                self._rep.add(purchase)
            self._send_html(handler, views.render_redirect("/purchases"))
        except Exception as e:
            suppliers, parts = self._get_dropdown_lists()
            p_dict = {k: form.get(k, [''])[0] for k in ['id', 'supplier_id', 'part_id', 'purchase_date', 'quantity']}
            self._send_html(handler, views.render_purchase_form(suppliers, parts, p_dict, error=str(e), is_edit=is_edit))

    def handle_delete(self, handler, query):
        pur_id = int(query.get('id', [0])[0])
        self._rep.delete(pur_id)
        self._send_html(handler, views.render_redirect("/purchases"))

    def _send_html(self, handler, html, status=200):
        try:
            handler.send_response(status)
            handler.send_header('Content-type', 'text/html; charset=utf-8')
            handler.end_headers()
            handler.wfile.write(html.encode('utf-8'))
        except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
            pass


# ==================== ГЛАВНЫЙ МАРШРУТИЗАТОР ====================

class MainController(BaseHTTPRequestHandler):
    _conn = DBConnection(host="localhost", user="root", password="pass", database="autoparts")
    _db_rep = PartRepDBAdapter(PartRepDB(_conn))
    _sup_rep = SupplierRepDBAdapter(SupplierRepDB(_conn))
    _pur_rep = PurchaseRepDBAdapter(PurchaseRepDB(_conn))

    _add_ctrl = AddController(_db_rep)
    _edit_ctrl = EditController(_db_rep)
    _del_ctrl = DeleteController(_db_rep)
    _sup_ctrl = SupplierController(_sup_rep)
    _pur_ctrl = PurchaseController(_pur_rep, _sup_rep, _db_rep)
    _event_ctrl = EventController()
    _refresher = Refresher()

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except (ConnectionAbortedError, ConnectionResetError):
            pass

    def do_GET(self):
        try:
            self._conn.connect().commit()
        except Exception:
            pass
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        query = parse_qs(parsed_path.query)

        if path == '/':
            min_price = query.get('min_price', [''])[0]
            sort_field = query.get('sort', [''])[0]
            err = query.get('err', [''])[0]
            active_rep = self._db_rep
            if min_price or sort_field:
                filter_fn = (lambda dto: dto['price'] >= float(min_price)) if min_price else None
                active_rep = FilterSortDecorator(active_rep, filter_fn=filter_fn, sort_key=sort_field or None)
            count = active_rep.get_count()
            dtos = active_rep.get_k_n_short_list(max(count, 1), 1) if count > 0 else []
            self._send_html(views.render_main_page(dtos, message=err, min_price=min_price, sort_field=sort_field))

        elif path == '/view':
            # self._refresher.purge()
            part_id = int(query.get('id', [0])[0])
            try:
                part = self._db_rep.get_by_id(part_id)
                part_dict = {
                    'id': part_id, 'article': part.article, 'name': part.name,
                    'price': part.price, 'manufacturer': part.manufacturer,
                    'weight': part.weight, 'warranty_months': part.warranty_months,
                    'stock_quantity': part.stock_quantity
                }
                self._send_html(views.render_view_page(part_dict))
            except KeyError:
                self.send_error(404, "Part not found")

        elif path in ('/add', '/edit', '/delete'):
            if path == '/add': self._add_ctrl.show_form(self)
            elif path == '/edit': self._edit_ctrl.show_form(self, query)
            elif path == '/delete': self._del_ctrl.handle_delete(self, query)

        elif path.startswith('/suppliers'):
            if path == '/suppliers': self._sup_ctrl.list_page(self, query)
            elif path == '/suppliers/view': self._sup_ctrl.view_page(self, query)
            elif path == '/suppliers/add': self._sup_ctrl.show_form(self, query, is_edit=False)
            elif path == '/suppliers/edit': self._sup_ctrl.show_form(self, query, is_edit=True)
            elif path == '/suppliers/delete': self._sup_ctrl.handle_delete(self, query)

        elif path.startswith('/purchases'):
            if path == '/purchases': self._pur_ctrl.list_page(self, query)
            elif path == '/purchases/add': self._pur_ctrl.show_form(self, query, is_edit=False)
            elif path == '/purchases/edit': self._pur_ctrl.show_form(self, query, is_edit=True)
            elif path == '/purchases/delete': self._pur_ctrl.handle_delete(self, query)

        elif path == '/events':
            self._event_ctrl = EventController()
            self._event_ctrl.handle_sse(self)
        else:
            self.send_error(404, "Page not found")

    def do_POST(self):
        try:
            self._conn.connect().commit()
        except Exception:
            pass
        path = urlparse(self.path).path

        routes = {
            '/add': lambda: self._add_ctrl.handle_post(self),
            '/edit': lambda: self._edit_ctrl.handle_post(self),
            '/suppliers/add': lambda: self._sup_ctrl.handle_post(self, is_edit=False),
            '/suppliers/edit': lambda: self._sup_ctrl.handle_post(self, is_edit=True),
            '/purchases/add': lambda: self._pur_ctrl.handle_post(self, is_edit=False),
            '/purchases/edit': lambda: self._pur_ctrl.handle_post(self, is_edit=True),
        }
        if path in routes:
            routes[path]()
        else:
            self.send_error(404, "Page not found")

    def _send_html(self, html, status=200):
        try:
            self.send_response(status)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode('utf-8'))
        except (ConnectionAbortedError, BrokenPipeError, ConnectionResetError):
            pass