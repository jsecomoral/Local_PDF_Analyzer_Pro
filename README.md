# 🚀 Local PDF Analyzer Pro: Large-Scale Document RAG

A high-performance document analyzer specifically designed for **large-volume PDFs**. While other tools attempt to load the entire text into the model's working memory (consuming massive resources), this program implements an extremely efficient **Small-to-Big Retrieval** architecture.



## 🧠 Technical Philosophy: RAG vs. Full Context Loading

Most local PDF analyzers require expensive hardware (at least **16 GB of RAM**) to process long documents before you can even ask the first question. 

**Local PDF Analyzer Pro** breaks this barrier:
- **Small-to-Big Retrieval:** Instead of saturating the context window, the system indexes the PDF into "small chunks" and only retrieves the relevant information, expanding it to a "big context" only when the AI needs it (small-to-big modular recursive RAG approach)
- **Extreme Efficiency:** Capable of analyzing books with hundreds of pages on devices with limited resources where other systems would crash.
- **Instant Loading:** Thanks to its persistent vector database (ChromaDB), once a document is indexed, you won't have to wait again. Access is immediate in future sessions.



## 🌟 Key Features

- **Smart Language Detection:** The program automatically identifies the PDF's language and adapts the report and chat to that language natively.
- **Multilingual Control:** You can force a specific language using the `--lang` flag (e.g., analyze a German PDF and receive responses in Spanish).
- **Real-Time RAM Monitor:** Full control over resource consumption displayed directly in the terminal prompt.
- **Professional Visual Formatting:** Reports are structured and color-coded by phases for quick insight reading.

## 🛠️ Installation & Requirements

1. **Ollama:** Ensure you have [Ollama](https://ollama.com) installed.
2. **Local Models:** Download the required models:
   - `ollama pull llama3`
   - `ollama pull nomic-embed-text`
3. **Environment with Pixi:** Run `pixi install` to set up all dependencies.

## 🚀 Quick Start

Example execution for an exhaustive analysis:

`python app.py --pdf large_book.pdf --db my_library --detail 8 --context 1500 --lang spanish`

This execution analyzes the large_book.pdf, using a context windows of 1500 (large enough to capture multiple pages) and produces a summary output in Spanish language

### Available Flags:
- `--pdf`: Path to the file (Required).
- `--db`: Custom name for the persistent database (Prevents re-indexing).
- `--lang`: Forces the output language (Overrides auto-detection).
- `--detail`: Exhaustiveness level (1-10). Controls analysis depth.
- `--context`: Chunk size in characters (500-4000). Optimizes technical search.

---
**Efficiency, Privacy, and Local Power.**
