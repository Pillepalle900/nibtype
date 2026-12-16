# TypedHand Studio

**TypedHand Studio** is a single-file, responsive web application for **iPad, Smartphone, and Desktop** that converts keyboard text into **your own natural handwriting** and exports directly as a native **`.goodnotes`** notebook archive, **PDF**, or **PNG**.

All processing—including template scanning, stroke vectorization, Apple LZ4 compression, Protobuf wire encoding, and `.goodnotes` archive generation—runs **100% client-side in your browser** with zero backend servers or API keys.

---

## Features

- **Fillable Handwriting Template & Auto-Scanner:**
  - Download an A4 template (`PNG` for Apple Pencil / iPad or `PDF` for printing) with 90 labeled character cells (`A–Z`, `a–z`, `ÄÖÜäöüß`, `0–9`, punctuation, and math symbols) and 4 corner registration markers.
  - Fill it out with your Apple Pencil or pen on paper, then upload the image/photo.
  - The built-in vectorizer locates the 4 corner markers, aligns the grid, filters out light-blue guide lines, thins ink pixels via **Zhang-Suen skeletonization**, and extracts smooth, normalized vector strokes.
- **Single-Character Touch / Pencil Pad:**
  - Fine-tune or draw individual characters directly on a touch-friendly canvas with ascender, x-height, baseline, and descender guides.
  - Unrecorded characters automatically fall back to a built-in vector handwriting font.
  - Auto-saves in `localStorage`, with JSON profile export/import to move your handwriting across devices.
- **Live Multi-Page Handwriting Preview:**
  - Configurable paper sizes (**A4**, **US Letter**, **A5**), rulings (**Lined**, **Grid**, **Dotted**, **Blank**), paper colors, ink colors, font size, pen thickness, line spacing, and natural organic jitter.
- **Native `.goodnotes` Exporter:**
  - Generates a valid `.goodnotes` ZIP archive directly in the browser using `JSZip`.
  - Encodes `schema.pb`, `document.info.pb`, `index.notes.pb`, `index.attachments.pb`, `index.search.pb`, `search/<UUID>`, `index.events.pb`, a multi-page vector background PDF (`attachments/<UUID>` with `/MediaBox` & ruling), per-page stroke records (`notes/<UUID>`), and `thumbnail.jpg`.
  - Strokes are scaled from 72 DPI PDF points to GoodNotes 132 DPI coordinates (`132 / 72`), packed into Troy Hanson TPL (`vuA(v)A(S(uu))A(S(uuuu))vA(f)`), framed as Apple `bv41`…`bv4$` LZ4 streams with RGBA color trailers, and wrapped in length-delimited Protobuf records.

---

## Quick Start

### Option 1: Open Locally
Open `index.html` (or `typedhand_studio.html`) directly in any modern browser, or serve it with a local HTTP server:

```bash
python -m http.server 8080 --bind 0.0.0.0
```

Then open `http://localhost:8080` on your computer, or `http://<YOUR_LOCAL_IP>:8080` on your iPad/Smartphone on the same Wi-Fi network.

### Option 2: Install on iPad / iPhone (Home Screen Web App)
1. Open the hosted URL in **Safari** on your iPad or iPhone.
2. Tap **Share** → **Add to Home Screen**.
3. Launch **TypedHand** full-screen, draw with your Apple Pencil, and export `.goodnotes` files straight into **Goodnotes** via the iOS Share sheet / Files.

---

## Tech Stack

- **UI & Canvas:** Vanilla HTML5, CSS3 (mobile-first responsive layout, safe-area support), JavaScript (ES2020+)
- **Archive & PDF:** `JSZip` (`.goodnotes` ZIP packaging) and `jsPDF` (PDF export) via CDN
- **Binary Encoding:** Custom zero-dependency Protobuf wire writer, Troy Hanson TPL binary serializer, Apple `bv41` LZ4 framer, and minimal PDF 1.4 vector generator
- **Computer Vision:** Client-side corner fiducial detection, bilinear grid warping, Zhang-Suen thinning, and Ramer-Douglas-Peucker polyline simplification

---

## Privacy

Everything runs locally in your browser. No text, handwriting data, images, or exported files are ever uploaded to any external server.
