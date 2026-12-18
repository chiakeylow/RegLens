from file_utils import load_sources, get_file_path, PDF_DIR
from read import read_pdf
from clean import find_repeated_lines, remove_headers_footers


def print_compare(raw_pages: list[dict], cleaned_pages: list[dict], page_index: int = 0) -> None:
    """Show one page before and after cleaning, and which lines were removed."""
    raw, clean = raw_pages[page_index], cleaned_pages[page_index]
    raw_lines = raw["text"].splitlines()
    clean_lines = clean["text"].splitlines()

    # Remove one match at a time, so repeated lines are counted correctly
    remaining = list(clean_lines)
    removed = []
    for line in raw_lines:
        if line in remaining:
            remaining.remove(line)
        else:
            removed.append(line)

    print(f"=== {raw['doc_id']} page {raw['page']} ===")
    print(f"Lines: {len(raw_lines)} before, {len(clean_lines)} after\n")
    print("--- BEFORE ---")
    print(raw["text"])
    print("--- AFTER ---")
    print(clean["text"])
    print("--- REMOVED ---")
    for line in removed:
        print(repr(line)) 

if __name__ == "__main__":
    
    all_pages: list[dict] = []
    for source in load_sources():
        file_path = get_file_path(source)
        if not file_path.exists():
            continue
        raw_pages = read_pdf(file_path, source.id)
        
        cleaned_pages = remove_headers_footers(raw_pages)
        print("%s: %d pages", source.id, len(cleaned_pages))
        all_pages.extend(cleaned_pages)


