# Anti-Gravity Workspace Projects

All projects in this repository follow a strict **Project ➔ Frontend / Backend** layered architecture:

```text
anti-gravity/
├── hotel-restaurant-booking/
│   ├── frontend/ (index.html, css/styles.css, js/app.js)
│   └── backend/  (app.py, models/, services/, tests/)
├── kirana-store/
│   ├── frontend/ (index.html, css/styles.css, js/app.js)
│   └── backend/  (app.py, models/, services/, tests/)
└── library-management/
    ├── frontend/ (index.html, css/styles.css, js/app.js)
    └── backend/  (app.py, models/, repositories/, services/, controllers/, tests/)
```

## Running Tests
From the repository root:
```bash
pytest -v
```

Or per project:
```bash
pytest kirana-store/backend/tests -v
```

## Running Library Management REST Server
```bash
python library-management/backend/app.py --serve --port 8080
```
