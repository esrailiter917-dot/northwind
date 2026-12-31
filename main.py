import sqlite3
from contextlib import contextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from seed import seed

BASE = Path(__file__).parent
DB = BASE / "northwind.db"

@contextmanager
def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        with db:
            yield db
    finally:
        db.close()

with connect() as c:
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name='Products'").fetchone():
        seed(c)

def query(sql, *args):
    with connect() as db:
        return [dict(r) for r in db.execute(sql, args)]

NET = "d.UnitPrice*d.Quantity*(1-d.Discount)"
TABLES = {
 "products": "SELECT p.*, c.CategoryName, s.CompanyName SupplierName FROM Products p JOIN Categories c USING(CategoryID) JOIN Suppliers s USING(SupplierID) ORDER BY ProductID",
 "categories": "SELECT c.*, COUNT(p.ProductID) ProductCount FROM Categories c LEFT JOIN Products p USING(CategoryID) GROUP BY c.CategoryID",
 "customers": "SELECT c.*, COUNT(o.OrderID) OrderCount FROM Customers c LEFT JOIN Orders o USING(CustomerID) GROUP BY c.CustomerID",
 "orders": f"SELECT o.OrderID, c.CompanyName, e.FirstName||' '||e.LastName Employee, o.OrderDate, o.ShipCountry, CASE WHEN o.ShippedDate IS NULL THEN 'Bekliyor' ELSE 'Gönderildi' END Status, ROUND(SUM({NET}),2) Total FROM Orders o JOIN Customers c USING(CustomerID) JOIN Employees e USING(EmployeeID) JOIN OrderDetails d USING(OrderID) GROUP BY o.OrderID",
 "employees": "SELECT * FROM Employees",
 "suppliers": "SELECT * FROM Suppliers",
}

app = FastAPI(title="Northwind Yönetim API")

class Product(BaseModel):
    ProductName: str = Field(min_length=1, max_length=80, pattern=r"\S")
    SupplierID: int
    CategoryID: int
    UnitPrice: float = Field(ge=0, le=1_000_000)
    UnitsInStock: int = Field(ge=0, le=1_000_000)
    ReorderLevel: int = Field(ge=0, le=1_000_000)
    Discontinued: bool = False

class Stock(BaseModel):
    UnitsInStock: int = Field(ge=0, le=1_000_000)

@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/api/dashboard")
def dashboard():
    kpi = query(f"""SELECT (SELECT COUNT(*) FROM Orders) orders,
      (SELECT ROUND(SUM({NET}),2) FROM OrderDetails d) sales,
      (SELECT COUNT(*) FROM Products) products,
      (SELECT COUNT(DISTINCT CustomerID) FROM Orders) customers,
      (SELECT COUNT(*) FROM Products WHERE Discontinued=0 AND UnitsInStock<=ReorderLevel) low""")[0]
    cats = query(f"SELECT c.CategoryName label, ROUND(SUM({NET}),2) value FROM OrderDetails d JOIN Products p USING(ProductID) JOIN Categories c USING(CategoryID) GROUP BY c.CategoryID ORDER BY value DESC")
    top = query("SELECT p.ProductName label, SUM(d.Quantity) value FROM OrderDetails d JOIN Products p USING(ProductID) GROUP BY p.ProductID ORDER BY value DESC LIMIT 8")
    return {"kpi": kpi, "categories": cats, "top": top}

@app.get("/api/orders/{oid}")
def order(oid: int):
    head = query(TABLES["orders"].replace("GROUP BY", "WHERE o.OrderID=? GROUP BY"), oid)
    if not head:
        raise HTTPException(404, "Sipariş bulunamadı")
    items = query(f"SELECT p.ProductName, d.UnitPrice, d.Quantity, d.Discount, ROUND({NET},2) Total FROM OrderDetails d JOIN Products p USING(ProductID) WHERE d.OrderID=?", oid)
    return {**head[0], "items": items}

@app.get("/api/{table}")
def table(table: str):
    if table not in TABLES:
        raise HTTPException(404, "Tablo bulunamadı")
    return query(TABLES[table])

def write(sql, args):
    try:
        with connect() as db:
            cur = db.execute(sql, args)
            if sql.startswith("UPDATE") and not cur.rowcount:
                raise HTTPException(404, "Ürün bulunamadı")
            return {"id": cur.lastrowid}
    except sqlite3.IntegrityError:
        raise HTTPException(400, "Geçersiz kategori veya tedarikçi")

@app.post("/api/products", status_code=201)
def add(p: Product):
    d = p.model_dump()
    return write(f"INSERT INTO Products({','.join(d)}) VALUES({','.join('?' * len(d))})", list(d.values()))

@app.put("/api/products/{pid}")
def edit(pid: int, p: Product):
    d = p.model_dump()
    write(f"UPDATE Products SET {','.join(k + '=?' for k in d)} WHERE ProductID=?", [*d.values(), pid])
    return {"id": pid}

@app.patch("/api/products/{pid}/stock")
def stock(pid: int, s: Stock):
    write("UPDATE Products SET UnitsInStock=? WHERE ProductID=?", [s.UnitsInStock, pid])
    return {"id": pid}
