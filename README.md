# CVPase

**CVPase** is a Python desktop application aligned with **SDG 8: Decent Work and Economic Growth**. It helps people prepare for employment with localized resume analysis, interview practice, PDF previews and exports, and QR contact cards.

## 🚀 Key Features

1. **Bilingual interface:** Switch between English and Spanish. Analysis guidance, interview questions and feedback, and PDF section labels follow the selected language. Resume content itself is not translated.

2. **ATS analysis and optimization (`app/cv_parser.py`):**
   * Import resume text from a PDF or paste it into the app; recognized English and Spanish section headings are supported.
   * Compare resume keywords with the target role and receive localized recommendations and an editable optimized-summary draft.
   * Role categories include software, data and AI, cybersecurity, cloud/DevOps, design, product and project management, support, sales, marketing, finance, HR, administration, and operations.

3. **Role-aware interview practice (`app/interview_ai.py`, `app/interview_questions.py`):**
   * Local interview questions are tailored to the selected role category and alternate with general questions.
   * Get local feedback without an API key. Optional Gemini-powered question generation and feedback are available when `GEMINI_API_KEY` is configured; the app falls back to local practice if AI is unavailable.

4. **Resume preview and PDF export (`ui/`, `app/pdf_ats_gen.py`):**
   * Edit shared profile details and preview the resume in the interface.
   * Choose among four templates: classic ATS, compact ATS, modern sidebar, and modern minimal. Exported PDFs use the selected template and language.

5. **Digital contact card via QR (`app/vcard_gen.py`):**
   * Encodes contact details into the standard `vCard 3.0` format.
   * Generate a PNG QR code that can be scanned by a phone to save contact information.

6. **Native modular Python GUI (`ui/`):**
   * Built with Flet and reusable Python components—no HTML, CSS, or JavaScript required.
   * Profile data is shared across ATS analysis, interview practice, and export screens.

7. **Privacy by design:** Resume processing is local. Gemini requests are made only when AI mode is selected and configured. Avoid entering sensitive information such as government IDs, bank details, or exact street addresses.

## 🧭 Future AI Development

The current optional Gemini integration provides interview questions and feedback, with local fallbacks. Future development may expand AI-assisted resume recommendations and role-specific coaching while keeping external AI optional and preserving a usable offline mode.

## 📂 Project Structure

```
CVPase/
├── .venv/               # Python virtual environment
├── app/
│   ├── cv_parser.py          # Resume parsing, role categories, and ATS analysis
│   ├── interview_ai.py       # AI/local interview flow and feedback
│   ├── interview_questions.py # Bilingual general and role-specific questions
│   ├── models.py             # Structured data models (Pydantic)
│   ├── pdf_ats_gen.py        # Multi-template PDF generator (ReportLab)
│   └── vcard_gen.py          # vCard 3.0 and QR code generator (PNG)
├── output/              # Output directory for generated PDFs and QR images
├── ui/
│   ├── components.py    # Reusable user interface components
│   ├── main_window.py   # Main window, shared state, and language toggle
│   └── translations.py  # English/Spanish interface translations
├── main.py              # Main application entry point
├── requirements.txt     # Project dependencies list
└── README.md            # Project documentation
```

## 💻 Prerequisites & Installation

### Requirements

* **Python 3.10** or higher.
* Python virtual environment (`venv`).
* Optional Gemini API key for AI interview generation and feedback. Local interview features work without it.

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

4. **Change language:** Use the language control in the sidebar to switch the interface and generated interview content between English and Spanish.

5. **Export files:** Open the export screen, select one of the four resume designs, review the preview, and export a PDF or vCard QR code to the `output/` folder.

6. **Enable optional AI:** Set `GEMINI_API_KEY` in your environment and turn on AI mode in interview practice. If no key is available, local questions and feedback remain available.


## 📊 SDG Alignment (Goal 8)

**CVPase** directly supports targets of **SDG 8 (Decent Work and Economic Growth)**:

* **Target 8.5:** Promote full and productive employment and decent work for all women and men, including young people.
* **Target 8.6:** Substantially reduce the proportion of youth not in employment, education, or training by providing practical employability tools.
* **Digital Inclusion:** Empowers independent workers and tradespeople with instant digital business cards without requiring paid web hosting or domain registration.

## 🛡️ Security and Privacy

* No personal data is stored on external servers without explicit user consent.
* Users are strongly advised not to include highly sensitive details (bank details, government identifiers, or exact physical street addresses) in public-facing resumes.