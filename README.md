# SkillStar Telegram-Based Learning Platform

SkillStar is a highly optimized, production-ready educational delivery platform serving students via a Telegram Bot interface in the Uzbek language. It features automated course catalog browsing, secure paid/free enrollment management, manual bank card deposits with admin verification panels, ledger-safe transaction recording, referral rewarding, and lesson progress tracking.

---

## 1. System Architecture

The project utilizes a **Clean Modular Monolith** architecture with strict separation of concerns across multiple layers:
*   **Presentation / Telegram Layer (`bot/handlers/`)**: Handles message routers, callback routing, FSM states, keyboard layouts, and response formatting in Uzbek. It contains no core business logic; instead, it delegates actions directly to the service layer.
*   **API Layer (`api/routes/`)**: Exposes webhooks and health inspection endpoints using FastAPI.
*   **Service Layer (`services/`)**: The core application driver implementing business rules, workflow orchestrations, access verification, and transaction processing.
*   **Repository Layer (`repositories/`)**: Handles database abstractions, encapsulating all SQL queries and updates.
*   **Domain / Models (`models/`)**: Defines database schemas and constraints as SQLAlchemy Declarative classes.
*   **Config / Settings (`config/`)**: Manages configuration parsing and environment-specific settings.

---

## 2. Database Schema

The relational database schema is structured as follows:
*   `students`: Represents users. Holds `telegram_id` (unique/indexed), `balance` (numeric, default 0), `referral_code` (unique, default random 8-character string), and `role` (STUDENT or ADMIN).
*   `courses`: Represents courses. Holds `title`, `description`, `price` (default 0), `is_free` (boolean), `status` (DRAFT or PUBLISHED).
*   `lessons`: Represents individual learning items. Holds `course_id` (foreign key), `title`, `lesson_order` (integer), `status` (DRAFT or PUBLISHED), and `content_reference_id` (foreign key). Features a unique constraint `uq_course_lesson_order` on `(course_id, lesson_order)`.
*   `content_references`: Stores delivery pointers. Holds `content_type` (TEXT, TELEGRAM, IMAGE, VIDEO, FILE, EXTERNAL), `tg_chat_id`, `tg_message_id`, `file_id`, and `text_content`.
*   `enrollments`: Connects students to courses. Holds `student_id`, `course_id`, `access_type` (FREE or PURCHASED), `status` (ACTIVE or COMPLETED), `completed_at`, and `last_accessed_at` timestamps.
*   `payment_requests`: Stores deposits. Holds `student_id`, `amount`, `screenshot_ref` (Telegram file ID), `status` (PENDING, CONFIRMED, REJECTED), `reviewed_by` (Admin Telegram ID), and `reviewed_at`.
*   `course_purchases`: Stores immutable records of purchased courses. Holds `student_id`, `course_id`, `amount` (historical price paid), `status` (COMPLETED), and `completed_at`.
*   `balance_transactions`: Financial ledger. Holds `student_id`, `amount` (positive for credits, negative for debits), `transaction_type` (DEPOSIT, COURSE_PURCHASE, REFERRAL_REWARD), `description`, `payment_id` (nullable foreign key), and `purchase_id` (nullable foreign key).
*   `referrals`: Establishes invitation links. Holds `referrer_id` (Student FK) and `referred_id` (Student FK, unique/one referrer per student constraint).
*   `admin_audit_logs`: Audit trail for actions. Holds `admin_id` (Student FK), `action`, `details`, and `created_at`.

---

## 3. Environment Variables

Create a `.env` file in the root folder of the project based on `.env.example`:
```ini
# Environment settings
ENVIRONMENT=production
LOG_LEVEL=INFO

# Telegram API Token
TELEGRAM_BOT_TOKEN=123456789:YOUR_BOT_TOKEN_FROM_BOTFATHER

# Database URI (Use PostgreSQL async pg driver)
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/skillstar

# Commas-separated list of Telegram User IDs for Admin role bootstrapping
ADMIN_TELEGRAM_IDS=123456789,987654321

# Referral configuration
REFERRAL_REWARD_PERCENT=10

# Wallet configuration
MIN_DEPOSIT_UZS=10000
PAYMENT_INSTRUCTIONS=💳 To'lov: 8600 0000 1111 2222 (SkillStar Inc).\n\nIltimos, to'lovni amalga oshirib, chek rasmini yuboring.
```

---

## 4. Run Locally

### Prerequisites
*   Python 3.14+
*   PostgreSQL running locally

### Installation
1.  Initialize Python virtual environment:
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

### Running Modules
Start modules using the launcher script:
*   **Web API only**: `python3 main.py api`
*   **Telegram Bot only**: `python3 main.py bot`
*   **Both concurrently**: `python3 main.py all`

---

## 5. Migrations

Alembic handles all migration workflows:
*   **Run migrations**:
    ```bash
    alembic upgrade head
    ```
*   **Revert migrations**:
    ```bash
    alembic downgrade -1
    ```
*   **Generate new migrations**:
    ```bash
    alembic revision --autogenerate -m "describe changes here"
    ```

---

## 6. How to Create an Admin

Admin access is verified server-side. To register/bootstrap an administrator:
1.  Add the administrator's Telegram User ID to `ADMIN_TELEGRAM_IDS` in the `.env` file.
2.  Send the `/start` command to the Telegram bot. The bot registers the user and elevates their database role to `UserRole.ADMIN` automatically.

---

## 7. Manual Payments Workflow

1.  **Request**: Student clicks `➕ Balans to'ldirish` under `💰 Balans`, submits an amount, and gets payment instructions.
2.  **Screenshot Proof**: Student uploads the transaction screenshot.
3.  **Pending Request**: The request is created in the database under `PaymentStatus.PENDING`.
4.  **Admin Alert**: All admins configured in `ADMIN_TELEGRAM_IDS` receive the screenshot with details and two inline buttons: `[✅ Tasdiqlash]` and `[❌ Rad etish]`.
5.  **Confirmation**: When an admin confirms:
    *   Payment status transitions to `CONFIRMED`.
    *   Ledger creates a `DEPOSIT` transaction.
    *   Student gets balance incremented and receives notification.
    *   Referral rewards are evaluated and processed if the student joined via an invite link.
6.  **Rejection**: If rejected:
    *   Payment status transitions to `REJECTED`.
    *   Student gets a notification; balance remains untouched.

All balance credits are locked using `SELECT FOR UPDATE` to ensure atomicity.

---

## 8. Referral System Workflow

1.  **Invite Link**: Student gets their link: `https://t.me/BotUsername?start=ref_ABC123` via `🎁 Referal`.
2.  **Relationship**: When a new user registers using the start link, the system assigns the referrer id in the `referrals` table. Self-referrals are rejected.
3.  **Reward**: When the referee's first deposit payment is confirmed by an admin, the referrer receives a referral reward (e.g. 10% of the deposit amount) credited directly to their balance as a `REFERRAL_REWARD` transaction.
4.  **Double-reward prevention**: Tied to specific payment requests; duplicate validations prevent rewarding the same deposit twice.

---

## 9. Course and Lesson Management

*   **Catalog**: Students view published courses (`📚 Kurslar`).
*   **Paid Enrollment**: If a course is paid, students click `[💳 Sotib olish]`. The transaction locks the student row, verifies sufficient balance, debits the wallet, creates an enrollment, and completes a purchase log. All purchases are idempotent.
*   **Free Enrollment**: Free courses enroll immediately without wallet transactions.
*   **Lesson Navigation**: Lessons are rendered based on the order `lesson_order`. If a lesson is completed, the user gets success feedback and buttons to proceed to the next lesson or view active enrollments.

---

## 10. Telegram Content Delivery

*   **Referencing**: Bot uses references (`tg_chat_id` and `tg_message_id`) to fetch content from private/public channels. No credentials/tokens are saved in the DB.
*   **Error Handling**: If content is missing, a warning message is shown to the student, the `[✅ Darsni tugatish]` option is hidden, and `TELEGRAM_CONTENT_ACCESS_ERROR` is logged internally.

---

## 11. Testing

To run the offline test suite:
```bash
python3 -m unittest discover tests
```

---

## 12. Deployment

### Systemd Service Configuration
For running the bot in production under Linux:
```ini
[Unit]
Description=SkillStar Telegram Bot Service
After=network.target

[Service]
Type=simple
User=begi
WorkingDirectory=/home/begi/projects/SkillStar
ExecStart=/home/begi/projects/SkillStar/.venv/bin/python main.py all
Restart=on-failure
EnvironmentFile=/home/begi/projects/SkillStar/.env

[Install]
WantedBy=multi-user.target
```
