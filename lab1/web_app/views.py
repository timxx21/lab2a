def _nav_menu(active: str = "parts") -> str:
    """Общее меню навигации между сущностями предметной области."""

    def link(url, title, key):
        style = "font-weight:bold; text-decoration:underline;" if active == key else "text-decoration:none;"
        return f'<a href="{url}" style="margin-right: 15px; {style}">{title}</a>'

    return f"""
    <nav style="margin-bottom: 20px; padding: 10px; background: #e3e8ee; border-bottom: 2px solid #ccc;">
        {link("/", "Запчасти", "parts")}
        {link("/suppliers", "Поставщики", "suppliers")}
        {link("/purchases", "Закупки", "purchases")}
    </nav>
    """


def _sse_script() -> str:
    """Общий скрипт Real-Time обновления (SSE из ЛР3)."""
    return """
    <script>
        const evtSource = new EventSource("/events");
        evtSource.onmessage = function(e) {
            const data = JSON.parse(e.data);
            if (data.type === "data_changed") {
                window.location.reload();
            }
        };
    </script>
    """


# ==================== 1. ЗАПЧАСТИ (PARTS) ====================

def render_main_page(parts, message="", min_price="", sort_field=""):
    rows = ""
    for p in parts:
        rows += f"""
        <tr>
            <td>{p['id']}</td>
            <td>{p['article']}</td>
            <td>{p['name']}</td>
            <td>{p['price']} ₽</td>
            <td>{p['stock_quantity']} шт.</td>
            <td>
                <a href="/view?id={p['id']}">Подробнее</a> |
                <a href="/edit?id={p['id']}">Редактировать</a> |
                <a href="/delete?id={p['id']}" onclick="return confirm('Удалить {p['name']}?')" style="color: red;">Удалить</a>
            </td>
        </tr>
        """

    err_html = f"<p style='color:red; font-weight:bold;'>{message}</p>" if message else ""

    return f"""
    <html>
    <head><meta charset="utf-8"><title>Автозапчасти</title></head>
    <body>
        {_nav_menu("parts")}
        <h1>Список запчастей</h1>
        {err_html}
        <form method="GET" action="/" style="margin-bottom: 20px; padding: 10px; background: #f0f0f0;">
            <label>Цена от: <input type="number" step="0.01" name="min_price" value="{min_price}"></label>
            <label>Сортировать по: 
                <select name="sort">
                    <option value="">Без сортировки</option>
                    <option value="article" {"selected" if sort_field == "article" else ""}>Артикулу</option>
                    <option value="price" {"selected" if sort_field == "price" else ""}>Цене</option>
                    <option value="name" {"selected" if sort_field == "name" else ""}>Названию</option>
                </select>
            </label>
            <button type="submit">Применить</button>
            <a href="/" style="margin-left: 10px;">Сбросить</a>
        </form>

        <a href="/add" style="display:inline-block; margin-bottom: 10px; padding: 5px 10px; border: 1px solid #ccc; text-decoration: none;">Добавить запчасть</a>

        <table border="1" cellpadding="5" style="border-collapse: collapse;">
            <tr><th>ID</th><th>Артикул</th><th>Название</th><th>Цена</th><th>На складе</th><th>Действие</th></tr>
            {rows}
        </table>
        {_sse_script()}
    </body>
    </html>
    """


def render_view_page(part):
    return f"""
    <html>
    <head><meta charset="utf-8"><title>Просмотр запчасти</title></head>
    <body>
        {_nav_menu("parts")}
        <h1>Деталь: {part['name']}</h1>
        <p><b>Артикул:</b> {part['article']}</p>
        <p><b>Производитель:</b> {part['manufacturer']}</p>
        <p><b>Цена:</b> {part['price']} ₽</p>
        <p><b>Вес:</b> {part['weight']} кг</p>
        <p><b>Гарантия:</b> {part['warranty_months']} мес.</p>
        <p><b>Остаток на складе:</b> {part['stock_quantity']} шт.</p>
        <a href="/">Назад</a>
    </body>
    </html>
    """


def render_form(part=None, error="", is_edit=False):
    error_html = f"<p style='color:red; font-weight:bold;'>{error}</p>" if error else ""
    action = "/edit" if is_edit else "/add"
    title = "Редактировать деталь" if is_edit else "Добавить новую деталь"
    button_text = "Обновить" if is_edit else "Сохранить"

    def val(key):
        return part.get(key, '') if part else ''

    id_input = f'<input type="hidden" name="id" value="{val("id")}">' if is_edit else ''

    return f"""
    <html>
    <head><meta charset="utf-8"><title>{title}</title></head>
    <body>
        {_nav_menu("parts")}
        <h1>{title}</h1>
        {error_html}
        <form method="POST" action="{action}">
            {id_input}
            <p><label>Артикул: <input type="text" name="article" value="{val('article')}"></label></p>
            <p><label>Название: <input type="text" name="name" value="{val('name')}"></label></p>
            <p><label>Цена: <input type="number" step="0.01" name="price" value="{val('price')}"></label></p>
            <p><label>Производитель: <input type="text" name="manufacturer" value="{val('manufacturer')}"></label></p>
            <p><label>Вес: <input type="number" step="0.01" name="weight" value="{val('weight')}"></label></p>
            <p><label>Гарантия (мес): <input type="number" name="warranty_months" value="{val('warranty_months')}"></label></p>
            <button type="submit">{button_text}</button>
        </form>
        <br><a href="/">Отмена</a>
    </body>
    </html>
    """


# ==================== 2. ПОСТАВЩИКИ (SUPPLIERS) ====================

def render_suppliers_page(suppliers, message="", search_name="", sort_field=""):
    rows = ""
    for s in suppliers:
        rows += f"""
        <tr>
            <td>{s['id']}</td>
            <td>{s['name']}</td>
            <td>{s['inn']}</td>
            <td>{s['phone']}</td>
            <td>{s['contact_person']}</td>
            <td>
                <a href="/suppliers/view?id={s['id']}">Подробнее</a> |
                <a href="/suppliers/edit?id={s['id']}">Редактировать</a> |
                <a href="/suppliers/delete?id={s['id']}" onclick="return confirm('Удалить поставщика {s['name']}?')" style="color: red;">Удалить</a>
            </td>
        </tr>
        """

    err_html = f"<p style='color:red; font-weight:bold;'>{message}</p>" if message else ""

    return f"""
    <html>
    <head><meta charset="utf-8"><title>Поставщики</title></head>
    <body>
        {_nav_menu("suppliers")}
        <h1>Список поставщиков</h1>
        {err_html}
        <form method="GET" action="/suppliers" style="margin-bottom: 20px; padding: 10px; background: #f0f0f0;">
            <label>Поиск по названию: <input type="text" name="q" value="{search_name}"></label>
            <label>Сортировать по: 
                <select name="sort">
                    <option value="">Без сортировки</option>
                    <option value="name" {"selected" if sort_field == "name" else ""}>Названию</option>
                    <option value="inn" {"selected" if sort_field == "inn" else ""}>ИНН</option>
                </select>
            </label>
            <button type="submit">Применить</button>
            <a href="/suppliers" style="margin-left: 10px;">Сбросить</a>
        </form>

        <a href="/suppliers/add" style="display:inline-block; margin-bottom: 10px; padding: 5px 10px; border: 1px solid #ccc; text-decoration: none;">Добавить поставщика</a>

        <table border="1" cellpadding="5" style="border-collapse: collapse;">
            <tr><th>ID</th><th>Компания</th><th>ИНН</th><th>Телефон</th><th>Контактное лицо</th><th>Действие</th></tr>
            {rows}
        </table>
        {_sse_script()}
    </body>
    </html>
    """


def render_supplier_view(s):
    return f"""
    <html>
    <head><meta charset="utf-8"><title>Просмотр поставщика</title></head>
    <body>
        {_nav_menu("suppliers")}
        <h1>Поставщик: {s['name']}</h1>
        <p><b>ИНН:</b> {s['inn']}</p>
        <p><b>Адрес:</b> {s['address']}</p>
        <p><b>Телефон:</b> {s['phone']}</p>
        <p><b>Email:</b> {s['email']}</p>
        <p><b>Контактное лицо:</b> {s['contact_person']}</p>
        <a href="/suppliers">Назад</a>
    </body>
    </html>
    """


def render_supplier_form(supplier=None, error="", is_edit=False):
    error_html = f"<p style='color:red; font-weight:bold;'>{error}</p>" if error else ""
    action = "/suppliers/edit" if is_edit else "/suppliers/add"
    title = "Редактировать поставщика" if is_edit else "Добавить поставщика"
    button_text = "Обновить" if is_edit else "Сохранить"

    def val(key):
        return supplier.get(key, '') if supplier else ''

    id_input = f'<input type="hidden" name="id" value="{val("id")}">' if is_edit else ''

    return f"""
    <html>
    <head><meta charset="utf-8"><title>{title}</title></head>
    <body>
        {_nav_menu("suppliers")}
        <h1>{title}</h1>
        {error_html}
        <form method="POST" action="{action}">
            {id_input}
            <p><label>Название компании: <input type="text" name="name" value="{val('name')}"></label></p>
            <p><label>Адрес: <input type="text" name="address" value="{val('address')}"></label></p>
            <p><label>Телефон: <input type="text" name="phone" value="{val('phone')}" placeholder="+7-999-123-45-67"></label></p>
            <p><label>Email: <input type="text" name="email" value="{val('email')}" placeholder="info@company.ru"></label></p>
            <p><label>ИНН (10 или 12 цифр): <input type="text" name="inn" value="{val('inn')}"></label></p>
            <p><label>Контактное лицо: <input type="text" name="contact_person" value="{val('contact_person')}"></label></p>
            <button type="submit">{button_text}</button>
        </form>
        <br><a href="/suppliers">Отмена</a>
    </body>
    </html>
    """


# ==================== 3. ЗАКУПКИ (PURCHASES) ====================

def render_purchases_page(purchases, message="", min_cost="", sort_field=""):
    rows = ""
    for p in purchases:
        rows += f"""
        <tr>
            <td>{p['id']}</td>
            <td>{p['purchase_date']}</td>
            <td>{p['supplier_name']}</td>
            <td>{p['part_name']}</td>
            <td>{p['quantity']} шт.</td>
            <td><b>{p['total_cost']:.2f} ₽</b></td>
            <td>
                <a href="/purchases/edit?id={p['id']}">Редактировать</a> |
                <a href="/purchases/delete?id={p['id']}" onclick="return confirm('Удалить закупку №{p['id']}?')" style="color: red;">Удалить</a>
            </td>
        </tr>
        """

    err_html = f"<p style='color:red; font-weight:bold;'>{message}</p>" if message else ""

    return f"""
    <html>
    <head><meta charset="utf-8"><title>Закупки</title></head>
    <body>
        {_nav_menu("purchases")}
        <h1>Журнал закупок у поставщиков</h1>
        {err_html}
        <form method="GET" action="/purchases" style="margin-bottom: 20px; padding: 10px; background: #f0f0f0;">
            <label>Сумма от: <input type="number" step="0.01" name="min_cost" value="{min_cost}"></label>
            <label>Сортировать по: 
                <select name="sort">
                    <option value="">Без сортировки</option>
                    <option value="purchase_date" {"selected" if sort_field == "purchase_date" else ""}>Дате</option>
                    <option value="total_cost" {"selected" if sort_field == "total_cost" else ""}>Итоговой сумме</option>
                    <option value="quantity" {"selected" if sort_field == "quantity" else ""}>Количеству</option>
                </select>
            </label>
            <button type="submit">Применить</button>
            <a href="/purchases" style="margin-left: 10px;">Сбросить</a>
        </form>

        <a href="/purchases/add" style="display:inline-block; margin-bottom: 10px; padding: 5px 10px; border: 1px solid #ccc; text-decoration: none;">Оформить закупку</a>

        <table border="1" cellpadding="5" style="border-collapse: collapse;">
            <tr><th>ID</th><th>Дата</th><th>Поставщик</th><th>Запчасть</th><th>Кол-во</th><th>Итого</th><th>Действие</th></tr>
            {rows}
        </table>
        {_sse_script()}
    </body>
    </html>
    """


def render_purchase_form(suppliers, parts, purchase=None, error="", is_edit=False):
    error_html = f"<p style='color:red; font-weight:bold;'>{error}</p>" if error else ""
    action = "/purchases/edit" if is_edit else "/purchases/add"
    title = "Редактировать закупку" if is_edit else "Оформить новую закупку"
    button_text = "Обновить" if is_edit else "Оформить"

    def val(key):
        return str(purchase.get(key, '')) if purchase else ''

    id_input = f'<input type="hidden" name="id" value="{val("id")}">' if is_edit else ''

    sup_options = ""
    for s in suppliers:
        selected = "selected" if str(s['id']) == val('supplier_id') else ""
        sup_options += f'<option value="{s["id"]}" {selected}>{s["name"]} (ИНН: {s["inn"]})</option>'

    part_options = ""
    for pt in parts:
        selected = "selected" if str(pt['id']) == val('part_id') else ""
        part_options += f'<option value="{pt["id"]}" {selected}>{pt["name"]} [{pt["article"]}] — {pt["price"]} ₽</option>'

    return f"""
    <html>
    <head><meta charset="utf-8"><title>{title}</title></head>
    <body>
        {_nav_menu("purchases")}
        <h1>{title}</h1>
        {error_html}
        <form method="POST" action="{action}">
            {id_input}
            <p><label>Поставщик: <select name="supplier_id">{sup_options}</select></label></p>
            <p><label>Запчасть: <select name="part_id">{part_options}</select></label></p>
            <p><label>Дата закупки: <input type="date" name="purchase_date" value="{val('purchase_date')}"></label></p>
            <p><label>Количество (шт.): <input type="number" name="quantity" value="{val('quantity')}"></label></p>
            <button type="submit">{button_text}</button>
        </form>
        <br><a href="/purchases">Отмена</a>
    </body>
    </html>
    """


def render_redirect(url="/"):
    return f"""
    <html>
    <head><meta http-equiv="refresh" content="0; url={url}"></head>
    <body>Перенаправление...</body>
    </html>
    """