# Sample data with similar names

Demo data for trying AIOOMS: 8 sellers, 6-9 products each, 6-8 customers each, with names that look alike on purpose.

| File | What is in it |
|---|---|
| `shops.csv` | 8 sellers. Look-alike shop names: `Rehan Autos` / `rehan autos`, `Sara Collection` / `Sara Collections`, `Naseem Mart` / `NaseemMart` |
| `products.csv` | 62 product rows: different capitals and spaces (`Brake Pads` / `brake pads`), two prices for one product, the same size listed twice, look-alikes (`Cup Cakes` / `Cupcakes`) |
| `messages.csv` | 53 customer messages on Facebook, Instagram and the shop page, with repeated customer names (`Ali Khan` in two shops) and orders in every status |
| `products_with_duplicates.csv` | A small file to import by hand under Settings > Import products |
| `seed_demo.py` | Loads all of the above through the API and prints every caution the app gives |

## Load the demo (keeps your real data separate)

Terminal 1, the backend on a separate demo database:

```powershell
cd D:\aiooms\backend
$env:DATABASE_URL = "sqlite:///D:/aiooms/sample_data/demo.db"; .\venv\Scripts\python.exe -m uvicorn main:app
```

Terminal 2:

```powershell
cd D:\aiooms; .\backend\venv\Scripts\python.exe sample_data\seed_demo.py
```

Then start the frontend (`npm start` in `frontend`) and log in with any email from `shops.csv`. The password for every demo seller is `demo12345`.

To go back to your own data, start the backend again without `DATABASE_URL`.

## Cautions the app gives

- A new shop whose name looks like an existing one: the shop is created, and the seller is told the other shop exists and which link is theirs.
- A product with the same name as one already in the shop: refused, with a hint to edit the existing one.
- The same size and colour twice in one product: refused.
- CSV import: names that differ only in capitals or spaces are merged into one product; different prices use the first one; repeated sizes add their stock together; products already in the shop are skipped; look-alike names are kept apart but flagged; prices that are not numbers are refused. Every case is listed under "Please check".
