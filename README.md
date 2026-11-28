# CVPase

**CVPase** is a desktop application built entirely in Python aligned with **SDG 8: Decent Work and Economic Growth**. It was created to break down technological barriers to entering formal and freelance employment, allowing young people and professionals to optimize their resumes for Applicant Tracking Systems (ATS), practice AI-assisted job interviews, and share contact details instantly using QR codes (`vCard`).

## 🚀 Key Features

1. **ATS Analysis and Optimization (`cv_parser.py` & `pdf_ats_gen.py`):**
   * Text extraction from existing resumes (PDF files or plain text).
   * Keyword comparison against target job descriptions.
   * Export to a clean **single-column** PDF with clear hierarchy and selectable text (free of complex tables or graphics that confuse ATS parsers).

2. **AI-Assisted Interview Simulator (`interview_ai.py`):**
   * Dynamic generation of technical and situational questions tailored to the applicant's profile and target job.
   * Real-time feedback and recommendations to strengthen response quality.
   * **Offline Mode:** Local fallback engine to practice interviews without relying on internet access or API quotas.

3. **Digital Contact Card via QR (`vcard_gen.py`):**
   * Encodes contact details into the standard `vCard 3.0` format.
   * Automatic generation of a PNG QR code image ready to be scanned by any smartphone camera to save contact info directly to the address book (ideal for freelancers, technicians, or independent trades).

4. **Native Modular Python GUI (`ui/`):**
   * Built with reusable UI components without needing HTML, CSS, or JavaScript.
   * Organized into three screens—profile and ATS analysis, interview practice, and PDF/QR export—with a sidebar for navigation. Profile data remains available across screens.
   * Low CPU and RAM resource consumption.

5. **Privacy by Design:**
   * All processing occurs in local memory.
   * Built-in warnings to prevent accidental exposure of sensitive personal data (national ID/SSN, bank accounts, or exact physical address).

## 📂 Project Structure

```
CVPase/
├── .venv/               # Python virtual environment
├── app/
│   ├── __init__.py      # Main package initializer
│   ├── cv_parser.py     # Resume extraction and ingestion logic
│   ├── interview_ai.py  # Simulated interview module (AI + local fallback)
│   ├── models.py        # Structured data models (Pydantic)
│   ├── pdf_ats_gen.py   # ATS-compatible PDF generator (ReportLab)
│   └── vcard_gen.py     # vCard 3.0 and QR code generator (PNG)
├── output/              # Output directory for generated PDFs and QR images
├── ui/
│   ├── components.py    # Reusable user interface components
│   └── main_window.py   # Main application window and navigation
├── main.py              # Main application entry point
├── requirements.txt     # Project dependencies list
└── README.md            # Project documentation
```

## 💻 Prerequisites & Installation

### Requirements

* **Python 3.10** or higher.
* Python virtual environment (`venv`).

### 1. Clone the repository

```bash
git clone https://github.com/your-username/CVPase.git
cd CVPase
```

### 2. Create and activate virtual environment

* **On Linux/macOS:**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

* **On Windows (PowerShell):**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  ```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

## 🛠️ Usage

1. **Launch the application:**
   ```bash
   python main.py
   ```

2. **Profile and ATS:** Upload a PDF or paste CV text in the shared intake panel, then analyze it against the target role. Use **Add/Edit CV** to maintain structured profile details; the same CV data is available in all three screens.

3. **Practice an interview:** Use the sidebar to open the interview screen, start a session for the target role, and answer each question. **Add/Edit CV** remains available here.

4. **Export files:** Open the export screen from the sidebar to create an ATS-compatible PDF or a vCard QR code in the `output/` folder.


## 📊 SDG Alignment (Goal 8)

**CVPase** directly supports targets of **SDG 8 (Decent Work and Economic Growth)**:

* **Target 8.5:** Promote full and productive employment and decent work for all women and men, including young people.
* **Target 8.6:** Substantially reduce the proportion of youth not in employment, education, or training by providing practical employability tools.
* **Digital Inclusion:** Empowers independent workers and tradespeople with instant digital business cards without requiring paid web hosting or domain registration.

## 🛡️ Security and Privacy

* No personal data is stored on external servers without explicit user consent.
* Users are strongly advised not to include highly sensitive details (bank details, government identifiers, or exact physical street addresses) in public-facing resumes.