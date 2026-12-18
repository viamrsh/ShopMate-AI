# 🛒 ShopMate AI — Multimodal Agentic AI Shopping Assistant

### Beyond Conversation — An AI Agent That Listens, Understands, Interacts, and Acts.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![React](https://img.shields.io/badge/React-18-61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-black)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57)
![Three.js](https://img.shields.io/badge/Three.js-3D%20Avatar-orange)
![AI](https://img.shields.io/badge/AI-Agentic-purple)
![Status](https://img.shields.io/badge/Status-Working%20Prototype-brightgreen)

---

## 📌 Overview

ShopMate AI is a locally deployed, multimodal Agentic AI virtual shopping assistant designed to automate customer interactions, product enquiries, inventory management, and retail order processing.

The system combines natural voice interaction, a conversational 3D avatar, local Large Language Model inference, intelligent tool calling, and deterministic business workflows to deliver an interactive shopping experience.

Unlike traditional chatbots that only generate text responses, ShopMate AI can interact with a real database, retrieve product information, calculate purchase amounts, collect customer details, prepare quotations, execute authorized orders, and update inventory.

The project uses a hybrid AI architecture that combines the conversational intelligence of Qwen 2.5 with a deterministic finite state machine to ensure reliable execution of critical business operations.

All core AI inference runs locally without requiring paid AI APIs or cloud-based AI services.

---

## 📑 Table of Contents

1. Problem Statement
2. Project Motivation
3. Objectives
4. Key Features
5. Technology Stack
6. System Architecture
7. End-to-End Workflow
8. Agentic AI Architecture
9. Tool Calling
10. Order Management
11. Human-in-the-Loop Confirmation
12. Voice Processing
13. 3D Avatar and Lip Synchronization
14. WebSocket Communication
15. Database Architecture
16. Project Structure
17. Installation and Setup
18. Running the Application
19. Example Conversations
20. Testing and Results
21. Challenges and Solutions
22. Security and Privacy
23. Current Limitations
24. Future Enhancements
25. Learning Outcomes
26. Author and Acknowledgements

---

## 🎯 Problem Statement

Traditional retail businesses rely heavily on manual customer interactions and order management processes.

Common challenges include:

- Repeated customer enquiries regarding product prices and availability.
- Manual stock verification.
- Time-consuming order collection.
- Errors in customer information.
- Incorrect quantity and price calculations.
- Inconsistent inventory updates.
- Limited customer assistance outside normal working hours.
- Dependence on employees for repetitive operational activities.

Conventional AI chatbots can answer questions but often lack the ability to perform reliable business transactions.

ShopMate AI addresses these challenges by integrating conversational AI with real inventory tools, structured order workflows, and explicit customer authorization.

---

## 💡 Project Motivation

The motivation for this project comes from my practical experience in order and inventory management at Sri Lakshmi Agencies, a family-owned business located in Krishnagiri, Tamil Nadu, India.

The business involves customer order collection, supplier coordination, stock verification, warehouse management, billing, packing, and product dispatch.

Through this experience, I identified opportunities to automate repetitive customer-facing activities using artificial intelligence.

ShopMate AI was developed as a proof of concept to demonstrate how Agentic AI and multimodal interaction can support real-world retail operations.

The current prototype uses a demonstration product catalogue rather than a live commercial inventory system.

---

## 🎯 Project Objectives

- Develop an intelligent virtual shopping representative.
- Enable natural voice-based customer interaction.
- Create an interactive 3D conversational avatar.
- Integrate local Large Language Models with external tools.
- Retrieve current product information from a database.
- Automate price calculation and stock verification.
- Implement structured and reliable order management.
- Prevent unauthorized and hallucinated transactions.
- Introduce human-in-the-loop order confirmation.
- Maintain consistent order and inventory records.
- Eliminate dependence on paid AI inference APIs.

---

## ✨ Key Features

### 1. Natural Voice Conversation

- Automatic microphone recording.
- Voice activity detection.
- Speech-to-text conversion.
- Natural conversational responses.
- Local text-to-speech generation.
- Automatic turn-based conversation.

### 2. Interactive 3D Avatar

- Procedurally generated 3D human avatar.
- Automatic eye blinking.
- Head movement and breathing animation.
- Listening and thinking expressions.
- Audio amplitude-based lip synchronization.
- Real-time avatar state updates.

### 3. Agentic AI

- Local LLM inference.
- Intelligent tool selection.
- Database-grounded responses.
- Context-aware conversation.
- Hybrid AI routing.
- Deterministic business workflow execution.

### 4. Inventory Management

- Product catalogue retrieval.
- Product search.
- Product identification.
- Unit price retrieval.
- Stock availability checking.
- Automatic purchase amount calculation.

### 5. Intelligent Order Processing

- Purchase intent detection.
- Product selection.
- Quantity extraction.
- Quantity validation.
- Customer information collection.
- Quotation preparation.
- Order confirmation and cancellation.
- Automatic stock updates.
- Persistent order storage.

### 6. Multimodal Interaction

- Voice-based product enquiries.
- Voice-based product selection.
- Voice-based quantity collection.
- Keyboard-based customer name collection.
- Keyboard-based mobile number collection.
- Visual order review.
- Button-based confirmation and cancellation.

### 7. Transaction Reliability

- Human-in-the-loop authorization.
- Unique confirmation identifiers.
- Duplicate confirmation protection.
- Quotation expiry.
- Stock revalidation before purchase.
- Atomic database transactions.
- Error handling and rollback.

### 8. Local AI Processing

- No paid LLM APIs.
- No cloud speech recognition dependency.
- No paid avatar generation service.
- No API keys required for the core local workflow.
- Local product and order storage.

---

## 🛠️ Technology Stack

| Category | Technology | Purpose |
|---|---|---|
| Programming | Python 3.12 | Backend development |
| Frontend | React.js | Interactive user interface |
| 3D Rendering | Three.js | Avatar visualization |
| 3D Integration | React Three Fiber | React-based 3D rendering |
| 3D Utilities | React Three Drei | Camera and rendering utilities |
| Backend | FastAPI | Application server |
| Server | Uvicorn | ASGI server |
| Communication | WebSocket | Real-time bidirectional communication |
| LLM Runtime | Ollama | Local model execution |
| Language Model | Qwen 2.5 3B | Conversation and tool selection |
| Speech Recognition | Faster Whisper | Speech-to-text |
| Voice Detection | Silero VAD | Speech activity detection |
| Speech Synthesis | Piper TTS | Text-to-speech |
| Audio Capture | SoundDevice | Microphone recording |
| Audio Processing | NumPy | Audio signal processing |
| Deep Learning | PyTorch | VAD model execution |
| Inference | ONNX Runtime | Optimized model execution |
| Database | SQLite | Product and order storage |
| HTTP Communication | Requests | Ollama API communication |
| Audio Playback | WinSound | Local Windows audio playback |
| Frontend Build | Vite | Development and build tooling |
| Version Control | Git and GitHub | Source code management |

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Customer Voice Input] --> B[SoundDevice Microphone]
    B --> C[Silero VAD]
    C --> D[Faster Whisper STT]
    D --> E[Hybrid Agentic AI Router]

    E --> F[Qwen 2.5 via Ollama]
    E --> G[Deterministic Order Manager]

    F --> H[Inventory Tools]
    H --> I[(SQLite Database)]
    I --> H
    H --> F

    G --> J[Order Validation Tools]
    J --> I
    J --> G

    G --> K[Customer Information Forms]
    K --> G

    G --> L[Visual Order Summary]
    L --> M{Customer Confirmation}

    M -->|Confirm| N[Database Transaction]
    M -->|Cancel| O[Discard Pending Order]

    N --> I
    N --> P[Confirmation Response]
    O --> P

    F --> Q[Response Generation]
    G --> Q
    P --> Q

    Q --> R[Piper Text-to-Speech]
    R --> S[Audio Playback]
    R --> T[RMS Audio Processing]

    T --> U[FastAPI WebSocket]
    Q --> U
    U --> V[React Frontend]
    V --> W[Interactive 3D Avatar]

    V -->|Keyboard and Button Events| U
    U --> G
```

### Architectural Layers

The system consists of the following major layers:

1. Audio acquisition.
2. Voice activity detection.
3. Automatic speech recognition.
4. Hybrid artificial intelligence.
5. Agentic tool execution.
6. Deterministic order management.
7. Database management.
8. Speech synthesis.
9. Real-time communication.
10. Frontend and avatar visualization.

---

## 🔄 End-to-End Workflow

### Step 1 — Customer Interaction

The customer starts a conversation using the frontend interface.

ShopMate AI welcomes the customer through voice and the animated avatar.

### Step 2 — Audio Acquisition

The microphone captures the customer's voice using SoundDevice.

Audio is collected as mono digital samples at a sampling frequency of 16 kHz.

### Step 3 — Voice Activity Detection

Silero VAD processes incoming audio blocks and identifies human speech.

The recording ends after sufficient silence is detected.

### Step 4 — Speech Recognition

Faster Whisper converts the recorded audio into English text.

Unreliable transcription segments are filtered using confidence-related parameters and audio quality checks.

### Step 5 — Intent Processing

The hybrid AI router determines whether the customer is making a general enquiry or attempting to purchase a product.

### Step 6 — Tool Execution

For general product enquiries, the LLM can select appropriate inventory tools to retrieve current database information.

### Step 7 — Order Management

For purchase requests, the deterministic order manager collects product information, quantity, customer name, and mobile number.

### Step 8 — Visual Confirmation

A structured order summary is displayed in the frontend.

The microphone pauses while the customer reviews the order.

### Step 9 — Transaction Execution

If the customer confirms the order, the backend validates the pending quotation and executes a database transaction.

If the customer cancels, the pending quotation is discarded.

### Step 10 — Response and Animation

Piper TTS generates a spoken response.

Audio amplitude information is transmitted through WebSocket to animate the 3D avatar.

The system resumes listening for further customer requests.

---

## 🧠 Hybrid Agentic AI Architecture

ShopMate AI uses a hybrid architecture rather than relying entirely on an LLM.

The system separates flexible conversational intelligence from critical business operations.

### Conversational Intelligence

Qwen 2.5 3B is executed locally through Ollama.

The LLM handles:

- General product enquiries.
- Natural language understanding.
- Conversational context.
- Inventory tool selection.
- Interpretation of tool results.
- Natural response generation.

### Deterministic Intelligence

The order manager handles:

- Purchase intent detection.
- Product matching.
- Quantity extraction.
- Input validation.
- Customer information collection.
- Order preparation.
- Confirmation and cancellation.
- Database transaction execution.

```mermaid
flowchart TD
    A[Customer Request] --> B[Hybrid Router]

    B --> C{Order Workflow Required?}

    C -->|No| D[Ollama LLM]
    C -->|Yes| E[Deterministic Order Manager]

    D --> F[Read-Only Inventory Tools]
    F --> G[Grounded Conversational Response]

    E --> H[Order State Machine]
    H --> I[Human Authorization]
    I --> J[Validated Transaction]
```

### Why a Hybrid Architecture?

Large Language Models may hallucinate or generate inaccurate claims.

During development, the LLM could potentially claim that an order was confirmed without executing the required database transaction.

To address this problem, critical business operations were separated from LLM-generated responses.

The LLM is responsible for conversational intelligence, while deterministic Python functions control transactional actions.

This architecture improves reliability, predictability, and control.

---

## 🤖 Local LLM — Qwen 2.5 3B

The project uses Qwen 2.5 3B through Ollama.

### Reasons for Model Selection

- Relatively lightweight model.
- Suitable for local inference.
- Supports tool calling.
- Capable of natural language understanding.
- Compatible with consumer-grade GPU hardware.
- No per-request API charges.
- Greater control over local data processing.

### Local API Endpoint

```text
http://localhost:11434/api/chat
```

### Model Installation

```bash
ollama pull qwen2.5:3b
```

### Model Testing

```bash
ollama run qwen2.5:3b
```

The model is used through inference. It is not trained or fine-tuned as part of this project.

---

## 🔧 Agentic Tool Calling

Tool calling enables the LLM to interact with external Python functions instead of relying entirely on its internal knowledge.

### Inventory Tools

Implemented in `agent_tools.py`.

| Function | Description |
|---|---|
| `list_products()` | Retrieve available products |
| `search_products(query)` | Search the product catalogue |
| `get_product(product_name)` | Retrieve specific product information |
| `check_stock(product_name, quantity)` | Check product availability |
| `get_price(product_name)` | Retrieve unit price |
| `calculate_total(product_name, quantity)` | Calculate purchase amount |

### Tool Calling Example

Customer request:

```text
What is the price of an LED bulb?
```

Illustrative LLM tool selection:

```json
{
    "name": "get_price",
    "arguments": {
        "product_name": "LED bulb 9W"
    }
}
```

Illustrative tool result:

```json
{
    "success": true,
    "product_name": "LED bulb 9W",
    "unit_price": 75,
    "currency": "INR"
}
```

Generated response:

```text
Our 9-watt LED bulb costs 75 rupees per piece.
```

The actual price is retrieved from the database rather than generated from the LLM's training knowledge.

---

## 📦 Deterministic Order Management

Order management is implemented in `order_manager.py` using a finite state machine.

### Order States

| State | Responsibility |
|---|---|
| `IDLE` | Wait for a customer request |
| `SELECT_PRODUCT` | Resolve missing or ambiguous products |
| `GET_QUANTITY` | Collect and validate quantity |
| `GET_NAME` | Collect customer name |
| `GET_PHONE` | Collect mobile number |
| `AWAIT_CONFIRMATION` | Wait for explicit order authorization |

### State Machine Diagram

```mermaid
stateDiagram-v2
    [*] --> IDLE

    IDLE --> SELECT_PRODUCT: Product unclear
    IDLE --> GET_QUANTITY: Product identified
    IDLE --> GET_NAME: Product and quantity available

    SELECT_PRODUCT --> GET_QUANTITY: Product selected
    SELECT_PRODUCT --> GET_NAME: Quantity already available

    GET_QUANTITY --> GET_QUANTITY: Invalid quantity
    GET_QUANTITY --> GET_NAME: Valid quantity

    GET_NAME --> GET_NAME: Invalid name
    GET_NAME --> GET_PHONE: Valid name

    GET_PHONE --> GET_PHONE: Invalid mobile
    GET_PHONE --> AWAIT_CONFIRMATION: Valid mobile

    AWAIT_CONFIRMATION --> IDLE: Order confirmed
    AWAIT_CONFIRMATION --> IDLE: Order cancelled
    AWAIT_CONFIRMATION --> IDLE: Quotation expired
```

### Purchase Intent Detection

Regular expressions are used to recognize purchase-related phrases such as:

```text
I want to buy
I need
I would like
Place an order
I will take
```

### Product Matching

Products are identified using:

- Exact product names.
- Product aliases.
- Product categories.
- Product dimensions and sizes.

If multiple products match a request, the customer is asked to specify the required product.

### Quantity Validation

The system supports numeric quantities and spoken number words.

It checks for:

- Positive quantities.
- Valid numeric values.
- Whole-number quantities for individual pieces and rolls.
- Product availability.
- Valid total price calculation.

---

## 👤 Human-in-the-Loop Confirmation

ShopMate AI requires explicit customer authorization before completing a purchase.

After collecting all required information, the backend generates a pending order containing:

- Unique confirmation ID.
- Product name.
- Required quantity.
- Unit price.
- Total amount.
- Customer name.
- Masked mobile number.
- Quotation expiry time.

The customer reviews the quotation and selects either Confirm Order or Cancel Order.

### Confirmation

When the customer selects Confirm Order:

1. The confirmation ID is validated.
2. The quotation expiry is checked.
3. Product stock and price are revalidated.
4. Duplicate confirmation is checked.
5. The database transaction is executed.
6. The order ID is returned.
7. The customer receives confirmation.

### Cancellation

When the customer selects Cancel Order:

- The pending order is discarded.
- No new order is inserted.
- Inventory remains unchanged.
- The conversation returns to the idle state.

### Quotation Expiry

Pending orders expire after 300 seconds.

This prevents outdated quotations from being confirmed indefinitely.

---

## 🎙️ Voice Processing Pipeline

```mermaid
flowchart LR
    A[Microphone] --> B[SoundDevice]
    B --> C[Silero VAD]
    C --> D[Audio Validation]
    D --> E[Faster Whisper]
    E --> F[Customer Text]
    F --> G[AI Processing]
    G --> H[Response Text]
    H --> I[Piper TTS]
    I --> J[WAV Audio]
    J --> K[Speaker]
```

### Audio Configuration

| Parameter | Configuration |
|---|---|
| Sample rate | 16,000 Hz |
| Audio channels | Mono |
| Audio block size | 512 samples |
| Input data type | Float32 |
| Speech recognition model | Whisper Small |
| Whisper inference device | CPU |
| Whisper compute type | INT8 |
| Speech language | English |

### Voice Activity Detection

Silero VAD identifies speech and silence in incoming audio.

Each audio block is evaluated to determine whether it contains human speech.

The system uses speech detection, minimum recording duration, silence detection, and audio validation to reduce unnecessary transcription.

### Speech-to-Text

Faster Whisper converts the recorded speech into text.

The transcription pipeline uses confidence-related filtering, no-speech probability, average log probability, and audio RMS checks to reject unreliable inputs.

### Text-to-Speech

Piper TTS generates spoken responses using a local neural voice model.

Voice model:

```text
en_US-lessac-medium.onnx
```

The generated audio is stored temporarily as a WAV file and played through the Windows audio system.

---

## 🧑‍💻 Interactive 3D Avatar

The avatar is developed using React, Three.js, React Three Fiber, and React Three Drei.

The character is generated using procedural 3D geometries rather than a paid avatar generation platform.

### Avatar Components

- Head.
- Eyes.
- Eyebrows.
- Nose.
- Mouth.
- Hair.
- Neck.
- Upper body.

### Animation States

| State | Behaviour |
|---|---|
| Idle | Breathing and blinking |
| Listening | Attentive head movement |
| Thinking | Thinking posture |
| Speaking | Mouth movement and head animation |

### Why an Avatar?

A visual avatar provides a human-like interaction point for customers.

It also communicates the current system state through visual feedback, allowing customers to understand whether the assistant is listening, processing, or responding.

The avatar is designed to improve engagement and make the shopping interaction more approachable.

The effect on customer engagement has not yet been quantitatively evaluated.

---

## 🔊 Audio-Based Lip Synchronization

ShopMate AI uses amplitude-based lip synchronization.

The generated speech audio is divided into approximately 40-millisecond chunks.

For each chunk, the Root Mean Square amplitude is calculated.

```text
RMS = sqrt(sum(audio_sample²) / number_of_samples)
```

The amplitude values are normalized and transmitted to the frontend through WebSocket.

The avatar adjusts its mouth opening according to the received audio level.

```mermaid
flowchart LR
    A[Piper WAV Audio] --> B[Audio Chunks]
    B --> C[RMS Calculation]
    C --> D[Normalization]
    D --> E[WebSocket]
    E --> F[Avatar Mouth Animation]
```

This approach provides approximate real-time lip synchronization without requiring external facial animation services.

It is amplitude-based animation rather than phoneme-based or viseme-based facial synchronization.

---

## 🌐 FastAPI and WebSocket Communication

FastAPI acts as the communication layer between the Python backend and the React frontend.

### Server Addresses

| Service | Address |
|---|---|
| Backend | `http://127.0.0.1:8001` |
| Frontend | `http://localhost:5173` |
| Ollama | `http://localhost:11434` |
| WebSocket | `ws://127.0.0.1:8001/ws/avatar` |

### HTTP Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Application information |
| GET | `/api/health` | Backend health and session status |
| POST | `/api/start` | Start conversation |
| POST | `/api/stop` | Stop conversation |
| WS | `/ws/avatar` | Real-time communication |

### Frontend-to-Backend Events

| Action | Purpose |
|---|---|
| `start` | Start conversation |
| `stop` | Stop conversation |
| `submit_name` | Submit customer name |
| `submit_phone` | Submit mobile number |
| `confirm_order` | Confirm pending order |
| `cancel_order` | Cancel pending order |
| `ping` | Check connection |

### Backend-to-Frontend Events

| Event | Purpose |
|---|---|
| `status` | Update avatar animation state |
| `transcript` | Display conversation |
| `audio_level` | Update mouth animation |
| `session` | Update conversation status |
| `input_required` | Display keyboard input form |
| `input_accepted` | Accept customer input |
| `input_error` | Display input validation error |
| `input_cancelled` | Clear input form |
| `order_summary` | Display pending quotation |
| `order_confirmed` | Display successful transaction |
| `order_cancelled` | Display cancellation |
| `order_error` | Display order-related errors |

### Example Confirmation Message

```json
{
    "action": "confirm_order",
    "confirmation_id": "unique-confirmation-id"
}
```

WebSocket provides persistent, bidirectional communication for avatar animation, live transcripts, and interactive order processing.

---

## 🗄️ Database Architecture

SQLite is used for local persistent storage.

Database file:

```text
backend/shopmate.db
```

### Logical Products Table

| Field | Description |
|---|---|
| `id` | Unique product identifier |
| `name` | Product name |
| `unit` | Product measurement unit |
| `price` | Unit price |
| `stock` | Available stock |
| `active` | Product availability status |

### Logical Orders Table

| Field | Description |
|---|---|
| `id` | Unique order identifier |
| `product_id` | Associated product |
| `customer_name` | Customer name |
| `phone` | Customer mobile number |
| `quantity` | Purchased quantity |
| `unit_price` | Product unit price |
| `total_amount` | Final purchase amount |
| `confirmation_id` | Unique confirmation identifier |
| `status` | Order status |

### Entity Relationship Diagram

```mermaid
erDiagram
    PRODUCTS ||--o{ ORDERS : contains

    PRODUCTS {
        integer id PK
        string name
        string unit
        float price
        float stock
        boolean active
    }

    ORDERS {
        integer id PK
        integer product_id FK
        string customer_name
        string phone
        float quantity
        float unit_price
        float total_amount
        string confirmation_id UK
        string status
    }
```

The diagram represents the main logical database fields.

### Database Transaction Management

Confirmed orders use SQLite transactions to maintain consistency between order records and inventory.

The backend uses `BEGIN IMMEDIATE` to begin a write transaction.

The order insertion and inventory reduction are committed together.

If an operation fails, the transaction is rolled back.

This approach supports atomicity and prevents partial database updates.

---

## 📋 Demonstration Product Catalogue

| Product | Unit | Unit Price |
|---|---|---:|
| 1.5 mm copper wire | Metre | ₹12 |
| 2.5 mm copper wire | Metre | ₹18 |
| Electrical switch 6A | Piece | ₹35 |
| LED bulb 9W | Piece | ₹75 |
| PVC insulation tape | Roll | ₹25 |

The available stock is retrieved dynamically from the local SQLite database.

The catalogue and prices are intended for demonstration purposes.

---

## 📁 Project Structure

```text
ShopMate-AI/
│
├── backend/
│   │
│   ├── agentic_voice_agent.py
│   ├── agent_brain.py
│   ├── agent_tools.py
│   ├── order_manager.py
│   ├── order_tools.py
│   ├── avatar_server.py
│   ├── shopmate.db
│   │
│   └── voices/
│       ├── en_US-lessac-medium.onnx
│       └── en_US-lessac-medium.onnx.json
│
├── frontend/
│   │
│   ├── src/
│   │   ├── components/
│   │   │   └── Avatar.jsx
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   │
│   ├── index.html
│   ├── package.json
│   └── package-lock.json
│
├── .gitignore
└── README.md
```

This structure represents the primary application files. Local virtual environments, generated audio, model caches, and backup files are excluded from the recommended repository structure.

### Backend Modules

| File | Responsibility |
|---|---|
| `agentic_voice_agent.py` | Voice recording, VAD, STT and TTS |
| `agent_brain.py` | LLM communication and hybrid routing |
| `agent_tools.py` | Product and inventory tools |
| `order_manager.py` | Deterministic order state machine |
| `order_tools.py` | Order validation and database transactions |
| `avatar_server.py` | FastAPI server and WebSocket integration |
| `shopmate.db` | Local SQLite database |

### Frontend Modules

| File | Responsibility |
|---|---|
| `Avatar.jsx` | 3D avatar rendering and animation |
| `App.jsx` | Main application interface and WebSocket handling |
| `main.jsx` | React application entry point |
| `styles.css` | Application styling |
| `package.json` | Frontend dependencies and scripts |

---

## ⚙️ Installation and Setup

### Prerequisites

- Windows 10 or Windows 11.
- Python 3.12.
- Node.js and npm.
- Git.
- Ollama.
- Working microphone.
- Speakers or headphones.
- Internet connection for initial model and dependency downloads.

The current implementation uses Windows-specific audio playback through WinSound.

### Development Environment

The prototype was developed and tested using:

| Component | Specification |
|---|---|
| RAM | Approximately 16 GB |
| GPU | NVIDIA GeForce RTX 3050 |
| GPU memory | 6 GB |
| Operating system | Windows |
| Python | 3.12 |
| LLM | Qwen 2.5 3B |
| STT model | Whisper Small |

These specifications describe the development environment, not formally benchmarked minimum requirements.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/ShopMate-AI.git

cd ShopMate-AI
```

Replace `YOUR_USERNAME` with the repository owner's GitHub username.

### Step 2 — Install Ollama

Download and install Ollama from:

https://ollama.com/download

Download the required model:

```powershell
ollama pull qwen2.5:3b
```

Verify the model:

```powershell
ollama list
```

Start Ollama if it is not already running:

```powershell
ollama serve
```

### Step 3 — Create the Python Environment

```powershell
cd backend

python -m venv .venv_clean

.\.venv_clean\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

### Step 4 — Install Backend Dependencies

```powershell
pip install fastapi uvicorn websockets requests numpy scipy sounddevice faster-whisper piper-tts silero-vad torch torchaudio onnxruntime
```

SQLite and WinSound are included with the standard Windows Python installation.

For reproducible installation, use the exact dependency versions from the working development environment when a pinned requirements file is available.

### Step 5 — Download Piper Voice Model

Create the voice directory:

```powershell
New-Item -ItemType Directory -Force voices
```

Download the voice model:

```powershell
curl.exe -L "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx" -o "voices/en_US-lessac-medium.onnx"
```

Download the voice configuration:

```powershell
curl.exe -L "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json" -o "voices/en_US-lessac-medium.onnx.json"
```

Verify both files exist:

```powershell
Get-ChildItem voices
```

Faster Whisper and Silero model files may also need to be downloaded during initial execution.

### Step 6 — Prepare the Database

Ensure that `backend/shopmate.db` contains the demonstration product catalogue.

The order database initialization function can be executed using:

```powershell
python -c "from order_tools import initialize_order_database; initialize_order_database()"
```

Verify product retrieval:

```powershell
python -c "from agent_tools import list_products; print(list_products())"
```

The order initialization function prepares the order-related database structure. A populated products table must already exist or be created using a separate catalogue initialization script.

### Step 7 — Install Frontend Dependencies

Open another terminal:

```powershell
cd frontend

npm.cmd install
```

If the required 3D packages are not already included in `package.json`, install the compatible versions:

```powershell
npm.cmd install three@0.170.0 @react-three/fiber@8.17.10 @react-three/drei@9.117.3
```

These versions were selected for compatibility with React 18.

---

## 🚀 Running the Application

### Terminal 1 — Ollama

Ensure Ollama is running:

```powershell
ollama list
```

If required:

```powershell
ollama serve
```

### Terminal 2 — Backend

```powershell
cd backend

.\.venv_clean\Scripts\Activate.ps1

python avatar_server.py
```

Expected startup output:

```text
SHOPMATE AI AVATAR SERVER V5

[SERVER] Avatar server ready.
[SERVER] Customer name keyboard input enabled.
[SERVER] Mobile number keyboard input enabled.
[SERVER] Automatic microphone pause enabled.
[SERVER] Visual order confirmation enabled.
```

Backend health check:

```text
http://127.0.0.1:8001/api/health
```

### Terminal 3 — Frontend

```powershell
cd frontend

npm.cmd run dev -- --host localhost --port 5173 --strictPort
```

Open the application:

```text
http://localhost:5173
```

Click **Start Conversation** to interact with ShopMate AI.

Use a single browser tab during the demonstration because the current backend uses a shared local conversation session.

---

## 💬 Example Customer Conversations

### Example 1 — Product Enquiry

**Customer:**

What products do you have?

**ShopMate AI:**

We have copper wires, LED bulbs, electrical switches, and PVC insulation tape.

### Example 2 — Price Enquiry

**Customer:**

What is the price of an LED bulb?

**ShopMate AI:**

Our 9-watt LED bulb costs 75 rupees per piece.

### Example 3 — Stock Enquiry

**Customer:**

How many LED bulbs are available?

**ShopMate AI:**

The current available quantity is retrieved from the inventory database.

### Example 4 — Product Selection

**Customer:**

I want to buy copper wire.

**ShopMate AI:**

Would you like 1.5 mm copper wire or 2.5 mm copper wire?

**Customer:**

2.5 mm copper wire.

**ShopMate AI:**

How many metres would you like?

### Example 5 — Complete Order

**Customer:**

I want to buy five LED bulbs.

**ShopMate AI:**

Your total is 375 rupees. Please enter your name using your keyboard.

**Customer:**

Demo Customer

**ShopMate AI:**

Please enter your 10-digit mobile number using your keyboard.

**Customer:**

Enters a valid-format demonstration mobile number.

**ShopMate AI:**

Please review your order and click Confirm Order or Cancel Order.

### Order Summary

| Field | Value |
|---|---|
| Product | LED bulb 9W |
| Quantity | 5 pieces |
| Unit price | ₹75 |
| Total amount | ₹375 |
| Customer | Demo Customer |
| Mobile number | ********99 |
| Status | Awaiting confirmation |

After the customer confirms, the system executes the database transaction and returns an order ID.

The examples above illustrate the intended conversational workflow. Actual LLM wording may vary.

---

## 🧪 Testing and Results

The application was tested through individual component tests and integrated customer conversations.

### Latest Successful Transaction

| Parameter | Observed Result |
|---|---|
| Product | LED bulb 9W |
| Confirmed quantity | 7 pieces |
| Unit price | ₹75 |
| Total amount | ₹525 |
| Order ID | 6 |
| Confirmation method | Visual confirmation button |
| Database transaction | Successful |
| Conversation resumption | Successful |
| Session termination | Successful |

### Backend Execution Evidence

```text
[ORDER] Pending order prepared.
[STATE] AWAIT_CONFIRMATION

[ORDER] Waiting for visual confirmation.
[MICROPHONE] Paused.

[WEBSOCKET] Action: confirm_order
[ORDER] Database transaction successful. Order ID: 6

[ORDER] CONFIRMED
[AVATAR] SPEAKING

[ORDER STATE] IDLE
[AVATAR] LISTENING
```

### Functional Testing

| Test | Status |
|---|---|
| Model initialization | Passed |
| Backend startup | Passed |
| WebSocket connection | Passed |
| Microphone recording | Passed |
| Voice activity detection | Passed |
| Speech-to-text | Passed with occasional recognition errors |
| Text-to-speech | Passed |
| Product identification | Passed |
| Price calculation | Passed |
| Customer name input | Passed |
| Mobile number input | Passed |
| Automatic microphone pause | Passed |
| Visual order confirmation | Passed |
| Database transaction | Passed |
| Conversation resumption | Passed |
| English thank-you response | Passed |
| Session termination | Passed |
| Visual cancellation integration | Pending final verification |
| Independent inventory reconciliation | Pending final verification |
| External user evaluation | Pending documentation |

### Observed Performance

During the successful local test:

- Accepted speech transcription took approximately 1.8–2.0 seconds.
- Deterministic order-manager processing took approximately 0.00–0.01 seconds in the observed logs.
- The system successfully resumed voice interaction after order confirmation.

These are individual observed measurements rather than formal benchmark results.

### Database Verification

Retrieve saved orders:

```powershell
python -c "from order_tools import list_saved_orders; print(list_saved_orders())"
```

Retrieve current product stock:

```powershell
python -c "from agent_tools import get_product; print(get_product('LED bulb 9W'))"
```

---

## 🧩 Challenges and Solutions

| Challenge | Implemented Solution |
|---|---|
| Paid AI API dependency | Local Ollama, Faster Whisper and Piper |
| Background noise | Silero voice activity detection |
| Speech recognition inaccuracies | Audio validation and confidence filtering |
| Incorrect customer names | Keyboard-based name collection |
| Incorrect mobile numbers | Keyboard input and format validation |
| LLM hallucinated order confirmation | Deterministic order management |
| Unauthorized transactions | Human-in-the-loop confirmation |
| Duplicate order submission | Unique confirmation identifiers |
| Outdated quotations | Five-minute quotation expiry |
| Database inconsistency | Atomic SQLite transactions |
| Avatar synchronization | RMS-based mouth animation |
| Assistant recognizing its own voice | Microphone pause during playback |
| Unexpected non-English responses | Basic English-response protection |
| Mobile number exposure | Masked transcripts and order summaries |
| Frontend/backend compatibility | Structured WebSocket events |

### Major Technical Challenge

One of the most important challenges was preventing the LLM from claiming that an order had been successfully placed without executing a database transaction.

The solution was to introduce a deterministic order manager and restrict critical transaction execution to validated Python functions.

The system now separates conversational responses from transactional authority.

This demonstrates how Agentic AI can be combined with traditional software engineering to improve reliability.

---

## 🔐 Security and Privacy

The prototype includes several basic safety and reliability mechanisms:

- Local AI inference.
- Local database storage.
- Explicit customer authorization.
- Mobile number format validation.
- Mobile number masking in visible transcripts.
- Unique confirmation identifiers.
- Quotation expiry.
- Duplicate confirmation protection.
- Stock and price revalidation.
- Database transaction rollback.
- Local WebSocket origin restrictions.
- Restricted LLM access to read-only inventory tools.

### Important Security Considerations

The current application is a local proof of concept and is not production-ready.

Customer names and mobile numbers are stored in the local database for order management. Masking protects visible transcripts but does not encrypt the stored database.

Production deployment would require authentication, authorization, encryption, secure session isolation, audit logging, data retention policies, and appropriate privacy controls.

Real customer information should not be uploaded to a public GitHub repository.

---

## ⚠️ Current Limitations

- Speech recognition may occasionally misinterpret product names and quantities.
- The current conversation pipeline is turn-based rather than full-duplex.
- The avatar uses amplitude-based rather than phoneme-based lip synchronization.
- The backend currently supports a shared local conversation session.
- Multiple browser connections may require additional lifecycle management.
- The current workflow supports one product per order.
- Payment processing is not implemented.
- Mobile number ownership is not verified.
- The prototype primarily supports English interaction.
- SQLite is used for local storage rather than a distributed database.
- The current audio playback implementation is Windows-specific.
- External user testing and formal performance evaluation require further work.

---

## 🔮 Future Enhancements

### Artificial Intelligence

- Improved domain-specific speech recognition.
- Multilingual support for Tamil, Hindi, and other languages.
- Retrieval-Augmented Generation for larger product catalogues.
- Personalized product recommendations.
- Advanced conversational memory.
- Improved intent classification.

### Voice and Avatar

- Full-duplex voice interaction.
- Customer interruption handling.
- Streaming speech recognition.
- Streaming text-to-speech.
- Phoneme-based lip synchronization.
- Advanced facial expressions.
- More realistic 3D character animation.

### Retail and Business Operations

- Multi-product shopping cart.
- Customer order history.
- Order modification.
- Invoice generation.
- Payment gateway integration.
- Supplier management.
- Warehouse management integration.
- Low-stock notifications.
- Sales analytics dashboard.

### Deployment and Scalability

- Independent multi-user sessions.
- PostgreSQL integration.
- Redis-based session management.
- Docker containerization.
- Cloud deployment.
- Authentication and role-based authorization.
- Automated testing and CI/CD.
- Application monitoring and observability.

---

## 📚 Learning Outcomes

This project provided practical experience in:

- Agentic AI application development.
- Local LLM deployment.
- LLM tool calling.
- Hybrid AI system architecture.
- Deterministic workflow design.
- Finite state machines.
- Human-in-the-loop systems.
- Automatic speech recognition.
- Voice activity detection.
- Neural text-to-speech.
- Audio signal processing.
- Real-time WebSocket communication.
- FastAPI backend development.
- React frontend development.
- Three.js-based 3D visualization.
- Database design and transaction management.
- Error handling and system debugging.
- End-to-end AI application integration.

---

## 📸 Screenshots and Demonstration

Recommended screenshots for the repository:

1. ShopMate AI home interface.
2. Avatar listening state.
3. Live conversation transcript.
4. Customer name collection.
5. Mobile number collection.
6. Visual order summary.
7. Successful order confirmation.
8. Backend transaction output.

Screenshots and a demonstration video can be added after recording the final working application.

---

## 🤝 Contribution

Suggestions and improvements are welcome.

Potential contribution areas include:

- Speech recognition accuracy.
- Avatar animation.
- Multilingual support.
- Database scalability.
- Automated testing.
- User interface improvements.
- Agentic AI capabilities.
- Production deployment.

---

## 📄 License

A repository license has not yet been specified.

Third-party libraries, language models, and voice models remain subject to their respective licenses.

---

## 👨‍💻 Author

### Viamrsh P S

B.Tech — Robotics and Artificial Intelligence  
SASTRA Deemed University, India

Areas of interest:

- Artificial Intelligence and Machine Learning
- Agentic AI and Generative AI
- Large Language Models
- Robotics and Automation
- Computer Vision
- Software Engineering
- Intelligent Systems Development

ShopMate AI combines my interest in artificial intelligence and intelligent automation with practical experience in retail order and inventory management.

---

## 🙏 Acknowledgements

This project utilizes technologies and contributions from:

- OpenAI Whisper — Automatic speech recognition.
- Faster Whisper — Optimized Whisper inference.
- Silero — Voice activity detection.
- Qwen — Large Language Model.
- Ollama — Local model execution.
- Piper — Neural text-to-speech.
- FastAPI — Backend development.
- React — Frontend development.
- Three.js — 3D rendering.
- SQLite — Local database management.
- The open-source developer community.

---

## ⭐ Conclusion

ShopMate AI demonstrates how conversational AI can evolve beyond traditional question-answering systems into intelligent applications capable of performing useful real-world actions.

By integrating local language models, voice processing, tool calling, deterministic business workflows, human authorization, and interactive 3D visualization, the project provides a practical foundation for reliable AI-powered retail automation.

The core principle of ShopMate AI is simple:

**Listen. Understand. Interact. Validate. Act.**

---

**Developed by Viamrsh P S — ShopMate AI**
