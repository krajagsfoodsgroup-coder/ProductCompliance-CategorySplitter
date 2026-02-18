import fitz  # PyMuPDF
import os
import re
import io
import csv
import shutil
import pytesseract
from PIL import Image
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
from tqdm import tqdm
import pandas as pd

# --- CONFIGURATION ---
DOCS_FOLDER = "Docs_Mar_2024__Feb_2026"
OUTPUT_BASE_FOLDER = "Items_Processed"
REVIEW_FOLDER = "Manual_Review"
LOG_FILE = "extraction_report.txt"
CSV_MANIFEST = "processing_manifest.csv"
START_DATE = datetime(2024, 3, 1)

# List of Non-Food Item IDs
non_food_df = pd.read_excel("Non_Food_Items.xlsx")
NON_FOOD_LIST = non_food_df["No."].tolist()


CATEGORIES = {
    "Nutrition": ["nutrition", "cholesterol", "total fat", "sodium", "protein", "carbohydrate", "fiber", "sugar", "ingredients"],
    "PSS": ["specification", "packing", "packaging", "package", "pack", "case", "pallet", "dimensions", "weight"],
    "PFS": ["formulation", "cn", "creditable"] 
}

def clean_for_matching(text):
    if not text: return ""
    return " ".join(re.sub(r'[^a-z0-9 ]', ' ', text.lower()).split())

def process_single_pdf(filename):
    pdf_path = os.path.join(DOCS_FOLDER, filename)
    item_name = os.path.splitext(filename)[0]
    
    # 1. Date Filter
    mtime = datetime.fromtimestamp(os.path.getmtime(pdf_path))
    if mtime < START_DATE:
        return {"file": item_name, "status": "Skipped: Pre-2024", "is_food": None, "categories": []}

    # 2. Food vs Non-Food Logic
    is_food = not any(nf_id in item_name for nf_id in NON_FOOD_LIST)
    active_categories = {k: v for k, v in CATEGORIES.items() if (is_food or k != "PFS")}

    src = None
    try:
        src = fitz.open(pdf_path)
        matches = {key: [] for key in active_categories.keys()}
        full_text_found = False
        
        for page_num in range(len(src)):
            page = src[page_num]
            text = clean_for_matching(page.get_text("text"))
            
            # OCR Fallback
            if len(text.strip()) < 20:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img = Image.open(io.BytesIO(pix.tobytes()))
                text += " " + clean_for_matching(pytesseract.image_to_string(img))
            
            if text.strip(): full_text_found = True

            for cat, keywords in active_categories.items():
                if any(clean_for_matching(kw) in text for kw in keywords):
                    if page_num not in matches[cat]:
                        matches[cat].append(page_num)

        # 3. Success vs. Manual Review Routing
        found_cats = [cat for cat, pgs in matches.items() if pgs]
        
        if found_cats:
            item_root = os.path.join(OUTPUT_BASE_FOLDER, item_name)
            os.makedirs(item_root, exist_ok=True)
            for cat in found_cats:
                cat_folder = os.path.join(item_root, cat)
                os.makedirs(cat_folder, exist_ok=True)
                new_doc = fitz.open()
                for p in matches[cat]: new_doc.insert_pdf(src, from_page=p, to_page=p)
                new_doc.save(os.path.join(cat_folder, f"{item_name}_{cat}.pdf"))
                new_doc.close()
            return {"file": filename, "status": "Success", "is_food": is_food, "categories": found_cats}
        
        # If no keywords found, route to specific Manual Review subfolder
        reason = "No_Keywords" if full_text_found else "Needs_OCR_Check"
        target_dir = os.path.join(REVIEW_FOLDER, reason)
        os.makedirs(target_dir, exist_ok=True)
        shutil.copy(pdf_path, os.path.join(target_dir, filename))
        
        return {"file": filename, "status": f"Review: {reason}", "is_food": is_food, "categories": []}

    except Exception as e:
        err_dir = os.path.join(REVIEW_FOLDER, "Corrupt_or_Error")
        os.makedirs(err_dir, exist_ok=True)
        shutil.copy(pdf_path, os.path.join(err_dir, filename))
        return {"file": filename, "status": f"Error: {str(e)}", "is_food": is_food, "categories": []}
    finally:
        if src: src.close()

def generate_outputs(results):
    # --- WRITE CSV MANIFEST ---
    with open(CSV_MANIFEST, mode='w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["file", "status", "is_food", "categories"])
        writer.writeheader()
        writer.writerows(results)

    # --- WRITE SUMMARY REPORT ---
    processed = [r for r in results if r['status'] == "Success"]
    reviews = [r for r in results if "Review" in r['status']]
    
    with open(LOG_FILE, "w") as f:
        f.write(f"PROCESSED REPORT - {datetime.now()}\n" + "="*30 + "\n")
        f.write(f"Total Files Scanned: {len(results)}\n")
        f.write(f"Successfully Split: {len(processed)}\n")
        f.write(f"Sent to Manual Review: {len(reviews)}\n\n")
        
        # Example Ratio for Food items
        food_total = [r for r in processed if r['is_food']]
        if food_total:
            miss_nut = sum(1 for r in food_total if "Nutrition" not in r['categories'])
            f.write(f"Food Item Audit: {miss_nut}/{len(food_total)} missing Nutrition tags.\n")

if __name__ == "__main__":
    os.makedirs(OUTPUT_BASE_FOLDER, exist_ok=True)
    os.makedirs(REVIEW_FOLDER, exist_ok=True)
    
    all_files = [f for f in os.listdir(DOCS_FOLDER) if f.lower().endswith(".pdf")]
    
    with ProcessPoolExecutor() as executor:
        results = list(tqdm(executor.map(process_single_pdf, all_files), total=len(all_files)))
    
    generate_outputs(results)
    print(f"\nDone! Check '{CSV_MANIFEST}' for the full item list.")