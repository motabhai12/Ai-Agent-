# Anti-Gravity Workspace Projects

Every project in this repository has its own isolated **`COMMUNICATION_BOARD.md`**, **`frontend/`**, and **`backend/`** layers:

```text
anti-gravity/
├── hotel-restaurant-booking/
│   ├── COMMUNICATION_BOARD.md
│   ├── frontend/ (index.html, css/styles.css, js/app.js)
│   └── backend/  (app.py, models/, services/, tests/)
├── kirana-store/
│   ├── COMMUNICATION_BOARD.md
│   ├── frontend/ (index.html, css/styles.css, js/app.js)
│   └── backend/  (app.py, models/, services/, tests/)
└── library-management/
    ├── COMMUNICATION_BOARD.md
    ├── frontend/ (index.html, css/styles.css, js/app.js)
    └── backend/  (app.py, models/, repositories/, services/, controllers/, tests/)
```

## Running Tests
From the repository root:
```bash
pytest -v
```

## Running Library Management REST Server
```bash
python library-management/backend/app.py --serve --port 8080
```
