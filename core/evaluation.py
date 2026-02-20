"""
Study evaluation pipeline for the domain-agnostic framework.

Handles PDF text extraction, AI model invocation, response parsing,
and N-context evaluation dictionaries.
"""

import numpy as np
import os

from .columns import make_column_name, sanitize_factor_name
from .prompts import create_prompt, build_glossary_definitions


def get_info_from_pdf(pdf_path):
    """
    Extract text from a PDF file, sanitizing surrogate characters.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        str: Extracted text, or error message string.
    """
    from PyPDF2 import PdfReader

    text = ""
    try:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text.encode("utf-8", "ignore").decode("utf-8")
    except Exception as e:
        text = f"Error reading PDF: {e}"
        print(text)
    return text


def chunk_study_text(study_text, max_budget):
    """
    Split study text into chunks if it exceeds the character budget.

    Args:
        study_text: Full study text.
        max_budget: Maximum characters per chunk.

    Returns:
        str: Original text or chunked text with XML document_part tags.
    """
    if max_budget <= 0 or len(study_text) <= max_budget:
        return study_text

    num_chunks = (len(study_text) + max_budget - 1) // max_budget
    target_chunk_size = (len(study_text) + num_chunks - 1) // num_chunks

    chunks = [study_text[i:i + target_chunk_size] for i in range(0, len(study_text), target_chunk_size)]

    result = ""
    for i, chunk in enumerate(chunks):
        result += f"<document_part index='{i+1}' total_parts='{len(chunks)}'>\n{chunk}\n</document_part>\n"
        if i < len(chunks) - 1:
            result += "NOTE: This is not the full document content. I will provide additional parts. Do not proceed with the evaluation task yet. Await the final part and instruction.\n"
        else:
            result += "NOTE: This is the final part of the document. You can now process the complete document content and proceed with the evaluation task outlined below.\n"
    return result


def parse_ai_response(response_text, config):
    """
    Parse AI model response into evaluation dictionaries.

    Extracts context evaluation dicts, metadata, and reasoning log
    from executable Python code returned by the AI.

    Args:
        response_text: Raw text response from the AI model.
        config: DomainConfig dictionary.

    Returns:
        dict with keys:
            - 'evaluations': {context_id: {factor_name: score}} for each context
            - 'first_author': str
            - 'publication_year': str
            - 'study_type': str
            - 'reasoning_log_text': str
    """
    # Strip markdown code blocks if present
    code_to_execute = response_text.strip()
    if "```python" in code_to_execute:
        start_idx = code_to_execute.find("```python") + len("```python")
        end_idx = code_to_execute.find("```", start_idx)
        if end_idx != -1:
            code_to_execute = code_to_execute[start_idx:end_idx].strip()

    # Execute in controlled scope
    local_scope = {"np": np}
    exec(code_to_execute, {"np": np}, local_scope)

    # Extract per-context evaluations
    evaluations = {}
    for ctx in config["contexts"]:
        var_name = f"{ctx['id'].lower()}_evaluations"
        ctx_eval = local_scope.get(var_name, {})
        # Fill missing factors with np.nan
        for factor_name, details in config["glossary"].items():
            if ctx["id"] in details["modes"]:
                ctx_eval.setdefault(factor_name, np.nan)
        evaluations[ctx["id"]] = ctx_eval

    # Default study type from config
    default_type = config["study_types"][0]["label"] if config["study_types"] else "Unknown"

    return {
        "evaluations": evaluations,
        "first_author": local_scope.get("first_author", "Unknown"),
        "publication_year": local_scope.get("publication_year", "YYYY"),
        "study_type": local_scope.get("study_type", default_type),
        "reasoning_log_text": local_scope.get("reasoning_log_text", "No reasoning log provided by AI."),
    }


def get_study_eval(study_text, model_name, config, prompt_max_chars=32000,
                   ai_generate_fn=None, local_client=None, local_model_prefix="local/"):
    """
    Evaluate a study text using an AI model against a domain config.

    This is the main evaluation function that:
    1. Builds the prompt from the config
    2. Handles text chunking if needed
    3. Sends to the AI model
    4. Parses the response into N-context evaluation dicts

    Args:
        study_text: Extracted text from the study.
        model_name: AI model name/identifier.
        config: DomainConfig dictionary.
        prompt_max_chars: Maximum prompt length in characters.
        ai_generate_fn: Callable for cloud AI (e.g., google.colab.ai.generate_text).
        local_client: OpenAI-compatible client for local models.
        local_model_prefix: Prefix indicating local model names.

    Returns:
        dict with keys:
            - 'evaluations': {context_id: {factor_name: score}}
            - 'first_author': str
            - 'publication_year': str
            - 'study_type': str
            - 'reasoning_log_text': str
    """
    if not model_name:
        empty_evals = {}
        for ctx in config["contexts"]:
            empty_evals[ctx["id"]] = {
                name: np.nan for name, details in config["glossary"].items()
                if ctx["id"] in details["modes"]
            }
        return {
            "evaluations": empty_evals,
            "first_author": None,
            "publication_year": None,
            "study_type": config["study_types"][0]["label"] if config["study_types"] else "Unknown",
            "reasoning_log_text": "AI model not selected.",
        }

    # Estimate prompt overhead and chunk study text if needed
    dummy_prompt = create_prompt("", config)
    base_overhead = len(dummy_prompt)
    max_text_budget = prompt_max_chars - base_overhead - 500

    final_study_text = study_text
    if max_text_budget > 0 and len(study_text) > max_text_budget:
        final_study_text = chunk_study_text(study_text, max_text_budget)

    prompt = create_prompt(final_study_text, config)

    try:
        if model_name.startswith(local_model_prefix) and local_client:
            local_model_id = model_name[len(local_model_prefix):]
            response = local_client.chat.completions.create(
                model=local_model_id,
                messages=[{"role": "user", "content": prompt}],
                stream=False,
            )
            full_response_text = response.choices[0].message.content
        elif ai_generate_fn:
            full_response_text = ai_generate_fn(prompt=prompt, model_name=model_name, stream=False)
        else:
            raise RuntimeError(f"No AI backend available for model '{model_name}'")

        return parse_ai_response(full_response_text, config)

    except Exception as e:
        print(f"Error during AI evaluation or parsing: {e}")
        empty_evals = {}
        for ctx in config["contexts"]:
            empty_evals[ctx["id"]] = {
                name: np.nan for name, details in config["glossary"].items()
                if ctx["id"] in details["modes"]
            }
        return {
            "evaluations": empty_evals,
            "first_author": None,
            "publication_year": None,
            "study_type": config["study_types"][0]["label"] if config["study_types"] else "Unknown",
            "reasoning_log_text": f"Error: {e}",
        }


def batch_evaluate_papers(model_name, papers_path, config, dashboard=None,
                          prompt_max_chars=32000, pdf_files_to_process=None,
                          ai_generate_fn=None, local_client=None, local_model_prefix="local/"):
    """
    Evaluate all PDFs in a directory using an AI model.

    Args:
        model_name: AI model name.
        papers_path: Directory containing PDF files.
        config: DomainConfig dictionary.
        dashboard: Optional StudyBenchmarkDashboard instance to update.
        prompt_max_chars: Maximum prompt length.
        pdf_files_to_process: Optional list of specific filenames to process.
        ai_generate_fn: Cloud AI generation function.
        local_client: Local model OpenAI client.
        local_model_prefix: Prefix for local model names.

    Returns:
        list: List of result dicts from get_study_eval for each paper.
    """
    if not os.path.exists(papers_path):
        print(f"Error: papers_path '{papers_path}' does not exist.")
        return []

    if pdf_files_to_process is not None:
        pdf_files = pdf_files_to_process
    else:
        pdf_files = [f for f in os.listdir(papers_path) if f.endswith(".pdf")]

    if not pdf_files:
        print(f"No PDF files found in '{papers_path}'.")
        return []

    reasoning_log_dir = os.path.join(papers_path, "reasoning_log")
    os.makedirs(reasoning_log_dir, exist_ok=True)

    results = []
    for paper_filename in sorted(pdf_files):
        print(f"\n--- Processing: {paper_filename} ---")
        full_pdf_path = os.path.join(papers_path, paper_filename)

        study_text = get_info_from_pdf(full_pdf_path)
        if study_text.startswith("Error reading PDF:"):
            print(f"Skipping {paper_filename} due to PDF reading error.")
            continue

        result = get_study_eval(
            study_text, model_name, config,
            prompt_max_chars=prompt_max_chars,
            ai_generate_fn=ai_generate_fn,
            local_client=local_client,
            local_model_prefix=local_model_prefix,
        )

        # Save reasoning log
        author = result.get("first_author") or os.path.splitext(paper_filename)[0]
        year = result.get("publication_year") or "YYYY"
        log_filename = f"{str(author).replace(' ', '_')}_{year}_{model_name.replace('/', '-')}.txt"
        with open(os.path.join(reasoning_log_dir, log_filename), "w") as f:
            f.write(result.get("reasoning_log_text", ""))

        # Add to dashboard if provided
        if dashboard:
            dashboard.add_evaluation_result(result, model_name)

        results.append(result)

    print("Batch evaluation complete.")
    return results
