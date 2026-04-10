import fitz
import sys

doc = fitz.open(r"e:\MS-DS\Sem-4\Agentic AI\LaunchMind\LaunchMind_Assignment.pdf")
for i, page in enumerate(doc):
    print(f"=== PAGE {i+1} ===")
    print(page.get_text())
doc.close()
