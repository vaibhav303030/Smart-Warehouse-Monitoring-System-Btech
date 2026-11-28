# OnionWatch — Complete Project Flowchart

This diagram follows the repository's data paths. Solid arrows show implemented connections; dashed arrows in the AI pipeline show intended processing that currently needs fixes. Hardware is the expected external sensor source.

```mermaid
flowchart TD
    subgraph SENSOR["1. Live sensor collection"]
        STORE["Onion storage environment"] --> DEVICE["ESP32 / IoT sensors<br/>Temperature, humidity, moisture, gas"]
        DEVICE --> BLYNK["Blynk Cloud<br/>V0, V1, V3, V4"]
        BOOT["Start Node.js backend<br/>Connect Redis; start Express"] --> ENABLE{"Blynk poller enabled?"}
        ENABLE -->|Yes| POLL["Backend fetches Blynk values<br/>Every 5 seconds"]
        BLYNK --> POLL
        POLL --> VALID{"Fetch and parse successful?"}
        VALID -->|Yes| READDB[("MySQL: sensor_readings")]
        VALID -->|No| RETRY["Log error; retry next cycle"]
        RETRY --> POLL
        MANUAL["External client<br/>POST /api/readings"] --> VALIDATE["Validate required fields"] --> READDB
    end

    subgraph AI["2. Model training and prediction"]
        DATA["Labeled Excel dataset"] --> PREP["Normalize four features<br/>Encode risk labels; split data"]
        PREP --> TRAIN["Train and evaluate multi-head ANN<br/>Shared layers: 64 → 32 → 16"]
        TRAIN --> FILES["Keras model + JSON artifacts<br/>Feature ranges and risk classes"]
        BLYNK -.-> PY["Separate Python Blynk predictor<br/>Intended 5-second loop; currently broken"]
        FILES -.-> INFER["Normalize live readings<br/>Run trained ANN"]
        PY -.-> INFER
        INFER -.-> OUTPUT["Shelf life in days<br/>Risk class; spoilage probability<br/>Confidence from risk probabilities"]
        OUTPUT -.-> GEMINI["Gemini receives readings + predictions<br/>Generates recommendation and actions"]
        GEMINI -.-> PREDDB[("MySQL: spoilage_predictions")]
        EXTERNAL["External client<br/>POST /api/predictions"] --> PREDDB
        FILES -.-> SERVICE["Separate FastAPI /predict service<br/>Model path and output handling need alignment<br/>Not wired into the dashboard flow"]
    end

    subgraph AUTH["3. Farmer access and profile"]
        OPEN["Open React app<br/>Choose interface language"] --> CHECK{"Valid JWT cookie?<br/>GET /api/auth/me"}
        CHECK -->|No| LOGIN["Register or log in<br/>Validate details; hash / check password"]
        LOGIN <--> USERS[("MySQL: farmers<br/>farmer_profiles")]
        LOGIN -->|Success: set HTTP-only JWT cookie| DASH["Authenticated dashboard"]
        LOGIN -->|Invalid details| LOGIN
        CHECK -->|Yes| DASH
        DASH --> PROFILE["View / edit profile<br/>Upload profile photo"]
        PROFILE <-->|Protected profile API| USERS
        PROFILE --> UPLOAD["Photo stored in backend/uploads<br/>Photo URL saved in profile"]
        DASH --> LOGOUT["Log out: clear cookie"] --> OPEN
    end

    subgraph UI["4. Monitoring and farmer decisions"]
        READDB --> READAPI["Express GET /api/readings<br/>List or latest reading"]
        PREDDB --> PREDAPI["Express GET /api/predictions<br/>List or latest prediction"]
        DASH --> PAGES["Navigate pages<br/>Mounted monitoring pages refresh every 5 seconds"]
        PAGES --> HOME["Home: live gauges<br/>Storage readings and farm details"]
        PAGES --> HISTORY["History: sensor trends and charts"]
        PAGES --> SPOIL["Spoilage: prediction cards<br/>Shelf life, risk, confidence, recommendation"]
        PAGES --> ALERT["Alerts: check latest reading<br/>Temperature > 26 C; humidity > 80%<br/>Gas > 50 ppm; moisture > 70%"]
        READAPI --> HOME
        READAPI --> HISTORY
        READAPI --> SPOIL
        READAPI --> ALERT
        PREDAPI --> SPOIL
        ALERT --> STATE["Create alerts in React memory<br/>Unread count; filter; mark as read"]
        HOME --> FARMER["Farmer reviews conditions<br/>and takes storage-management action"]
        HISTORY --> FARMER
        SPOIL --> FARMER
        STATE --> FARMER
        FARMER --> STORE
    end

    classDef sensor fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e;
    classDef ai fill:#f3e8ff,stroke:#9333ea,color:#581c87;
    classDef database fill:#fef3c7,stroke:#d97706,color:#78350f;
    classDef ui fill:#dcfce7,stroke:#16a34a,color:#14532d;
    class DEVICE,BLYNK,POLL,READAPI,PREDAPI sensor;
    class DATA,PREP,TRAIN,FILES,PY,INFER,OUTPUT,GEMINI,SERVICE ai;
    class READDB,PREDDB,USERS database;
    class DASH,HOME,HISTORY,SPOIL,ALERT,STATE,FARMER ui;
```

Implementation notes:

- The Python predictor reads Blynk directly and intends to write predictions directly to MySQL. It does not obtain readings from the Node backend or call the FastAPI service.
- That predictor currently contains invalid indentation, a misplaced prediction return, and an incomplete database insert. Its dashed path describes the intended operation, not a verified working pipeline.
- The separate FastAPI service expects a different local model filename from the training output and calls `.tolist()` on a multi-output prediction. It also does not apply the training normalization.
- Alerts are generated while the Alerts page is mounted and stored in React memory; they are not persistent database alerts or email/SMS notifications.
- Redis is connected at backend startup; the inspected routes use MySQL and JWT cookies, with no Redis caching or session flow implemented.
- The prediction GET queries have no `ORDER BY`, so their current results are not guaranteed to be the newest predictions.

Sources: `backend/index.js`, `backend/services/blynkPoller.js`, `backend/controllers/`, `frontend-only/src/App.tsx`, `frontend-only/src/pages/`, `aimodel/onionAI/train_onionwatch_ann.py`, `aimodel/onionAI/predict_from_blynk.py`, and `aimodel/service/app.py`.
