# Backend API - Frontend Developer Guide

This guide documents the API endpoints and workflows for building the frontend (Admin Dashboard & Student App) for the University Food System.

## 🚀 Getting Started

- **Base URL**: `http://localhost:8000/api/v1`
- **Swagger Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs) (Use this to test endpoints interactively)
- **Authentication**: JWT Bearer Token

---

## 🔐 Authentication

All protected endpoints require a valid JWT token in the header.

**Header Format:**
```
Authorization: Bearer <your_access_token>
```

### 1. Login
**Endpoint**: `POST /login/access-token`  
**Content-Type**: `application/x-www-form-urlencoded`  
**Body**:
- `username`: (email)
- `password`: (password)

**Response**:
```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "role": "admin"  // or "user" (student), "vendor"
}
```
> **Note**: Store the `access_token` and `role` in `localStorage`. Use the role to redirect user to the correct dashboard (Admin vs Student).

---

## 👨‍💼 Admin / Vendor Dashboard Features

### 1. Mess Management
*   **Create a Mess** (Admin Only):
    *   `POST /mess/`
    *   Body: `{"name": "Hostel Block A Mess", "description": "..."}`
    *   Response includes a **`join_code`** (e.g., `AB12CD`). Share this code with students.

*   **View My Messes**:
    *   `GET /mess/my-messes`

*   **Upload Menu** (For specific Mess):
    *   `POST /mess/{mess_id}/menu/upload`
    *   Body: Form Data with file field `file` (Excel/xlsx or Word/docx)
    *   Parses the file and updates the daily menu.

### 2. Shop Management
*   **Create Shop**: `POST /shops/`
*   **Add Item to Shop**: `POST /shops/{shop_id}/items`
    *   Body: `{"name": "Samosa", "price": 15.0, "category": "Snacks", "is_available": true}`

---

## 👨‍🎓 Student App Features

Students must "join" a mess to view its menu and react.

### 1. Join a Mess
*   **Join**: `POST /mess/join`
    *   Body: `{"join_code": "AB12CD"}`
*   **View My Messes**: `GET /mess/my-memberships`

### 2. View Menu & React
*   **Get Menu**: `GET /mess/{mess_id}/menu`
    *   Returns list of daily menus (Breakfast, Lunch, Dinner).
*   **React to Menu Item**:
    *   `POST /mess/menu/{menu_id}/reaction`
    *   Body: `{"reaction_type": "like", "comment": "Lunch was good"}` (Reaction types: "like", "dislike")

### 3. Shops & Items
*   **List Shops**: `GET /shops/`
*   **List Items in Shop**: `GET /shops/{shop_id}/items`
*   **Item Details**: `GET /shops/{shop_id}/items/{item_id}`
    *   Includes `average_rating`.
*   **Rate an Item**:
    *   `POST /shops/{shop_id}/items/{item_id}/rate`
    *   Body: `{"rating": 5, "review": "Tasty!"}` (Rating 1-5)

---

## 🛠 Common Errors
*   **401 Unauthorized**: Token missing or expired. Redirect to Login.
*   **403 Forbidden**: User ignores role permissions (e.g., Student trying to create a Mess).
*   **422 Validation Error**: Invalid data format (check Swagger docs for correct schema).
