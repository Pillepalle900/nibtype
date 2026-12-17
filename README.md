# NibType (V1.1)

**NibType** is a single-file, responsive web application for **iPad, Smartphone, and Desktop** that converts keyboard text into **your own natural handwriting** and exports directly as a native **`.goodnotes`** notebook archive, **PDF**, or **PNG**.

All processing—including template scanning, stroke vectorization, Apple LZ4 compression, Protobuf wire encoding, and `.goodnotes` archive generation—runs **100% client-side in your browser** with zero backend servers or API keys.

---

## Features

- **Glyph Pools (Up to 3 Variants per Character):**
  - Record or scan up to **3 distinct variants** (`V1`, `V2`, `V3`) per character via the tracing pad or multi-template upload (`Variant 1`, `Variant 2`, `Variant 3`, or `Next free slot`).
  - Toggleable **Glyph-Pool Variation** automatically cycles through your recorded shapes so repeated letters look naturally handwritten.
- **Toggleable Natural Imperfections (Jitter & Pen Pressure):**
  - Master **On / Off** switch for organic variation.
  - Adjustable baseline/size/slant jitter and selectable **Stroke Pressure Look** (`Off`, `Ballpoint`, `Fountain Pen` with downstroke emphasis exported straight to `.goodnotes`).
- **Vector Math & LaTeX Formula Engine:**
  - Renders fractions (`\frac{a}{b}`), roots (`\sqrt{x}`, `\sqrt[n]{x}`), superscripts & subscripts (`x^{2}`, `H_{2}O`, `x_1`), and Greek/math symbols (`\alpha`, `\beta`, `\pi`, `\sum`, `\int`, `\Delta`, `\pm`, `\to`) as true handwritten vector strokes.
- **Inline Multi-Color Ink in One Document:**
  - Switch pen colors mid-sentence or per answer box using inline tags (`[rot]...[/rot]`, `[blau]...[/blau]`, `[schwarz]...[/schwarz]`, `[grün]...[/grün]`, `[violett]...[/violett]`, or `[#RRGGBB]...[/]`).
  - Every stroke carries its own RGBA color inside the `.goodnotes` archive.
- **PDF & `.goodnotes` Worksheet Import + Answer Placement:**
  - Import any multi-page **PDF worksheet** or existing **`.goodnotes`** template directly in the browser (via `pdf.js`).
  - Click on the preview canvas to place & drag handwritten answer boxes onto worksheet gaps, and export a `.goodnotes` archive embedding the original PDF pages with your vector strokes on top.
- **Fillable Handwriting Template & Auto-Scanner:**
  - Download an A4 template (`PNG` for Apple Pencil / iPad or `PDF` for printing) with 90 labeled character cells (`A–Z`, `a–z`, `ÄÖÜäöüß`, `0–9`, punctuation, and math symbols) and 4 corner registration markers.
  - Fill it out with your Apple Pencil or pen on paper, then upload the image/photo.
  - The built-in vectorizer locates the 4 corner markers, aligns the grid, filters out light-blue guide lines, thins ink pixels via **Zhang-Suen skeletonization**, and extracts smooth, normalized vector strokes.
- **Single-Character Touch / Pencil Pad:**
  - Fine-tune or draw individual characters directly on a touch-friendly canvas with ascender, x-height, baseline, and descender guides.
  - Unrecorded characters automatically fall back to a built-in vector handwriting font.
  - Auto-saves in `localStorage`, with JSON profile export/import to move your handwriting across devices.
- **Live Multi-Page Handwriting Preview:**
  - **9 Paper Formats:** A4 (Portrait & Landscape), A3 (Portrait & Landscape), A5, B5, US Letter, US Legal, and GoodNotes iPad 4:3.
  - **8 Paper Rulings:** Lined, Wide Lined, Grid (5 mm), Large Grid (10 mm), Dotted, Cornell Notes, Music Staff, and Blank.
  - **Full Typography & Style Controls:** Custom notebook title, font size, pen thickness, line height, letter spacing, slant angle (`-12°` to `+15°`), organic variation/jitter, quick text presets, live character/stroke counter, and ink/paper color swatches (including dark paper).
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
3. Launch **NibType** full-screen, draw with your Apple Pencil, and export `.goodnotes` files straight into **Goodnotes** via the iOS Share sheet / Files.

---

## Tech Stack

- **UI & Canvas:** Vanilla HTML5, CSS3 (mobile-first responsive layout, safe-area support), JavaScript (ES2020+)
- **Archive & PDF:** `JSZip` (`.goodnotes` ZIP packaging) and `jsPDF` (PDF export) via CDN
- **Binary Encoding:** Custom zero-dependency Protobuf wire writer, Troy Hanson TPL binary serializer, Apple `bv41` LZ4 framer, and minimal PDF 1.4 vector generator
- **Computer Vision:** Client-side corner fiducial detection, bilinear grid warping, Zhang-Suen thinning, and Ramer-Douglas-Peucker polyline simplification

---

## Privacy

Everything runs locally in your browser. No text, handwriting data, images, or exported files are ever uploaded to any external server.

Private, non-commercial open-source project.
