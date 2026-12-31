import random
from datetime import date, timedelta

SCHEMA = """
CREATE TABLE Categories(CategoryID INTEGER PRIMARY KEY, CategoryName TEXT NOT NULL, Description TEXT);
CREATE TABLE Suppliers(SupplierID INTEGER PRIMARY KEY, CompanyName TEXT, ContactName TEXT, City TEXT, Country TEXT, Phone TEXT);
CREATE TABLE Products(ProductID INTEGER PRIMARY KEY, ProductName TEXT NOT NULL, SupplierID INTEGER NOT NULL REFERENCES Suppliers, CategoryID INTEGER NOT NULL REFERENCES Categories,
 UnitPrice REAL CHECK(UnitPrice>=0), UnitsInStock INTEGER CHECK(UnitsInStock>=0), ReorderLevel INTEGER CHECK(ReorderLevel>=0), Discontinued INTEGER DEFAULT 0);
CREATE TABLE Customers(CustomerID TEXT PRIMARY KEY, CompanyName TEXT, ContactName TEXT, City TEXT, Country TEXT);
CREATE TABLE Employees(EmployeeID INTEGER PRIMARY KEY, FirstName TEXT, LastName TEXT, Title TEXT, City TEXT, HireDate TEXT);
CREATE TABLE Orders(OrderID INTEGER PRIMARY KEY, CustomerID TEXT REFERENCES Customers, EmployeeID INTEGER REFERENCES Employees, OrderDate TEXT, ShippedDate TEXT, ShipCountry TEXT);
CREATE TABLE OrderDetails(OrderID INTEGER REFERENCES Orders, ProductID INTEGER REFERENCES Products, UnitPrice REAL, Quantity INTEGER, Discount REAL, PRIMARY KEY(OrderID,ProductID));
"""

def rows(text):
    return [line.split("|") for line in text.strip().split("\n")]

CATEGORIES = rows("""
İçecekler|Meşrubat, kahve, çay
Çeşniler|Soslar ve baharatlar
Şekerlemeler|Tatlılar ve şekerler
Süt Ürünleri|Peynirler
Tahıllar|Ekmek, makarna, gevrek
Et ve Tavuk|Hazır etler
Sebze ve Meyve|Kurutulmuş ürünler
Deniz Ürünleri|Balık ve deniz mahsulleri""")
SUPPLIERS = rows("""
Exotic Liquids|Charlotte Cooper|London|UK|(171) 555-2222
New Orleans Cajun Delights|Shelley Burke|New Orleans|USA|(100) 555-4822
Grandma Kelly's Homestead|Regina Murphy|Ann Arbor|USA|(313) 555-5735
Tokyo Traders|Yoshi Nagase|Tokyo|Japan|(03) 3555-5011
Pavlova, Ltd.|Ian Devling|Melbourne|Australia|(03) 444-2343
Specialty Biscuits, Ltd.|Peter Wilson|Manchester|UK|(161) 555-4448""")
# ad|tedarikçi|kategori|fiyat|stok|kritik seviye
PRODUCTS = rows("""
Chai|1|1|18|39|10
Chang|1|1|19|17|25
Aniseed Syrup|1|2|10|13|25
Chef Anton's Cajun Seasoning|2|2|22|53|0
Chef Anton's Gumbo Mix|2|2|21.35|0|0
Grandma's Boysenberry Spread|3|2|25|120|25
Uncle Bob's Organic Dried Pears|3|7|30|15|10
Northwoods Cranberry Sauce|3|2|40|6|10
Mishi Kobe Niku|4|6|97|29|0
Ikura|4|8|31|31|0
Queso Cabrales|5|4|21|22|30
Konbu|4|8|6|24|5
Tofu|4|7|23.25|35|0
Pavlova|5|3|17.45|29|10
Alice Mutton|5|6|39|0|0
Carnarvon Tigers|5|8|62.5|42|0
Teatime Chocolate Biscuits|6|3|9.2|25|5
Sir Rodney's Marmalade|6|3|81|40|0
Sir Rodney's Scones|6|3|10|3|5
Gustaf's Knäckebröd|6|5|21|104|25""")
CUSTOMERS = rows("""
ALFKI|Alfreds Futterkiste|Maria Anders|Berlin|Germany
ANATR|Ana Trujillo Emparedados|Ana Trujillo|México D.F.|Mexico
AROUT|Around the Horn|Thomas Hardy|London|UK
BERGS|Berglunds snabbköp|Christina Berglund|Luleå|Sweden
BLONP|Blondesddsl père et fils|Frédérique Citeaux|Strasbourg|France
BOTTM|Bottom-Dollar Markets|Elizabeth Lincoln|Tsawassen|Canada
ERNSH|Ernst Handel|Roland Mendel|Graz|Austria
FRANK|Frankenversand|Peter Franken|München|Germany
HANAR|Hanari Carnes|Mario Pontes|Rio de Janeiro|Brazil
QUICK|QUICK-Stop|Horst Kloss|Cunewalde|Germany
SAVEA|Save-a-lot Markets|Jose Pavarotti|Boise|USA
WOLZA|Wolski Zajazd|Zbyszko Piestrzeniewicz|Warszawa|Poland""")
EMPLOYEES = rows("""
Nancy|Davolio|Satış Temsilcisi|Seattle|1992-05-01
Andrew|Fuller|Satış Başkan Yardımcısı|Tacoma|1992-08-14
Janet|Leverling|Satış Temsilcisi|Kirkland|1992-04-01
Margaret|Peacock|Satış Temsilcisi|Redmond|1993-05-03
Steven|Buchanan|Satış Müdürü|London|1993-10-17
Michael|Suyama|Satış Temsilcisi|London|1993-10-17""")

def seed(db):
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO Categories(CategoryName,Description) VALUES(?,?)", CATEGORIES)
    db.executemany("INSERT INTO Suppliers(CompanyName,ContactName,City,Country,Phone) VALUES(?,?,?,?,?)", SUPPLIERS)
    db.executemany("INSERT INTO Products(ProductName,SupplierID,CategoryID,UnitPrice,UnitsInStock,ReorderLevel) VALUES(?,?,?,?,?,?)", PRODUCTS)
    db.execute("UPDATE Products SET Discontinued=1 WHERE ProductName IN ('Chef Anton''s Gumbo Mix','Alice Mutton')")
    db.executemany("INSERT INTO Customers VALUES(?,?,?,?,?)", CUSTOMERS)
    db.executemany("INSERT INTO Employees(FirstName,LastName,Title,City,HireDate) VALUES(?,?,?,?,?)", EMPLOYEES)
    r = random.Random(42)
    for i in range(150):
        cust = r.choice(CUSTOMERS)
        day = date(1997, 1, 2) + timedelta(days=i * 3)
        shipped = None if i >= 140 else str(day + timedelta(days=r.randint(1, 8)))
        oid = 10248 + i
        db.execute("INSERT INTO Orders VALUES(?,?,?,?,?,?)", (oid, cust[0], r.randint(1, 6), str(day), shipped, cust[4]))
        for pid in r.sample(range(1, len(PRODUCTS) + 1), r.randint(1, 4)):
            db.execute("INSERT INTO OrderDetails VALUES(?,?,?,?,?)", (oid, pid, float(PRODUCTS[pid-1][3]), r.randint(1, 30), r.choice([0, 0, 0, .05, .1])))
