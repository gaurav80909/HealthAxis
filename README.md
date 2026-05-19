# HealthAxis - Hospital Appointment Management Platform

HealthAxis is a highly engineered, professional, local-first Hospital Appointment Management Platform. It enables doctors to manage schedule slots, and patients to browse and book specialists. Under the hood, HealthAxis implements production-grade backend design patterns: PostgreSQL transaction locks to eliminate booking race conditions, automated Google Calendar event syncing via OAuth2, and event-driven email notifications using a local Serverless microservice.

---

## 1. Setup and Run

### Prerequisites
* **Python 3.11** or above
* **Node.js** (v18 or above) and **npm**
* **PostgreSQL** (Optional: HealthAxis has a built-in zero-setup fallback)

---

### Step A: System Installation & Seeding

1. **Clone or Open the workspace**: Ensure you are in the `healthaxis` directory.
2. **Install Django Backend Dependencies**:
   Open a terminal in the root folder and run:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure Environment Variables**:
   Copy the example environment template to create a live config:
   ```bash
   copy .env.example .env
   ```
4. **Run Database Migrations**:
   HealthAxis is built with an **Automatic SQLite Fallback Mechanism** in `settings.py`. On startup, it attempts to ping a local PostgreSQL server on port 5432. If none is active, it logs a clear developer console warning and automatically configures a local SQLite database (`hms/db.sqlite3`). 
   Run the following commands inside the `hms/` folder:
   ```bash
   cd hms
   python manage.py makemigrations accounts
   python manage.py makemigrations appointments
   python manage.py migrate
   ```
5. **Seed Demo User Accounts**:
   Initialize our SQLite/PostgreSQL database instantly with pre-configured doctor and patient accounts by running our custom seeding script in the `hms/` folder:
   ```bash
   python create_demo_users.py
   ```
   * **Demo Doctor Account**: Username: `doctor1` | Password: `password123`
   * **Demo Patient Account**: Username: `patient1` | Password: `password123`
   * **Demo Superuser Account**: Username: `admin` | Password: `password123`

---

### Step B: Launching the Services

You must run two concurrent local servers to experience all features:

#### 1. Start the Django Web Application
In the `hms/` directory, spin up the Django development server:
```bash
python manage.py runserver
```
The application will load at **`http://localhost:8000`**.

#### 2. Start the Serverless Email Microservice
Open a **separate** terminal window, navigate to the `email-service/` folder, and run:
```bash
cd email-service
npm install
npm start
```
This runs `serverless-offline` locally. The email server will expose a local HTTP gateway at **`http://localhost:3000`**.

---

## 2. System Architecture

```mermaid
graph TD
    Client[Web Browser] <-->|HTTP Session| Django[Django Backend: Port 8000]
    Django <-->|ORM / SELECT FOR UPDATE| DB[(PostgreSQL Database: Port 5432)]
    Django <-->|OAuth2 / Calendar Events| GCal[Google Calendar API]
    Django -->|HTTP POST Request| EmailService[Serverless Offline Email Service: Port 3000]
    EmailService -->|SMTP| Gmail[Gmail SMTP Server]
```

### Component Details
1. **Accounts App**: Handles custom user models, session authentication, and role-based validation.
2. **Appointments App**: Manages availability slots, calendar integrations, and database operations.
3. **Template System**: Standard Bootstrap 5 theme with localized variables and custom card animations in `static/css/style.css`.
4. **Google Calendar OAuth**: Initiates dynamic client authentication via `/calendar/auth/` and captures the refresh token into `hms/token.json` for offline usage.
5. **Serverless Email Service**: Exposes `POST /send-email` using smtplib. If no SMTP credentials exist in `.env`, the service logs HTML mail contents directly to the node console to allow zero-configuration local testing.

---

## 3. The Design Decision

### Realistic Hospital Scheduling Architecture
In the previous iteration, an entire `Availability` block (e.g., 10:00 AM - 5:00 PM) was booked by a single patient. This was refactored into a two-model architecture to support realistic hospital operations:
1. `DoctorAvailability`: Represents the doctor's core working hours for a given day.
2. `AppointmentSlot`: When a `DoctorAvailability` block is created, the system automatically runs `_generate_slots()` to divide the working hours into independent, 30-minute bookable chunks.

**Why this was separated:**
* **Realistic Patient Flow:** A doctor sees multiple patients during their shift. This architecture enables multiple patients to book different 30-minute intervals within the same shift.
* **Concurrency-Safe Slot Booking:** Since each 30-minute chunk is its own isolated database row, `select_for_update()` only locks the specific 30-minute slot being booked, rather than locking the doctor's entire day. This significantly improves database throughput.
* **Scalability:** It is now trivial to support custom slot durations (e.g., 15-min or 45-min checkups) by simply adjusting the `timedelta` during slot generation.

### Booking Race Condition Prevention
When two patients simultaneously attempt to book the exact same availability slot, a naive database query would check `is_booked == False`, approve both bookings, and lead to double booking. This is a severe threat to patient satisfaction.

**Why `select_for_update()` was Chosen & How Race Conditions Are Prevented**
Pessimistic locking was implemented within an atomic transaction:
```python
with transaction.atomic():
    slot = Availability.objects.select_for_update().get(pk=slot_id)
    if slot.is_booked:
         raise ValidationError(...)
    slot.is_booked = True
    slot.save()
    Booking.objects.create(slot=slot, ...)
```
1. **Row-level block**: PostgreSQL locks that specific row. Transaction B is forced to block until Transaction A completes or rolls back.
2. **Data Consistency**: Guarantees that validation runs against the absolute latest committed row state.
3. **Simplicity**: No retry loop complexity is injected into Django.

### Admin Interface Architecture & Unified Login Flow
Rather than engineering a custom administrative frontend dashboard from scratch, HealthAxis routes all authenticated **ADMIN** users directly to the **Django Built-in Admin Panel** (`/admin/`).

* **Why the Built-in Admin Panel is Used**:
  1. **Strict Hardened Security**: Django’s built-in administrative suite is battle-tested, providing robust defense-in-depth protections.
  2. **Production-Standard Approach**: Utilizing the integrated admin page for low-level system curation is standard enterprise architecture practice.
  3. **Faster Administrative Workflows**: Operators can perform immediate, site-wide database-level CRUD operations through a unified layout without custom logic.

### Serverless Email Service Separation
**Why the serverless email service was separated:**
1. **Asynchronous Execution**: Email sending (via SMTP) can be slow and block the main Django request-response cycle. By moving this to a separate microservice, the main web server remains highly responsive.
2. **Scalability**: A serverless function can scale independently based on the volume of emails without putting load on the core Django application server.
3. **Microservice Architecture**: Decoupling the notification logic ensures that failures in the email system do not crash or roll back successful database transactions in the main app.

---

## 4. Limitations

1. **Local Execution**: Running offline restricts absolute internet hooks. In production, Serverless deploys to AWS Lambda, and Django to EC2 or ECS.
2. **Sync Blocking**: In HealthAxis, Google Calendar requests are fired right after transactions commit in the view thread. In production, this causes latency bottlenecks. These integrations should be delegated to **Celery** with a **Redis** or RabbitMQ message broker.
3. **OAuth Insecure Transport**: Local OAuth2 callback runs over HTTP. We bypass security using `os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'`. Production environments must enforce HTTPS (SSL) for OAuth callbacks.
