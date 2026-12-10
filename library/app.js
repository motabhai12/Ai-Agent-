/**
 * Athenaeum Library Management System - Frontend Controller
 * Follows frontend-patterns SKILL.md:
 * - Component Composition (Card, CardHeader, CardBody, CardFooter)
 * - Compound Components (Tabs, TabList, Tab)
 * - DataLoader pattern with seamless REST API or local sandbox fallback
 * - Strict Privacy Boundaries (synthetic Member IDs only; zero PII, emails, phones, or tracking)
 */

const STORAGE_KEY = "athenaeum_library_state_v1";
const FINE_PER_DAY = 1.0;
const MAX_ACTIVE_LOANS = 5;

const INITIAL_STATE = {
  books: [
    {
      isbn: "978-0132350884",
      title: "Clean Code: A Handbook of Agile Software Craftsmanship",
      author: "Robert C. Martin",
      genre: "Software Engineering",
      totalCopies: 3,
      availableCopies: 2,
      waitlist: []
    },
    {
      isbn: "978-0135957059",
      title: "The Pragmatic Programmer",
      author: "David Thomas & Andrew Hunt",
      genre: "Software Engineering",
      totalCopies: 2,
      availableCopies: 0,
      waitlist: ["LIB-MEM-102"]
    },
    {
      isbn: "978-1449373320",
      title: "Designing Data-Intensive Applications",
      author: "Martin Kleppmann",
      genre: "Architecture",
      totalCopies: 4,
      availableCopies: 3,
      waitlist: []
    },
    {
      isbn: "978-0262033848",
      title: "Introduction to Algorithms",
      author: "Thomas H. Cormen",
      genre: "Data & AI",
      totalCopies: 2,
      availableCopies: 2,
      waitlist: []
    },
    {
      isbn: "978-0141439518",
      title: "Pride and Prejudice",
      author: "Jane Austen",
      genre: "Classic Literature",
      totalCopies: 3,
      availableCopies: 3,
      waitlist: []
    }
  ],
  members: [
    { memberId: "LIB-MEM-101", displayName: "Patron Alpha", tier: "Standard", unpaidFine: 0.0 },
    { memberId: "LIB-MEM-102", displayName: "Patron Beta", tier: "Scholar", unpaidFine: 2.0 },
    { memberId: "LIB-MEM-103", displayName: "Patron Gamma", tier: "Faculty", unpaidFine: 0.0 }
  ],
  loans: [
    {
      loanId: "LN-9001",
      isbn: "978-0132350884",
      bookTitle: "Clean Code: A Handbook of Agile Software Craftsmanship",
      memberId: "LIB-MEM-101",
      issuedDays: 14,
      status: "ACTIVE",
      fineAssessed: 0.0
    },
    {
      loanId: "LN-9002",
      isbn: "978-0135957059",
      bookTitle: "The Pragmatic Programmer",
      memberId: "LIB-MEM-101",
      issuedDays: 14,
      status: "ACTIVE",
      fineAssessed: 0.0
    },
    {
      loanId: "LN-9003",
      isbn: "978-0135957059",
      bookTitle: "The Pragmatic Programmer",
      memberId: "LIB-MEM-103",
      issuedDays: 14,
      status: "ACTIVE",
      fineAssessed: 0.0
    },
    {
      loanId: "LN-9004",
      isbn: "978-1449373320",
      bookTitle: "Designing Data-Intensive Applications",
      memberId: "LIB-MEM-102",
      issuedDays: 14,
      status: "ACTIVE",
      fineAssessed: 0.0
    }
  ]
};

let appState = loadLocalState();
let activeGenre = "All";
let searchQuery = "";
let useBackendApi = false;

function loadLocalState() {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (raw) {
    try {
      return JSON.parse(raw);
    } catch {
      // Fallback to initial seed
    }
  }
  return JSON.parse(JSON.stringify(INITIAL_STATE));
}

function saveLocalState() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(appState));
}

/* =========================================================
   Component Composition & Compound Components (frontend/SKILL.md)
   ========================================================= */

function createElement(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
}

function Card({ variant = "default", children = [] }) {
  const card = createElement("article", variant === "outlined" ? "card card-outlined" : "card");
  children.forEach(child => child && card.appendChild(child));
  return card;
}

function CardHeader({ title, subtitle, badge }) {
  const header = createElement("div", "card-header");
  const titleWrap = createElement("div");
  titleWrap.appendChild(createElement("h3", "card-title", title));
  if (subtitle) titleWrap.appendChild(createElement("p", "card-subtitle", subtitle));
  header.appendChild(titleWrap);
  if (badge) header.appendChild(badge);
  return header;
}

function CardBody(children = []) {
  const body = createElement("div", "card-body");
  children.forEach(child => child && body.appendChild(child));
  return body;
}

function CardFooter(children = []) {
  const footer = createElement("div", "card-footer");
  children.forEach(child => child && footer.appendChild(child));
  return footer;
}

function createTabs({ tabs, defaultTab, onChange }) {
  let activeTab = defaultTab;
  const tabList = createElement("div", "tab-list");
  tabList.setAttribute("role", "tablist");

  const buttons = tabs.map(tabDef => {
    const btn = createElement("button", tabDef.id === activeTab ? "glass-tab active" : "glass-tab", tabDef.label);
    btn.type = "button";
    btn.setAttribute("role", "tab");
    btn.setAttribute("aria-selected", String(tabDef.id === activeTab));
    btn.addEventListener("click", () => {
      activeTab = tabDef.id;
      buttons.forEach((b, idx) => {
        const isCurrent = tabs[idx].id === activeTab;
        b.classList.toggle("active", isCurrent);
        b.setAttribute("aria-selected", String(isCurrent));
      });
      onChange(activeTab);
    });
    tabList.appendChild(btn);
    return btn;
  });

  return tabList;
}

/* =========================================================
   DataLoader Pattern: Syncs with REST API if served via Python
   ========================================================= */

async function dataLoader(apiPath, fallbackFn) {
  if (window.location.protocol === "http:" || window.location.protocol === "https:") {
    try {
      const res = await fetch(apiPath);
      if (res.ok) {
        useBackendApi = true;
        document.getElementById("backend-mode-indicator").textContent = "REST API Connected";
        return await res.json();
      }
    } catch {
      // Fallback smoothly to local sandbox state
    }
  }
  useBackendApi = false;
  return fallbackFn();
}

async function apiAction(apiPath, method, payload, localFallback) {
  if (useBackendApi) {
    const res = await fetch(apiPath, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "API request failed");
    }
    await syncFromServer();
    return data;
  }
  const result = localFallback();
  saveLocalState();
  renderAll();
  return result;
}

async function syncFromServer() {
  const [books, loans, members] = await Promise.all([
    dataLoader("/api/books", () => appState.books),
    dataLoader("/api/loans", () => appState.loans),
    dataLoader("/api/members", () => appState.members)
  ]);
  appState = { books, loans, members };
  renderAll();
}

/* =========================================================
   Rendering Functions
   ========================================================= */

function renderAll() {
  renderKpis();
  renderGenrePills();
  renderCatalog();
  renderLoans();
  renderMembers();
  populateIssueDropdowns();
}

function renderKpis() {
  const mount = document.getElementById("kpi-cards-mount");
  mount.innerHTML = "";

  const totalCopies = appState.books.reduce((sum, b) => sum + b.totalCopies, 0);
  const availableCopies = appState.books.reduce((sum, b) => sum + b.availableCopies, 0);
  const activeLoans = appState.loans.filter(l => l.status === "ACTIVE").length;
  const totalFines = appState.members.reduce((sum, m) => sum + m.unpaidFine, 0);

  const kpis = [
    { value: String(appState.books.length), label: "Catalog Titles" },
    { value: `${availableCopies}/${totalCopies}`, label: "Copies Available" },
    { value: String(activeLoans), label: "Active Loans" },
    { value: `$${totalFines.toFixed(2)}`, label: "Unpaid Fines" }
  ];

  kpis.forEach(item => {
    const box = createElement("div", "kpi-card");
    box.appendChild(createElement("span", "kpi-value", item.value));
    box.appendChild(createElement("span", "kpi-label", item.label));
    mount.appendChild(box);
  });
}

function renderGenrePills() {
  const mount = document.getElementById("genre-pills-mount");
  mount.innerHTML = "";
  const genres = ["All", ...new Set(appState.books.map(b => b.genre))];

  genres.forEach(genre => {
    const pill = createElement("button", genre === activeGenre ? "glass-pill active" : "glass-pill", genre);
    pill.type = "button";
    pill.addEventListener("click", () => {
      activeGenre = genre;
      renderGenrePills();
      renderCatalog();
    });
    mount.appendChild(pill);
  });
}

function renderCatalog() {
  const mount = document.getElementById("catalog-grid-mount");
  mount.innerHTML = "";

  const query = searchQuery.toLowerCase().trim();
  const filtered = appState.books.filter(b => {
    const matchesGenre = activeGenre === "All" || b.genre === activeGenre;
    const matchesSearch =
      !query ||
      b.title.toLowerCase().includes(query) ||
      b.author.toLowerCase().includes(query) ||
      b.isbn.toLowerCase().includes(query);
    return matchesGenre && matchesSearch;
  });

  if (filtered.length === 0) {
    mount.appendChild(createElement("p", "muted-text", "No books match the current search or genre filter."));
    return;
  }

  filtered.forEach(book => {
    const isAvailable = book.availableCopies > 0;
    const statusBadge = createElement(
      "span",
      isAvailable ? "status-pill status-available" : "status-pill status-waitlist",
      isAvailable ? `${book.availableCopies} Available` : `Waitlist (${book.waitlist.length})`
    );

    const actionBtn = createElement(
      "button",
      isAvailable ? "glass-btn glass-btn-prominent" : "glass-btn",
      isAvailable ? "Borrow Copy" : "Join Waitlist"
    );
    actionBtn.type = "button";
    actionBtn.addEventListener("click", () => {
      if (isAvailable) {
        openIssueModalForBook(book.isbn);
      } else {
        handleJoinWaitlist(book.isbn);
      }
    });

    const card = Card({
      children: [
        CardHeader({ title: book.title, subtitle: `${book.author} • ${book.genre}`, badge: statusBadge }),
        CardBody([
          createElement("span", "", `ISBN: ${book.isbn}`),
          createElement("span", "", `Holdings: ${book.availableCopies} of ${book.totalCopies} copies on shelf`)
        ]),
        CardFooter([
          createElement("span", "card-subtitle", isAvailable ? "14-day standard loan" : "All copies checked out"),
          actionBtn
        ])
      ]
    });
    mount.appendChild(card);
  });
}

function renderLoans() {
  const mount = document.getElementById("loans-grid-mount");
  mount.innerHTML = "";

  const sortedLoans = [...appState.loans].sort((a, b) => (a.status === "ACTIVE" ? -1 : 1));
  if (sortedLoans.length === 0) {
    mount.appendChild(createElement("p", "muted-text", "No circulation records yet."));
    return;
  }

  sortedLoans.forEach(loan => {
    const isActive = loan.status === "ACTIVE";
    const badge = createElement(
      "span",
      isActive ? "status-pill status-waitlist" : "status-pill status-available",
      loan.status
    );

    const footerChildren = [
      createElement("span", "card-subtitle", loan.fineAssessed > 0 ? `Fine Assessed: $${loan.fineAssessed.toFixed(2)}` : "No overdue fine")
    ];

    if (isActive) {
      const returnBtn = createElement("button", "glass-btn glass-btn-prominent", "Return Book");
      returnBtn.type = "button";
      returnBtn.addEventListener("click", () => openReturnModal(loan));
      footerChildren.push(returnBtn);
    }

    const card = Card({
      variant: isActive ? "default" : "outlined",
      children: [
        CardHeader({ title: loan.bookTitle, subtitle: `Loan ${loan.loanId} • Member ${loan.memberId}`, badge }),
        CardBody([
          createElement("span", "", `ISBN: ${loan.isbn}`),
          createElement("span", "", `Loan Window: ${loan.issuedDays} days`)
        ]),
        CardFooter(footerChildren)
      ]
    });
    mount.appendChild(card);
  });
}

function renderMembers() {
  const mount = document.getElementById("members-grid-mount");
  mount.innerHTML = "";

  appState.members.forEach(member => {
    const activeCount = appState.loans.filter(l => l.memberId === member.memberId && l.status === "ACTIVE").length;
    const hasFine = member.unpaidFine > 0;
    const badge = createElement(
      "span",
      hasFine ? "status-pill status-overdue" : "status-pill status-available",
      hasFine ? `Fine: $${member.unpaidFine.toFixed(2)}` : "Good Standing"
    );

    const payBtn = createElement("button", "glass-btn", hasFine ? "Settle Fine" : "No Fine Due");
    payBtn.type = "button";
    payBtn.disabled = !hasFine;
    payBtn.addEventListener("click", () => handlePayFine(member.memberId));

    const card = Card({
      children: [
        CardHeader({ title: member.displayName, subtitle: `${member.memberId} • ${member.tier} Tier`, badge }),
        CardBody([
          createElement("span", "", `Active Loans: ${activeCount} / ${MAX_ACTIVE_LOANS}`),
          createElement("span", "", `Balance Due: $${member.unpaidFine.toFixed(2)}`)
        ]),
        CardFooter([
          createElement("span", "card-subtitle", "Zero-PII Synthetic Profile"),
          payBtn
        ])
      ]
    });
    mount.appendChild(card);
  });
}

function populateIssueDropdowns() {
  const bookSel = document.getElementById("issue-book-select");
  const memberSel = document.getElementById("issue-member-select");

  bookSel.innerHTML = "";
  appState.books
    .filter(b => b.availableCopies > 0)
    .forEach(b => {
      const opt = createElement("option", "", `${b.title} (${b.availableCopies} avail.)`);
      opt.value = b.isbn;
      bookSel.appendChild(opt);
    });

  memberSel.innerHTML = "";
  appState.members.forEach(m => {
    const opt = createElement("option", "", `${m.displayName} (${m.memberId})`);
    opt.value = m.memberId;
    memberSel.appendChild(opt);
  });
}

/* =========================================================
   Domain Actions (Mirrors LibraryService invariants)
   ========================================================= */

function openModal(id) {
  document.getElementById(id).hidden = false;
}

function closeModal(id) {
  document.getElementById(id).hidden = true;
}

function openIssueModalForBook(isbn) {
  populateIssueDropdowns();
  document.getElementById("issue-book-select").value = isbn;
  openModal("issue-modal");
}

function openReturnModal(loan) {
  document.getElementById("return-loan-id").value = loan.loanId;
  document.getElementById("return-late-days").value = "0";
  document.getElementById("return-loan-summary").textContent =
    `Checking in "${loan.bookTitle}" from ${loan.memberId} (${loan.loanId}).`;
  openModal("return-modal");
}

async function handleIssueSubmit(event) {
  event.preventDefault();
  const isbn = document.getElementById("issue-book-select").value;
  const memberId = document.getElementById("issue-member-select").value;
  const issuedDays = parseInt(document.getElementById("issue-days-input").value, 10) || 14;

  try {
    await apiAction(
      "/api/loans",
      "POST",
      { isbn, memberId, issuedDays },
      () => {
        const book = appState.books.find(b => b.isbn === isbn);
        if (!book || book.availableCopies <= 0) {
          throw new Error("No available copies remaining for checkout.");
        }
        const memberLoans = appState.loans.filter(l => l.memberId === memberId && l.status === "ACTIVE");
        if (memberLoans.length >= MAX_ACTIVE_LOANS) {
          throw new Error(`Member ${memberId} has reached the max limit of ${MAX_ACTIVE_LOANS} active loans.`);
        }
        if (memberLoans.some(l => l.isbn === isbn)) {
          throw new Error(`Member ${memberId} already holds an active loan for this book.`);
        }

        book.availableCopies -= 1;
        const loan = {
          loanId: `LN-${Math.floor(1000 + Math.random() * 9000)}`,
          isbn: book.isbn,
          bookTitle: book.title,
          memberId,
          issuedDays,
          status: "ACTIVE",
          fineAssessed: 0.0
        };
        appState.loans.unshift(loan);
        return loan;
      }
    );
    closeModal("issue-modal");
    showToast(`Issued book to ${memberId}.`);
  } catch (err) {
    showToast(err.message);
  }
}

async function handleReturnSubmit(event) {
  event.preventDefault();
  const loanId = document.getElementById("return-loan-id").value;
  const daysOverdue = Math.max(0, parseInt(document.getElementById("return-late-days").value, 10) || 0);

  try {
    await apiAction(
      `/api/loans/${loanId}/return`,
      "POST",
      { daysOverdue },
      () => {
        const loan = appState.loans.find(l => l.loanId === loanId && l.status === "ACTIVE");
        if (!loan) throw new Error("Active loan record not found.");

        const book = appState.books.find(b => b.isbn === loan.isbn);
        const member = appState.members.find(m => m.memberId === loan.memberId);

        const fine = daysOverdue * FINE_PER_DAY;
        loan.status = "RETURNED";
        loan.fineAssessed = fine;

        if (book) {
          book.availableCopies = Math.min(book.totalCopies, book.availableCopies + 1);
        }
        if (member && fine > 0) {
          member.unpaidFine = Number((member.unpaidFine + fine).toFixed(2));
        }
        return loan;
      }
    );
    closeModal("return-modal");
    showToast(daysOverdue > 0 ? `Book returned with $${(daysOverdue * FINE_PER_DAY).toFixed(2)} late fine.` : "Book returned on time.");
  } catch (err) {
    showToast(err.message);
  }
}

async function handleJoinWaitlist(isbn) {
  const memberId = appState.members[0]?.memberId || "LIB-MEM-101";
  try {
    await apiAction(
      `/api/books/${isbn}/reserve`,
      "POST",
      { memberId },
      () => {
        const book = appState.books.find(b => b.isbn === isbn);
        if (!book) throw new Error("Book not found.");
        if (book.waitlist.includes(memberId)) {
          throw new Error(`${memberId} is already in the waitlist for "${book.title}".`);
        }
        book.waitlist.push(memberId);
        return book;
      }
    );
    showToast(`Added ${memberId} to waitlist.`);
  } catch (err) {
    showToast(err.message);
  }
}

async function handlePayFine(memberId) {
  try {
    await apiAction(
      `/api/members/${memberId}/pay-fine`,
      "POST",
      {},
      () => {
        const member = appState.members.find(m => m.memberId === memberId);
        if (!member || member.unpaidFine <= 0) throw new Error("No unpaid fine found.");
        member.unpaidFine = 0.0;
        return member;
      }
    );
    showToast(`Settled unpaid fine for ${memberId}.`);
  } catch (err) {
    showToast(err.message);
  }
}

async function handleAddBookSubmit(event) {
  event.preventDefault();
  const isbn = document.getElementById("new-book-isbn").value.trim();
  const title = document.getElementById("new-book-title").value.trim();
  const author = document.getElementById("new-book-author").value.trim();
  const genre = document.getElementById("new-book-genre").value;
  const totalCopies = parseInt(document.getElementById("new-book-copies").value, 10) || 1;

  try {
    await apiAction(
      "/api/books",
      "POST",
      { isbn, title, author, genre, totalCopies },
      () => {
        if (appState.books.some(b => b.isbn === isbn)) {
          throw new Error(`Book with ISBN ${isbn} already exists in catalog.`);
        }
        const newBook = {
          isbn,
          title,
          author,
          genre,
          totalCopies,
          availableCopies: totalCopies,
          waitlist: []
        };
        appState.books.unshift(newBook);
        return newBook;
      }
    );
    document.getElementById("add-book-form").reset();
    closeModal("add-book-modal");
    showToast(`Added "${title}" to catalog.`);
  } catch (err) {
    showToast(err.message);
  }
}

function showToast(message) {
  const mount = document.getElementById("toast-mount");
  const toast = createElement("div", "glass-toast", message);
  mount.appendChild(toast);
  setTimeout(() => toast.remove(), 3200);
}

/* =========================================================
   App Bootstrap
   ========================================================= */

document.addEventListener("DOMContentLoaded", () => {
  const tabsMount = document.getElementById("primary-tabs-mount");
  const tabs = createTabs({
    defaultTab: "catalog",
    tabs: [
      { id: "catalog", label: "Book Catalog" },
      { id: "circulation", label: "Circulation Desk" },
      { id: "members", label: "Members & Fines" }
    ],
    onChange: activeId => {
      document.getElementById("tab-panel-catalog").hidden = activeId !== "catalog";
      document.getElementById("tab-panel-circulation").hidden = activeId !== "circulation";
      document.getElementById("tab-panel-members").hidden = activeId !== "members";
    }
  });
  tabsMount.appendChild(tabs);

  document.getElementById("catalog-search").addEventListener("input", e => {
    searchQuery = e.target.value;
    renderCatalog();
  });

  document.getElementById("open-add-book-btn").addEventListener("click", () => openModal("add-book-modal"));
  document.getElementById("open-issue-modal-btn").addEventListener("click", () => {
    populateIssueDropdowns();
    openModal("issue-modal");
  });

  document.querySelectorAll("[data-close-modal]").forEach(btn => {
    btn.addEventListener("click", () => closeModal(btn.getAttribute("data-close-modal")));
  });

  document.getElementById("issue-book-form").addEventListener("submit", handleIssueSubmit);
  document.getElementById("return-book-form").addEventListener("submit", handleReturnSubmit);
  document.getElementById("add-book-form").addEventListener("submit", handleAddBookSubmit);

  syncFromServer();
});
