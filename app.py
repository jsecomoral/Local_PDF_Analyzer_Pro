import os
import sys
import shutil
import re
import gc
import psutil

# --- STEP 1: SILENCIO DE SISTEMA ---
stderr_fd = sys.stderr.fileno()
saved_stderr_fd = os.dup(stderr_fd)
devnull = os.open(os.devnull, os.O_WRONLY)

try:
    os.dup2(devnull, stderr_fd)
    os.environ['GRPC_VERBOSITY'] = 'NONE'
    os.environ['GLOG_minloglevel'] = '3'
    
    import warnings
    import logging
    import argparse
    from rich.console import Console
    from rich.panel import Panel
    from langdetect import detect, DetectorFactory

    import chromadb
    from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, StorageContext, Settings
    from llama_index.core.node_parser import SentenceWindowNodeParser, SentenceSplitter
    from llama_index.core.postprocessor import MetadataReplacementPostProcessor
    from llama_index.vector_stores.chroma import ChromaVectorStore
    from llama_index.embeddings.ollama import OllamaEmbedding
    from llama_index.llms.ollama import Ollama

    DetectorFactory.seed = 0
finally:
    os.dup2(saved_stderr_fd, stderr_fd)
    os.close(saved_stderr_fd)
    os.close(devnull)

console = Console()
OLLAMA_MODEL = "llama3"
EMBED_MODEL = "nomic-embed-text"

def get_ram_usage():
    process = psutil.Process(os.getpid())
    return f"{process.memory_info().rss / 1024 / 1024:.2f} MB"

def detect_pdf_language(pdf_path):
    try:
        documents = SimpleDirectoryReader(input_files=[pdf_path]).load_data()
        sample_text = "".join([doc.get_content()[:500] for doc in documents[:2]])
        lang_code = detect(sample_text)
        mapping = {"es": "Spanish", "en": "English", "fr": "French", "de": "German"}
        return mapping.get(lang_code, "English")
    except:
        return "English"

def setup_pro_rag(pdf_path, db_name, chunk_chars):
    if not db_name:
        db_name = "db_auto_" + re.sub(r'\W+', '', os.path.basename(pdf_path))[:25]
    
    db_path = f"./{db_name}"
    db = chromadb.PersistentClient(path=db_path)
    chroma_collection = db.get_or_create_collection("content")
    
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    if chroma_collection.count() == 0:
        with console.status(f"[bold yellow]Indexando ({chunk_chars} chars)..."):
            node_parser = SentenceWindowNodeParser.from_defaults(
                sentence_splitter=SentenceSplitter(chunk_size=chunk_chars, chunk_overlap=int(chunk_chars*0.1)).split_text,
                window_size=2,
                window_metadata_key="window",
                original_text_metadata_key="original_text"
            )
            documents = SimpleDirectoryReader(input_files=[pdf_path]).load_data()
            for doc in documents:
                doc.set_content(re.sub(r'\s+', ' ', doc.get_content()))
            
            nodes = node_parser.get_nodes_from_documents(documents)
            index = VectorStoreIndex(nodes, storage_context=storage_context, show_progress=True)
    else:
        with console.status(f"[bold blue]Cargando DB: {db_name}..."):
            index = VectorStoreIndex.from_vector_store(vector_store, storage_context=storage_context)
    
    return index

def bulletproof_render(content, lang):
    """Detecta secciones en varios idiomas para aplicar colores correctamente."""
    text = content.replace("**", "")
    console.print(f"\n[bold magenta] REPORT [{lang.upper()}] | RAM: {get_ram_usage()} [/bold magenta]\n")
    
    # Regex que detecta PHASE, FASE, STAGE o ETAPA seguido de un número
    phase_pattern = r'((?:PHASE|FASE|STAGE|ETAPA)\s\d:?)'
    parts = re.split(phase_pattern, text, flags=re.IGNORECASE)
    
    current_color = "white"
    for part in parts:
        segment = part.strip()
        if not segment: continue
        
        # Si el segmento coincide con el patrón de cabecera de fase
        if re.match(phase_pattern, segment, re.IGNORECASE):
            if "1" in segment: current_color = "yellow"
            elif "2" in segment: current_color = "green"
            elif "3" in segment: current_color = "red"
            elif "4" in segment: current_color = "blue"
            
            console.print(f"[bold]{segment.upper()}[/bold]")
        else:
            console.print(Panel(f"[{current_color}]{segment}[/{current_color}]", border_style=current_color))

def main():
    parser = argparse.ArgumentParser(description="Local PDF Analyzer Pro")
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--db", type=str)
    parser.add_argument("--lang", type=str)
    parser.add_argument("--detail", type=int, default=5)
    parser.add_argument("--context", type=int, default=500)
    args = parser.parse_args()

    Settings.llm = Ollama(model=OLLAMA_MODEL, request_timeout=600.0)
    Settings.embed_model = OllamaEmbedding(model_name=EMBED_MODEL)

    final_lang = args.lang if args.lang else detect_pdf_language(args.pdf)
    index = setup_pro_rag(args.pdf, args.db, args.context)
    
    console.print(f"[bold white]Modo:[/bold white] [bold cyan]{final_lang}[/bold cyan] | [bold white]RAM:[/bold white] [bold cyan]{get_ram_usage()}[/bold cyan]")
    
    query_engine = index.as_query_engine(
        similarity_top_k=5, 
        node_postprocessors=[MetadataReplacementPostProcessor(target_metadata_key="window")]
    )

    detail_instruction = "breve" if args.detail < 4 else "exhaustivo" if args.detail > 7 else "técnico"

    # Forzamos que mantenga los encabezados aunque traduzca el contenido
    master_prompt = f"""
    Analiza {os.path.basename(args.pdf)}. RESPONDE SOLO EN {final_lang}. 
    Nivel de detalle: {detail_instruction}. 
    IMPORTANTE: Usa obligatoriamente estos encabezados para estructurar:
    FASE 1: CLASIFICACIÓN
    FASE 2: PUNTOS CLAVE
    FASE 3: TOP 10 INSIGHTS
    FASE 4: RESUMEN EJECUTIVO
    No uses asteriscos.
    """
    
    with console.status(f"[bold green]Generando reporte en {final_lang}..."):
        response = str(query_engine.query(master_prompt))
    
    bulletproof_render(response, final_lang)

    prompt_label = "Pregunta" if final_lang.lower() == "spanish" else "Question"
    while True:
        query = console.input(f"\n[bold yellow]{prompt_label} ({final_lang}) [RAM: {get_ram_usage()}]: [/bold yellow]")
        if query.lower() in ['exit', 'quit']: break
        
        strict_query = f"Responde únicamente en {final_lang}. Pregunta: {query}"
        with console.status(f"[bold blue]Consultando..."):
            bundle = query_engine.query(strict_query)
        console.print(f"\n[bold green]AI ({final_lang}):[/bold green]\n{bundle.response}")

if __name__ == "__main__":
    main()
