# Label Generator

Simple Flask app that generates a shipping label PDF (barcode + QR) using ReportLab.

Files:
- generate_label.py  -- drawing logic (draw_label)
- app.py             -- Flask app with index and /generate
- templates/index.html -- web form
- requirements.txt

Quick start:

1. Clone the repo:
   git clone https://github.com/rckwd/label-generator.git
   cd label-generator

2. Create virtualenv and install:
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt

3. Run the app:
   python app.py

4. Open http://127.0.0.1:5000 and fill the form, then click Generate PDF.

Notes:
- The layout is an approximation of the sample label. Adjust generate_label.py (fonts, sizes, positions) to match exact print templates.
- For production, run behind a WSGI server (gunicorn) and disable debug mode.
